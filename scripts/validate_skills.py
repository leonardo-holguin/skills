"""Validate every skills/<block>/<name>/SKILL.md against the Agent Skills spec and repo rules.

Usage: python scripts/validate_skills.py [skills_dir]
Exit code 1 if any error is found. Standard library only.
"""

import re
import sys
import unicodedata
from pathlib import Path

NAME_RE = re.compile(r"^python-[a-z0-9]+(?:-[a-z0-9]+)*$")
ALLOWED_FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
SCOPES = {"agnostic", "framework", "architecture"}
CATALOG_ROW_RE = re.compile(r"^\|\s*`?(python-[a-z0-9-]+)`?\s*\|", re.MULTILINE)
ACTION_RE = re.compile(r"uses:\s*([\w.-]+/[\w./-]+)@(\S+)")
INSTALL_RE = re.compile(r"npx skills add \"?leonardo-holguin/skills(#v\d+\.\d+\.\d+)?")
LINK_RE = re.compile(r"\]\(([^)#]+)\)")
FENCE_RE = re.compile(r"^(`{3,}).*?^\1", re.MULTILINE | re.DOTALL)
CATALOGS = {
    "architecture": Path("architecture/python-architecture/references/catalog.md"),
    "testing": Path("testing/python-testing/references/types.md"),
}
BLOCKS = ("general", "architecture", "testing", "integrations")
MAX_NAME = 64
MAX_DESCRIPTION = 1024
MAX_COMPATIBILITY = 500
MAX_LINES = 500
WARN_LINES = 200


def parse_frontmatter(text: str) -> tuple[dict[str, str], dict[str, str], str] | None:
    """Return (top-level fields, metadata fields, body) or None if missing."""
    match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?(.*)$", text, re.DOTALL)
    if not match:
        return None
    raw, body = match.groups()
    fields: dict[str, str] = {}
    metadata: dict[str, str] = {}
    current: str | None = None
    for line in raw.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line[0].isspace():
            key, _, value = line.partition(":")
            current = key.strip()
            fields[current] = value.strip()
        elif current == "metadata":
            key, _, value = line.strip().partition(":")
            metadata[key.strip()] = value.strip().strip("\"'")
        elif current:  # continuation of a folded/multi-line value
            fields[current] = f"{fields[current]} {line.strip()}".strip()
    for key, value in fields.items():
        if value[:1] in {">", "|"}:
            value = value[1:].lstrip("+-").strip()
        fields[key] = value.strip("\"'")
    return fields, metadata, body


def validate_document(document: Path, skill_dir: Path) -> list[str]:
    """Check relative links, hidden characters and pinned installs in a Markdown file."""
    text = document.read_text(encoding="utf-8")
    name = document.relative_to(skill_dir).as_posix()
    errors = [
        f"{name}: broken relative link: {link}"
        for link in LINK_RE.findall(FENCE_RE.sub("", text))
        if not re.match(r"^[a-z]+:", link) and not (document.parent / link).exists()
    ]
    if hidden := {f"U+{ord(c):04X}" for c in text if unicodedata.category(c) in {"Cf", "Co"}}:
        errors.append(f"{name}: invisible characters: {', '.join(sorted(hidden))}")
    if any(not version for version in INSTALL_RE.findall(text)):
        errors.append(f"{name}: install command must pin a version tag (#vX.Y.Z)")
    return errors


