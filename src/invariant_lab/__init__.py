"""Invariant Lab package."""

from invariant_lab.interfaces.inferencer import BaseInferencer
from invariant_lab.interfaces.validator import BaseValidator
from invariant_lab.models.domain import (
    Invariant,
    InvariantKind,
    InvariantResult,
    ProgramPoint,
    ProgramPointKind,
)
from invariant_lab.static_inferencer import StaticInferencer

__version__ = "0.1.0"

__all__ = [
    "BaseInferencer",
    "BaseValidator",
    "Invariant",
    "InvariantKind",
    "InvariantResult",
    "ProgramPoint",
    "ProgramPointKind",
    "StaticInferencer",
]
