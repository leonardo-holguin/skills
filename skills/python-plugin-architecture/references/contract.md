# Contract

## Compatibility

| Change | Compatible |
| --- | --- |
| New field with default in a type the core passes to plugins | Yes |
| New extension point | Yes |
| New required method in a `Protocol` | No |
| New field expected in what plugins return | No, unless optional |
| Renaming, removing or changing meaning | No |

- Incompatible change: increase `API_VERSION`, support the previous one for an announced period and warn when loading it.
- Publish the contract as its own small package if plugins should not install the whole application.
- Export public names in `__all__`; everything else can change without notice.

## Contract tests for plugin authors

Ship a reusable test, for example in `<package>.testing`:

```python
class ExporterContract:
    def make_exporter(self) -> Exporter:
        raise NotImplementedError

    def test_empty_report(self) -> None:
        assert isinstance(self.make_exporter().export(Report("t", [])), bytes)
```

Authors subclass it with their implementation. Run it against built-in plugins too.

## Configuration

- Each plugin receives its own section (`[plugins.excel]`) and validates it.
- The core does not interpret plugin settings.
- Changing the constructor to receive settings is a contract change: decide it before version 1.

## Security

- Installing a plugin is running its code: say so in the documentation.
- Offer an allowlist for managed environments.
- Do not install plugins automatically.
