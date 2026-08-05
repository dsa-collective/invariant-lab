"""Unit tests for the StaticInferencer static invariant candidate generator."""

import pytest

from invariant_lab.models.domain import InvariantKind, ProgramPointKind
from invariant_lab.static_inferencer import StaticInferencer


def test_syntax_error() -> None:
    """Test that invalid python code raises SyntaxError."""
    inferencer = StaticInferencer()
    with pytest.raises(SyntaxError):
        inferencer.infer("def invalid_code(:")


def test_index_bounds_for_loops() -> None:
    """Test generating index-bound candidates for standard range-based for loops."""
    inferencer = StaticInferencer()

    # Case 1: single argument range
    code_single = "def test_func(arr):\n    for i in range(len(arr)):\n        pass\n"
    invariants = inferencer.infer(code_single)
    assert len(invariants) == 1
    inv = invariants[0]
    assert inv.expression == "0 <= i <= len(arr)"
    assert inv.kind == InvariantKind.RANGE
    assert inv.program_point.kind == ProgramPointKind.LOOP_HEAD
    assert inv.program_point.name == "test_func"

    # Case 2: two argument range
    code_two = "def test_func(arr):\n    for j in range(1, len(arr)):\n        pass\n"
    invariants_two = inferencer.infer(code_two)
    assert len(invariants_two) == 1
    inv_two = invariants_two[0]
    assert inv_two.expression == "1 <= j <= len(arr)"
    assert inv_two.kind == InvariantKind.RANGE


def test_index_bounds_while_loops() -> None:
    """Test generating index-bound candidates for while loops with manual increment/decrement."""
    inferencer = StaticInferencer()

    # Case 1: incrementing while loop
    code_inc = "def run(n):\n    i = 0\n    while i < n:\n        i += 1\n"
    invariants = inferencer.infer(code_inc)
    assert len(invariants) == 1
    inv = invariants[0]
    assert inv.expression == "0 <= i <= n"
    assert inv.kind == InvariantKind.RANGE

    # Case 2: decrementing while loop
    code_dec = "def run(n):\n    i = n\n    while i > 0:\n        i -= 1\n"
    invariants_dec = inferencer.infer(code_dec)
    assert len(invariants_dec) == 1
    inv_dec = invariants_dec[0]
    assert inv_dec.expression == "0 <= i <= n"
    assert inv_dec.kind == InvariantKind.RANGE


def test_accumulator_candidates() -> None:
    """Test generating running sum and running product accumulator candidates."""
    inferencer = StaticInferencer()

    # Running sum accumulator
    code_sum = (
        "def running_sum(arr):\n"
        "    total = 0\n"
        "    for idx in range(len(arr)):\n"
        "        total += arr[idx]\n"
    )
    invariants = inferencer.infer(code_sum)
    # We should get: 1. range-bound for index, 2. accumulator sum
    assert len(invariants) == 2
    range_inv = next(inv for inv in invariants if inv.kind == InvariantKind.RANGE)
    acc_inv = next(inv for inv in invariants if inv.kind == InvariantKind.EQUALITY)

    assert range_inv.expression == "0 <= idx <= len(arr)"
    assert acc_inv.expression == "total == sum(arr[:idx])"

    # Running product accumulator (using multiplication reassignment)
    code_prod = (
        "def running_prod(arr):\n"
        "    acc = 1\n"
        "    for idx in range(len(arr)):\n"
        "        acc = acc * arr[idx]\n"
    )
    invariants_prod = inferencer.infer(code_prod)
    acc_prod = next(inv for inv in invariants_prod if inv.kind == InvariantKind.EQUALITY)
    assert acc_prod.expression == "acc == prod(arr[:idx])"


def test_prefix_sortedness_candidates() -> None:
    """Test generating prefix-sortedness candidates for incremental sorted-insert patterns."""
    inferencer = StaticInferencer()

    # Case 1: Incremental sorted insertion with comparison against last element
    code_sorted = (
        "def build_sorted(arr):\n"
        "    res = []\n"
        "    for x in arr:\n"
        "        if not res or x >= res[-1]:\n"
        "            res.append(x)\n"
    )
    invariants = inferencer.infer(code_sorted)
    # Note: no range check since it's not a range-based loop
    assert len(invariants) == 1
    inv = invariants[0]
    assert inv.expression == "is_sorted(res)"
    assert inv.kind == InvariantKind.ORDERING
    assert inv.program_point.kind == ProgramPointKind.LOOP_HEAD


