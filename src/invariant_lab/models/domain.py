"""Domain models representing program points, invariants, and validation results."""

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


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
        kind: The category of the program point (e.g., 'loop_head', 'function_entry').
        name: A descriptive name or identifier of the location (e.g., function name).
        line_number: The line number in the source file, if available.
    """

    kind: ProgramPointKind
    name: str
    line_number: int | None = None

    def __post_init__(self) -> None:
        """Validate properties and coerce kind to ProgramPointKind."""
        object.__setattr__(self, "kind", ProgramPointKind(self.kind))
        if self.line_number is not None and self.line_number < 0:
            raise ValueError("line_number cannot be negative")


@dataclass(frozen=True)
class Invariant:
    """Represents a program invariant.

    Attributes:
        expression: The predicate expression that must hold at the program point.
        program_point: The program point this invariant is attached to.
        kind: The category of the invariant (e.g., RANGE, EQUALITY, ORDERING, MEMBERSHIP).
        description: An optional human-readable description of the invariant.
    """

    expression: str
    program_point: ProgramPoint
    kind: InvariantKind
    description: str | None = None

    def __post_init__(self) -> None:
        """Validate properties and coerce kind to InvariantKind."""
        object.__setattr__(self, "kind", InvariantKind(self.kind))
        if not self.expression:
            raise ValueError("expression cannot be empty")


@dataclass(frozen=True)
class InvariantResult:
    """Represents the validation result of checking an invariant.

    Attributes:
        invariant: The target Invariant that was checked.
        is_held: Whether the invariant held true under all checked execution traces.
        counterexample: Variable bindings or trace information representing a counterexample
            if the invariant failed to hold.
    """

    invariant: Invariant
    is_held: bool
    counterexample: dict[str, Any] | None = field(default=None, compare=False, hash=False)

    def __post_init__(self) -> None:
        """Validate that a held invariant has no counterexample."""
        if self.is_held and self.counterexample is not None:
            raise ValueError("A held invariant cannot have a counterexample")
