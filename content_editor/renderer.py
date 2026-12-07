import inspect
import warnings
from collections import deque
from collections.abc import Sequence
from contextvars import ContextVar
from functools import cached_property

from django.core.cache import cache
from django.core.exceptions import ImproperlyConfigured
from django.template import Context, Engine
from django.utils.functional import SimpleLazyObject
from django.utils.safestring import mark_safe

from content_editor.contents import contents_for_item


__all__ = (
    "PluginNotRegisteredError",
    "RegionRenderer",
    "default_context",
    "render_in_context",
    "template_renderer",
)


class PluginNotRegisteredError(Exception):
    """
    Exception raised when encountering a plugin which isn't known to the
    renderer.
    """


def default_context(plugin, context):
    """
    Return the default context for plugins rendered with a template, which
    simply is a single variable named ``plugin`` containing the plugin
    instance.
    """
    return {"plugin": plugin}


def render_in_context(context, template, local_context=None):
    """Render using a template rendering context

    This utility avoids the problem of ``render_to_string`` requiring a
    ``dict`` and not a full-blown ``Context`` instance which would needlessly
    burn CPU cycles."""

    if context is None:
        context = Context()

    if not hasattr(template, "render"):  # Quacks like a template?
        try:
            engine = context.template.engine  # ty: ignore[missing-union-attribute]
        except AttributeError:
            engine = Engine.get_default()

        if isinstance(template, (list, tuple)):
            template = engine.select_template(template)
        else:
            template = engine.get_template(template)

    with context.push(local_context):
        return template.render(context)


def template_renderer(template_name, local_context=default_context, /):
    """
    Build a renderer for the region renderer which uses a template (or a list
    of templates) and optionally a local context function. The context contains
    the site-wide context variables too when invoked via ``{% render_region %}``

    The children of containers are available as ``children``.
    """

    def renderer(plugin, context, children=None):
        local = local_context(plugin, context)
        if children is not None:
            local = {**local, "children": children}
        return render_in_context(context, template_name, local)

    return renderer


# See RegionRenderer.register()
_default_marks = {"default"}
_plugin = 0
_renderer = 1
_subregion = 2
_marks = 3
_fetch = 4

# Maps id(container) to the list of its children while rendering a region
_children = ContextVar("content_editor_children", default=None)


def _with_children(children, function, *args):
    token = _children.set(children)
    try:
        return function(*args)
    finally:
        _children.reset(token)


class _Child:
    """
    A child of a container. Offers the child's ``plugin`` and the return value
    of its renderer as ``rendered``, and renders as the child's HTML.
    """

    def __init__(self, renderer, plugin, context, children):
        self.plugin = plugin
        self._renderer = renderer
        self._context = context
        self._children = children

    @cached_property
    def rendered(self):
        return _with_children(
            self._children,
            self._renderer.render_plugin,
            self.plugin,
            self._context,
        )

    def __html__(self):
        return mark_safe(self.rendered)

    __str__ = __html__


class _Children(Sequence):
    """
    The children of a container, as a sequence of ``_Child`` nodes. Offers the
    return value of ``render_siblings`` as ``rendered``, which is the
    concatenated HTML of the children (using subregions) by default.
    """

    def __init__(self, renderer, plugins, context, children):
        self._renderer = renderer
        self._plugins = plugins
        self._context = context
        self._children = children
        self._nodes = [
            _Child(renderer, plugin, context, children) for plugin in plugins
        ]

    def __getitem__(self, index):
        return self._nodes[index]

    def __len__(self):
        return len(self._nodes)

    @cached_property
    def rendered(self):
        return _with_children(
            self._children,
            self._renderer.render_siblings,
            self._plugins,
            self._context,
        )

    def __html__(self):
        return self.rendered

    __str__ = __html__


