# Evaluation

| Test | What it covers | When |
| --- | --- | --- |
| Unit | Tools and loop with a scripted model | Every change |
| Evaluation | Real model on fixed tasks | Changes of prompt, tool or model; before release |
| Production | Sampled transcripts, user corrections, cost | Continuously |

## Set

- Real tasks, including ambiguous ones, some that must be refused and some with hostile content.
- Every production failure becomes a case.
- Keep a part unseen while tuning prompts.

## Grading

1. Code: final state of the database, output schema, forbidden calls not made.
2. Model as judge, with a written rubric, only for what code cannot check; compare it with human grades on a sample.
3. People, for a sample and for disagreements.

- Grade the outcome, not the exact sequence of steps.
- Run each case several times: report the success rate, not a single result.
- Track cost, latency and turns together with quality.
- Use a resettable environment; never production systems.

Read failed transcripts before changing anything: most failures come from unclear tools or missing information, not from the prompt's wording.
