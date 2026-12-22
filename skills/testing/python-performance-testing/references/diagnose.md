# Something is slow

1. Reproduce it with a figure: operation, data, time. Repeat three times.
2. Find where the time goes, before proposing a cause:

   | Suspicion | Tool |
   | --- | --- |
   | Database | Count queries and rows read ([cost.md](cost.md)) |
   | Processor | `python -m cProfile -s cumulative`, or `py-spy record` on a running process |
   | Waiting | Time of each external call in the logs |
   | Memory | `tracemalloc` |

3. Write the test that fails: queries, rows or time against the agreed target.
4. Change one thing. Usual order by benefit: fewer queries, index, fewer data, better algorithm, tasks in the background, cache. Concurrency comes last.
5. Measure again with the same data and machine. No improvement: undo it.
6. Report before and after, with the spread.

- A cache hides the problem and adds another one: when to discard the data. Not as a first option.
- An index makes writing slower. Create it in a migration; in PostgreSQL, `CONCURRENTLY` on large tables in use.
- Attaching a profiler to production needs the user's approval.
