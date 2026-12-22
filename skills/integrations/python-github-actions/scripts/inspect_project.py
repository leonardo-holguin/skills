"""Report what a continuous integration workflow must respect in a project.

Usage: python inspect_project.py [project_folder]

Reads files only: it runs nothing and changes nothing. Standard library only.
"""

import json
import re
import sys
import tomllib
from collections.abc import Iterator
from pathlib import Path
from typing import Any

LOCKS = {
    "uv.lock": "uv",
    "poetry.lock": "poetry",
    "pdm.lock": "pdm",
    "Pipfile.lock": "pipenv",
    "requirements.txt": "pip",
}
RUNNERS = {
    "justfile": r"^([\w-]+)[^:=\n]*:(?!=)",
    "Makefile": r"^([\w-]+)\s*:(?!=)",
    "noxfile.py": r"^def (\w+)\(",
    "tox.ini": r"^\[testenv:([\w-]+)\]",
}
OTHER_CI = (".gitlab-ci.yml", "azure-pipelines.yml", "Jenkinsfile", ".circleci/config.yml")
SKILLS = (".claude/skills", ".agents/skills", ".cursor/skills", ".github/skills")
FILES = {
    "coverage report": "tests/coverage_report.py",
    "contract comparison": "tests/contract/check_breaking.py",
    "permission matrix": "tests/security/permissions.toml",
    "performance targets": "tests/performance/targets.toml",
    "SonarQube": "sonar-project.properties",
    "pre-commit": ".pre-commit-config.yaml",
    "import limits": ".importlinter",
    "Dependabot": ".github/dependabot.yml",
    "Renovate": "renovate.json",
}


def workflows(root: Path) -> Iterator[dict[str, Any]]:
    """Yield each workflow with its commands and its risks."""
    for path in sorted((root / ".github/workflows").glob("*.y*ml")):
        text = path.read_text(encoding="utf-8")
        uses = re.findall(r"uses:\s*([\w./-]+)@(\S+)", text)
        yield {
            "file": path.name,
            "jobs": re.findall(r"^  ([\w-]+):\s*$", text.partition("\njobs:")[2], re.MULTILINE),
            "commands": re.findall(r"run:\s*([^|>\s].*)", text),
            "actions_without_commit": sorted(
                {f"{name}@{ref}" for name, ref in uses if not re.fullmatch(r"[0-9a-f]{40}", ref)}
            ),
            "permissions": "permissions:" in text,
            "pull_request_target": "pull_request_target" in text,
        }


def commands(root: Path, project: dict[str, Any]) -> dict[str, list[str]]:
    """Return the commands that each task runner offers."""
    tools = project.get("tool", {})
    found = {
        "poe": list(tools.get("poe", {}).get("tasks", {})),
        "hatch": list(tools.get("hatch", {}).get("envs", {}).get("default", {}).get("scripts", {})),
    }
    for name, pattern in RUNNERS.items():
        if (path := root / name).is_file():
            found[name] = re.findall(pattern, path.read_text(encoding="utf-8"), re.MULTILINE)
    return {name: names for name, names in found.items() if names}


def test_types(root: Path) -> dict[str, dict[str, Any]]:
    """Return the folders of tests and what each one needs."""
    result = {}
    for folder in sorted(path for path in (root / "tests").glob("*") if path.is_dir()):
        files = list(folder.rglob("*.py"))
        text = "\n".join(path.read_text(encoding="utf-8") for path in files)
        if not re.search(r"^\s*(async )?def test_|HttpUser", text, re.MULTILINE):
            continue
        result[folder.name] = {
            "coverage": (folder / "coverage.toml").is_file(),
            "containers": "testcontainers" in text or "docker" in text,
            "browser": "playwright" in text,
            "essential_marker": "mark.essential" in text,
        }
    return result


def main() -> int:
    """Print the report as JSON."""
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    path = root / "pyproject.toml"
    project = tomllib.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    pinned = root / ".python-version"
    installed = {p.parent.name for f in SKILLS for p in (root / f).glob("*/SKILL.md")}
    lock = root / "skills-lock.json"
    if lock.is_file():
        installed |= set(json.loads(lock.read_text(encoding="utf-8")).get("skills", {}))
    types = test_types(root)
    offered = commands(root, project)
    names = {name.replace("_", "-") for values in offered.values() for name in values}
    report = {
        "workflows": list(workflows(root)),
        "other_ci": [name for name in OTHER_CI if (root / name).is_file()],
        "package_manager": [tool for name, tool in LOCKS.items() if (root / name).is_file()],
        "python": {
            "requires": project.get("project", {}).get("requires-python"),
            "pinned": pinned.read_text(encoding="utf-8").strip() if pinned.is_file() else None,
        },
        "dependency_groups": list(project.get("dependency-groups", {})),
        "commands": offered,
        "tools": sorted({"ruff", "ty", "mypy", "pyright"} & set(project.get("tool", {}))),
        "test_types": types,
        "types_without_command": [t for t in types if not any(f"test-{t}" in n for n in names)],
        "existing_files": [label for label, name in FILES.items() if (root / name).is_file()],
        "installed_skills": sorted(name for name in installed if name.startswith("python-")),
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
