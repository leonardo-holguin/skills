# Architecture Catalog

Single source of the architectures this skill may offer. One row per published skill, grouped by the question it answers. Options in different groups can be combined; options in group B exclude each other within one module.

## A. Shape: what drives the program

| Skill | Best for | Avoid when | Cost | Combines with |
| --- | --- | --- | --- | --- |
| `python-pipeline-architecture` | Data goes through known steps in batches: ETL, reports, ingestion, training, fixed LLM steps | Requests needing an answer now; CRUD; one-off script; next step decided at run time | Low-Medium: rerun and data quality discipline | B for a service that serves the results |
| `python-mvvm-architecture` | Desktop or terminal GUI with several screens or background work | One window with few actions; no GUI | Medium: state, signals, threads | `python-hexagonal-architecture` only if the model has complex rules |
| `python-agentic-architecture` | A language model must choose the next step, errors can be recovered and value justifies cost | One model call or fixed steps are enough; errors cannot be undone | High: evaluation, safety, variable cost | B for the application behind the tools |
| `python-plugin-architecture` | Third parties or other teams add features without changing the core; two or more real variants exist | All variants in this repository; extension is hypothetical; untrusted code | Medium: public contract to maintain | Any |

## B. Internal organization: how one application or module is arranged

| Skill | Best for | Avoid when | Cost | Combines with |
| --- | --- | --- | --- | --- |
| `python-layered-architecture` | Mostly CRUD or some rules; uniform operations; small team; web APIs and internal tools | Many interacting rules and states; most changes touch every folder; Django; no database or service | Low: logic coupled to the ORM | C; hexagonal for one complex area |
| `python-vertical-slice-architecture` | Many different use cases with little in common; frequent independent changes; API of medium size | Few uniform CRUD endpoints; invariants shared by most operations | Low-Medium: accepted duplication, judgment on what to share | C |
| `python-hexagonal-architecture` | Many rules, states and exceptions; same logic behind several entry points; integrations that change; long life. Covers Clean and Onion | Mostly CRUD; prototype; library or wrapper; Django built around its ORM | Medium-High: more files, mapping, discipline | A, C; layered for simple areas |

## C. Division: how the system is split

| Skill | Best for | Avoid when | Cost | Combines with |
| --- | --- | --- | --- | --- |
| `python-modular-monolith-architecture` | Several independent business areas or teams in one deployable, Django included | One area; unknown domain; script, CLI, library; small service | Medium: APIs and data ownership between modules | B inside each module, chosen per module |
| `python-event-driven-architecture` | Several systems react to the same fact; load peaks; services that must not wait for each other | Result needed now; one process; one slow task (one queue is enough); team cannot operate a broker | High: eventual consistency, duplicates, operation | B inside each service |

## Columns

- **Best for / Avoid when:** conditions checkable against the answers in [questions.md](questions.md).
- **Cost:** Low, Medium or High, plus its main source.
- **Combines with:** allowed combinations. A letter means any skill of that group.
