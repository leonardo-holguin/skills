"""Measure how many planted bugs are caught by tests, depending on what their author sees.

Usage: python evals/bias/run_bias.py [--model sonnet] [--repeat 2]

Four arms: the author sees the buggy code or only the interface, and receives a short
description or the approved rules. A bug is caught when a test that passes on the correct
module fails on the buggy one. Needs Claude Code and pytest, consumes the usage of your
account and executes tests written by the model: use a disposable environment.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

MODULES = json.loads((Path(__file__).parent / "modules.json").read_text(encoding="utf-8"))
HIDDEN = "    ...  # implementation not shown\n"
PROMPT = """Write the unit tests with pytest for this Python module.

What the business needs:
{knowledge}

```python
{code}```

Reply only with the complete test file in one Python code block. Import from `{module}`. Do not ask questions."""


class Job(NamedTuple):
    module: str
    sees_code: bool
    knowledge: str  # "brief" or "rules"
    bug: int | None  # Bug in the code shown; None when it is hidden


def source(module: dict, bug: int | None = None) -> str:
    body = module["body"]
    if bug is not None:
        change = module["bugs"][bug]
        body = body.replace(change["replace"], change["with"])
    return module["contract"] + body


def ask(prompt: str, model: str, folder: Path) -> str:
    command = [
        shutil.which("claude") or "claude", "-p", prompt, "--model", model,
        "--setting-sources", "project", "--strict-mcp-config", "--no-session-persistence",
        "--disable-slash-commands", "--tools", "", "--output-format", "json", "--max-budget-usd", "0.6",
    ]  # fmt: skip
    env = {k: v for k, v in os.environ.items() if k not in {"CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT"}}
    done = subprocess.run(
        command, cwd=folder, env=env, stdin=subprocess.DEVNULL,
        capture_output=True, text=True, encoding="utf-8", timeout=280, check=True,
    )  # fmt: skip
    answer = json.loads(done.stdout).get("result") or ""
    return max(re.findall(r"```(?:python)?\n(.*?)```", answer, re.DOTALL), key=len, default="")


def run_tests(folder: Path, module: str, code: str) -> dict[str, bool]:
    """Return which tests pass against the given version of the module."""
    (folder / f"{module}.py").write_text(code, encoding="utf-8")
    report = folder / "report.xml"
    report.unlink(missing_ok=True)
    subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"--junitxml={report}", "test_module.py"],
        cwd=folder, capture_output=True, timeout=60, check=False,
    )  # fmt: skip
    if not report.exists():
        return {}
    cases = ET.parse(report).iter("testcase")
    return {c.get("name", ""): c.find("failure") is None and c.find("error") is None for c in cases}


def run_job(job: Job, model: str) -> dict[str, int]:
    module = MODULES[job.module]
    code = source(module, job.bug) if job.sees_code else module["contract"] + HIDDEN
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temporary:
        folder = Path(temporary)
        prompt = PROMPT.format(knowledge=module[job.knowledge], code=code, module=job.module)
        (folder / "test_module.py").write_text(ask(prompt, model, folder), encoding="utf-8")
        reference = run_tests(folder, job.module, source(module))
        valid = {name for name, passed in reference.items() if passed}
        bugs = [job.bug] if job.bug is not None else range(len(module["bugs"]))
        caught = 0
        for bug in bugs:
            result = run_tests(folder, job.module, source(module, bug))
            caught += any(not result.get(name, True) for name in valid)
    return {"caught": caught, "bugs": len(bugs), "wrong": len(reference) - len(valid), "tests": len(reference)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", default="sonnet")
    parser.add_argument("--repeat", type=int, default=2)
    args = parser.parse_args()

    arms = [(sees_code, knowledge) for knowledge in ("brief", "rules") for sees_code in (True, False)]
    jobs = [
        Job(module, sees_code, knowledge, bug)
        for sees_code, knowledge in arms
        for module in MODULES
        # A hidden module is tested against its four bugs, so it needs fewer sessions.
        for bug in (range(4) if sees_code else [None, None])
        for _ in range(args.repeat)
    ]
    with ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(lambda job: run_job(job, args.model), jobs))

    for sees_code, knowledge in arms:
        arm = [r for job, r in zip(jobs, rows, strict=True) if (job.sees_code, job.knowledge) == (sees_code, knowledge)]
        total = {key: sum(row[key] for row in arm) for key in arm[0]}
        author = "sees code" if sees_code else "interface only"
        print(f"{author:<15}{knowledge:<7}caught {total['caught']}/{total['bugs']}", end="  ")
        print(f"wrong tests {total['wrong']}/{total['tests']}")


if __name__ == "__main__":
    main()
