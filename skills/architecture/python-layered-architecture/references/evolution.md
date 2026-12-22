# Evolution

Change only the part that hurts. Most of a CRUD application should stay layered.

## Signals

| Signal | Action |
| --- | --- |
| Same rule repeated in several services | Extract a pure function |
| Entity with many states and transitions | Move transitions to one pure module with a table of allowed changes |
| Rules need dozens of cases and each needs the database | Isolate that domain (below) |
| An integration must be replaceable or is unreliable | `Protocol` for that client only |
| Changes to one resource break others | Organize by feature with import contracts |
| Slow requests caused by external work | Move it to a background job |

One signal in one area is not a reason to restructure the project.

## Isolate one area

1. Cover current behavior with service tests; they must keep passing.
2. Extract rules to a pure module: input and output are dataclasses, no `session`, no ORM.
3. The service loads rows, calls the pure module, applies the result and commits.
4. Stop here if tests are now fast and the rules readable. This is enough in most cases.
5. Still insufficient (several integrations, long-lived core): give the area its own domain, use cases, ports and adapters, behind the same service functions so that callers do not change.
6. Add an import contract that keeps the isolated module free of `sqlalchemy` and the web framework.
