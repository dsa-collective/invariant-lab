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
    point = ProgramPoint(kind="loop_head", name="loop")
    assert isinstance(point.kind, ProgramPointKind)
    assert point.kind == ProgramPointKind.LOOP_HEAD

    inv = Invariant(expression="x > 0", program_point=point, kind="range")
    assert isinstance(inv.kind, InvariantKind)
    assert inv.kind == InvariantKind.RANGE


def test_coercion_rejects_unknown_string() -> None:
    """Test that a string outside the enum fails at construction."""
    with pytest.raises(ValueError, match="loop_haed"):
        ProgramPoint(kind="loop_haed", name="loop")

    point = ProgramPoint(kind=ProgramPointKind.LOOP_HEAD, name="loop")
    with pytest.raises(ValueError, match="rnge"):
        Invariant(expression="x > 0", program_point=point, kind="rnge")


def test_validation_raises_value_error() -> None:
    """Test that nonsense field values raise ValueError."""
    # Line numbers are 1-based, so 0 and negatives are both invalid
    for line_number in (-1, 0):
        with pytest.raises(ValueError, match="line_number must be positive"):
            ProgramPoint(kind=ProgramPointKind.LOOP_HEAD, name="loop", line_number=line_number)

    # Blank name
    with pytest.raises(ValueError, match="name cannot be empty"):
        ProgramPoint(kind=ProgramPointKind.LOOP_HEAD, name="   ")

    point = ProgramPoint(kind=ProgramPointKind.LOOP_HEAD, name="loop")

    # Empty or whitespace-only expression
    for expression in ("", "   "):
        with pytest.raises(ValueError, match="expression cannot be empty"):
            Invariant(expression=expression, program_point=point, kind=InvariantKind.RANGE)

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
    """Test that equal models hash alike and survive a round trip through a set."""
    point1 = ProgramPoint(kind=ProgramPointKind.LOOP_HEAD, name="loop", line_number=10)
    point2 = ProgramPoint(kind=ProgramPointKind.LOOP_HEAD, name="loop", line_number=10)
    assert hash(point1) == hash(point2)
    assert len({point1, point2}) == 1

    inv1 = Invariant(expression="x > 0", program_point=point1, kind=InvariantKind.RANGE)
    inv2 = Invariant(expression="x > 0", program_point=point2, kind=InvariantKind.RANGE)
    assert hash(inv1) == hash(inv2)
    assert len({inv1, inv2}) == 1

    # A dict counterexample must not make the result unhashable
    res1 = InvariantResult(invariant=inv1, is_held=False, counterexample={"x": -1})
    res2 = InvariantResult(invariant=inv2, is_held=False, counterexample={"x": -1})
    assert hash(res1) == hash(res2)
    assert res1 == res2
    assert len({res1, res2}) == 1


def test_distinct_counterexamples_are_not_deduplicated() -> None:
    """Test that results differing only in counterexample stay distinct in a set."""
    point = ProgramPoint(kind=ProgramPointKind.LOOP_HEAD, name="loop", line_number=10)
    inv = Invariant(expression="x > 0", program_point=point, kind=InvariantKind.RANGE)

    res1 = InvariantResult(invariant=inv, is_held=False, counterexample={"x": -1})
    res2 = InvariantResult(invariant=inv, is_held=False, counterexample={"x": -2})

    assert res1 != res2
    assert len({res1, res2}) == 2

    # A missing counterexample is distinct from any recorded one
    assert InvariantResult(invariant=inv, is_held=False) != res1

    # Key order must not affect identity
    assert InvariantResult(
        invariant=inv, is_held=False, counterexample={"a": 1, "b": 2}
    ) == InvariantResult(invariant=inv, is_held=False, counterexample={"b": 2, "a": 1})


def test_result_equality_with_foreign_type() -> None:
    """Test that comparing against an unrelated type defers instead of raising."""
    point = ProgramPoint(kind=ProgramPointKind.LOOP_HEAD, name="loop", line_number=10)
    inv = Invariant(expression="x > 0", program_point=point, kind=InvariantKind.RANGE)
    res = InvariantResult(invariant=inv, is_held=True)

    assert res != "not a result"
    assert res == InvariantResult(invariant=inv, is_held=True)

    # A result without a counterexample is still hashable
    assert len({res, InvariantResult(invariant=inv, is_held=True)}) == 1


def test_counterexample_is_read_only() -> None:
    """Test that a recorded counterexample cannot be mutated after construction."""
    point = ProgramPoint(kind=ProgramPointKind.LOOP_HEAD, name="loop", line_number=10)
    inv = Invariant(expression="x > 0", program_point=point, kind=InvariantKind.RANGE)

    bindings = {"x": -1}
    res = InvariantResult(invariant=inv, is_held=False, counterexample=bindings)

    # Mutating the source dict must not reach into the recorded result
    bindings["x"] = 99
    assert res.counterexample == {"x": -1}

    assert res.counterexample is not None
    with pytest.raises(TypeError):
        res.counterexample["x"] = 99  # type: ignore[index]
