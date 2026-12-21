# Example: PySide6

Docstrings omitted for brevity.

## Model: `model/notes.py`

```python
@dataclass(frozen=True, slots=True)
class Note:
    id: int
    text: str


class NoteStore(Protocol):
    def load(self) -> Sequence[Note]: ...
    def add(self, text: str) -> Note: ...
```

## View model: `viewmodels/notes.py`

```python
class NotesViewModel(QObject):
    changed = Signal()

    def __init__(
        self, store: NoteStore, tasks: TaskRunner, parent: QObject | None = None
    ) -> None:
        super().__init__(parent)
        self._store = store
        self._tasks = tasks
        self._notes: tuple[Note, ...] = ()
        self._busy = False
        self._error = ""

    @property
    def items(self) -> list[str]:
        return [note.text for note in self._notes]

    @property
    def is_busy(self) -> bool:
        return self._busy

    @property
    def error(self) -> str:
        return self._error

    @Slot()
    def load(self) -> None:
        if self._busy:
            return
        self._busy, self._error = True, ""
        self.changed.emit()
        self._tasks.submit(self._store.load, self._on_loaded, self._on_error)

    @Slot(str)
    def add(self, text: str) -> None:
        text = text.strip()
        if self._busy or not text:
            return
        self._busy, self._error = True, ""
        self.changed.emit()
        self._tasks.submit(
            lambda: self._store.add(text), self._on_added, self._on_error
        )

    def _on_loaded(self, notes: Sequence[Note]) -> None:
        self._notes, self._busy = tuple(notes), False
        self.changed.emit()

    def _on_added(self, note: Note) -> None:
        self._notes, self._busy = (*self._notes, note), False
        self.changed.emit()

    def _on_error(self, exc: Exception) -> None:
        logger.error("Notes operation failed", exc_info=exc)
        self._busy, self._error = False, "Could not complete the operation."
        self.changed.emit()
```

One `changed` signal is enough for small screens. Use one signal per property when rendering everything is slow or when binding from QML.

## View: `views/main_window.py`

```python
class NotesView(QWidget):
    def __init__(self, view_model: NotesViewModel) -> None:
        super().__init__()
        self._vm = view_model
        self.input = QLineEdit()
        self.add_button = QPushButton("Add")
        self.list = QListWidget()
        self.error = QLabel()
        layout = QVBoxLayout(self)
        for widget in (self.input, self.add_button, self.list, self.error):
            layout.addWidget(widget)

        self.add_button.clicked.connect(self._on_add)
        self._vm.changed.connect(self._render)
        self._render()

    @Slot()
    def _on_add(self) -> None:
        self._vm.add(self.input.text())
        self.input.clear()

    @Slot()
    def _render(self) -> None:
        self.add_button.setDisabled(self._vm.is_busy)
        self.error.setText(self._vm.error)
        self.list.clear()
        self.list.addItems(self._vm.items)
```

## Tests

```python
class ImmediateRunner:
    def submit[T](
        self,
        work: Callable[[], T],
        on_done: Callable[[T], None],
        on_error: Callable[[Exception], None],
    ) -> None:
        try:
            result = work()
        except Exception as exc:
            on_error(exc)
        else:
            on_done(result)
```

```python
def test_load_and_add() -> None:
    view_model = NotesViewModel(FakeStore(), ImmediateRunner())
    view_model.load()
    view_model.add("  second ")
    assert view_model.items == ["first", "second"]


def test_failure_shows_a_message_and_unblocks() -> None:
    view_model = NotesViewModel(FakeStore(fail=True), ImmediateRunner())
    view_model.load()
    assert view_model.error
    assert not view_model.is_busy


def test_view_renders_the_view_model() -> None:
    view = NotesView(NotesViewModel(FakeStore(), ImmediateRunner()))
    view.input.setText("second")
    view.add_button.click()
    assert view.list.item(0).text() == "second"
```

- Set `QT_QPA_PLATFORM=offscreen` in CI and create one `QApplication` per session, or use `pytest-qt`.
- Most tests target view models; a few check that a view renders and forwards actions.
