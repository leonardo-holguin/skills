# Threading

## Runner for Qt

```python
class TaskRunner(Protocol):
    def submit[T](
        self,
        work: Callable[[], T],
        on_done: Callable[[T], None],
        on_error: Callable[[Exception], None],
    ) -> None: ...


class QtTaskRunner(QObject):
    """Run work in a thread pool and deliver callbacks in this object's thread."""

    _finished = Signal(object)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._pool = QThreadPool(self)
        self._finished.connect(self._deliver)  # Bound slot: queued to this thread

    def submit[T](
        self,
        work: Callable[[], T],
        on_done: Callable[[T], None],
        on_error: Callable[[Exception], None],
    ) -> None:
        def job() -> None:
            try:
                callback = partial(on_done, work())
            except Exception as exc:  # noqa: BLE001 - thread boundary, reported
                callback = partial(on_error, exc)
            self._finished.emit(callback)

        self._pool.start(job)

    @Slot(object)
    def _deliver(self, callback: Callable[[], None]) -> None:
        callback()
```

- The signal is connected to a bound slot of an object living in the interface thread, so Qt queues the call there. Do not connect worker signals directly to lambdas or plain functions: they may run in the worker's thread.
- Keep a reference to the runner while work is pending.
- `on_done` errors surface in the interface thread; the runner reports only errors of `work`.

## Stale results

```python
def search(self, text: str) -> None:
    self._request += 1
    request = self._request

    def done(items: Sequence[Item]) -> None:
        if request == self._request:  # A newer search replaced this one
            self._show(items)

    self._tasks.submit(lambda: self._store.search(text), done, self._on_error)
```

## Cancellation and progress

- Python threads cannot be killed: pass a `threading.Event` and check it between chunks.
- Report progress through a signal at a limited rate (about 10 per second).
- Heavy computation in pure Python holds the interpreter lock and still freezes the interface: use `ProcessPoolExecutor`.

## Data

- Pass immutable data between threads.
- SQLite: one connection per thread, or open it inside the work function.
- `asyncio` client libraries: `PySide6.QtAsyncio` or `qasync`; do not mix with the thread runner in the same screen.
