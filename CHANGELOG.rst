==========
Change log
==========

Next version
============

- Dropped support for Python 3.10, Django 4.2 and Django 5.1. The minimum
  versions are now Python 3.11 and Django 5.2.
- Switched to ``functools.cached_property`` since Django's
  ``cached_property`` is deprecated in Django's main branch.
- **Security:** Restricted cloning to plugins contained in the inline's
  ``get_queryset(request)``, so users who may add but not view a plugin type
  (or plugins hidden by the inline's queryset) cannot clone existing plugins
  through crafted requests. This is hardening, since cloning still only copies
  plugins of the object being edited. ``CloneForm`` accepts an optional
  ``querysets`` argument restricting the plugins which may be cloned.

11.1.1 (2026-12-09)
===================

- Started type checking the package with `ty <https://docs.astral.sh/ty/>`__
  and django-types as a pre-commit hook. pre-commit.ci skips it since it
  needs network access to install the project's dependencies.
- Changed ``ContentEditor.render_change_form`` to add the content editor's
  media to the context before calling ``super()`` instead of patching the
  response's ``context_data`` afterwards.
- Changed dragging so that the pointer has to move sideways by 70% of an
  indentation instead of half of it before the depth changes. Dragging
  slightly askew no longer moves plugins into or out of containers by
  accident.
- Added a brief highlight of dropped plugins, so that it is visible where they
  ended up.
- Imported ``mark_safe`` from ``django.utils.safestring`` instead of
  ``django.utils.html``, which only re-exports it.
- Added a ``concrete_plugins()`` classmethod to plugin base classes which
  returns all concrete (neither abstract nor proxy) plugin models derived from
  them, e.g. for passing them to ``contents_for_item``.
- Made Cmd+click select plugins on macOS, where Ctrl+click opens the context
  menu instead of selecting.

11.1 (2026-12-05)
=================

- ``.content-editor-invisible`` (plugins of other regions, inactive tabbed
  fieldsets, deactivated plugins) uses ``display: none`` instead of
  ``visibility: hidden``. The contents no longer pile up at the top of the
  editor, where ``IntersectionObserver`` reported them as visible: rich text
  editors which start lazily when they come near the viewport started for
  every region on load. Widgets which measure themselves while hidden get no
  dimensions anymore; the next django-imagefield release positions
  its PPOI point without them.

11.0.3 (2026-12-05)
===================

- Made the Alt+Shift+Left/Right shortcuts for outdenting and indenting work
  in editors using iframes such as CKEditor 4.
- Changed dragging so that the depth follows the horizontal movement of the
  pointer instead of its position: dragging straight down keeps the depth,
  moving left by one indentation outdents by one level. Items are usually
  grabbed at their title, which used to drop them at the deepest level
  allowed, so moving them out of a container was hard to discover.
- Separated consecutive containers: outlines have a top edge, and a container
  directly following the end of another container starts further down.
  Containers are coloured by their nesting level, so consecutive containers at
  the same level looked like one.

11.0.2 (2026-12-05)
===================

- Sped up drawing the container outlines on large pages by reading the
  positions of all plugins at once instead of forcing a layout of the page for
  every container.

11.0.1 (2026-11-26)
===================

11.0 (2026-11-26)
=================

- Made the structure of large pages easier to read: plugins are closed cards
  with a visible border, containers have rails coloured by nesting level and
  an end label, the containers of the hovered or focused plugin are
  highlighted, and the sticky region tabs show the containers containing the
  topmost visible plugin.
- Made the controls in plugin headers and the insert buttons neutral until
  they are used, and made adding plugins possible using the keyboard.
- Replaced all literal colours with Django's admin CSS variables and added
  ``--ce-*`` variables for theming the editor, see the theming section in the
  admin classes documentation. ``--admin-border-strong`` and
  ``--admin-radius`` are used if a theme sets them.

10.0 (2026-11-13)
=================

- Fixed plugins whose ``regions`` restriction evaluates to an empty set (e.g.
  ``deny_regions`` denying all regions) being allowed in every region.
- Fixed the clone dialog: canceling it still cloned the selected plugins on
  the next save.
- Restricted cloning to plugins of the edited object which the user may add.
  Crafted requests could clone plugins of other objects or arbitrary models.
  ``CloneForm`` requires the plugin models which may be cloned as ``plugins``
  argument now.
- Fixed dragging also moving inlines selected in other regions.
- Fixed a server error when posting an empty ``depth``.
- Fixed server errors when cloning with invalid or out of range data.
- Changed the object returned by ``regions_from_item`` and
  ``regions_from_contents`` to render the regions only once. Previously, all
  regions were rendered again for each ``render()`` call. The context passed to
  the first ``render()`` call is now used for all regions.

10.0a2 (2026-10-28)
===================

- Changed ``compute_depths`` to group plugins by their ``parent`` foreign key.
  It used the first foreign key to the content model, which may be another
  field, e.g. a link target. The ``content_model`` argument has been removed,
  the plugins of several content models can be passed at once.

10.0a1 (2026-10-28)
===================

Upgrading: every plugin model gets a ``depth`` field, so run
``makemigrations`` and migrate, also if you don't use sections. Plugin
containers replace the closer-based ``sections``; see the documentation for
migrating existing content using ``compute_depths``, and upgrade feincms3 at
the same time so that its renderer knows containers. See the "Upgrading to
10.0" page in the documentation for step by step instructions.

- Added the ``region`` and ``ordering`` fields to ``ContentEditorInline``
  fieldsets (or fields) automatically if they are missing, and removed the
  ``content_editor.E001`` system check which required listing them.
- Moved the ``RegionRenderer`` (including subregions, marks and the
  ``{% render_region %}`` template tag) from feincms3 into the new
  ``content_editor.renderer`` module and the ``content_editor`` template tag
  library.
- Added a ``depth`` field to plugins created by ``create_plugin_base``, which
  stores the nesting of plugins explicitly. Projects have to generate
  migrations for their plugin models. Plugin models overriding ``depth`` with
  a field of their own are rejected (``content_editor.E005``).
- Added the ``container`` attribute to plugin models (``False`` by default on
  ``PluginBase``), which replaces plugins opening (``sections = 1``) and
  closing (``sections = -1``) sections. ``depth`` is added to the inline forms
  automatically, normalized when saving, and kept relative to the root when
  cloning plugins. ``sections`` is deprecated
  (``content_editor.W001``), and an admin cannot use both
  (``content_editor.E004``).
- Added editor support for containers: the horizontal pointer position chooses
  the depth when dropping anywhere, items can be indented and outdented using
  buttons and Alt+Shift+Left/Right, new items take the depth of their
  position (with one "+" per level where containers end, also at the end of
  a region), and containers are moved to other regions together with their
  contents. Containers ending at the same item are drawn with increasing
  space below them.
- Added depth-based container rendering to the ``RegionRenderer``: renderers
  of container plugins receive the rendered children as a third argument, and
  ``render_siblings`` renders the top level of a region and the children of
  each container. The output isn't restricted to HTML: overriding
  ``render_siblings`` to return lists generates nested JSON, using the
  ``rendered`` attribute of the children.
- Added ``content_editor.migrations_utils.compute_depths`` for data migrations
  computing ``depth`` from closer-based sections. Openers and closers may be
  passed as querysets, which is required for proxies sharing a table such as
  JSON plugins.
- Translated all messages to every shipped language, and renamed the
  ``zh_CN`` catalog to ``zh_Hans`` so that it's used for Django's ``zh-hans``
  language code. The deprecated ``zh-cn`` code isn't translated anymore, the
  same as in Django itself.
- Renamed sections to containers in the editor, including the CSS classes
  (``.order-machine-section`` is now ``.order-machine-container``,
  ``dialog.section-delete`` is now ``dialog.container-delete``), the
  ``sections.js`` module (now ``containers.js``) and the deletion dialog's
  messages.
- Set the module of inlines created using ``ContentEditorInline.create`` to
  the plugin model's module instead of ``django.forms.widgets``.

9.2 (2026-10-27)
================

- Drew sections which are still open at the end of a region open-ended.
- Added the closing plugin automatically when adding a section opener, if
  there's exactly one plugin closing a single section.
- Asked whether only the section or the section and its contents should be
  marked for deletion when marking a section opener for deletion.
- Allowed dragging items out of sections which are still open at the end of a
  region by moving the pointer into the indentation of an outer level; the
  required closing plugins are added automatically.
- Determined the drop position from the pointer position inside the whole
  order machine instead of only the inline below the pointer, and showed
  exactly one drop indicator per gap, at the depth the dropped items will have.
- Fixed the editor failing to initialize when the browser blocks access to
  ``localStorage``.
- Fixed restoring collapsed inlines after saving; they were uncollapsed again
  unless "Collapse all items" was active.
- Uncollapsed sections containing inlines with errors, and kept inlines of
  collapsed sections nested in uncollapsed sections hidden after reloading.

9.1 (2026-10-26)
================

9.1a3 (2026-10-20)
==================

- Switched from the deprecated ``JS(src, {...})`` form of django-js-asset to
  ``Script(src, **attrs)``.

9.1a2 (2026-10-01)
==================

- Added Django 6.1 to the CI.
- Fixed a deprecation warning because of the way the import map was defined.


9.1a1 (2026-09-28)
==================

- Avoided submitting the clone from region form when canceling.
- Fixed the mapping from an inline's DOM id back to its plugin: the formset
  prefix is now matched exactly after stripping the form index instead of
  matching the longest prefix the id starts with. Proxy models of the same
  concrete model all inherit the same default formset prefix, and Django
  disambiguates the duplicates by appending ``-2``, ``-3``, ... -- which the
  prefix match confused with the third and fourth form of the undecorated
  prefix. Cloning such a plugin submitted the wrong model and therefore changed
  the plugin's type.
- Changed cloning to fetch plugins using the plugin model's own
  ``get_queryset()`` instead of the plain base manager, so that plugin models
  which share a table (and downcast their instances) keep their type.
- Fixed the move-to-region dropdown to actually honor the plugin's allowed
  regions; it looked them up by a key which the editor context never contained,
  so it always offered all regions. The region a plugin currently is in stays
  offered even when the plugin isn't allowed there, so that content predating a
  restriction can still be moved out.
- Updated the media and import map handling for DEP 0022 and django-js-asset
  5.0a1.


9.0 (2026-06-12)
================

- Dropped support for Django versions older than 4.2. This is a prerequisite
  for modernizing the content editor JavaScript, since Django only switched the
  ``formset:added`` / ``formset:removed`` events to native ``CustomEvent``
  instances in Django 4.1.
- Restructured the content editor JavaScript into native ES modules, split by
  concern (context, regions/rights, order machine, drag and drop, sections,
  cloning) with a single central initialization. The modules are loaded through
  an import map so that hashed static file storage keeps working. Bumped the
  django-js-asset dependency so that we can use the new import map utilities.
- Removed the jQuery dependency from the content editor JavaScript; it is now
  vanilla JavaScript. jQuery is only still used as the DOM-ready hook so that
  initialization runs after Django's admin inline setup.
- **Backwards incompatible:** the ``content-editor:activate`` and
  ``content-editor:deactivate`` events are now native ``CustomEvent`` instances.
  The affected inline is passed as ``event.detail.inline`` (a DOM element) and
  the plugin's formset prefix as ``event.detail.prefix``, instead of the inline
  being a second, jQuery-wrapped handler argument. See the quickstart guide for
  how to write listeners that support both the old and the new behavior.
- Fixed a rights handling bug: it was possible to add plugins to an instance
  that has no regions at all. Adding now requires a valid, non-unknown region.


8.1 (2026-02-05)
================

- Fixed the ordering calculation when cloning content: The gap for the new
  cloned content already had the correct size, but the base ordering value was
  incorrect.
- Fixed the ordering calculation again.
- Added ``role="button"`` to plugin buttons to avoid link styles.
- Added testing using Django 6.0 and Python 3.14.
- Added a Django system check (with INFO severity) to detect non-abstract base
  classes when creating plugins. The check does not warn about proxy models
  since they are expected to inherit from non-abstract base classes.


8.0 (2025-08-25)
================

- Implemented cloning of plugins between regions.
- Replaced the plugin expanding and collapsing animation with a version for
  modern browsers.
- Made the content editor region tabs stick to the top of the browser window
  when scrolling down.
- Saved the editor state in the URL instead of using session storage because
  this allows loading a specific region explicitly.
- Fixed a bug where the section highlighting was broken when the the last
  plugin in a region wasn't visible at all.
- Refactored the JavaScript a bit, it's still ugly though.


7.4 (2025-07-02)
================

- Introduced ``RefinedModelAdmin`` as a lightweight base class providing common
  admin enhancements (currently save shortcuts). The ``ContentEditor`` now
  inherits from this base class, and ``RefinedModelAdmin`` can be used
  independently for regular model admins that want these tweaks.
- Reorganized the documentation and modified the quickstart section to no
  longer mention or recommend CKEditor 4.
- Dropped some CSS rules which prevented usage of ``position: sticky`` in the
  admin.


7.3 (2025-06-23)
================

- Removed mentions of the ``Template`` type from the docs and deprecated the
  class. django-content-editor never used it, only FeinCMS did; feincms3 ships
  its own ``TemplateType`` type replacing it.
- Prepared for the new object-based ``Script`` by moving from django-js-asset's
  ``JS`` to a script without attributes, and moved the configuration into an
  inline JSON blob.
- Rewrote ``content_editor/save_shortcut.js`` without jQuery.
- Added a safety check to ``save_shortcut.js`` which shows a confirmation
  dialog when attempting to delete the whole object instead of deleting only
  inlines.


7.2 (2025-01-27)
================

- Added Python 3.13. Removed Python 3.8 and 3.9.
- Added Django 5.2a1.
- Changed ``Type`` and therefore also ``Region`` and ``Template`` to be
  hashable. This is achieved by hashing the ``key`` field (which all existing
  uses of ``Type`` have).


7.1 (2024-10-02)
================

- Changed the plugin buttons grid to allow collapsing empty rows.
- Disabled dragging plugins when changes are not allowed anyway.
- Stopped collapsing plugin initially when they contain errors.
- Added automatic scrolling while dragging plugins.
- Fixed a bug where a plugin with multiple fieldsets wouldn't collapse
  completely.
- Added Django 5.1 to the CI.
- Introduced sections. Content editor inlines can now define a ``sections``
  attribute; recommended values include 0 (the default), 1 (open one section)
  and -1 (close one section). Those sections are collapsed and moved as one
  unit during editing.
- Added a red border to the region dropdown of plugins in unknown regions.


7.0 (2024-05-31)
================

- Switched from ESLint to biome.
- Completely revamped the plugin buttons control. It now doesn't take up any
  place on the side anymore but instead appears when clicking the insertion
  target.
- Added plugin icons to inlines instead of the generic drag handle.


6.5 (2024-05-16)
================

- Fixed the content editor initialization: The active region was only set after
  saving and not initially.
- Removed the maximum height from content editor inlines.
- Started showing the target indicator again when dragging over collapsed
  plugins.
- Allowed dragging plugins to positions *after* existing plugins, not just
  *before*. This allows dragging a plugin directly to the end, finally.
- Changed the content editor to work better if changing the parent object isn't
  allowed. Plugin buttons (which didn't do anything) are now hidden, and the
  region tabs work correctly.
- Updated the bundled material icons font.
- Preferred the admin form's model instance to the ``original`` context
  variable. This lets us pick better content editor defaults.
- Started hiding all plugin buttons when showing an unknown region.


6.4 (2024-02-16)
================

- Stopped showing plugin buttons if user has no permission to add the plugin.
- Added Python 3.11, Django 4.1 and 4.2 to the CI matrix.
- Removed Django 4.0 from the CI (3.2 is still there).
- Added ``Type`` to ``content_editor.models.__all__`` since it is used in
  feincms3.
- Tweak the plugin button positioning a bit.
- Added padding to form rows in tabbed fieldsets below 767px.
- Switched to hatchling and ruff.
- Started restoring not only the region but also the collapsed state of inlines
  and the vertical scroll position.


`6.3`_ (2022-04-30)
===================

.. _6.3: https://github.com/matthiask/django-content-editor/compare/6.2...6.3

- Increased the ``max-height`` of content editor fieldsets so that stupidly
  high fieldsets stay completely visible.
- Changed missing icons to a generic extension icon instead of the question
  mark.
- Added a system check for the ``regions`` attribute of content editor inlines.
  It verifies that the attribute is either ``None`` or an iterable.


`6.2`_ (2022-03-04)
===================

.. _6.2: https://github.com/matthiask/django-content-editor/compare/6.1...6.2

- Changed the handling of ``formset:added`` and ``formset:removed`` for
  compatibility with Django 4.1.
- **POSSIBLY BACKWARDS INCOMPATIBLE:** Disallowed region keys which do not have
  the form of an identifer, e.g. ``content-main``. Such keys cannot be used in
  templates etc. and are therefore a bad idea.


`6.1`_ (2022-02-17)
===================

.. _6.1: https://github.com/matthiask/django-content-editor/compare/6.0...6.1

- **POSSIBLY BACKWARDS INCOMPATIBLE:** Disallowed region keys starting with an
  underscore. It was a bad idea to allow these in the first place and caused
  some ... unnecessary interactions when wrapping ``Contents`` in lazy objects.
- Fixed an edge case where multiple machine messages were shown.
- Made it possible to move plugins out of unknown regions even if there is only
  one valid region at all.


`6.0`_ (2022-01-13)
===================

.. _6.0: https://github.com/matthiask/django-content-editor/compare/5.1...6.0

- Made the ``inherit_from`` argument to ``contents_for_item`` keyword-only.
- Added an optional ``regions`` argument to ``contents_for_items`` and
  ``contents_for_item`` which allows passing in a list of ``Region`` objects to
  limit the regions fetched.
- Renamed the undocumented ``_regions`` attribute of the ``Contents`` object to
  ``regions``.


`5.1`_ (2021-12-30)
===================

- Added pre-commit.
- Changed the minimum versions to Django 3.2 and Python 3.8.
- Added compatibility with `django-jazzmin
  <https://github.com/farridav/django-jazzmin/>`__.


`5.0`_ (2021-12-03)
===================

- Allowed dragging text etc. inside the content editor (made the ``dragstart``
  handling only trigger when dragging the title of fieldsets).
- Fixed a bug where overlong fieldset titles would cause wrapping, which made
  the region move dropdown and the deletion UI elements inaccessible.
- Made the submit row sticky in content editors.
- Reworked the machine control to always add plugin buttons for all plugins and
  removed the plugins dropdown and moved the control to the right hand side of
  the editor to improve the visibility of plugin labels.
- Made it possible to drag several content blocks at once.
- Made it possible to directly insert plugins in the middle of the content, not
  just at the end.
- Added a bundled copy of `Google's Material Icons library
  <https://fonts.google.com/icons>`__ for use in the editor.
- Stopped overflowing the content editor horizontally when using (very) long
  descriptions for content blocks.
- Changed the transitions to avoid ugly artefacts when switching regions.
- Stopped merging unknown regions into one tab.
- Fixed one instance of a slightly timing-dependent initialization.
- Added Python 3.10, Django 4.0rc1 to the CI.


`4.1`_ (2021-04-15)
===================

- Fixed the rich text plugin to use the correct selector for the
  documented JavaScript code.
- Added ``allow_regions`` and ``deny_regions`` helpers to restrict
  plugins to specific regions. This was possible before but may be a
  little bit nicer with those helpers.
- Added a workaround for a Chrome regression where the contents of a
  collapsed fieldset were still visible. (See `the Chromium bug
  <https://bugs.chromium.org/p/chromium/issues/detail?id=1151858>`__.)
- Fixed an edge case where passing a generator to ``contents_for_item``
  would cause too many queries because of a missing ``parent`` foreign
  key caching.
- Disabled the content editor when there are no regions or when the current
  region doesn't allow any plugins.
- Changed the content editor interface to collapse and expand fieldsets with a
  single click instead of requiring a totally not discoverable doubleclick.
- Switched to saving the "Collapse all items" state inside the browsers'
  localStorage instead of starting with expanded fieldsets every time.
- Changed the JavaScript code to not add history entries anymore when changing
  tabs.
- Fixed the layout and sizing of controls in the title of heading blocks (the
  dropdown to move the block to a different region and the delete checkbox).
- Changed the content editor to always add new items in an uncollapsed state.
- Added a workaround for Django admin's failure to collapse/uncollapse
  fieldsets which have been added dynamically.
- Changed the "Collapse all items" behavior to never collapse fieldsets with
  errors inside.
- Changed ``Region`` and ``Template`` to require all of their fields.


`4.0`_ (2020-11-28)
===================

- **BACKWARDS INCOMPATIBLE**: Plugins now use the inline prefix inside
  the content editor. ``ContentEditor.addPluginButton()`` now requires
  the inline prefix of plugins, not an arbitrary key. E.g.  instead of
  ``<app_label>_<model_name>`` it now expects
  ``<app_label>_<model_name>_set``. This change allows using the same
  plugin model several times with different inlines.
- Allowed configuring plugin buttons by setting the ``button`` attribute
  of ``ContentEditorInline`` classes/objects.
- Added highlighting of the current content block in the editor.
- Added focussing of the first input field of new content blocks.
- Added a dragging affordance to content blocks.
- Made hovered and focussed content blocks stand out more.
- Fixed styling problems when using tabbed fieldsets with inlines.
- Fixed a long-standing bug where dropping a content block on top of
  e.g. a CKEditor instance wouldn't actually move the dragged block to
  the new position.
- Changed the JavaScript code to also handle Ctrl-S, not just Cmd-S to
  save; modified the event handler to always save and continue.
- Replaced the collapse-all button with a checkbox to make it clearer
  what the state is.
- Allowed collapsing individual content blocks by doubleclicking the
  title. This may change in the future (as all things) because it's not
  discoverable at all.
- Added a small note when a fieldset is collapsed.
- Changed CSS variables to use the same names as `django-variable-admin
  <https://github.com/matthiask/django-variable-admin/>`__.
- Moved the ``Ctrl-S`` and ``Cmd-S`` shortcut handling into its own
  ``content_editor/save_shortcut.js`` static file to allow easier reuse
  in other model admin classes.
- Started modernizing the JavaScript code, dropped Internet Explorer
  polyfills. Django dropped support for legacy browsers in the
  administration interface in the Django 3.1 release too.
- Changed the JavaScript code to not swallow unrelated drag/drop events.


`3.0`_ (2020-06-06)
===================

- Added Django 3.0 and 3.1a1 to the test matrix.
- Dropped Django 1.11, 2.0 and 2.1.
- Fixed a problem where the content editor JavaScript code would produce
  an invalid ``action`` upon submit.


`2.0`_ (2019-11-11)
===================

- Changed the minimum versions to Django 1.11 and Python 3.5. Removed
  the dependency on six again.
- Dropped the ``contents_for_mptt_item`` utility.
- Dropped the ``PluginRenderer`` -- people should really either use
  feincms3's ``TemplatePluginRenderer`` or implement a project-specific
  solution.


`1.5`_ (2019-09-26)
===================

- Added an additional check to avoid processing inlines not managed by
  the content editor.
- Allowed uncollapsing tabbed fieldsets after page load by specifying
  ``"classes": ["tabbed", "uncollapse"]``
- Added a place to edit items assigned to unknown regions.


`1.4`_ (2019-03-18)
===================

- Added configuration to make running prettier and ESLint easy.
- Added a different message when a region is empty and its ``inherited``
  flag is set.
- Make the ``regions`` attribute on ``ContentEditorInline`` objects a
  callable.
- Added a six dependency, Django 3.0 will ship without
  ``@python_2_unicode_compatible``.
- Deprecated ``contents_for_mptt_item`` and removed the django-mptt
  dependency from the testsuite.
- Made the dependency of our JS on ``django.jQuery`` explicit which is
  necessary to avoid invalid orderings with Django 2.2 because of its
  updated ``Media.merge`` algorithm.


`1.3`_ (2018-12-10)
===================

- Added back the possibility to move new content blocks in-between other
  content blocks without having to save first. To achieve this the CSS
  and JavaScript of the content editor was rewritten using `flex
  ordering <https://developer.mozilla.org/en-US/docs/Web/CSS/order>`__
  instead of modifying the order of elements in the DOM. This also
  implies that reordering content blocks does not require deactivation
  and activation steps anymore e.g. to preserve the functionality of a
  rich text editor, possibly making it easier to implement custom
  editors for individual plugins.
- Added a button to the content editor to toggle the content of inlines
  (making reordering contents easier).
- Added a workaround for a bug with Django's responsive administration
  panel CSS where form fields where shown below the 767px breakpoint
  despite them being ``.hidden``.
- Reformatted the CSS and JavaScript code using `prettier
  <https://prettier.io/>`__.


`1.2`_ (2018-10-06)
===================

- Fixed our use of internal API of ``forms.Media`` that will be removed
  in Django 2.0.
- Fixed an elusive bug with our formsets handling. Newly added content
  blocks have to be saved before they can be reordered.
- Fixed a handful of minor CSS bugs.
- Updated the documentation with a few improved recommendations.
- Moved plugin buttons before the dropdown.
- Removed the JavaScript's dependency on the exact ``related_name``
  value of plugins.


`1.1`_ (2017-06-27)
===================

- Moved the ``JS`` form assets helper to django-js-asset_, thereby raising
  our own Python code coverage to 100%.
- Added Django 1.11 and Django@master to the Travis build.
- Added a tox_ configuration file for building docs and running style
  checks and the test suite.
- Added a check which errors if the model registered with the
  ``ContentEditor`` has no ``regions`` attribute or property.
- Expanded the documentation a bit.
- Fixed occasional problems when sorting by keeping the empty inline
  formsets at the end at all times. Thanks to Tom Van Damme for the
  contribution!


`1.0`_ (2017-01-23)
===================

- Moved the regions inheritance handling from ``contents_for_mptt_item``
  to ``contents_for_item`` to make it reusable outside MPTT hierarchies.
- Reworded the introduction to the documentation.


`0.10`_ (2016-09-06)
====================

- Changed ``Region`` and ``Template`` to extend
  ``types.SimpleNamespace`` on Python versions that support this
  (>3.3)
- Allowed restricting individual plugin types to a subset of available
  regions by setting ``ContentEditorInline.plugins`` to a list of region
  keys. Thanks to Tom Van Damme for the contribution!
- Removed Django from ``install_requires`` -- updating
  django-content-editor does not necessarily mean users want to update
  Django as well.


`0.9`_ (2016-08-12)
===================

- Some browsers do not support ``Math.sign``...
- Automatically open the first tab with errors when using tabbed
  fieldsets.
- Improve visibility of plugin fieldsets.
- Fixed widgets using their own size in tabbed fieldsets and the
  content editor (for example django-versatileimagefield_'s primary
  point of interest field).
- Use django.contrib.staticfiles' static URL generation if it is
  installed.


`0.8`_ (2016-07-07)
===================

- Modified ``PluginRenderer.render`` and
  ``PluginRenderer.render_content`` to pass on keyword arguments (if
  any) to the registered render functions.
- Made tabbed fieldsets' titles stand out if the tab contains invalid fields.


`0.7`_ (2016-06-29)
===================

- Raise tests coverage back to 100% after the ``PluginRenderer.render``
  change in 0.6.
- Simplify the implementation of the return value of
  ``PluginRenderer.render``. Empty regions are now falsy again.


`0.6`_ (2016-06-25)
===================

- The return value of ``PluginRenderer.render`` now allows outputting
  individual items as well as the concatenated output of all items as
  before.
- Added this change log.


`0.5`_ (2016-06-21)
===================

- Made tests using Django@master pass again by switching to my fork of
  django-mptt.
- Simplified the way package data is specified in setup.py.


`0.4`_ (2016-04-14)
===================

- Added a check to Django's checks framework for custom content editor
  fieldsets.
- Streamlined the implementation of ``PluginRenderer``, allow rendering
  a single plugin.
- Added documentation for ``Contents`` and its helpers.
- Added infrastructure for running the tests using ``./setup.py test``.


`0.3`_ (2016-02-28)
===================

- Replaced the ``ContentEditorForm`` with a ``formfield_for_dbfield``
  override for easier model form customization.
- Replaced the ``ContentProxy`` concept with a generic ``Contents``
  class and various helpers for fetching contents.
- Added a simple ``PluginRenderer`` for registering render functions
  for a plugin class tree.


`0.2`_ (2016-02-26)
===================

- Added comments, documentation.
- Fixed the JavaScript tag generation by the ``JS`` class.
- Only auto-fill our own ordering fields.


`0.1`_ (2016-02-16)
===================

Initial public release of django-content-editor.

The last common commit of FeinCMS 1 and django-content-editor before the fork
was `made in 2015
<https://github.com/feincms/feincms/commit/30d1e263e1ac32cdd1550517de003791e533b2de>`__.
The core concepts were basically unchanged since 2009. django-content-editor is
a modernization of FeinCMS's ItemEditor while keeping the good parts about it.


.. _django-ckeditor: https://pypi.python.org/pypi/django-ckeditor
.. _django-content-editor: http://django-content-editor.readthedocs.org/en/latest/
.. _django-js-asset: https://github.com/matthiask/django-js-asset
.. _django-mptt: https://github.com/django-mptt/django-mptt/
.. _feincms-cleanse: https://pypi.python.org/pypi/feincms-cleanse
.. _django-versatileimagefield: http://django-versatileimagefield.readthedocs.io/en/latest/
.. _tox: https://tox.readthedocs.io/

.. _0.1: https://github.com/matthiask/django-content-editor/commit/2bea5456
.. _0.2: https://github.com/matthiask/django-content-editor/compare/0.1.0...0.2.0
.. _0.3: https://github.com/matthiask/django-content-editor/compare/0.2.0...0.3.0
.. _0.4: https://github.com/matthiask/django-content-editor/compare/0.3.0...0.4.0
.. _0.5: https://github.com/matthiask/django-content-editor/compare/0.4.0...0.5.0
.. _0.6: https://github.com/matthiask/django-content-editor/compare/0.5.0...0.6.0
.. _0.7: https://github.com/matthiask/django-content-editor/compare/0.6.0...0.7.0
.. _0.8: https://github.com/matthiask/django-content-editor/compare/0.7.0...0.8.0
.. _0.9: https://github.com/matthiask/django-content-editor/compare/0.8.0...0.9.0
.. _0.10: https://github.com/matthiask/django-content-editor/compare/0.9.0...0.10.0
.. _1.0: https://github.com/matthiask/django-content-editor/compare/0.10.0...1.0.0
.. _1.1: https://github.com/matthiask/django-content-editor/compare/1.0.0...1.1.0
.. _1.2: https://github.com/matthiask/django-content-editor/compare/1.1.0...1.2
.. _1.3: https://github.com/matthiask/django-content-editor/compare/1.2...1.3
.. _1.4: https://github.com/matthiask/django-content-editor/compare/1.3...1.4
.. _1.5: https://github.com/matthiask/django-content-editor/compare/1.4...1.5
.. _2.0: https://github.com/matthiask/django-content-editor/compare/1.5...2.0
.. _3.0: https://github.com/matthiask/django-content-editor/compare/2.0...3.0
.. _4.0: https://github.com/matthiask/django-content-editor/compare/3.0...4.0
.. _4.1: https://github.com/matthiask/django-content-editor/compare/4.0...4.1
.. _5.0: https://github.com/matthiask/django-content-editor/compare/4.1...5.0
.. _5.1: https://github.com/matthiask/django-content-editor/compare/5.0...5.1
