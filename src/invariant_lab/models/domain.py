"""Domain models representing program points, invariants, and validation results."""

import json
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType
from typing import Any


def _counterexample_key(counterexample: Mapping[str, Any] | None) -> str | None:
    """Return a stable, hashable key for a counterexample mapping.

    Counterexamples hold arbitrary JSON-like bindings, so they are keyed by their
    serialized form rather than by identity. Values that JSON cannot represent fall
    back to ``repr``, which keeps the key stable without constraining what a
    validator may record.
    """
    if counterexample is None:
        return None
    return json.dumps(counterexample, sort_keys=True, default=repr)


class ProgramPointKind(StrEnum):
    """The kind of program point where an invariant can be attached."""

    LOOP_HEAD = "loop_head"
    FUNCTION_ENTRY = "function_entry"
    FUNCTION_EXIT = "function_exit"
    RECURSIVE_CALL = "recursive_call"


class InvariantKind(StrEnum):
    """The kind of invariant predicate."""

    RANGE = "range"
    EQUALITY = "equality"
    ORDERING = "ordering"
    MEMBERSHIP = "membership"


@dataclass(frozen=True)
class ProgramPoint:
    """Represents a location in a program where an invariant is attached.

    Attributes:
        kind: The category of the program point. Raw strings are accepted at the
            boundary and coerced to ProgramPointKind; unknown values raise ValueError.
        name: A descriptive name or identifier of the location (e.g., function name).
        line_number: The 1-based line number in the source file, if available.
    """

    kind: ProgramPointKind | str
    name: str
    line_number: int | None = None

    def __post_init__(self) -> None:
        """Coerce kind to ProgramPointKind and reject invalid field values."""
        object.__setattr__(self, "kind", ProgramPointKind(self.kind))
        if not self.name.strip():
            raise ValueError("name cannot be empty")
        if self.line_number is not None and self.line_number < 1:
            raise ValueError("line_number must be positive")


@dataclass(frozen=True)
class Invariant:
    """Represents a program invariant.

    Attributes:
        expression: The predicate expression that must hold at the program point.
        program_point: The program point this invariant is attached to.
        kind: The category of the invariant. Raw strings are accepted at the boundary
            and coerced to InvariantKind; unknown values raise ValueError.
        description: An optional human-readable description of the invariant.
    """

    expression: str
    program_point: ProgramPoint
    kind: InvariantKind | str
    description: str | None = None

    def __post_init__(self) -> None:
        """Coerce kind to InvariantKind and reject invalid field values."""
        object.__setattr__(self, "kind", InvariantKind(self.kind))
        if not self.expression.strip():
            raise ValueError("expression cannot be empty")


@dataclass(frozen=True, eq=False)
class InvariantResult:
    """Represents the validation result of checking an invariant.

    Attributes:
        invariant: The target Invariant that was checked.
        is_held: Whether the invariant held true under all checked execution traces.
        counterexample: Variable bindings or trace information representing a counterexample
            if the invariant failed to hold. Exposed as a read-only mapping and part of
            equality, so results carrying distinct evidence never collapse in a set.
            It stays optional for failures, because a validator may prove a violation
            without being able to extract concrete bindings for it.
    """

    invariant: Invariant
    is_held: bool
    counterexample: Mapping[str, Any] | None = None

    def __post_init__(self) -> None:
        """Freeze the counterexample and reject a held result that carries one."""
        if self.is_held and self.counterexample is not None:
            raise ValueError("A held invariant cannot have a counterexample")
        if self.counterexample is not None:
            object.__setattr__(self, "counterexample", MappingProxyType(dict(self.counterexample)))

    def __hash__(self) -> int:
        """Hash the result, keying the counterexample by its serialized form."""
        return hash((self.invariant, self.is_held, _counterexample_key(self.counterexample)))

    def __eq__(self, other: object) -> bool:
        """Compare results by invariant, outcome and counterexample contents."""
        if not isinstance(other, InvariantResult):
            return NotImplemented
        return (self.invariant, self.is_held, dict(self.counterexample or {})) == (
            other.invariant,
            other.is_held,
            dict(other.counterexample or {}),
        )
