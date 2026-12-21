---
name: python-mvvm-architecture
description: MVVM architecture for Python desktop applications - model without GUI code, testable view models, thin views, background work without freezing the interface, with PySide6/Qt examples and notes for other toolkits. Use when building or reviewing desktop GUIs with PySide, PyQt, Tkinter, Textual or similar, separating logic from widgets, fixing frozen windows or thread errors, or testing GUI behavior.
license: MIT
metadata:
  scope: architecture
  architecture: mvvm
  python: ">=3.12"
---

# Python MVVM Architecture

Views only draw and forward actions; state and behavior live in view models that are tested without windows.

## When Not to Use

Say so and propose the simpler option before applying it:

| Situation | Simpler option |
| --- | --- |
| One window with a couple of actions | One widget class and pure functions |
| Internal tool where a web page is enough | Web application, or Streamlit/NiceGUI |
| No graphical or terminal interface | Any non-GUI architecture |

If the user still wants it, proceed.

## Structure

```
src/<package>/
├── model/          # Data, rules, storage and API clients. No GUI imports
├── viewmodels/     # State and actions per screen. No widgets
├── views/          # Widgets and layout
└── main.py         # Composition root: creates and connects everything
```

- Imports: `views → viewmodels → model`.
- One view model per screen or independent panel, not per widget.

## Rules

### Model

- Never imports the GUI toolkit; usable from a CLI or a test.
- Blocking calls are allowed: threads are the view model's concern.

### View model

- Exposes state ready to display (`items`, `is_busy`, `error`) and actions (`load()`, `add(text)`).
- Notifies changes; never touches or returns widgets, colors or dialogs.
- Every action handles success, failure and being called while busy.
- Error text is for users; the exception goes to the log.
- Receives the model and the task runner in the constructor.
- Qt: `QObject`, `Signal` and `Slot` from `QtCore` are allowed; `QtWidgets` and `QtGui` are not.

### View

- Reads state, draws it, and forwards user actions. An `if` on business data belongs in the view model.
- Rendering is repeatable: `_render()` draws the current state completely. Optimize only with evidence; large lists use the toolkit's item model.
- Dialogs, focus and animations are the view's responsibility.
- Confirmation: the view asks, then calls the action.

### Threads

- Nothing above ~50 ms in the interface thread: files, network, database and heavy computation go to a worker.
- Workers never touch widgets or view model state; results return to the interface thread through a queued signal.
- Ignore or cancel stale results when a newer request replaces them.
- On close: stop accepting work, wait or cancel, then exit.
- Details: [references/threading.md](references/threading.md).

### Composition

- `main.py` creates model, view models and views. No global singletons or service locators.
- View models communicate through the shared model or through signals connected in `main.py`; they do not know each other.

## Enforcement

`uv add --dev import-linter`, merge [assets/boundaries.toml](assets/boundaries.toml) into `pyproject.toml`, and run `uv run lint-imports` and `uv run ruff check` in CI.

## Workflow

### Add a screen

1. List its states: empty, loading, with data, error.
2. View model with tests for each state, using a fake model and an immediate runner.
3. View bound to it. Code: [references/example-pyside6.md](references/example-pyside6.md).
4. Connect in `main.py`.
5. Run the application and check that it stays responsive with slow operations.

### Extract from an existing GUI

One screen at a time: move file, network and database calls to `model/`; then state and decisions to a view model; leave widgets in the view. Keep it working after each move.

### Review

Report with `file:line`, in this order: widgets touched from another thread; blocking work in the interface thread; GUI imports in the model; logic in views; unhandled failures that leave the screen busy; stale results.

Other toolkits and packaging: [references/toolkits.md](references/toolkits.md).
