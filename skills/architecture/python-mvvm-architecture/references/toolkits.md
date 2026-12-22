# Toolkits

| Toolkit | View model notifications | Return to the interface thread |
| --- | --- | --- |
| PySide6 / PyQt6 | `Signal` | Queued signal |
| Tkinter | List of callbacks | Worker puts in `queue.Queue`; `root.after()` polls it |
| Textual | Callbacks or messages | `call_from_thread`, or async workers |
| Kivy | Properties and events | `Clock.schedule_once` |

- Outside Qt, write the view model in plain Python with an observer callback; it needs no toolkit imports at all.
- Prefer PySide6 (LGPL) over PyQt6 (GPL or commercial) unless the project already uses it. Confirm licensing with the user for distributed applications.
- QML: expose view models with `Property` and one notify signal per property; lists through `QAbstractListModel`.

## Application concerns

- Settings and data in the user's directories (`platformdirs` or `QStandardPaths`), never next to the executable.
- Install `sys.excepthook` to log unhandled errors and show a generic dialog.
- Packaging: PyInstaller, Nuitka or Briefcase; build and smoke-test on each target system. Load assets with `importlib.resources`.
