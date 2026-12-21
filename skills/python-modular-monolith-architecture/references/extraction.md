# Extracting a Service

## Only with a concrete reason

- It needs to scale or fail independently, with measurements that show it.
- A separate team needs its own release cycle.
- It requires a different runtime, hardware or security isolation.

"Cleaner", "modern" or "might need it" are not reasons: a module already gives the separation.

## Steps

1. Confirm the module passes all import contracts and no one reads its tables.
2. Replace cross-module foreign keys with plain ids.
3. Move its events to an outbox and a broker.
4. Write a client with the same methods as its `api.py`; add timeouts, retries and error handling. Callers must accept that calls can now fail.
5. Deploy the service, move the data, switch the client in `main.py`, then delete the module.

If step 1 fails, fix the monolith first: extracting a tangled module produces a distributed monolith.
