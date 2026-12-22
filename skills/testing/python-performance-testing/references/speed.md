# Speed

```python
def test_repeated_meets_its_target(
    benchmark: BenchmarkFixture, targets: dict[str, Any]
) -> None:
    """95 of every 100 runs finish in time with the approved input size."""
    target = targets["functions"]["repeated"]
    codes = [f"code-{n}" for n in range(target["input_size"])]

    benchmark.pedantic(repeated, args=(codes,), rounds=20, warmup_rounds=1)

    assert benchmark.stats is not None
    p95 = quantiles(benchmark.stats.stats.data, n=20)[-1] * 1000
    assert p95 <= target["p95_ms"]
```

- Functions with calculations over many elements. For operations that wait for the database, cost and load say more.
- Input of the approved size: a quadratic algorithm looks fast with 100 elements.
- Leave out the preparation of the data. If the function changes its input, create a new one per round with `setup`.
- `pytest-xdist` distorts times: `-p no:xdist`.

## Compare versions

Without a target in milliseconds, compare two versions **on the same machine, one after the other**:

```bash
pytest tests/performance -k speed --benchmark-save=before
pytest tests/performance -k speed --benchmark-compare --benchmark-compare-fail=median:20%
```

- Below 10-20%, the difference is usually noise. Repeat both before concluding.
- Never compare with a file saved on another machine.
