# Agent Instructions for django-content-editor

This document provides guidance for AI coding agents working on the django-content-editor codebase.

## Repository Overview

django-content-editor is a Django library for editing structured content in the admin interface. It extends Django's inlines mechanism to manage heterogeneous collections of content blocks (plugins) organized into regions, commonly used for CMS-style content editing.

**Key directories:**

- `content_editor/` - Main package code
- `tests/testapp/` - Test application and test suite
- `docs/` - Sphinx documentation (reStructuredText)

**Core modules:**

- `admin.py` - ContentEditor, ContentEditorInline, and admin check classes
- `models.py` - PluginBase model and Region class
- `contents.py` - Contents class and helpers for fetching/organizing content
- `checks.py` - Django system checks

## Development Workflow

### Before Making Changes

1. **Always read files before editing them** - Use the Read tool to understand existing code structure
2. **Check for existing tests** - Look in `tests/testapp/test_*.py` for related test coverage
3. **Review system checks** - Changes to admin classes should consider the checks in `checks.py`
4. **Check documentation** - Related docs may need updates in `docs/`

### Testing Requirements

**Run tests through tox:**

```bash
tox -e py312-dj52  # Run specific Python/Django version
tox -l             # List available test environments
```

**Test suite structure:**

- `test_content_editor.py` - Basic ContentEditor functionality
- `test_contents.py` - Contents class and helpers
- `test_checks.py` - Django system checks
- `test_playwright.py` - Browser-based integration tests
- `test_playwright_helpers.py` - Playwright utilities

**Important testing practices:**

- Write tests for new functionality in appropriate test files
- Place imports at the top of test files, not inside test methods
- Playwright tests require Chromium installation (handled by tox)
- Tests must pass before changes are considered complete
- Integration tests use pytest-playwright and test real browser interactions

### Code Style

- Follow existing code style (project uses pre-commit hooks with ruff and biome)
- Run `prek` to execute pre-commit hooks before committing
- Keep code minimal and focused - avoid over-engineering
- Prefer editing existing files over creating new ones
- Don't add comments, docstrings, or type annotations to unchanged code
- Only add error handling where truly necessary (at boundaries)

## Architecture Considerations

### Plugin System

**PluginBase model:**

- Abstract base class for all content plugins
- Provides `parent`, `region`, `ordering` and `depth` fields
- Plugins containing other plugins set `container = True` on the model. Use
  "container" for this concept everywhere (code, CSS, UI strings, docs);
  "sections" only refers to the deprecated `sections` inline attribute
  (closer-based sections)
- Plugins are typically defined per-project (not in this library)

**ContentEditorInline:**

- Specialized StackedInline for plugins
- Used as a marker to differentiate plugins from regular inlines
- Can restrict plugins to specific regions using `regions` attribute
- Supports customization via `icon`, `color`, `button` attributes

**Important patterns:**

- ContentEditor identifies plugins by checking `isinstance(inline, ContentEditorInline)`
- The `.create()` classmethod dynamically creates inline classes
- Plugins are rendered in regions using drag-and-drop interface

### Region System

**Regions organize content:**

- Defined as a `regions` attribute/property on the model
- Must return a list of `Region` instances
- Each region has `key`, `title`, and optional `inherited` attributes
- Region keys must be valid Python identifiers

**Contents class:**

- Groups content blocks by region
- Supports inheritance (empty regions can inherit from parent instances)
- Access content via attribute (`contents.main`) or subscription (`contents["main"]`)
- Unknown regions go to `_unknown_region_contents`

### System Checks

The library provides system checks (`content_editor.E001`, missing
region/ordering in fieldsets, was removed since those fields are now added
automatically):

- `content_editor.E002` - Missing regions attribute on model
- `content_editor.E003` - Regions not iterable
- `content_editor.E004` - Inlines using both `sections` and container plugins
- `content_editor.E005` - Plugin models overriding the `depth` field of `create_plugin_base`
- `content_editor.W001` - Inlines using the deprecated `sections`
- `content_editor.I001` - Non-abstract base classes warning

**Check implementation:**

- Admin checks use custom `checks_class` on admin classes
- Model checks use `@register()` decorator
- All checks documented in `docs/checks.rst`

## Documentation Practices