class RegionRenderer:
    """
    The region renderer knows how to render single plugins and also complete
    regions.

    The basic usage is to instantiate the region renderer, register plugins
    and render a full region with it.
    """

    def __init__(self):
        self._plugins = {}
        self._handlers = {
            key[7:]: getattr(self, key)
            for key in dir(self)
            if key.startswith("handle_")
        }

    def copy(self):
        """
        Return a shallow copy of the renderer
        """
        obj = self.__class__()
        obj._plugins = dict(self._plugins)
        return obj

    def unregister(self, *plugins, keep=()):
        """
        Unregister plugins

        You can either pass a list of plugins which should be unregistered:

        .. code-block:: python

            renderer.unregister(HTML, RichText)

        Or you can specify which plugins should be kept:

        .. code-block:: python

            renderer.unregister(keep=(HTML, RichText))

        You cannot do both at the same time.

        Plugins can either be the plugin classes themselves or base classes.
        """
        if bool(plugins) == bool(keep):
            raise ImproperlyConfigured(
                "Only ever provide either a list of plugins or a list of plugins to keep."
            )

        test = (
            (lambda cls: not issubclass(cls, plugins))
            if plugins
            else (lambda cls: issubclass(cls, tuple(keep)))
        )
        self._plugins = {
            plugin: cfg for plugin, cfg in self._plugins.items() if test(plugin)
        }

    def register(
        self,
        plugin,
        renderer,
        /,
        *,
        subregion="default",
        marks=_default_marks,
        fetch=True,
    ):
        """
        Register a plugin class

        The renderer is either a static value or a function which always
        receives two arguments: The plugin instance and the context. When using
        ``{% render_region %}`` and the Django template language the context
        will be a Django template ``Context`` (or even ``RequestContext``)
        instance.

        The optional keyword arguments are:

        - ``subregion: str = "default"``: The subregion for this plugin as a
          string or as a callable accepting a single plugin instance. A
          matching ``handle_<subregion>`` callable has to exist on the region
          renderer instance or rendering **will** crash loudly.
        - ``marks: Set[str] = {"default"}``: The marks of this plugin. Marks
          only have the meaning you assign to them. Marks are preferrable to
          running ``isinstance`` on plugin instances especially when using the
          same region renderer class for different content types (e.g. pages
          and blog articles).
        - ``fetch = True``: By default a plugin is fetched from the database;
          setting this to ``False`` allows registering plugin classes which
          shouldn't be fetched from the database.

        The renderer of containers (plugin models with ``container = True``)
        receives the children as a third argument, a sequence of nodes with
        ``plugin`` and ``rendered`` (the return value of the child's renderer)
        attributes. The sequence's ``rendered`` attribute contains the return
        value of ``render_siblings``. Nodes and the sequence render as HTML in
        templates.
        """
        if not isinstance(plugin, (list, tuple)):
            plugin = [plugin]

        for p in plugin:
            container = getattr(p, "container", False)
            if callable(renderer) and len(inspect.signature(renderer).parameters) < (
                3 if container else 2
            ):
                raise ImproperlyConfigured(
                    f"The renderer function {renderer} has less than the"
                    f" {'three' if container else 'two'} required arguments."
                )

            if p in self._plugins:
                warnings.warn(
                    f"The plugin {p} has already been registered with {self.__class__} before.",
                    stacklevel=2,
                )

            if p._meta.proxy and fetch:
                warnings.warn(
                    f'The plugin {p} is a proxy but is also registered with the default "fetch=True". This can cause plugins to be fetched (and rendered) twice.',
                    stacklevel=2,
                )

            self._plugins[p] = (p, renderer, subregion, marks, fetch)

    def plugins(self, *, fetch=True):
        """
        Return a list of all registered plugin classes

        By default and because of backwards compatibility concerns the method
        only returns plugins which have been registered for fetching.
        """
        return [
            cfg[_plugin]
            for cfg in self._plugins.values()
            if (cfg[_fetch] if fetch else True)
        ]

    def _config(self, plugin):
        try:
            return self._plugins[plugin.__class__]
        except KeyError as exc:
            raise PluginNotRegisteredError(
                f"Plugin {plugin._meta.label_lower} is not registered"
            ) from exc

    def render_plugin(self, plugin, context):
        """
        Render a single plugin using the registered renderer
        """
        config = self._config(plugin)
        renderer = config[_renderer]
        if not callable(renderer):
            return renderer
        if getattr(plugin, "container", False):
            children = _children.get() or {}
            return renderer(
                plugin,
                context,
                _Children(self, children.get(id(plugin), []), context, children),
            )
        return renderer(plugin, context)

    def subregion(self, plugin):
        """
        Return the subregion of a plugin instance
        """
        subregion = self._config(plugin)[_subregion]
        if callable(subregion):
            return subregion(plugin)
        return subregion

    def takewhile_subregion(self, plugins, subregion):
        """
        Yield all plugins from the head of the ``plugins`` deque as long as
        their subregion equals ``subregion``.
        """
        while plugins and self.subregion(plugins[0]) == subregion:
            yield plugins.popleft()

    def marks(self, plugin):
        """
        Return the marks of a plugin instance
        """
        marks = self._config(plugin)[_marks]
        if callable(marks):
            return marks(plugin)
        return marks

    def takewhile_mark(self, plugins, mark):
        """
        Yield all plugins from the head of the ``plugins`` deque as long as
        their marks include ``mark``.
        """
        while plugins and mark in self.marks(plugins[0]):
            yield plugins.popleft()

    def handle(self, plugins, context):
        """
        Runs the ``handle_<subregion>`` handler for the head of the ``plugins``
        deque.

        This method requires that a matching handler for all values returned by
        ``self.subregion()`` exists.

        You probably want to call this method when overriding the rendering of
        a complete region.
        """
        plugins = deque(plugins)
        while plugins:
            yield from self._handlers[self.subregion(plugins[0])](plugins, context)

    def handle_default(self, plugins, context):
        """
        Renders plugins from the queue as long as there are plugins belonging
        to the ``default`` subregion.
        """
        for plugin in self.takewhile_subregion(plugins, "default"):
            yield self.render_plugin(plugin, context)

    def render_siblings(self, plugins, context):
        """
        Render a list of siblings, that is, the top level of a region or the
        children of a container. Subregions only ever group siblings.

        Concatenates the output of the subregion handlers to HTML. Override
        this method to produce other output, e.g. a list for JSON.
        """
        return mark_safe("".join(self.handle(plugins, context)))

    def _tree(self, plugins):
        """
        Return the top level plugins and a mapping of ``id(container)`` to the
        children of each container. Plugins belong to the closest preceding
        container with a lower ``depth``.
        """
        top, children, stack = [], {}, []
        for plugin in plugins:
            depth = getattr(plugin, "depth", 0)
            while stack and stack[-1][0] >= depth:
                stack.pop()
            (children[id(stack[-1][1])] if stack else top).append(plugin)
            if getattr(plugin, "container", False):
                children[id(plugin)] = []
                stack.append((depth, plugin))
        return top, children

    def render_region(self, *, region, contents, context):
        """
        Render one region.
        """
        top, children = self._tree(contents[region.key])
        return _with_children(children, self.render_siblings, top, context)

    def render_regions(self, *, regions, contents, context):
        """
        Render multiple regions.

        This method should return a dictionary.
        """
        return {
            region.key: self.render_region(
                region=region, contents=contents, context=context
            )
            for region in regions
        }

    # Main external rendering API

    def regions_from_contents(self, contents, **kwargs):
        """
        Return an opaque object encapsulating
        :mod:`content_editor.contents.Contents` and the logic required to
        render them.

        All you need to know is that the return value has a ``regions``
        attribute containing a list of regions and a ``render`` method
        accepting a region key and a context instance.
        """
        return _Regions(contents=contents, renderer=self, **kwargs)

    def regions_from_item(self, item, /, *, inherit_from=None, timeout=None, **kwargs):
        """
        Return an opaque object, see
        :func:`~content_editor.renderer.RegionRenderer.regions_from_contents`

        Automatically caches the return value if ``timeout`` is truthy. The
        default cache key only takes the ``item``'s class and primary key into
        account. You may have to override the cache key by passing
        ``cache_key`` if you're doing strange^Wadvanced things.
        """
        if timeout and kwargs.get("cache_key") is None:
            kwargs["cache_key"] = f"regions-{item._meta.label_lower}-{item.pk}"

        contents = SimpleLazyObject(
            lambda: contents_for_item(item, self.plugins(), inherit_from=inherit_from)
        )
        return self.regions_from_contents(contents, timeout=timeout, **kwargs)


class _Regions:
    """
    Opaque object implementing the following interface:

    - ``regions``: A list of regions used for the content editor ``Contents``
      instance.
    - ``render(region_key, context)``: A function which actually runs the
      renderer.
    """

    def __init__(self, *, contents, renderer, cache_key=None, timeout=None):
        self._contents = contents
        self._renderer = renderer
        self._cache_key = cache_key
        self._timeout = timeout
        self._result = None

    def _rendered(self, context):
        # All regions are rendered at once, and only once. The context of the
        # first render() call is used for all regions.
        if self._result is not None:
            return self._result
        caching = self._cache_key and self._timeout
        if caching and (result := cache.get(self._cache_key)) is not None:
            self._result = result
            return result
        result = self._renderer.render_regions(
            regions=self.regions, contents=self._contents, context=context
        )
        if caching:
            cache.set(self._cache_key, result, timeout=self._timeout)
        self._result = result
        return result

    @property
    def regions(self):
        return self._contents.regions

    def render(self, region_key, context):
        rendered = self._rendered(context)
        return rendered.get(region_key, "")
