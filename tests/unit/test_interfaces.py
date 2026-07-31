"""Unit tests for invariant-lab abstract interfaces."""

from typing import Any

import pytest

from invariant_lab.interfaces.inferencer import BaseInferencer
from invariant_lab.interfaces.validator import BaseValidator
from invariant_lab.models.domain import (
    Invariant,
    InvariantResult,
)


def test_cannot_instantiate_base_interfaces() -> None:
    """Test that abstract base classes cannot be instantiated directly."""
    with pytest.raises(TypeError):
        BaseInferencer()  # type: ignore[abstract]

    with pytest.raises(TypeError):
        BaseValidator()  # type: ignore[abstract]


def test_interface_implementations() -> None:
    """Test that valid implementations of the interfaces can be instantiated."""

    class MockInferencer(BaseInferencer):
        def infer(
            self, source_code: str, execution_data: list[Any] | None = None
        ) -> list[Invariant]:
            return []

    class MockValidator(BaseValidator):
        def validate(
            self, invariants: list[Invariant], execution_traces: list[Any]
        ) -> list[InvariantResult]:
            return []

    inferencer = MockInferencer()
    validator = MockValidator()

    assert isinstance(inferencer, BaseInferencer)
    assert isinstance(validator, BaseValidator)

    # Test invoking the mocked methods
    invariants = inferencer.infer("def foo(): pass")
    assert invariants == []

    results = validator.validate([], [])
    assert results == []

    # Verify that calling base methods directly raises NotImplementedError
    with pytest.raises(NotImplementedError):
        BaseInferencer.infer(inferencer, "def foo(): pass")

    with pytest.raises(NotImplementedError):
        BaseValidator.validate(validator, [], [])
