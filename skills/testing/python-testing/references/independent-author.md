# Independent author

Whoever sees the implementation tends to confirm it, bugs included. The author of these tests receives the rules and the interface, nothing else.

## Prepare

1. Extract the interface. The script parses the files without running them and drops function bodies, comments, private names and constant values:

   ```bash
   python <skill folder>/scripts/extract_contract.py src/shop/refund.py > <new empty folder>/contract.py
   ```

2. Read the result. Docstrings are kept: remove any that describe how the code works instead of what it promises.
3. Copy the approved rules for that module. Exclude open questions.
4. Put both files in a new folder outside the repository.

## Delegate

Start a subagent with a clean context, limited to that folder. If its tools can be restricted, allow only reading and writing there. Do not give it the repository path, the conversation, known bugs or your opinion of the code.

```text
Write pytest tests for the interface in contract.py from the rules in rules.md.
- Use only these two files. Do not look for the implementation.
- Every expected value comes from a rule.
- Type hints everywhere. A docstring in the module and in every test, fixture and helper; in tests, one line that cites the rule: """BR-03: ..."""
- Cover both sides of each limit and the combinations where two rules meet.
- Use only public names from the contract.
- If a rule does not determine a result, do not guess: list it under "Questions".
Return the test file and the questions.
```

No subagents available: ask the user to open a new session in that folder with the same prompt. Not possible either: write the tests from the rules before reading the implementation, and tell the user that the author was not independent.

## Receive

1. Answer the questions with the user and update the rules.
2. Review that each expected value follows from its rule. Do not compare it with the code.
3. Move the file to its folder, apply the project's linter and `python-best-practices`, and run it. Style changes must not touch expected values.
4. Classify failures as in step 8 of the workflow. Send back only interface errors, never what the code returns.

## Limits

- The same model can share blind spots with the author of the code. Approved rules with examples reduce this more than independence does.
- Integration tests also need the schema or migrations; include them in the folder.
- Not worth it for glue code, configuration, `architecture` or `performance`.