def test_combined_multi_invariant_loop() -> None:
    """Test generating multiple invariants (bounds, accumulator, sortedness) for a single loop."""
    inferencer = StaticInferencer()

    code_combined = (
        "def complex_loop(arr):\n"
        "    total = 0\n"
        "    out = []\n"
        "    for i in range(len(arr)):\n"
        "        total += arr[i]\n"
        "        if not out or arr[i] >= out[-1]:\n"
        "            out.append(arr[i])\n"
    )
    invariants = inferencer.infer(code_combined)
    # We expect three invariants: range bound, accumulator sum, and sortedness ordering
    assert len(invariants) == 3

    range_inv = next(inv for inv in invariants if inv.kind == InvariantKind.RANGE)
    acc_inv = next(inv for inv in invariants if inv.kind == InvariantKind.EQUALITY)
    sort_inv = next(inv for inv in invariants if inv.kind == InvariantKind.ORDERING)

    assert range_inv.expression == "0 <= i <= len(arr)"
    assert acc_inv.expression == "total == sum(arr[:i])"
    assert sort_inv.expression == "is_sorted(out)"


def test_program_point_identification() -> None:
    """Test that all function boundaries and loop heads are correctly identified."""
    inferencer = StaticInferencer()

    code = "async def async_func(arr):\n    for i in range(10):\n        pass\n"
    # Trigger inference to walk AST and identify program points
    inferencer.infer(code)

    pts = inferencer.program_points
    assert len(pts) == 3

    entry_pt = pts[0]
    loop_pt = pts[1]
    exit_pt = pts[2]

    assert entry_pt.kind == ProgramPointKind.FUNCTION_ENTRY
    assert entry_pt.name == "async_func"

    assert loop_pt.kind == ProgramPointKind.LOOP_HEAD
    assert loop_pt.name == "async_func"

    assert exit_pt.kind == ProgramPointKind.FUNCTION_EXIT
    assert exit_pt.name == "async_func"


def test_class_definition() -> None:
    """Test that loops inside class methods are correctly processed."""
    inferencer = StaticInferencer()
    code = "class MyClass:\n    def method(self):\n        for i in range(5):\n            pass\n"
    invariants = inferencer.infer(code)
    assert len(invariants) == 1
    assert invariants[0].expression == "0 <= i <= 5"


def test_while_loop_comparator_var() -> None:
    """Test index bounds where the comparator is the loop variable (reversed condition)."""
    inferencer = StaticInferencer()
    code = "def run(n):\n    i = 0\n    while n > i:\n        i = i + 1\n"
    invariants = inferencer.infer(code)
    assert len(invariants) == 1
    assert invariants[0].expression == "0 <= i <= n"


def test_while_loop_comparator_var_decrement() -> None:
    """Test index bounds for a decrementing while loop with comparator variable."""
    inferencer = StaticInferencer()
    code = "def run(n):\n    i = n\n    while 0 < i:\n        i -= 1\n"
    invariants = inferencer.infer(code)
    assert len(invariants) == 1
    assert invariants[0].expression == "0 <= i <= n"


def test_while_loop_assign_increment() -> None:
    """Test manual increment using direct assignments (i = i + 1)."""
    inferencer = StaticInferencer()
    code = "def run(n):\n    i = 0\n    while i < n:\n        i = i + 1\n"
    invariants = inferencer.infer(code)
    assert len(invariants) == 1
    assert invariants[0].expression == "0 <= i <= n"


def test_while_loop_ann_assign() -> None:
    """Test variable initialization using annotated assignment (i: int = 0)."""
    inferencer = StaticInferencer()
    code = "def run(n):\n    i: int = 0\n    while i < n:\n        i += 1\n"
    invariants = inferencer.infer(code)
    assert len(invariants) == 1
    assert invariants[0].expression == "0 <= i <= n"


def test_while_accumulator() -> None:
    """Test generating accumulator invariants inside while loops."""
    inferencer = StaticInferencer()
    code = (
        "def run(arr):\n"
        "    i = 0\n"
        "    total = 0\n"
        "    while i < len(arr):\n"
        "        total += arr[i]\n"
        "        i += 1\n"
    )
    invariants = inferencer.infer(code)
    assert len(invariants) == 2
    acc_inv = next(inv for inv in invariants if inv.kind == InvariantKind.EQUALITY)
    assert acc_inv.expression == "total == sum(arr[:i])"


def test_while_accumulator_comparator_var() -> None:
    """Test accumulator invariants where the loop comparator is the loop variable."""
    inferencer = StaticInferencer()
    code = (
        "def run(arr):\n"
        "    i = 0\n"
        "    total = 0\n"
        "    while len(arr) > i:\n"
        "        total += arr[i]\n"
        "        i += 1\n"
    )
    invariants = inferencer.infer(code)
    assert len(invariants) == 2
    acc_inv = next(inv for inv in invariants if inv.kind == InvariantKind.EQUALITY)
    assert acc_inv.expression == "total == sum(arr[:i])"


