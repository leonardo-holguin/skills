# Loop

Provider-neutral core. Docstrings omitted for brevity.

## Types: `model.py`

```python
@dataclass(frozen=True, slots=True)
class ToolCall:
    id: str
    name: str
    arguments: Mapping[str, Any]


@dataclass(frozen=True, slots=True)
class ToolResult:
    call_id: str
    content: str
    is_error: bool = False


@dataclass(frozen=True, slots=True)
class ModelTurn:
    stop: Literal["done", "tool_calls", "truncated", "refused"]
    text: str = ""
    calls: tuple[ToolCall, ...] = ()
    tokens: int = 0
    raw: object = None  # Provider content, sent back unchanged by the adapter


@dataclass(frozen=True, slots=True)
class UserMessage:
    text: str


type Entry = UserMessage | ModelTurn | tuple[ToolResult, ...]


@dataclass(frozen=True, slots=True)
class ToolSpec:
    name: str
    description: str
    schema: Mapping[str, Any]


class Model(Protocol):
    def respond(
        self, *, system: str, history: Sequence[Entry], tools: Sequence[ToolSpec]
    ) -> ModelTurn: ...
```

The adapter implements `Model`: converts history and tools to the provider's format, keeps the original response in `raw`, sends it back unchanged, and maps stop reasons. An unknown stop reason raises an error. Timeouts and retries belong to the provider's SDK.

## Tools: `tools.py`

```python
class ToolError(Exception):
    """Expected failure whose message helps the model to correct itself."""


@dataclass(frozen=True, slots=True)
class Tool[A: BaseModel]:
    name: str
    description: str
    arguments: type[A]
    run: Callable[[A], str]
    needs_approval: bool = False

    @property
    def spec(self) -> ToolSpec:
        schema = self.arguments.model_json_schema()
        return ToolSpec(self.name, self.description, schema)

    def execute(self, call: ToolCall) -> ToolResult:
        try:
            content = self.run(self.arguments.model_validate(call.arguments))
        except (ValidationError, ToolError) as exc:
            return ToolResult(call.id, str(exc), is_error=True)
        except Exception:
            logger.exception("Tool failed", extra={"tool": self.name})
            return ToolResult(call.id, "Internal error; do not retry.", is_error=True)
        return ToolResult(call.id, content)
```

## Loop: `loop.py`

```python
@dataclass(frozen=True, slots=True)
class Limits:
    turns: int = 20
    tokens: int = 200_000


@dataclass(frozen=True, slots=True)
class Outcome:
    status: Literal["done", "truncated", "refused", "limit"]
    text: str
    history: tuple[Entry, ...]


@dataclass(frozen=True, slots=True)
class Agent:
    model: Model
    system: str
    tools: Sequence[Tool[Any]]
    approve: Callable[[ToolCall], bool]
    limits: Limits = Limits()

    def run(self, history: Sequence[Entry]) -> Outcome:
        specs = [tool.spec for tool in self.tools]
        entries = list(history)  # Append only: never edit or reorder past entries
        tokens = 0
        for _ in range(self.limits.turns):
            turn = self.model.respond(system=self.system, history=entries, tools=specs)
            entries.append(turn)
            tokens += turn.tokens
            if turn.stop != "tool_calls":  # Never run calls from an incomplete turn
                return Outcome(turn.stop, turn.text, tuple(entries))
            entries.append(tuple(self._execute(call) for call in turn.calls))
            if tokens >= self.limits.tokens:
                break
        return Outcome("limit", "", tuple(entries))

    def _execute(self, call: ToolCall) -> ToolResult:
        tool = next((tool for tool in self.tools if tool.name == call.name), None)
        if tool is None:
            return ToolResult(call.id, f"Unknown tool {call.name}", is_error=True)
        if tool.needs_approval and not self.approve(call):
            return ToolResult(call.id, "The user declined this action.", is_error=True)
        return tool.execute(call)
```

Extensions:

- **Read-only calls in parallel:** mark tools as safe and run those with a thread pool; keep the original order of results.
- **Asynchronous approval:** when a call needs a person, save the history and the pending calls, end the run and resume later with their results. Do not block a request waiting.
- **Streaming:** emit events (text, tool started, tool finished) to a callback; the loop does not know the interface.
- **Cost:** accumulate the cost per run and per user, and stop before the next call.

## Tests

```python
class ScriptedModel:
    def __init__(self, *turns: ModelTurn) -> None:
        self._turns = iter(turns)
        self.seen: list[Entry] = []

    def respond(self, *, history: Sequence[Entry], **_: Any) -> ModelTurn:
        self.seen = list(history)
        return next(self._turns)
```

```python
def test_declined_action_does_not_run() -> None:
    model = ScriptedModel(call(order_id=7), ModelTurn("done"))
    _, refunded = run(model, approved=False)
    assert refunded == []
    assert model.seen[-1] == (
        ToolResult("c1", "The user declined this action.", is_error=True),
    )


def test_invalid_arguments_and_unknown_tools_return_errors() -> None:
    for turn in (call(order_id="x"), call("missing")):
        model = ScriptedModel(turn, ModelTurn("done"))
        _, refunded = run(model)
        assert refunded == []
        assert model.seen[-1][0].is_error


def test_loop_is_bounded() -> None:
    outcome, _ = run(ScriptedModel(*[call(order_id=1)] * 3), turns=3)
    assert outcome.status == "limit"


def test_truncated_turn_runs_nothing() -> None:
    turn = ModelTurn("truncated", calls=call(order_id=7).calls)
    outcome, refunded = run(ScriptedModel(turn))
    assert (outcome.status, refunded) == ("truncated", [])
```

`call` builds a tool-calling turn and `run` returns the outcome and the refunds made. These tests need no network and run on every change; behavior of the real model belongs to evaluations.
