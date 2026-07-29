"""Interface definition for invariant inferencers."""

from abc import ABC, abstractmethod
from typing import Any

from invariant_lab.models.domain import Invariant


class BaseInferencer(ABC):
    """Abstract base class representing an invariant inferencer.

    Implementations will inspect source code and/or execution data (e.g., traces)
    to generate candidate Invariants.
    """

    @abstractmethod
    def infer(self, source_code: str, execution_data: list[Any] | None = None) -> list[Invariant]:
        """Infer candidate invariants from source code and optional execution data.

        Args:
            source_code: The target program's source code.
            execution_data: Optional execution traces or runs data.

        Returns:
            A list of inferred Invariant candidates.
        """
        raise NotImplementedError
