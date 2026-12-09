import warnings

from django.core.exceptions import ImproperlyConfigured
from django.db import models


__all__ = ("Region", "Template", "Type", "create_plugin_base")


class Type(dict):
    _REQUIRED = {"key"}

    def __init__(self, **kwargs):
        missing = self._REQUIRED - set(kwargs)
        if missing:
            raise TypeError(
                f"Missing arguments to {self.__class__.__name__}: {missing}"
            )
        super().__init__(**kwargs)

    def __getattr__(self, attr):
        try:
            return self[attr]
        except KeyError as exc:
            raise AttributeError(f"Unknown attribute {attr!r}") from exc

    def __hash__(self):
        return hash(self.key)


class Region(Type):
    _REQUIRED = {"key", "title", "inherited"}

    def __init__(self, *, key, **kwargs):
        kwargs.setdefault("inherited", False)
        if key == "regions":
            raise ImproperlyConfigured("'regions' cannot be used as a Region key.")
        elif key.startswith("_"):
            raise ImproperlyConfigured(f"Region key {key!r} cannot start with '_'.")
        elif not key.isidentifier():
            raise ImproperlyConfigured(f"Region key {key!r} is no identifier.")
        super().__init__(key=key, **kwargs)


class Template(Type):
    _REQUIRED = {"key", "template_name", "title", "regions"}

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        warnings.warn(
            "Template is deprecated, use feincms3's TemplateType instead.",
            DeprecationWarning,
            stacklevel=2,
        )


class PluginBase(models.Model):
    """
    Abstract base class for content editor plugins.

    This class is used by create_plugin_base() to create plugin base classes.
    It serves as a marker to identify plugin models in system checks.

    Plugins which contain other plugins (the following plugins with a greater
    ``depth``) set ``container = True``.
    """

    container = False

    class Meta:
        abstract = True

    def __str__(self):
        return f"{self._meta.label}<region={self.region} ordering={self.ordering} pk={self.pk}>"  # pragma: no cover  # ty: ignore[missing-attribute]

    @classmethod
    def get_queryset(cls):
        return cls.objects.all()

    @classmethod
    def concrete_plugins(cls):
        """
        Return this class and all its subclasses which are neither abstract
        nor proxies, e.g. for passing them as ``plugins`` to
        ``contents_for_item``
        """
        plugins = []
        queue = [cls]
        while queue:
            model = queue.pop(0)
            if not model._meta.abstract and not model._meta.proxy:
                plugins.append(model)
            queue.extend(model.__subclasses__())
        return list(dict.fromkeys(plugins))


def create_plugin_base(content_base):
    """
    Create and return a base class for plugins

    The base class contains a ``parent`` foreign key and the required
    ``region``, ``ordering`` and ``depth`` fields.
    """

    class PluginBaseImpl(PluginBase):
        parent = models.ForeignKey(
            content_base,
            related_name="%(app_label)s_%(class)s_set",
            on_delete=models.CASCADE,
        )
        region = models.CharField(max_length=255)
        ordering = models.IntegerField(default=0)
        depth = models.PositiveSmallIntegerField(default=0)

        class Meta:
            abstract = True
            app_label = content_base._meta.app_label
            ordering = ["ordering"]

    return PluginBaseImpl
