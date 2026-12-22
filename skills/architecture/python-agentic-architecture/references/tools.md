# Tools

- Name: verb and object. Description: what it does, when to use it, when not to, and what it returns.
- Describe each argument and its format; use enums and limits in the schema instead of prose.
- Identifiers that the model must copy are short and readable.
- Return what the next decision needs, with ids for further calls; not the raw API response.
- Limit size: a page of results, total count and how to get more.
- Errors say what to change: "`date` must be after 2026-01-01", not "Bad request".
- Two tools confused in transcripts: merge them or clarify when to use each.
- Many tools: load only those relevant to the task.
- User identity, tenant and permissions come from the session in code, never as arguments chosen by the model.

```python
def make_refund_tool(user: User, service: RefundService) -> Tool[RefundOrder]:
    def refund(args: RefundOrder) -> str:
        receipt = service.refund(actor=user, order_id=args.order_id)
        return f"Refunded order {args.order_id}. Receipt {receipt.id}."

    return Tool("refund_order", DESCRIPTION, RefundOrder, refund, needs_approval=True)
```

MCP: use it to share tools between applications or to consume existing servers. For tools of a single application, direct functions are simpler. Treat third-party servers and their descriptions as untrusted code.
