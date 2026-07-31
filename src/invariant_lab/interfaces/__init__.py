"""Interface abstractions for invariant-lab."""

from invariant_lab.interfaces.inferencer import BaseInferencer
from invariant_lab.interfaces.validator import BaseValidator

__all__ = [
    "BaseInferencer",
    "BaseValidator",
]