### Sphinx Documentation Structure

Documentation is in `docs/` using reStructuredText:

- `index.rst` - Main entry with toctree
- `installation.rst` - Installation instructions
- `quickstart.rst` - Getting started guide
- `admin-classes.rst` - ContentEditor, ContentEditorInline, RefinedModelAdmin
- `contents.rst` - Contents class and regions
- `checks.rst` - System checks reference
- `design-decisions.rst` - Architecture explanations
- `changelog.rst` - Links to CHANGELOG.rst

### When Adding Documentation

1. Determine appropriate .rst file (or create new one if needed)
2. Keep documentation concise and practical
3. Use code-block directives with Python syntax highlighting
4. Add new files to index.rst toctree
5. Follow existing RST formatting conventions
6. Assume readers have Django knowledge

### README.rst

Keep the README minimal - it just points to Read the Docs. Full documentation lives in `docs/`.

## Common Patterns

### Creating Plugin Inlines

Use the `.create()` classmethod for convenience:

```python
ContentEditorInline.create(
    model=MyPlugin,
    icon="description",  # Material icon
    color="oklch(0.5 0.2 330)",  # Custom color
    regions={"main"},  # Restrict to regions
)
```

### Region Restrictions

Two helper functions for restricting plugins to regions:

- `allow_regions({"main", "sidebar"})` - Only allow these regions
- `deny_regions({"footer"})` - Allow all except these regions

The `deny_regions` helper returns a callable that computes allowed regions dynamically.

### Contents Helpers

Prefer using helper functions over instantiating `Contents` directly:

```python
# Single item
contents = contents_for_item(article, plugins=[RichText, Download])

# Multiple items (with batching)
contents = contents_for_items(articles, plugins=[RichText, Download])

# With inheritance
contents = contents_for_item(
    page,
    plugins=[RichText],
    inherit_from=page.ancestors().reverse(),
)
```

### Field Visibility

ContentEditorInline automatically adds the `region`, `ordering` and `depth` (if the model has it) fields (`_STRUCTURAL_FIELDS` in `admin.py`) to the fieldsets or fields if they are missing, and hides them using the `HiddenInput` widget.

## Git and Version Control

- Repository is at `github.com/matthiask/django-content-editor`
- Don't commit unless explicitly requested
- Commit feature by feature, not everything at once. Each commit should stand
  on its own: ship a change together with the tests covering it, so that the
  test suite passes at every commit.
- Write short commit messages: one imperative summary line, matching the
  existing log (no `feat:`/`fix:` prefixes). The message doesn't have to repeat
  what the diff already says; only add a body when the _why_ isn't obvious.
- Never add attribution to commits: no `Co-Authored-By` trailers, no
  "Generated with ..." lines, no other agent or tool attribution.
- Add an entry to the "Next version" section of `CHANGELOG.rst` with every
  change users or contributors would notice (behavior, API, tooling), in the
  same commit as the change. Purely cosmetic lint fixes don't need one.
- Never use `--no-verify` or skip hooks
- Stage specific files by name (avoid `git add -A`)
- Watch for sensitive files (.env, credentials) before staging

## File Organization

**Don't create unnecessary files:**

- No new markdown/documentation files without explicit request
- Don't create helper utilities for one-time operations
- Don't add configuration for hypothetical future needs

**Static files:**

- Admin CSS in `content_editor/static/content_editor/`
- Admin JavaScript in same directory
- Material icons CSS included

**Translations:**

- Locale files in `content_editor/locale/`
- Use Django's translation functions (`gettext`, `gettext_lazy`)

## When Stuck

If you need to understand complex behavior:

1. Read the test files - they demonstrate real usage patterns
2. Check `admin.py` for the ContentEditor implementation
3. Look at `contents.py` for the Contents class and helpers
4. Review `models.py` for PluginBase and Region
5. Check Playwright tests for browser interaction behavior
6. Look at `docs/` for architectural explanations

## JavaScript and Frontend

The content editor JavaScript is written as **native ES modules** (vanilla JS,
no build step) in `content_editor/static/content_editor/`:

- `index.js` - Entry point, loaded as `type="module"`. Runs the single,
  ordered initialization: parses the context, constructs and wires the
  subsystem classes, moves the plugin inlines into the order machine, then runs
  the initial state pass and restores persisted UI state.
