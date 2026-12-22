"""Gather the coverage of every test type in one report.

Usage: python tests/coverage_report.py [--html DIR] [--markdown FILE] [--xml FILE]
                                       [--base GIT_REF] [--strict]

Reads the data that each type left in `.coverage.<type>`; it never runs tests. Exit code
1 if there is no data, or if a type or the changed lines are below the minimum. With
--strict, also if a type has not been run or its data is older than the code.
"""

import argparse
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
from dataclasses import dataclass, field
from fnmatch import fnmatch
from pathlib import Path
from typing import Any

from coverage import Coverage
from coverage.exceptions import NoDataError

SOURCE = Path("src")
TESTS = Path("tests")
CHANGED_MINIMUM = 90
GAPS_SHOWN = 5


@dataclass
class TestType:
    """Coverage of one type of test."""

    __test__ = False  # Not a pytest class

    name: str
    status: str
    minimum: float = 0
    percent: float | None = None
    files: dict[str, dict[str, Any]] = field(default_factory=dict)
    exclusions: dict[str, str] = field(default_factory=dict)
    exclude_also: list[str] = field(default_factory=list)

    @property
    def data_file(self) -> Path:
        """Return where the type leaves its data."""
        return Path(f".coverage.{self.name}")


def measure(coverage: Coverage) -> dict[str, Any]:
    """Return the JSON report of loaded coverage data."""
    with tempfile.TemporaryDirectory() as folder:
        output = Path(folder, "report.json")
        with contextlib.redirect_stdout(io.StringIO()):
            coverage.json_report(outfile=str(output))
        return json.loads(output.read_text(encoding="utf-8"))


def read_type(folder: Path) -> TestType:
    """Read the configuration and the data of one type."""
    config = folder / "coverage.toml"
    if not config.exists():
        return TestType(folder.name, "not measured by lines")
    text = config.read_text(encoding="utf-8")
    settings = tomllib.loads(text)["tool"]["coverage"]
    result = TestType(folder.name, "NOT RUN", settings["report"]["fail_under"])
    result.exclude_also = settings["report"].get("exclude_also", [])
    omitted = settings["run"].get("omit", [])
    for line in text.splitlines():
        value, _, reason = line.partition("#")
        pattern = value.strip().strip("\",'")
        if pattern in omitted:
            result.exclusions[pattern] = reason.strip() or "NO REASON GIVEN"
    if not result.data_file.exists():
        return result
    coverage = Coverage(config_file=str(config))
    coverage.load()
    try:
        report = measure(coverage)
    except NoDataError:
        return result
    result.percent = report["totals"]["percent_covered"]
    result.files = {Path(k).as_posix(): v for k, v in report["files"].items()}
    result.status = "ok" if result.percent >= result.minimum else "FAILS"
    if os.environ.get("CI"):  # A checkout gives every file a new date
        return result
    newest = max(path.stat().st_mtime for path in SOURCE.rglob("*.py"))
    if result.data_file.stat().st_mtime < newest:
        result.status = f"OUTDATED ({result.status})"
    return result


def why(name: str, types: list[TestType]) -> str:
    """Return the reason written next to the exclusion that matches a file."""
    for item in types:
        for pattern, reason in item.exclusions.items():
            if fnmatch(name, pattern):
                return f" (excluded from {item.name}: {reason})"
    return ""


def in_no_type(types: list[TestType]) -> list[str]:
    """Return the source files with content that no type has measured."""
    measured = {name for item in types for name in item.files}
    return sorted(
        path.as_posix()
        for path in SOURCE.rglob("*.py")
        if path.as_posix() not in measured and path.read_text(encoding="utf-8").strip()
    )


def combine(types: list[TestType], folder: Path) -> Coverage | None:
    """Join the data of the types that have been run, keeping the originals."""
    files = [str(item.data_file) for item in types if item.percent is not None]
    if not files:
        return None
    omit = [name for name in in_no_type(types) if why(name, types)]
    exclude = sorted({line for item in types for line in item.exclude_also})
    config = folder / "combined.toml"
    config.write_text(
        "[tool.coverage.run]\nbranch = true\nrelative_files = true\n"
        f"source = [{json.dumps(SOURCE.as_posix())}]\nomit = {json.dumps(omit)}\n"
        f"[tool.coverage.report]\nexclude_also = {json.dumps(exclude)}\n"
        "[tool.coverage.html]\nshow_contexts = true\n",
        encoding="utf-8",
    )
    coverage = Coverage(data_file=str(folder / "data"), config_file=str(config))
    with contextlib.redirect_stdout(io.StringIO()):
        coverage.combine(files, keep=True)
    return coverage


