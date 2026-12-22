"""Fail when the published contracts break the consumers of another version.

Usage: python tests/contract/check_breaking.py [GIT_REF]

Compares `contracts/` with the same folder in GIT_REF (default: origin/main), so that
updating the files in the same change does not hide a break. Needs `oasdiff`, or Docker.
Approved breaks: add the text from "in API" to the code in brackets, one per line, to
`contracts/approved-breaks.txt`.
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

FOLDER = "contracts"
APPROVED = "approved-breaks.txt"
IMAGE = "tufin/oasdiff:v1.46.0"


def git(*arguments: str) -> str:
    """Return the output of a git command."""
    command = ["git", *arguments]
    return subprocess.run(  # noqa: S603
        command, check=True, capture_output=True, text=True, encoding="utf-8"
    ).stdout


def published_at(ref: str) -> dict[str, str]:
    """Return the contract files of a git reference, by relative name."""
    paths = git("ls-tree", "-r", "--name-only", ref, f"{FOLDER}/").splitlines()
    return {
        path.removeprefix(f"{FOLDER}/"): git("show", f"{ref}:{path}")
        for path in paths
        if path.endswith(".json")
    }


def published_now() -> dict[str, str]:
    """Return the contract files of the working tree, by relative name."""
    root = Path(FOLDER)
    return {
        path.relative_to(root).as_posix(): path.read_text(encoding="utf-8")
        for path in root.rglob("*.json")
    }


def as_openapi(files: dict[str, str]) -> dict[str, Any]:
    """Join API and events in one document; an event is compared like a response."""
    empty = {"openapi": "3.1.0", "info": {"title": "events", "version": "1"}}
    document = json.loads(files.get("openapi.json", json.dumps(empty)))
    paths = document.setdefault("paths", {})
    schemas = document.setdefault("components", {}).setdefault("schemas", {})
    for name, text in files.items():
        if not name.startswith("events/"):
            continue
        event = name.removeprefix("events/").removesuffix(".json")
        schema = json.loads(text.replace("#/$defs/", f"#/components/schemas/{event}."))
        for part, definition in schema.pop("$defs", {}).items():
            schemas[f"{event}.{part}"] = definition
        content = {"application/json": {"schema": schema}}
        response = {"description": event, "content": content}
        paths[f"/events/{event}"] = {"get": {"responses": {"200": response}}}
    return document


def oasdiff(folder: Path) -> int:
    """Compare `base.json` and `new.json`; return the exit code of oasdiff."""
    arguments = [
        "breaking",
        "base.json",
        "new.json",
        "--fail-on",
        "ERR",
        "--format",
        "singleline",
    ]
    if (folder / APPROVED).exists():
        arguments += ["--err-ignore", APPROVED]
    if program := shutil.which("oasdiff"):
        command = [program, *arguments]
    else:
        docker = shutil.which("docker")
        if docker is None:
            sys.exit("oasdiff is not available: install it, or start Docker")
        mount = ["-v", f"{folder}:/work", "-w", "/work"]
        command = [docker, "run", "--rm", *mount, IMAGE, *arguments]
    return subprocess.run(command, cwd=folder, check=False).returncode  # noqa: S603


def main() -> int:
    """Compare both versions."""
    ref = sys.argv[1] if len(sys.argv) > 1 else "origin/main"
    try:
        base = published_at(ref)
    except subprocess.CalledProcessError as exc:
        sys.exit(f"cannot read {ref}; fetch it first: {exc.stderr.strip()}")
    if not base:
        print(f"{ref} has no published contracts: nothing to break")  # noqa: T201
        return 0
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        for name, files in (("base", base), ("new", published_now())):
            text = json.dumps(as_openapi(files))
            (folder / f"{name}.json").write_text(text, encoding="utf-8")
        approved = Path(FOLDER, APPROVED)
        if approved.exists():
            shutil.copy(approved, folder / APPROVED)
        return oasdiff(folder)


if __name__ == "__main__":
    sys.exit(main())
