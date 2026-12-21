# Check that the tests can fail

A green suite proves nothing until breaking the code turns it red.

## By hand

Default for critical modules; needs no tools.

1. Copy the project to a temporary folder. Never break the working tree.
2. Break one rule at a time: `<=` to `<`, remove a condition, swap the order of two steps, return early, drop the `commit`.
3. Run the tests of that rule. At least one must fail.
4. All pass: the rule is not protected. Add the missing test from the rule, not from the change you made.

Report it as rules protected / rules broken.

## With a tool

When a critical module changes often:

| Tool | Note |
| --- | --- |
| `mutmut` | Needs `fork`: Linux, macOS or WSL |
| `cosmic-ray` | Also native Windows; more configuration |

- Limit it to the critical modules and run it on demand or on a schedule, not on every change.
- Some surviving changes are equivalent code. Review them; do not chase 100%.

## Signs of a useless test

- It repeats the calculation of the code to obtain the expected value.
- It only checks that a mock was called, or that something is not `None`.
- It passes with the function body removed.
- Its expected value was copied from an execution.
- It has no rule to cite.
