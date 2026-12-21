# Selection

## Procedure

Start from "no dedicated architecture" and add only what an answer demands.

1. **Shape (A).** Take one only if it describes what drives the program. Most APIs have none.
2. **Internal organization (B).** Take one if the application has business operations. Default for a backend: layered. Move to slices if operations are varied and independent; to hexagonal if rules are complex. Pure pipelines, CLIs and libraries usually need none.
3. **Division (C).** Take one only with several areas or several independent consumers today.
4. **Remove.** For each choice, name the current problem it solves. No problem: remove it.
5. **Limit.** One main skill, and at most one complementary skill at the start. Mention others only as future signals.

The main skill is the one that affects most of the code: usually A if present, otherwise C with several areas, otherwise B.

## Confidence

| Level | When | Do |
| --- | --- | --- |
| High | Answers match "Best for" and nothing in "Avoid when" | Recommend |
| Medium | Two candidates remain | Ask the question that separates them; if still tied, take the lower cost and name the runner-up |
| Low | Purpose or rules unknown | Recommend the simplest option and the point at which to review it |

## No dedicated architecture

Recommend it for scripts, prototypes of weeks, thin wrappers, small libraries and CLIs. Suggest a package with functions grouped by topic, I/O separated from logic, and tests. Name the signal that would justify a change.

## Cases

| Project | Recommendation | Not |
| --- | --- | --- |
| Internal inventory API, CRUD, two developers | Layered | Hexagonal: no rules to isolate |
| Insurance quotes with hundreds of rules, HTTP and batch | Hexagonal | Layered: rules need tests without a database |
| Booking API with 40 varied operations, weekly changes | Vertical slice | Layered: each change touches every folder |
| Shop with catalog, orders and billing, three teams | Modular monolith; internal organization per module | Microservices: no independent deployment need |
| Django site with one area | Django's structure; no skill | Hexagonal: works against the ORM |
| Orders announced to billing, shipping and analytics services | Event-driven; B per service | Direct calls: producer waits for all |
| API that also sends slow reports | Layered and one queue with a worker | Event-driven: one consumer |
| Backend on AWS with Terraform, FastAPI optional | Ask what it does. The same rules from HTTP and Lambda: hexagonal; simple logic: layered | Deciding by the infrastructure |
| Files arriving in S3, loaded daily into a warehouse | Pipeline | Event-driven: batch, one consumer |
| Desktop app for lab measurements | MVVM | Layered: GUI state and threads are the problem |
| Support assistant that looks up orders and issues refunds | Agentic; B for the order services if they are part of the project | Pipeline: steps depend on the conversation |
| Summaries of each uploaded contract | Pipeline, or one call inside the current app | Agentic: fixed steps |
| CLI whose exporters are written by customers | Plugin | Hexagonal: the need is external extension |
| Script that renames files | None | Any |

## Cloud deployment

Context for the user after recommending; do not generate infrastructure unless asked.

| Recommendation | Typical AWS deployment |
| --- | --- |
| Layered, slices, modular monolith | ECS and RDS |
| Hexagonal with several entry points | ECS or Lambda per entry point |
| Event-driven | SNS or EventBridge → SQS → Lambda or ECS |
| Pipeline | Scheduled ECS task, Batch, Glue or Step Functions |

In any architecture: IaC in `infra/`, outside `src/`; code receives resource names through environment variables and secrets from a secret manager.
