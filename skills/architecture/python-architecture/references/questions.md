# Strategic Questions

Ask to discriminate between candidates, not to fill a form. Skip a question when no answer to it would change the recommendation. Use the user's words and add an example to each option; do not assume they know architecture terms.

## Round 1: always needed

| # | Question | Options | Decides |
| --- | --- | --- | --- |
| 1 | What does it do, and what starts it? | A person or system calls an API or web page; a person uses a desktop or terminal interface; a schedule or a file processes data; messages or events arrive; a model decides what to do; a command or import (CLI, library) | Group A, or none |
| 2 | What is the hardest business rule? Ask for a real example | None, it stores and shows data; some validations and calculations; many states, exceptions and rules that affect each other | Layered or slices against hexagonal |
| 3 | Which business areas does it cover? Ask for their names | One; a few related; several that different people could own | Group C |
| 4 | How long will it live, and who maintains it? | Weeks, one person; 1-2 years, small team; years, several teams | How much structure pays off |

The example in question 2 matters more than the option chosen: people often call simple validations "complex".

## Round 2: only to separate remaining candidates

| Candidates | Question | Points to |
| --- | --- | --- |
| Layered / vertical slice | Are most operations alike, or does each one do something different? | Alike: layered. Different: slices |
| Layered / hexagonal | Do the rules need many tests without a database, or run from several entry points (HTTP, Lambda, worker)? | Yes, with real rules: hexagonal |
| Vertical slice / hexagonal | Do most operations protect the same data and rules? | Yes: hexagonal |
| Vertical slice / modular monolith | Does each area need its own data and owner? | Yes: modular monolith |
| Modular monolith / separate services | Which part must be deployed or scaled alone, and why? | No concrete answer: modular monolith |
| Any / event-driven | How many consumers react to the same event? May the result arrive later? | Two or more, and yes: event-driven. One: a queue |
| Pipeline / event-driven | Is data processed in batches or one by one as it arrives? | Batches: pipeline |
| Pipeline / agentic | Can the steps be written down in advance? | Yes: pipeline |
| Any / plugin | Who will write extensions, and which two exist today? | Nobody or none: no plugin |
| Any | Is the framework already chosen? | Django: its structure, with modular monolith if there are several areas |
| Existing project | What hurts today? | Nothing: keep it |

## Interpreting answers

- "It might grow" is not a requirement. Ask what is planned and when.
- Complexity outweighs size: a small service with intricate rules needs more isolation than a large CRUD.
- "We need microservices": ask for the independent deployment or scaling need.
- "We want AI" is not a shape: ask what the model must decide.
- An MCP server so that the assistants of others use the API is one more entry point, like HTTP: it does not make the system agentic.
- Cloud provider, Terraform or other IaC, containers and FastAPI do not decide the architecture. Use them to infer entry points and integrations.
- Contradictory answers (prototype with many teams): point out the conflict and ask which one prevails.
- Several deployables in one repository: answer per deployable.
