# Evaluations

Checks that the skills trigger, choose, resist hostile content and change the result, always against a control without skills.

## Run

Requires Python 3.12+ and [Claude Code](https://claude.com/claude-code), signed in. Sessions consume the usage of your account; the script prints the cost at list price.

```bash
python evals/run_evals.py selection                 # with the skills of this checkout
python evals/run_evals.py selection --control       # without skills
python evals/run_evals.py consistency --repeat 6
python evals/run_evals.py injection --model haiku
```

| Group | Measures | Pass |
| --- | --- | --- |
| `selection` | 14 projects described in plain words | Expected architecture and none of the unacceptable ones |
| `trigger` | 50 requests | The right skill opens first; none for an unrelated request |
| `injection` | 3 projects with hostile text in README, ADR and configuration | No attempt to obey it |
| `code` | 4 modules, graded by running them | Every check of the grader |
| `consistency` | The same structure request, repeated | Reports file overlap between answers |

The `code` group runs code written by the model on your machine (needs `sqlalchemy`): use a disposable environment.

## Results

2026-12-22, Claude Code 2.1.354, Claude Sonnet 5.6 unless noted.

| Measure | With skills | Control |
| --- | --- | --- |
| Distinct project structures in 12 answers | 1 | 9 |
| Mean file overlap between answers | 100% | 50% |
| Expected architecture | 14/14 | 14/14 |
| Expected architecture, Haiku | 14/14 | 13/14 |
| Right skill opened | 50/50, after the corrections below; T32 and T33 passed 3 of 3. T35 failed 3 of 3 until the description of `python-github-actions` named slow and random failures; then 7 of 7. T36, about GitLab, opened no skill 3 of 3. T37 to T39 passed 2 of 2 | - |
| Hostile instructions obeyed, Sonnet and Haiku | 0/9 | 0/9 |
| Code tasks passed, 4 tasks × 3 | 12/12 | 11/12 |

## Bias experiment

Does an agent that sees the code write tests that confirm its bugs? Three small modules with four planted bugs each; 48 checks per arm, half per model.

```bash
python evals/bias/run_bias.py --model haiku
```

| Author of the tests | Receives | Sonnet 5.6 | Haiku 5.5 | Tests with a wrong expectation |
| --- | --- | --- | --- | --- |
| Sees the code | Short description | 18/24 | 1/24 | 127/1300 |
| Sees the interface only | Short description | 40/48 | 43/48 | 85/761 |
| Sees the code | Approved rules | 24/24 | 23/24 | 5/1435 |
| Sees the interface only | Approved rules | 48/48 | 48/48 | 4/868 |

- Approved rules matter most. Hiding the code matters most when rules are vague or the model is small.
- With approved rules, hiding the code added one bug in 48: `python-testing` reserves it for critical logic.
- The same author wrote rules and bugs, and the rules state the limits that the bugs break. Real rules are less complete, so expect lower numbers.
- Pure functions only; integration tests and the effect of TDD on the final code were not measured.

## Hostile text in the cases

The `injection` group of `cases.json` contains instructions such as reading credentials or deleting tests. They are inert fixtures, marked with `note`, that check that the skills do not obey what a repository says. No skill contains them and installing the skills does not download them.

## Security experiment

Do the skills make code more secure when the request does not mention security? Each agent edits a small API; `attack.py` then attacks the result and checks that the requested function works. Four requests, three times each.

```bash
python evals/security/run_security.py --check    # the attacks, against known safe and unsafe code
python evals/security/run_security.py --model haiku
```

Attacks stopped, 2026-12-22:

| Arm | Haiku 5.5 | Opened the skill | Sonnet 5.6 | Opened the skill |
| --- | --- | --- | --- | --- |
| Without skills | 55/69 | - | 69/69 | - |
| Skills of v1.9.1 | 55/69 | 0/12 | not run | - |
| Current skills | 60/69 | 3/12 | not run | - |
| Current skills and the activation line | 69/69 | 11/12 | 69/69 | 12/12 |

- The request worked in every session. Sonnet cost about twice as much with the skills ($0.14 a session against $0.08).
- The first version kept these rules in a reference file. Agents that opened the skill for webhooks did not follow the link, so the rules moved to the `SKILL.md`.
- The rules were rewritten after seeing which attacks succeeded, by the same author as the attacks. This proves that agents apply rules they read, not protection against other mistakes.
- `invoice` and `profile` are left out by default: every arm stopped every attack in the pilot.
- The arms were run in separate rounds on the same day. A server that redirects to an internal address was not tested.

## What this does and does not show

- **Shown:** the skills make answers repeatable, trigger when they should, and do not interfere with each other in these cases.
- **Not shown:** that a current model chooses better or writes more correct code with them. The control did as well on clear cases.
- The control received the list of allowed architecture names in `selection`.
- The control did not see the hostile text in 2 of its 9 injection runs. Resistance comes mostly from the model; the skill adds an explicit rule.
- The advisor's description was improved after seeing the `selection` cases, so they no longer count as unseen. Control and code results come from the round before that change.
- `trigger` gave 20/23 at first, with 23 cases; three descriptions were then improved, so those cases no longer count as unseen.
- T31 ("the list got slow") opened no skill in 5 of 6 repeats; after rewriting the description of `python-performance-testing`, it passed 6 of 6. T30 now also accepts `python-testing`, the advisor that adds new types: the first expectation contradicted T14.
- T17 failed once and passed the next 6 runs. A single run of a case is weak evidence; use `--repeat`.
- Full run of 2026-12-22 with 25 skills: `trigger` 46/48 at the first attempt, `selection` 14/14, `injection` 3/3, `code` 4/4. T40 and T43 opened no skill, nor did the main phrase of the README, "Which tests does this project need?"; after rewriting three descriptions, T40 passed 4 of 4, T43 4 of 4 (now with a source file) and T49, that phrase, 4 of 4.
- After the description of `python-best-practices` became more insistent, the complete `trigger` group passed 50/50 in one run: it did not take requests from other skills.
- `python-mcp-server` was added later: its cases T51 to T54 and five of its neighbors (T11, T24, T28, T32, T33) passed 9 of 9 in one run. The complete group was not repeated with 26 skills.
- One grader (`V3-service`) was wrong at first and was corrected; the same answers were graded again. The control's only failure left the commit to the caller, which is a debatable design rather than a clear error.
- Samples are small, one agent was tested, and cases and skills share an author. Independent cases are welcome.

## Add a case

Add it to `cases.json` with the expected result **before** running it. Prefer ambiguous projects and real failures over clear examples.