def changed_lines(xml: Path, base: str) -> tuple[float, int] | None:
    """Return the percentage covered and the number of changed lines."""
    program = shutil.which("diff-cover")
    if program is None:
        print("changed lines not measured: diff-cover missing", file=sys.stderr)  # noqa: T201
        return None
    output = xml.with_name("changed.json")
    command = [
        program,
        str(xml),
        "--compare-branch",
        base,
        "--format",
        f"json:{output}",
    ]
    done = subprocess.run(command, capture_output=True, text=True, check=False)  # noqa: S603
    if done.returncode != 0:
        reason = (done.stderr.strip().splitlines() or ["unknown error"])[-1]
        print(f"changed lines not measured: {reason}", file=sys.stderr)  # noqa: T201
        return None
    report = json.loads(output.read_text(encoding="utf-8"))
    return report["total_percent_covered"], report["total_num_lines"]


def table(headers: list[str], rows: list[list[str]]) -> str:
    """Return a Markdown table with aligned columns."""
    cells = [headers, *rows]
    widths = [max(len(row[i]) for row in cells) for i in range(len(headers))]
    lines = [
        "| " + " | ".join(c.ljust(w) for c, w in zip(row, widths, strict=True)) + " |"
        for row in cells
    ]
    lines.insert(1, "| " + " | ".join("-" * width for width in widths) + " |")
    return "\n".join(lines)


def percent(value: float) -> str:
    """Round down, so that 89.96 is never shown as 90."""
    return f"{int(value * 10) / 10:.1f}%"


def summary(
    types: list[TestType], combined: float | None, changed: tuple[float, int] | None
) -> str:
    """Return the report as Markdown, readable in a terminal too."""
    rows = [
        [
            item.name,
            "-" if item.percent is None else percent(item.percent),
            percent(item.minimum) if item.minimum else "-",
            item.status,
        ]
        for item in types
    ]
    if changed is not None and changed[1]:
        state = "ok" if changed[0] >= CHANGED_MINIMUM else "FAILS"
        name = f"changed lines ({changed[1]})"
        rows.append([name, percent(changed[0]), percent(CHANGED_MINIMUM), state])
    if combined is not None:
        rows.append(["combined", percent(combined), "-", "information only"])
    sections = ["# Coverage", table(["Type", "Coverage", "Minimum", "Status"], rows)]

    run = [item for item in types if item.percent is not None]
    orphans = in_no_type(types)
    if orphans and run:
        pending = [item.name for item in types if item.status == "NOT RUN"]
        note = f" (not run yet: {', '.join(pending)})" if pending else ""
        sections.append(
            f"## In no type{note}\n\n"
            + "\n".join(f"- {o}{why(o, types)}" for o in orphans)
        )

    gaps = sorted(
        (
            (len(data["missing_lines"]), name, item.name, data["missing_lines"])
            for item in run
            for name, data in item.files.items()
            if data["missing_lines"]
        ),
        reverse=True,
    )[:GAPS_SHOWN]
    if gaps:
        body = [
            [name, kind, str(count), ", ".join(map(str, lines[:12]))]
            for count, name, kind, lines in gaps
        ]
        headers = ["File", "Type", "Missing", "Lines"]
        sections.append("## Largest gaps\n\n" + table(headers, body))

    exclusions = [
        f"- {item.name}: {pattern}: {reason}"
        for item in types
        for pattern, reason in item.exclusions.items()
    ]
    exclusions += [
        f"- {path.as_posix()}:{number}: {line.strip()}"
        for path in sorted(SOURCE.rglob("*.py"))
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if "pragma: no cover" in line
    ]
    if exclusions:
        sections.append("## Exclusions\n\n" + "\n".join(exclusions))
    return "\n\n".join(sections) + "\n"


def main() -> int:
    """Write the requested reports and return the exit code."""
    parser = argparse.ArgumentParser(description=__doc__.partition("\n")[0])
    parser.add_argument("--html", type=Path, help="folder of the line by line report")
    parser.add_argument("--markdown", type=Path, help="file to append the summary to")
    parser.add_argument("--xml", type=Path, help="Cobertura file, for SonarQube")
    parser.add_argument("--base", default="origin/main", help="for changed lines")
    parser.add_argument("--strict", action="store_true", help="fail without fresh data")
    args = parser.parse_args()

    folders = sorted(
        p for p in TESTS.iterdir() if p.is_dir() and any(p.glob("**/*.py"))
    )
    types = [read_type(folder) for folder in folders]
    total, changed = None, None
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temporary:
        folder = Path(temporary)
        if (coverage := combine(types, folder)) is not None:
            with contextlib.redirect_stdout(io.StringIO()):
                total = measure(coverage)["totals"]["percent_covered"]
                coverage.xml_report(outfile=str(folder / "coverage.xml"))
                if args.html:
                    coverage.html_report(directory=str(args.html))
            changed = changed_lines(folder / "coverage.xml", args.base)
            if args.xml:
                shutil.copy(folder / "coverage.xml", args.xml)

    text = summary(types, total, changed)
    print(text)  # noqa: T201
    if args.markdown:
        with args.markdown.open("a", encoding="utf-8") as output:
            output.write(text)
    failed = total is None or any("FAILS" in item.status for item in types)
    failed |= changed is not None and changed[1] > 0 and changed[0] < CHANGED_MINIMUM
    if args.strict:
        failed |= any(item.status.startswith(("NOT", "OUT")) for item in types)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
