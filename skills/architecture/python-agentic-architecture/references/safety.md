# Safety

## Classify actions

| Class | Example | Control |
| --- | --- | --- |
| Read, own data | Search my orders | Authorization in the tool |
| Reversible write | Create a draft | Log, offer undo |
| Irreversible, external or costly | Send, pay, delete, publish | Human approval of the exact arguments |
| Never | Change permissions, read secrets | Do not provide the tool |

- Approval shows the real effect ("Refund 45.00 EUR to order 7"), and applies to that call only.
- Rejection returns to the model as a result, so that it can continue.

## Prompt injection

No prompt or filter prevents it completely; limit what a manipulated model can do:

- Separate instructions from content, and mark external content as data.
- After reading untrusted content, disable tools that send data out, or require approval.
- Allowlist domains and recipients. Do not render links or images built by the model without checking their destination.
- Do not store untrusted content as permanent memory.

## Operation

- Trace each run: prompt version, model, turns, calls, results, tokens, cost and outcome. Redact personal data and define retention.
- Limits per user and per day, besides limits per run.
- Off switch for the agent and for each tool with effects.
- Tell users that they are talking to an automated system and how to reach a person.
