# Command line

```python
def run_shop(*arguments: str, folder: Path) -> subprocess.CompletedProcess[str]:
    """Run the installed command as a user would, inside a temporary folder."""
    return subprocess.run(  # noqa: S603
        [sys.executable, "-m", "shop.cli", *arguments],
        cwd=folder,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
        check=False,
    )


def test_report_adds_up_each_product(tmp_path: Path) -> None:
    """FLOW-05: the report file has one line per product."""
    orders = "product,cents\nMug,500\nPen,150\nMug,500\n"
    (tmp_path / "orders.csv").write_text(orders, encoding="utf-8")

    result = run_shop("orders.csv", "--output", "report.csv", folder=tmp_path)

    assert result.returncode == 0, result.stderr
    report = (tmp_path / "report.csv").read_text(encoding="utf-8")
    assert report == "product,cents\nMug,1000\nPen,150\n"


def test_missing_file_is_explained(tmp_path: Path) -> None:
    """FLOW-06: a missing file gives a readable error and a failure code."""
    result = run_shop("none.csv", "--output", "report.csv", folder=tmp_path)

    assert result.returncode == 2
    assert result.stderr == "error: none.csv does not exist\n"
    assert not (tmp_path / "report.csv").exists()
```

- Run the installed command (its entry point), in another process and in a temporary folder.
- Always pass a time limit. Check exit code, `stdout`, `stderr` and files.
- Exact text only where other programs read it; otherwise check the part that matters.
- Interactive commands: pass `input=`. If they need a real terminal, propose non-interactive options.
- Set the environment in the call if the command reads user configuration, so that it never touches the real one.