def validate(skill_dir: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    skill_file = skill_dir / "SKILL.md"
    if not skill_file.is_file():
        return ["missing SKILL.md"], warnings

    text = skill_file.read_text(encoding="utf-8")
    parsed = parse_frontmatter(text)
    if parsed is None:
        return ["missing or malformed YAML frontmatter"], warnings
    fields, metadata, body = parsed

    if unknown := set(fields) - ALLOWED_FIELDS:
        errors.append(f"unknown frontmatter fields: {', '.join(sorted(unknown))}")

    name = fields.get("name", "")
    if not name:
        errors.append("'name' is required")
    else:
        if not NAME_RE.match(name):
            errors.append(f"name '{name}' must match python-<lowercase-hyphenated>")
        if len(name) > MAX_NAME:
            errors.append(f"name exceeds {MAX_NAME} chars")
        if name != skill_dir.name:
            errors.append(f"name '{name}' must equal folder '{skill_dir.name}'")

    description = fields.get("description", "")
    if not description:
        errors.append("'description' is required")
    elif len(description) > MAX_DESCRIPTION:
        errors.append(f"description exceeds {MAX_DESCRIPTION} chars")
    elif not re.search(r"\buse (when|before)\b", description, re.IGNORECASE):
        warnings.append("description should state when to use it ('Use when ...')")

    if len(fields.get("compatibility", "")) > MAX_COMPATIBILITY:
        errors.append(f"compatibility exceeds {MAX_COMPATIBILITY} chars")

    scope = metadata.get("scope")
    if scope and scope not in SCOPES:
        errors.append(f"metadata.scope must be one of {sorted(SCOPES)}")
    if scope in {"framework", "architecture"} and scope not in metadata:
        errors.append(f"metadata.{scope} is required when scope is '{scope}'")

    lines = len(body.splitlines())
    if lines > MAX_LINES:
        errors.append(f"body has {lines} lines (max {MAX_LINES}); move detail to references/")
    elif lines > WARN_LINES:
        warnings.append(f"body has {lines} lines (target < {WARN_LINES})")

    for document in sorted(skill_dir.rglob("*.md")):
        errors.extend(validate_document(document, skill_dir))

    return errors, warnings


def validate_catalog(root: Path, kind: str, names: set[str]) -> list[str]:
    """Check that a catalog lists exactly the existing `python-<name>-<kind>` skills."""
    catalog = root / CATALOGS[kind]
    if not catalog.is_file():
        return []
    listed = set(CATALOG_ROW_RE.findall(catalog.read_text(encoding="utf-8")))
    existing = {name for name in names if re.fullmatch(rf"python-[a-z0-9-]+-{kind}", name)}
    errors = [f"{name} is missing from the catalog" for name in sorted(existing - listed)]
    errors += [f"{name} is listed but is not a {kind} skill here" for name in sorted(listed - existing)]
    return errors


def validate_blocks(root: Path) -> list[str]:
    """Check that skills live in a known block, and in the one that their name states."""
    errors = [
        f"{path.name}: unknown block; use {', '.join(BLOCKS)}"
        for path in sorted(root.iterdir())
        if path.name not in BLOCKS
    ]
    for skill_dir in sorted(root.glob("*/*")):
        block = skill_dir.parent.name
        if not skill_dir.is_dir():
            errors.append(f"{block}/{skill_dir.name}: only skill folders belong here")
        for kind in CATALOGS:
            if skill_dir.name.endswith(f"-{kind}") and block != kind:
                errors.append(f"{block}/{skill_dir.name}: belongs in {kind}/")
    return errors


def validate_readme(readme: Path, skill_dirs: list[Path]) -> list[str]:
    """Check that the README links every skill and states how many there are."""
    text = readme.read_text(encoding="utf-8")
    links = [f"skills/{path.parent.name}/{path.name}/SKILL.md" for path in skill_dirs]
    errors = [f"missing link: {link}" for link in links if link not in text]
    errors += [
        f"broken link: {link}"
        for link in LINK_RE.findall(FENCE_RE.sub("", text))
        if not re.match(r"^[a-z]+:", link) and not (readme.parent / link).exists()
    ]
    if f"{len(skill_dirs)} [Agent Skills]" not in text:
        errors.append(f"the number of skills is not {len(skill_dirs)}")
    return errors


def validate_actions(root: Path) -> list[str]:
    """Check that GitHub Actions are pinned by commit, with one commit for each action."""
    errors: list[str] = []
    commits: dict[str, dict[str, str]] = {}
    for path in sorted(p for p in root.rglob("*") if p.suffix in {".md", ".yml", ".yaml"}):
        name = path.relative_to(root).as_posix()
        for action, reference in ACTION_RE.findall(path.read_text(encoding="utf-8")):
            if re.fullmatch(r"[0-9a-f]{40}", reference):
                commits.setdefault(action, {})[reference] = name
            else:
                errors.append(f"{name}: {action} must be pinned by commit, not {reference}")
    errors += [
        f"{action} has different commits in {', '.join(sorted(found.values()))}"
        for action, found in sorted(commits.items())
        if len(found) > 1
    ]
    return errors


def validate_examples(guide: Path, names: set[str]) -> list[str]:
    """Check that the examples only name skills that exist."""
    if not guide.is_file():
        return [f"{guide.name} does not exist"]
    text = guide.read_text(encoding="utf-8")
    named = set(re.findall(r"`(python-[a-z0-9-]+)`|--skill (python-[a-z0-9-]+)", text))
    return [f"{name} is not a skill here" for name in sorted({a or b for a, b in named} - names)]


def validate_versions(documents: list[Path]) -> list[str]:
    """Check that every install command pins the same version tag."""
    tags = {
        tag: document.as_posix()
        for document in documents
        for tag in INSTALL_RE.findall(document.read_text(encoding="utf-8"))
        if tag
    }
    if len(tags) <= 1:
        return []
    return ["different version tags: " + ", ".join(f"{tag} in {name}" for tag, name in sorted(tags.items()))]


def main() -> int:
    repository = Path(__file__).resolve().parent.parent
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else repository / "skills"
    skill_dirs = sorted(p for p in root.glob("*/*") if p.is_dir())
    if not skill_dirs:
        print("No skills found.")
        return 0

    failed = False
    for skill_dir in skill_dirs:
        errors, warnings = validate(skill_dir)
        status = "FAIL" if errors else "OK"
        print(f"[{status}] {skill_dir.parent.name}/{skill_dir.name}")
        for msg in errors:
            print(f"  error: {msg}")
        for msg in warnings:
            print(f"  warning: {msg}")
        failed |= bool(errors)

    for kind in CATALOGS:
        if catalog_errors := validate_catalog(root, kind, {p.name for p in skill_dirs}):
            failed = True
            print(f"[FAIL] {kind} catalog")
            for msg in catalog_errors:
                print(f"  error: {msg}")

    checks = {"blocks": validate_blocks(root), "actions": validate_actions(root)}
    if len(sys.argv) == 1:
        checks["README.md"] = validate_readme(repository / "README.md", skill_dirs)
        checks["EXAMPLES.md"] = validate_examples(repository / "docs/EXAMPLES.md", {p.name for p in skill_dirs})
    for title, messages in checks.items():
        if messages:
            failed = True
            print(f"[FAIL] {title}")
            for msg in messages:
                print(f"  error: {msg}")

    documents = sorted(root.rglob("*.md"))
    if len(sys.argv) == 1:
        documents += [repository / "README.md", repository / "docs/EXAMPLES.md"]
    if version_errors := validate_versions(documents):
        failed = True
        print("[FAIL] install commands")
        for msg in version_errors:
            print(f"  error: {msg}")

    print(f"\n{len(skill_dirs)} skill(s) checked.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
