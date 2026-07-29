"""Unit tests for invariant-lab domain models."""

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