- `context.js` - Parses the JSON config into the singleton `window.ContentEditor`
  (public API: `addContent`, `addPluginButton`).
- `utils.js` - Pure helpers (`qs`/`qsa`/`crel`/`debounce`), storage, and the
  native custom-event `emit`/`delegate` helpers.
  - `crel(tag, attrs, children)` assigns most `attrs` as DOM **properties**
    (`dom[name] = value`), only using `setAttribute` for `data-`/`aria-`/`role`.
    This is deliberate: properties drive behavior (`checked`, `value`,
    `disabled` set the live state, not just a default). Consequence: don't
    assume a content attribute exists for property-set keys. In Playwright,
    prefer role/text locators (`get_by_role("button", name="Cancel")`) over
    `[value=...]` attribute selectors, which depend on the content attribute.
- `regions.js` - Region tabs, current region, region assignment + move-to-region
  dropdowns, and the plugin-button **rights/visibility** logic.
- `machine.js` - The order machine: scaffolding, `reorderInlines`, ordering
  math, the Django formset add/remove lifecycle, and collapse/expand.
- `containers.js`, `dragdrop.js`, `cloning.js` - Single-instance classes for
  nested containers, drag & drop, and the clone dialog.
  Containers come in two modes, chosen per admin: container plugins
  (`container = True` on the plugin model, nesting stored in the hidden `depth` field,
  `ContentEditor.usesDepth`) and the deprecated closer-based `sections`, where
  nesting is derived by counting openers and closers.
- `save_shortcut.js`, `tabbed_fieldsets.js` - Standalone scripts (Ctrl/Cmd-S
  save; tabbed fieldsets for `RefinedModelAdmin`).

**Module loading (important):**

- Modules import each other via **bare specifiers** (`content-editor/…`)
  resolved through an **import map**. Relative imports are NOT used because
  `ManifestStaticFilesStorage` does not rewrite JS `import` specifiers.
- The import map is built in `admin.py` from `_CONTENT_EDITOR_MODULES` using
  django-js-asset's importmap support built on its `Media` and `ImportMap`
  classes. The `Media` object automatically merges `ImportMap` objects since a
  page may only have one import map.
  **Adding a new module = add its name to `_CONTENT_EDITOR_MODULES`.**

**jQuery:** removed from all editor logic. The only remaining use is
`django.jQuery(init)` in `index.js` as the DOM-ready hook, so initialization
runs _after_ Django's admin `inlines.js` setup (which runs on the jQuery ready
queue). `admin/js/jquery.init.js` is declared as a `Media` dependency for this.
Requires Django >= 4.1 (the project targets >= 4.2), since formset events are
native `CustomEvent`s only from 4.1 on.

**Events:** `content-editor:ready`, `content-editor:activate`,
`content-editor:deactivate` are native `CustomEvent`s on `document`. For
activate/deactivate, `event.detail.inline` is the inline DOM element and
`event.detail.prefix` is the plugin's formset prefix.

**Context object:**

- JavaScript receives configuration via the `#content-editor-context` JSON
  script tag, generated by `_content_editor_context()` in admin.
- Context includes plugins, regions, messages, permissions.

**Rights handling:** plugins can only be added to a valid, declared
(non-`_unknown_`) region. The visibility pass always runs once during init (even
with zero regions), and `addContent` refuses without a valid current region.

## Common Issues

**Plugin not appearing:**

- Ensure inline uses `ContentEditorInline` (not just `StackedInline`)
- Check if plugin is restricted to regions the model doesn't have
- Verify model inherits from `PluginBase`

**Region errors:**

- Model must have `regions` attribute (not method)
- Regions must be iterable (list, tuple, set) not string
- Region keys must be valid Python identifiers

**Fieldsets:**

- `region` and `ordering` are added automatically if missing; listing them is
  optional
- These fields are automatically hidden (don't add HiddenInput manually)

## References

- Django documentation: https://docs.djangoproject.com/
- Read the Docs: https://django-content-editor.readthedocs.io/
- Related project FeinCMS: https://github.com/feincms/feincms/
- Related project feincms3: https://feincms3.readthedocs.io/
