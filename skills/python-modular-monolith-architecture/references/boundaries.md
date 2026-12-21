# Boundaries

## Find modules

1. List business capabilities in the users' words: what they do, not what is stored.
2. Group operations that change the same data under the same rules.
3. Note words that change meaning: a "product" with a price (catalog) and one with weight and stock (shipping) belong to two modules, each with its own model sharing the id.
4. Draw dependencies. A cycle or a module that everyone calls in both directions is a wrong cut.

## Check a cut

| Question | Good sign |
| --- | --- |
| Can its responsibility be said in one sentence without "and"? | Yes |
| Do typical changes stay inside one module? | Yes |
| Is its public API much smaller than its internals? | Yes |
| Do its operations need another module's transaction? | No |

## Fix a wrong cut

| Symptom | Fix |
| --- | --- |
| Two modules always change together | Merge |
| Two modules call each other | Invert one direction with an event, move the operation, or merge |
| One module has unrelated groups of operations | Split along its data |
| Module without data or rules, only forwarding | Remove |
| A `users` module that everyone extends | Keep identity there; each module stores its own data about the user id |

Splitting later is cheaper than maintaining a wrong boundary: when in doubt, keep code together.
