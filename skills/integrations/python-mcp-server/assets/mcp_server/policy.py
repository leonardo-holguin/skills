"""What the backend team allows AI assistants to do."""

import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Self


@dataclass(frozen=True, slots=True)
class Policy:
    """Decisions of the backend team.

    Attributes:
        operations: Operations that can be called, with access `read` or `write`.
        write_environments: Environments where write operations work.
        hidden_tags: Tags whose operations are not even described.
    """

    operations: dict[str, str]
    write_environments: frozenset[str]
    hidden_tags: frozenset[str]

    @classmethod
    def load(cls, path: Path) -> Self:
        """Read the policy from a TOML file.

        Args:
            path: Location of the file.

        Returns:
            The policy. What the file does not mention is not allowed.
        """
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        return cls(
            operations=data.get("operations", {}),
            write_environments=frozenset(data.get("write_environments", [])),
            hidden_tags=frozenset(data.get("hidden_tags", [])),
        )
