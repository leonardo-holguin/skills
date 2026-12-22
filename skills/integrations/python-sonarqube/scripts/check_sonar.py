"""Check the SonarQube configuration and the reports before an analysis.

Usage: python check_sonar.py [project_folder]

SonarQube accepts missing reports with a warning and stays green, so this fails instead.
Exit code 1 if something is missing, old or failed. Standard library only.
"""

import os
import sys
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from pathlib import Path

REQUIRED = ("sonar.projectKey", "sonar.sources", "sonar.tests", "sonar.python.version")
REPORTS = {
    "sonar.python.coverage.reportPaths": "coverage",
    "sonar.python.xunit.reportPath": "test results",
    "sonar.python.ruff.reportPaths": "ruff findings",
}
SECRETS = ("sonar.token", "sonar.login", "sonar.password")


def read_properties(path: Path) -> dict[str, str]:
    """Return the settings of a properties file."""
    lines = path.read_text(encoding="utf-8").splitlines()
    pairs = (line.partition("=") for line in lines if not line.lstrip().startswith("#"))
    return {key.strip(): value.strip() for key, sign, value in pairs if sign}


def split(value: str) -> list[str]:
    """Return the items of a comma separated setting."""
    return [item.strip() for item in value.split(",") if item.strip()]


def check_settings(root: Path, settings: dict[str, str]) -> Iterator[str]:
    """Yield the problems of the configuration."""
    yield from (f"missing setting: {name}" for name in REQUIRED if not settings.get(name))
    yield from (
        f"{name} is written in the file: remove it and revoke that credential"
        for name in SECRETS
        if name in settings
    )
    for name in ("sonar.sources", "sonar.tests"):
        for folder in split(settings.get(name, "")):
            if not any((root / folder).rglob("*.py")):
                yield f"{name}: no Python files in {folder}"


def check_reports(root: Path, settings: dict[str, str]) -> Iterator[str]:
    """Yield the problems of the reports that the configuration announces."""
    folders = split(settings.get("sonar.sources", "")) + split(settings.get("sonar.tests", ""))
    code = [path.stat().st_mtime for f in folders for path in (root / f).rglob("*.py")]
    for setting, label in REPORTS.items():
        if setting not in settings:
            print(f"note: {label} not configured ({setting})")
            continue
        for pattern in split(settings[setting]):
            found = sorted(root.glob(pattern))
            if not found:
                yield f"{label}: nothing matches {pattern}"
            for path in found:
                if not os.environ.get("CI") and code and path.stat().st_mtime < max(code):
                    yield f"{label}: {path.name} is older than the code; run the tests again"
                if "xunit" in setting:
                    yield from check_results(path)


def check_results(path: Path) -> Iterator[str]:
    """Yield the problems of a file of test results, and print its figures."""
    suites = list(ET.parse(path).getroot().iter("testsuite"))
    total, skipped, failed = (
        sum(int(suite.get(name) or 0) for suite in suites for name in names)
        for names in (("tests",), ("skipped",), ("failures", "errors"))
    )
    print(f"{path.name}: {total} tests, {failed} failed, {skipped} skipped")
    if not total:
        yield f"test results: {path.name} has no tests"
    if failed:
        yield f"test results: {path.name} has {failed} failed; the quality gate may still pass"


def main() -> int:
    """Print the problems and return the exit code."""
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    path = root / "sonar-project.properties"
    if not path.is_file():
        print("problem: sonar-project.properties does not exist")
        return 1
    settings = read_properties(path)
    problems = [*check_settings(root, settings), *check_reports(root, settings)]
    for problem in problems:
        print(f"problem: {problem}")
    print(f"project key: {settings.get('sonar.projectKey')}; problems: {len(problems)}")
    return int(bool(problems))


if __name__ == "__main__":
    sys.exit(main())
