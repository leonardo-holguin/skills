# Example

Docstrings omitted for brevity.

## Contract: `api.py`

```python
API_VERSION: Final = 1
ENTRY_POINT_GROUP: Final = "reporter.exporters"


@dataclass(frozen=True, slots=True)
class Report:
    title: str
    rows: Sequence[tuple[str, int]]


class Exporter(Protocol):
    """Turn a report into bytes. Instances are created once, without arguments."""

    api_version: int

    def export(self, report: Report) -> bytes: ...
```

## Discovery: `plugins.py`

```python
class PluginError(Exception): ...


@dataclass(slots=True)
class Registry:
    exporters: dict[str, Exporter] = field(default_factory=dict)
    failed: dict[str, str] = field(default_factory=dict)

    def get(self, name: str) -> Exporter:
        if name in self.exporters:
            return self.exporters[name]
        reason = self.failed.get(name, "not installed or disabled")
        msg = f"Exporter {name!r} unavailable: {reason}"
        raise PluginError(msg)


def _load(entry_point: EntryPoint) -> Exporter:
    exporter = entry_point.load()()
    version = getattr(exporter, "api_version", None)
    if version != API_VERSION:
        msg = f"needs API {version}, this is API {API_VERSION}"
        raise PluginError(msg)
    if not callable(getattr(exporter, "export", None)):
        msg = "has no export() method"
        raise PluginError(msg)
    return exporter


def discover(*, disabled: Collection[str] = ()) -> Registry:
    registry = Registry()
    for entry_point in sorted(entry_points(group=ENTRY_POINT_GROUP)):
        name = entry_point.name
        if name in disabled:
            continue
        if name in registry.exporters:
            registry.failed[name] = f"duplicate name in {entry_point.value}"
            logger.error("Duplicate plugin ignored", extra={"plugin": name})
            continue
        try:
            registry.exporters[name] = _load(entry_point)
        except Exception as exc:  # A broken plugin must not stop the application
            logger.exception("Plugin failed to load", extra={"plugin": name})
            registry.failed[name] = str(exc)
    return registry
```

This version instantiates every plugin at startup. For lazy loading, keep the `EntryPoint` and call `_load` in `get`.

## Registration: `pyproject.toml`

Built-in, in the core package:

```toml
[project.entry-points."reporter.exporters"]
csv = "reporter.csv_exporter:CsvExporter"
```

External package:

```toml
[project]
name = "reporter-excel"
dependencies = ["reporter>=1.4,<2"]

[project.entry-points."reporter.exporters"]
excel = "reporter_excel:ExcelExporter"
```

Entry points are read from installed metadata: reinstall the package (`uv sync`) after changing them.

## Tests

```python
@pytest.fixture(autouse=True)
def installed_plugins(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "demo_plugins.py").write_text(PLUGINS)
    dist = tmp_path / "demo-1.0.dist-info"
    dist.mkdir()
    (dist / "METADATA").write_text("Metadata-Version: 2.1\nName: demo\nVersion: 1.0\n")
    (dist / "entry_points.txt").write_text(ENTRY_POINTS)
    monkeypatch.syspath_prepend(tmp_path)


def test_broken_plugins_do_not_affect_the_rest() -> None:
    registry = discover()

    assert set(registry.exporters) == {"csv", "good"}
    assert registry.failed == {"broken": "boom", "old": "needs API 0, this is API 1"}
    assert registry.get("csv").export(Report("t", [("a", 1)])) == b"a,1"


def test_unavailable_plugin_explains_why() -> None:
    with pytest.raises(PluginError, match="needs API 0"):
        discover().get("old")


def test_disabled_plugin_is_not_loaded() -> None:
    assert "good" not in discover(disabled={"good"}).exporters
```

`PLUGINS` and `ENTRY_POINTS` hold the source and metadata of a fake installed distribution.
