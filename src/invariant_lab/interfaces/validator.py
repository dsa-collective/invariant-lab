"""Interface definition for invariant validators."""

from abc import ABC, abstractmethod
from typing import Any

from invariant_lab.models.domain import Invariant, InvariantResult


class BaseValidator(ABC):
    """Abstract base class representing an invariant validator.

    Implementations will validate a set of candidate Invariants against execution
    traces and return the validation results.
    """

    @abstractmethod
    def validate(
        self, invariants: list[Invariant], execution_traces: list[Any]
    ) -> list[InvariantResult]:
        """Validate candidate invariants against program execution traces.

        Args:
            invariants: A list of candidate Invariants to validate.
            execution_traces: The program execution traces to check against.

        Returns:
            A list of InvariantResult objects indicating whether each invariant held.
        """
        raise NotImplementedError
