---
name: python-plugin-architecture
description: Plugin (microkernel) architecture for Python - small core, versioned public contract with Protocol, discovery through entry points, isolation of failing plugins, pluggy hooks and contract tests. Use when building extensible CLIs, tools, editors or frameworks, letting third parties or other teams add behavior without changing the core, designing extension points, or loading plugins safely.
license: MIT
metadata:
  scope: architecture
  architecture: plugin
  python: ">=3.12"
---

# Python Plugin Architecture

A small core defines extension points, and features are added by installing packages, not by editing the core.

## When Not to Use

Say so and propose the simpler option before applying it:

| Situation | Simpler option |
| --- | --- |
| All variants live in this repository | Dictionary of implementations or strategy functions |
| One known alternative | `Protocol` and constructor injection |
| "Someone may extend it someday" | Nothing; add the extension point when the second real case exists |
| Untrusted code from users | Separate process, container or WebAssembly; plugins run with full privileges |

If the user still wants it, proceed.

## Structure

```
src/<package>/
├── api.py          # Public contract: Protocols, data types, API_VERSION
├── plugins.py      # Discovery, validation, registry
├── core/           # Application logic, uses the registry
└── <built-in>.py   # Built-in plugins, same contract as external ones
```

## Rules

### Contract

- Plugins import only `api.py`. It has no dependencies on the rest of the core.
- Small `Protocol`s, one per extension point; frozen dataclasses as input and output.
- Pass data in and receive results. Do not hand the core's internal objects to plugins.
- Design the contract with two or three real plugins before publishing it.
- Declare an integer `API_VERSION`; change it only for incompatible changes. Evolution: [references/contract.md](references/contract.md).

### Discovery

- Entry points (`importlib.metadata.entry_points(group=...)`). No directory scanning, no `sys.path` changes, no import side effects as registration.
- Built-in plugins register the same way, which proves that the contract is enough.
- Discover once at startup, in the composition root; pass the registry explicitly.
- Startup time matters (CLIs): list names first and load a plugin only when used.

### Isolation

- A plugin that fails to load is logged, recorded with its reason and skipped; the application starts.
- Check version and shape at load time, not at first use.
- Calls to plugins are a boundary: catch, log with the plugin's name and continue or report.
- Users can list, disable and diagnose plugins.
- Name collisions are an explicit error, never "last one wins".

### Hooks

- One implementation chosen by name: registry.
- Many plugins reacting to the same point: `pluggy`, instead of a homemade hook system.
- Do not let results depend on plugin order unless the order is part of the contract.

## Enforcement

`uv add --dev import-linter`, merge [assets/importlinter.toml](assets/importlinter.toml) into `pyproject.toml` and run `uv run lint-imports` in CI.

## Workflow

### New project

1. List the variants that exist today and who will write new ones.
2. Write the built-in variants, extract the common contract, then add discovery. Code: [references/example.md](references/example.md).
3. Document the contract, with a minimal plugin package as template.

### Add an extension point

1. Identify two real uses.
2. Add a new `Protocol` and group; do not extend an existing one with optional methods.
3. Convert the current behavior into the first plugin.

### Review

Report with `file:line`, in this order: core importing concrete plugins; plugins using internals; failures that stop the application; incompatible contract changes without a new version; unused extension points.
