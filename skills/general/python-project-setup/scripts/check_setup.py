"""Report what is missing in the base of a Python project.

Usage: python check_setup.py [project_folder]

Only reads. Never prints a value of .env, only names. Standard library only.
Exit code 1 if there are problems.
"""

import ast
import re
import subprocess
import sys
import tomllib
from collections.abc import Iterator
from pathlib import Path

LOCKS = ("uv.lock", "poetry.lock", "pdm.lock", "Pipfile.lock", "requirements.txt")
SETTINGS_FILES = {"config.py", "settings.py", "bootstrap.py"}


def git(root: Path, *arguments: str) -> tuple[int, list[str]]:
    """Return the exit code and the lines of a git command."""
    done = subprocess.run(
        ["git", *arguments], cwd=root, capture_output=True, text=True, check=False
    )
    return done.returncode, done.stdout.splitlines()


def names(path: Path) -> set[str]:
    """Return the variable names of an environment file, never the values."""
    text = path.read_text(encoding="utf-8", errors="replace")
    return set(re.findall(r"^\s*(?:export\s+)?(\w+)\s*=", text, re.MULTILINE))


def check_secrets(root: Path) -> Iterator[str]:
    """Yield the problems of the environment files."""
    code, _ = git(root, "rev-parse", "--git-dir")
    if code:
        yield "not a git repository"
        return
    if git(root, "check-ignore", "-q", "--no-index", ".env")[0]:
        yield ".env is not in .gitignore"
    for name in git(root, "ls-files", "*.env", ".env*", "**/.env*")[1]:
        if not name.endswith((".example", ".sample", ".template")):
            yield f"{name} is in git: remove it from git and replace its secrets"
    real, example = root / ".env", root / ".env.example"
    if real.is_file() and not example.is_file():
        yield ".env.example does not exist"
    elif real.is_file() and (missing := names(real) - names(example)):
        yield f".env.example does not have: {', '.join(sorted(missing))}"


def check_environment_use(root: Path) -> Iterator[str]:
    """Yield the modules that read the environment outside the settings."""
    base = root / "src"
    tracked = git(root, "ls-files", "-co", "--exclude-standard", "*.py")[1]
    for path in (root / name for name in tracked):
        relative = path.relative_to(root)
        if "tests" in relative.parts or path.name in SETTINGS_FILES or not path.is_file():
            continue
        if base.is_dir() and not path.is_relative_to(base):
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError):
            yield f"{relative.as_posix()} cannot be read"
            continue
        lines = [
            node.lineno
            for node in ast.walk(tree)
            if isinstance(node, ast.Attribute)
            and node.attr in {"environ", "getenv"}
            and isinstance(node.value, ast.Name)
            and node.value.id == "os"
        ]
        if lines:
            yield f"{relative.as_posix()}:{min(lines)} reads the environment outside the settings"


def check_dependencies(root: Path) -> Iterator[str]:
    """Yield the problems of the project file, the lock file and the Python version."""
    path = root / "pyproject.toml"
    if not path.is_file():
        yield "pyproject.toml does not exist"
        return
    project = tomllib.loads(path.read_text(encoding="utf-8"))
    if not project.get("project", {}).get("requires-python") and "poetry" not in project.get(
        "tool", {}
    ):
        yield "requires-python is not set"
    if not any((root / name).is_file() for name in LOCKS):
        yield "there is no lock file"
    for name in (*LOCKS, ".python-version"):
        if (root / name).is_file() and not git(root, "check-ignore", "-q", name)[0]:
            yield f"{name} is ignored by git"
    if not (root / ".python-version").is_file():
        yield ".python-version does not exist"


def check_docker(root: Path) -> Iterator[str]:
    """Yield the problems of the image, if there is one."""
    path = root / "Dockerfile"
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8")
    users = re.findall(r"^\s*USER\s+(\S+)", text, re.MULTILINE | re.IGNORECASE)
    if not users or users[-1].split(":")[0] in {"root", "0"}:
        yield "Dockerfile runs as administrator"
    if re.search(r"^\s*(?:ENV|ARG)\s+\w*(?:PASSWORD|SECRET|TOKEN|API_KEY)", text, re.M | re.I):
        yield "Dockerfile has a secret in ENV or ARG"
    if not (root / ".dockerignore").is_file():
        yield ".dockerignore does not exist: the image can receive .env and .git"


def main() -> int:
    """Print the problems and return the exit code."""
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    checks = (check_secrets, check_environment_use, check_dependencies, check_docker)
    problems = [problem for check in checks for problem in check(root)]
    for problem in problems:
        print(f"problem: {problem}")
    print(f"problems: {len(problems)}")
    return int(bool(problems))


if __name__ == "__main__":
    sys.exit(main())
