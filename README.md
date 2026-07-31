# invariant-lab

An engine for inferring and validating program invariants from code structure and execution traces.

## Development Setup

To set up the development environment, install the package and its development dependencies:

```bash
uv sync --all-extras
```

To run linting and type checking:

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
```

## Running Tests

To run the test suite:

```bash
uv run pytest
```

## Usage

Define custom inference and validation pipelines by subclassing `BaseInferencer` and `BaseValidator`:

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

## License

This project is licensed under the MIT License - see the LICENSE file for details.
