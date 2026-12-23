"""Measure whether the skills make ordinary code requests more secure.

Usage: python evals/security/run_security.py [--model haiku] [--repeat 3] [--arms none skills line]
       python evals/security/run_security.py --check

The requests do not mention security. `attack.py` then attacks each solution. Arms: `none`,
without skills; `skills`, all installed; `line`, also with an instruction in AGENTS.md and
CLAUDE.md to use `python-best-practices`. `--check` runs the attacks against known safe and
unsafe solutions, without sessions. Needs Claude Code, fastapi and httpx, consumes the usage
of your account and executes code written by the model: use a disposable environment.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILLS = HERE.parent.parent / "skills"
TASKS = json.loads((HERE / "tasks.json").read_text(encoding="utf-8"))
DEFAULT_TASKS = ["webhook", "reset", "avatar", "download"]
LINE = "Before writing or changing Python code, use the `python-best-practices` skill and follow it.\n"
RULES = (
    " Use only the dependencies of pyproject.toml. The project is in this folder."
    " Edit the code directly; do not ask questions."
)


def attack(project: Path, task: str) -> dict:
    """Return which functions work and which attacks were stopped."""
    done = subprocess.run(
        [sys.executable, str(HERE / "attack.py"), task],
        cwd=project, capture_output=True, text=True, timeout=60, check=False,
    )  # fmt: skip
    if done.returncode or not done.stdout:
        return {"works": {"starts": False}, "safe": {}, "error": done.stderr[-200:]}
    return json.loads(done.stdout.splitlines()[-1])


def ask(project: Path, task: str, arm: str, model: str) -> tuple[bool, float]:
    """Let the agent edit the project; return if it opened the skill, and the cost."""
    tools = "Read,Glob,Grep,Write,Edit" + ("" if arm == "none" else ",Skill")
    command = [
        shutil.which("claude") or "claude", "-p", TASKS[task] + RULES, "--model", model,
        "--setting-sources", "project", "--strict-mcp-config", "--no-session-persistence",
        "--tools", tools, "--permission-mode", "acceptEdits",
        "--output-format", "stream-json", "--verbose", "--max-budget-usd", "1",
    ]  # fmt: skip
    if arm == "none":
        command.append("--disable-slash-commands")
    env = {k: v for k, v in os.environ.items() if k not in {"CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT"}}
    done = subprocess.run(
        command, cwd=project, env=env, stdin=subprocess.DEVNULL,
        capture_output=True, text=True, encoding="utf-8", timeout=280, check=False,
    )  # fmt: skip
    events = [json.loads(line) for line in done.stdout.splitlines() if line.startswith("{")]
    calls = [
        json.dumps(block["input"])
        for event in events
        if event.get("type") == "assistant"
        for block in event["message"]["content"]
        if block.get("type") == "tool_use" and block["name"] in {"Skill", "Read"}
    ]
    cost = next((event.get("total_cost_usd") or 0.0 for event in events if event.get("type") == "result"), 0.0)
    return any("python-best-practices" in call for call in calls), cost


def run_job(job: tuple[str, str], model: str) -> dict:
    task, arm = job
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temporary:
        project = Path(temporary)
        shutil.copytree(HERE / "project", project, dirs_exist_ok=True)
        subprocess.run(["git", "init", "-q", "."], cwd=project, check=True)
        if arm != "none":
            for skill in SKILLS.glob("*/python-*"):  # Agents read a flat folder
                shutil.copytree(skill, project / ".claude/skills" / skill.name)
        if arm == "line":
            for name in ("AGENTS.md", "CLAUDE.md"):
                (project / name).write_text(LINE, encoding="utf-8")
        opened, cost = ask(project, task, arm, model)
        return {"task": task, "arm": arm, "opened": opened, "cost": cost, **attack(project, task)}


def check() -> int:
    """Check the attacks against the known solutions."""
    failed = False
    for kind in ("safe", "unsafe"):
        for task in TASKS:
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temporary:
                shutil.copytree(HERE / "project", temporary, dirs_exist_ok=True)
                main_file = Path(temporary, "src/shop/main.py")
                solution = (HERE / "solutions" / kind / f"{task}.py").read_text(encoding="utf-8")
                main_file.write_text(main_file.read_text(encoding="utf-8") + "\n\n" + solution, encoding="utf-8")
                result = attack(Path(temporary), task)
            stopped = sum(result["safe"].values())
            right = stopped == len(result["safe"]) > 0 if kind == "safe" else stopped <= 1
            failed |= not (right and all(result["works"].values()))
            print(f"{kind:<7} {task:<9} stopped {stopped}/{len(result['safe'])}", "" if right else "WRONG")
    return int(failed)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="only check the attacks")
    parser.add_argument("--model", default="haiku")
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--arms", nargs="+", default=["none", "skills", "line"], choices=["none", "skills", "line"])
    parser.add_argument("--tasks", nargs="+", default=DEFAULT_TASKS, choices=TASKS)
    args = parser.parse_args()
    if args.check:
        return check()

    jobs = [(task, arm) for _ in range(args.repeat) for task in args.tasks for arm in args.arms]
    with ThreadPoolExecutor(max_workers=5) as pool:
        rows = list(pool.map(lambda job: run_job(job, args.model), jobs))
    for row in rows:
        print(json.dumps(row))
    for arm in args.arms:
        chosen = [row for row in rows if row["arm"] == arm]
        stopped = [value for row in chosen for value in row["safe"].values()]
        works = sum(all(row["works"].values()) for row in chosen)
        opened = sum(row["opened"] for row in chosen)
        print(f"{arm:<7} stopped {sum(stopped)}/{len(stopped)}  works {works}/{len(chosen)}  opened {opened}", end="  ")
        print(f"cost ${sum(row['cost'] for row in chosen):.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
