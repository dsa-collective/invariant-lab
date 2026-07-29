# Invariant Lab

An engine for inferring and validating program invariants from code structure and execution traces.

## Usage

Below is a simple example showing how to subclass `BaseInferencer` and `BaseValidator` to define custom inference and validation pipelines:

```python
from typing import Any
from invariant_lab import BaseInferencer, BaseValidator, Invariant, InvariantResult


class SimpleInferencer(BaseInferencer):
    def infer(self, source_code: str, execution_data: list[Any] | None = None) -> list[Invariant]:
        # Custom logic to parse source code and extract candidate invariants
        return []


class SimpleValidator(BaseValidator):
    def validate(
        self, invariants: list[Invariant], execution_traces: list[Any]
    ) -> list[InvariantResult]:
        # Custom logic to evaluate invariants against execution traces
        return []
```
