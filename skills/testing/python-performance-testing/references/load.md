# Load

[../assets/locustfile.py](../assets/locustfile.py) reads users, rate, duration and targets from `targets.toml`, refuses other addresses, and ends with exit code 1 if a target is not met.

- Start the application like production: same image, workers and pool, debug mode off, with the approved volume of data.
- Fixed request rate (`constant_throughput`). If users only wait for the previous answer, a slow application receives fewer requests and its figures look better.
- Different identifiers in each request; otherwise only the cache is measured.
- Mix operations with weights (`@task(5)`) like real use.
- Replace payments, email and other external services with a local server.
- Generator and application on the same machine compete: useful to detect regressions, not to state how many users it supports. For that, use two machines.
- Ten seconds check that everything works. To decide, at least five minutes after warming up.
- Watch the generator: if its processor is full, the figures are of the generator.

| Kind | Question | How |
| --- | --- | --- |
| Load | Does it meet the targets with the expected use? | Expected rate |
| Stress | Where and how does it break? | Raise the rate until errors appear |
| Soak | Does it leak memory or connections? | Expected rate for hours |

Stress and soak only if the user asks, on an environment of their own.

## Reading the result

| Shows | Usually means |
| --- | --- |
| Low rate and high times | Blocking call inside `async def`, or few workers |
| p50 good, p99 bad | Locks, connection pool exhausted, a customer with much more data |
| Errors only at the start | Cold start: warm up before measuring |
| Everything rises together | Database or processor at its limit |
