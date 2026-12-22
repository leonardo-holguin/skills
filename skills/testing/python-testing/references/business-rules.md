# Business rules

Rules live in `docs/business-rules.md`, or where the project already documents them. They are the source of every expected value.

```markdown
## Refunds

- **BR-01** Up to day 30 after the purchase, included, the refund is the full amount.
  - Paid 100.00, day 30 -> 100.00. Day 31 -> see BR-02.
- **BR-02** From day 31 to 60, both included, it is half. Later it is rejected.
  - Paid 100.00, day 60 -> 50.00. Day 61 -> rejected.

Open questions:
- Does an opened product lose 20% before or after BR-02?
```

## Write them

1. Take the first draft from the user, tickets, documentation or contracts.
2. Complete it by asking. For every rule check:
   - Limits: is the edge value included?
   - Order: which rule applies first when two match?
   - Rounding, currency, time zone, units.
   - Empty, zero, repeated, cancelled, already done.
   - What happens on rejection: error, partial result, nothing?
3. Add one example per limit, with numbers.
4. Ask the user to approve or correct. Unanswered points stay under "Open questions" and get no test.

- Ask in small groups, the most expensive mistakes first.
- Never renumber: a removed rule is marked as removed.
- Business language, no class or function names.

## Rules deduced from the code

Use only when nobody can state them. Mark each one `(deduced from the code)` and tell the user that it may describe a bug. It becomes a rule only when they confirm it.

## No known rules

Before changing old code that nobody can explain, write characterization tests: they record what the code does today.

- Name them `test_current_behavior_...` and say in the file that they do not state correct behavior.
- Suspicious results: list them for the user, do not fix them.
- Replace each one when its rule is approved.