def test_aug_assign_product() -> None:
    """Test product accumulator using AugAssign (acc *= arr[i])."""
    inferencer = StaticInferencer()
    code = "def run(arr):\n    acc = 1\n    for i in range(len(arr)):\n        acc *= arr[i]\n"
    invariants = inferencer.infer(code)
    acc_inv = next(inv for inv in invariants if inv.kind == InvariantKind.EQUALITY)
    assert acc_inv.expression == "acc == prod(arr[:i])"


def test_assign_mult_right() -> None:
    """Test product accumulator using Assign with right-hand multiplication."""
    inferencer = StaticInferencer()
    code = "def run(arr):\n    acc = 1\n    for i in range(len(arr)):\n        acc = arr[i] * acc\n"
    invariants = inferencer.infer(code)
    acc_inv = next(inv for inv in invariants if inv.kind == InvariantKind.EQUALITY)
    assert acc_inv.expression == "acc == prod(arr[:i])"


def test_prefix_sortedness_insert() -> None:
    """Test sorted list building via list.insert."""
    inferencer = StaticInferencer()
    code = (
        "def run(arr):\n"
        "    res = []\n"
        "    for x in arr:\n"
        "        if not res or x < res[-1]:\n"
        "            res.insert(0, x)\n"
    )
    invariants = inferencer.infer(code)
    assert len(invariants) == 1
    assert invariants[0].expression == "is_sorted(res)"


def test_while_loop_nested_in_control_flow() -> None:
    """Test while loops nested inside if, try, and with statements."""
    inferencer = StaticInferencer()
    code = (
        "def run(n, flag):\n"
        "    i = 0\n"
        "    if flag:\n"
        "        try:\n"
        "            with lock:\n"
        "                while i < n:\n"
        "                    i += 1\n"
        "        except Exception:\n"
        "            pass\n"
    )
    invariants = inferencer.infer(code)
    assert len(invariants) == 1
    assert invariants[0].expression == "0 <= i <= n"


def test_nested_loop_accumulator_attribution() -> None:
    """Test that accumulator updates inside a nested loop are not attributed to outer loop."""
    inferencer = StaticInferencer()
    code = (
        "def matrix_sum(grid):\n"
        "    total = 0\n"
        "    for i in range(len(grid)):\n"
        "        for j in range(len(grid[i])):\n"
        "            total += grid[i][j]\n"
    )
    invariants = inferencer.infer(code)
    outer_invariants = [inv for inv in invariants if inv.program_point.line_number == 3]
    inner_invariants = [inv for inv in invariants if inv.program_point.line_number == 4]

    assert len(outer_invariants) == 1
    assert outer_invariants[0].expression == "0 <= i <= len(grid)"

    assert len(inner_invariants) == 2
    assert any(inv.expression == "total == sum(grid[i][:j])" for inv in inner_invariants)


def test_range_negative_step() -> None:
    """Test range loops with negative step yield valid satisfiable bounds."""
    inferencer = StaticInferencer()
    code = "def run(n):\n    for i in range(n, 0, -1):\n        pass\n"
    invariants = inferencer.infer(code)
    assert len(invariants) == 1
    assert invariants[0].expression == "0 <= i <= n"


def test_while_loop_no_initializer_parameter() -> None:
    """Test that a loop variable without a visible initializer is not assumed to start at 0."""
    inferencer = StaticInferencer()
    code = "def run(i, n):\n    while i < n:\n        i += 1\n"
    invariants = inferencer.infer(code)
    assert len(invariants) == 0


def test_async_for_loop() -> None:
    """Test candidate generation for async for loops."""
    inferencer = StaticInferencer()
    code = "async def run(arr):\n    async for i in range(len(arr)):\n        pass\n"
    invariants = inferencer.infer(code)
    assert len(invariants) == 1
    assert invariants[0].expression == "0 <= i <= len(arr)"


def test_control_flow_branches_coverage() -> None:
    """Test else, orelse, finalbody, async with, and try-except* branches for complete coverage."""
    inferencer = StaticInferencer()
    code = (
        "async def run(flag, lock):\n"
        "    if flag:\n"
        "        pass\n"
        "    else:\n"
        "        pass\n"
        "    async with lock:\n"
        "        pass\n"
        "    for x in range(1):\n"
        "        pass\n"
        "    else:\n"
        "        pass\n"
        "    async for y in range(1):\n"
        "        pass\n"
        "    else:\n"
        "        pass\n"
        "    i = 0\n"
        "    while i < 1:\n"
        "        i += 1\n"
        "    else:\n"
        "        pass\n"
        "    try:\n"
        "        pass\n"
        "    except Exception:\n"
        "        pass\n"
        "    else:\n"
        "        pass\n"
        "    finally:\n"
        "        pass\n"
        "    try:\n"
        "        pass\n"
        "    except* Exception:\n"
        "        pass\n"
        "    else:\n"
        "        pass\n"
        "    finally:\n"
        "        pass\n"
    )
    inferencer.infer(code)
