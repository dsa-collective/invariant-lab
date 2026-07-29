"""Unit tests for invariant-lab domain models."""

from dataclasses import FrozenInstanceError

import pytest

from invariant_lab.models.domain import (
    Invariant,
    InvariantKind,
    InvariantResult,
    ProgramPoint,
    ProgramPointKind,
)


def test_program_point_creation() -> None:
    """Test that ProgramPoint is initialized with correct values and defaults."""
    point = ProgramPoint(
        kind=ProgramPointKind.LOOP_HEAD,
        name="while_loop_1",
        line_number=15,
    )
    assert point.kind == ProgramPointKind.LOOP_HEAD
    assert point.name == "while_loop_1"
    assert point.line_number == 15


def test_program_point_defaults() -> None:
    """Test that ProgramPoint defaults are set correctly."""
    point = ProgramPoint(
        kind=ProgramPointKind.FUNCTION_ENTRY,
        name="binary_search",
    )
    assert point.line_number is None


def test_invariant_creation() -> None:
    """Test that Invariant is initialized correctly."""
    point = ProgramPoint(kind=ProgramPointKind.LOOP_HEAD, name="loop")
    inv = Invariant(
        expression="left <= right",
        program_point=point,
        kind=InvariantKind.RANGE,
        description="Loop index remains within boundaries",
    )
    assert inv.expression == "left <= right"
    assert inv.program_point == point
    assert inv.kind == InvariantKind.RANGE
    assert inv.description == "Loop index remains within boundaries"


def test_invariant_defaults() -> None:
    """Test that Invariant defaults are set correctly."""
    point = ProgramPoint(kind=ProgramPointKind.LOOP_HEAD, name="loop")
    inv = Invariant(
        expression="i >= 0",
        program_point=point,
        kind=InvariantKind.RANGE,
    )
    assert inv.description is None


def test_invariant_result_creation() -> None:
    """Test that InvariantResult is initialized correctly."""
    point = ProgramPoint(kind=ProgramPointKind.LOOP_HEAD, name="loop")
    inv = Invariant(expression="i >= 0", program_point=point, kind=InvariantKind.RANGE)
    res = InvariantResult(
        invariant=inv,
        is_held=False,
        counterexample={"i": -1},
    )
    assert res.invariant == inv
    assert res.is_held is False
    assert res.counterexample == {"i": -1}


def test_invariant_result_defaults() -> None:
    """Test that InvariantResult defaults are set correctly."""
    point = ProgramPoint(kind=ProgramPointKind.LOOP_HEAD, name="loop")
    inv = Invariant(expression="i >= 0", program_point=point, kind=InvariantKind.RANGE)
    res = InvariantResult(
        invariant=inv,
        is_held=True,
    )
    assert res.counterexample is None


def test_enum_serialization_values() -> None:
    """Test the exact string values of the StrEnum members."""
    assert ProgramPointKind.LOOP_HEAD.value == "loop_head"
    assert ProgramPointKind.FUNCTION_ENTRY.value == "function_entry"
    assert ProgramPointKind.FUNCTION_EXIT.value == "function_exit"
    assert ProgramPointKind.RECURSIVE_CALL.value == "recursive_call"

    assert InvariantKind.RANGE.value == "range"
    assert InvariantKind.EQUALITY.value == "equality"
    assert InvariantKind.ORDERING.value == "ordering"
    assert InvariantKind.MEMBERSHIP.value == "membership"


def test_coercion_from_string() -> None:
    """Test that string values passed for kind are coerced to enums."""
    point = ProgramPoint(kind="loop_head", name="loop")  # type: ignore[arg-type]
    assert isinstance(point.kind, ProgramPointKind)
    assert point.kind == ProgramPointKind.LOOP_HEAD

    inv = Invariant(
        expression="x > 0",
        program_point=point,
        kind="range",  # type: ignore[arg-type]
    )
    assert isinstance(inv.kind, InvariantKind)
    assert inv.kind == InvariantKind.RANGE


def test_validation_raises_value_error() -> None:
    """Test that nonsense field values raise ValueError."""
    # Negative line number
    with pytest.raises(ValueError, match="line_number cannot be negative"):
        ProgramPoint(kind=ProgramPointKind.LOOP_HEAD, name="loop", line_number=-1)

    point = ProgramPoint(kind=ProgramPointKind.LOOP_HEAD, name="loop")

    # Empty expression
    with pytest.raises(ValueError, match="expression cannot be empty"):
        Invariant(expression="", program_point=point, kind=InvariantKind.RANGE)

    inv = Invariant(expression="x > 0", program_point=point, kind=InvariantKind.RANGE)

    # Held invariant with counterexample
    with pytest.raises(ValueError, match="A held invariant cannot have a counterexample"):
        InvariantResult(invariant=inv, is_held=True, counterexample={"x": -1})


def test_frozen_instance_raises_frozen_instance_error() -> None:
    """Test that mutating attributes raises FrozenInstanceError."""
    point = ProgramPoint(kind=ProgramPointKind.LOOP_HEAD, name="loop")
    inv = Invariant(expression="x > 0", program_point=point, kind=InvariantKind.RANGE)
    res = InvariantResult(invariant=inv, is_held=False)

    with pytest.raises(FrozenInstanceError):
        point.name = "new_name"  # type: ignore[misc]

    with pytest.raises(FrozenInstanceError):
        inv.expression = "x == 0"  # type: ignore[misc]

    with pytest.raises(FrozenInstanceError):
        res.is_held = True  # type: ignore[misc]


def test_models_are_hashable() -> None:
    """Test that models can be hashed and used in sets/dict keys."""
    point1 = ProgramPoint(kind=ProgramPointKind.LOOP_HEAD, name="loop", line_number=10)
    point2 = ProgramPoint(kind=ProgramPointKind.LOOP_HEAD, name="loop", line_number=10)
    assert hash(point1) == hash(point2)

    inv1 = Invariant(expression="x > 0", program_point=point1, kind=InvariantKind.RANGE)
    inv2 = Invariant(expression="x > 0", program_point=point2, kind=InvariantKind.RANGE)
    assert hash(inv1) == hash(inv2)

    # InvariantResult with dictionary counterexample should still be hashable
    res1 = InvariantResult(invariant=inv1, is_held=False, counterexample={"x": -1})
    res2 = InvariantResult(invariant=inv2, is_held=False, counterexample={"x": -2})

    # Hashing should not raise TypeError
    h1 = hash(res1)
    h2 = hash(res2)

    # Since counterexample is ignored for comparison and hashing:
    assert h1 == h2
    assert res1 == res2

    # Verify we can use them in a set
    s = {point1, inv1, res1}
    assert len(s) == 3
