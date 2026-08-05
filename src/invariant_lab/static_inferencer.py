"""AST-based static loop invariant candidate generator."""

import ast
from typing import Any

from invariant_lab.interfaces.inferencer import BaseInferencer
from invariant_lab.models.domain import (
    Invariant,
    InvariantKind,
    ProgramPoint,
    ProgramPointKind,
)


def _get_loop_children(node: ast.AST) -> list[ast.AST]:
    """Return all descendant AST nodes within `node` excluding those inside nested loops."""
    children: list[ast.AST] = []
    stack = list(ast.iter_child_nodes(node))
    while stack:
        curr = stack.pop()
        children.append(curr)
        if not isinstance(curr, (ast.For, ast.AsyncFor, ast.While)):
            stack.extend(ast.iter_child_nodes(curr))
    return children


class StaticInferencer(BaseInferencer):
    """AST-based static loop invariant candidate generator."""

    def __init__(self) -> None:
        """Initialize the static candidate generator."""
        self.program_points: list[ProgramPoint] = []

    def infer(
        self,
        source_code: str,
        execution_data: list[Any] | None = None,  # noqa: ARG002
    ) -> list[Invariant]:
        """Infer candidate loop invariants from source code via AST analysis.

        Args:
            source_code: The target program's source code.
            execution_data: Optional execution traces or runs data (unused).

        Returns:
            A list of inferred Invariant candidates.
        """
        self.program_points = []
        tree = ast.parse(source_code)

        invariants: list[Invariant] = []

        class InvariantVisitor(ast.NodeVisitor):
            def __init__(self, outer: "StaticInferencer") -> None:
                self.outer = outer
                self.current_function: str = "module"
                self.statements_stack: list[list[ast.stmt]] = []

            def _visit_block(self, body: list[ast.stmt]) -> None:
                if not body:
                    return
                self.statements_stack.append(body)
                for stmt in body:
                    self.visit(stmt)
                self.statements_stack.pop()

            def visit_Module(self, node: ast.Module) -> None:
                self._visit_block(node.body)

            def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
                entry_point = ProgramPoint(
                    kind=ProgramPointKind.FUNCTION_ENTRY,
                    name=node.name,
                    line_number=node.lineno,
                )
                self.outer.program_points.append(entry_point)

                old_func = self.current_function
                self.current_function = node.name

                self._visit_block(node.body)

                self.current_function = old_func

                end_line = getattr(node, "end_lineno", node.lineno)
                exit_point = ProgramPoint(
                    kind=ProgramPointKind.FUNCTION_EXIT,
                    name=node.name,
                    line_number=end_line,
                )
                self.outer.program_points.append(exit_point)

            def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
                entry_point = ProgramPoint(
                    kind=ProgramPointKind.FUNCTION_ENTRY,
                    name=node.name,
                    line_number=node.lineno,
                )
                self.outer.program_points.append(entry_point)

                old_func = self.current_function
                self.current_function = node.name

                self._visit_block(node.body)

                self.current_function = old_func

                end_line = getattr(node, "end_lineno", node.lineno)
                exit_point = ProgramPoint(
                    kind=ProgramPointKind.FUNCTION_EXIT,
                    name=node.name,
                    line_number=end_line,
                )
                self.outer.program_points.append(exit_point)

            def visit_ClassDef(self, node: ast.ClassDef) -> None:
                self._visit_block(node.body)

            def visit_For(self, node: ast.For) -> None:
                loop_point = ProgramPoint(
                    kind=ProgramPointKind.LOOP_HEAD,
                    name=self.current_function,
                    line_number=node.lineno,
                )
                self.outer.program_points.append(loop_point)

                self._process_loop_rules(node, loop_point)

                self._visit_block(node.body)
                if node.orelse:
                    self._visit_block(node.orelse)

            def visit_AsyncFor(self, node: ast.AsyncFor) -> None:
                loop_point = ProgramPoint(
                    kind=ProgramPointKind.LOOP_HEAD,
                    name=self.current_function,
                    line_number=node.lineno,
                )
                self.outer.program_points.append(loop_point)

                self._process_loop_rules(node, loop_point)

                self._visit_block(node.body)
                if node.orelse:
                    self._visit_block(node.orelse)

            def visit_While(self, node: ast.While) -> None:
                loop_point = ProgramPoint(
                    kind=ProgramPointKind.LOOP_HEAD,
                    name=self.current_function,
                    line_number=node.lineno,
                )
                self.outer.program_points.append(loop_point)

                self._process_loop_rules(node, loop_point)

                self._visit_block(node.body)
                if node.orelse:
                    self._visit_block(node.orelse)

            def visit_If(self, node: ast.If) -> None:
                self._visit_block(node.body)
                if node.orelse:
                    self._visit_block(node.orelse)

            def visit_With(self, node: ast.With) -> None:
                self._visit_block(node.body)

            def visit_AsyncWith(self, node: ast.AsyncWith) -> None:
                self._visit_block(node.body)

            def visit_Try(self, node: ast.Try) -> None:
                self._visit_block(node.body)
                for handler in node.handlers:
                    self._visit_block(handler.body)
                if node.orelse:
                    self._visit_block(node.orelse)
                if node.finalbody:
                    self._visit_block(node.finalbody)

            def visit_TryStar(self, node: Any) -> None:
                self._visit_block(node.body)
                for handler in node.handlers:
                    self._visit_block(handler.body)
                if node.orelse:
                    self._visit_block(node.orelse)
                if node.finalbody:
                    self._visit_block(node.finalbody)

            def _process_loop_rules(
                self,
                loop_node: ast.For | ast.AsyncFor | ast.While,
                loop_point: ProgramPoint,
            ) -> None:
                self._check_index_bounds(loop_node, loop_point)
                self._check_accumulators_and_sortedness(loop_node, loop_point)

            def _find_initializer(self, loop_node: ast.AST, loop_var: str) -> str | None:
                target: ast.AST = loop_node
                for body in reversed(self.statements_stack):
                    target_idx = -1
                    for i, stmt in enumerate(body):
                        if stmt == target or any(n == target for n in ast.walk(stmt)):
                            target_idx = i
                            break

                    if target_idx != -1:
                        preceding = body[:target_idx]
                        for stmt in reversed(preceding):
                            for sub_node in ast.walk(stmt):
                                if isinstance(sub_node, ast.Assign):
                                    for target_name in sub_node.targets:
                                        if (
                                            isinstance(target_name, ast.Name)
                                            and target_name.id == loop_var
                                        ):
                                            return ast.unparse(sub_node.value).strip()
                                elif (
                                    isinstance(sub_node, ast.AnnAssign)
                                    and isinstance(sub_node.target, ast.Name)
                                    and sub_node.target.id == loop_var
                                    and sub_node.value
                                ):
                                    return ast.unparse(sub_node.value).strip()
                        target = body[target_idx]
                return None

            def _check_index_bounds(
                self,
                loop_node: ast.For | ast.AsyncFor | ast.While,
                loop_point: ProgramPoint,
            ) -> None:
                if isinstance(loop_node, (ast.For, ast.AsyncFor)):
                    target_var = ast.unparse(loop_node.target).strip()
                    if (
                        isinstance(loop_node.iter, ast.Call)
                        and isinstance(loop_node.iter.func, ast.Name)
                        and loop_node.iter.func.id == "range"
                    ):
                        args = loop_node.iter.args
                        if len(args) == 1:
                            limit = ast.unparse(args[0]).strip()
                            invariants.append(
                                Invariant(
                                    expression=f"0 <= {target_var} <= {limit}",
                                    program_point=loop_point,
                                    kind=InvariantKind.RANGE,
                                    description=f"Index bound for loop variable {target_var}",
                                )
                            )
                        elif len(args) >= 2:
                            start = ast.unparse(args[0]).strip()
                            limit = ast.unparse(args[1]).strip()
                            is_negative_step = False
                            if len(args) >= 3:
                                is_negative_step = ast.unparse(args[2]).strip().startswith("-")

                            expr = (
                                f"{limit} <= {target_var} <= {start}"
                                if is_negative_step
                                else f"{start} <= {target_var} <= {limit}"
                            )
                            invariants.append(
                                Invariant(
                                    expression=expr,
                                    program_point=loop_point,
                                    kind=InvariantKind.RANGE,
                                    description=f"Index bound for loop variable {target_var}",
                                )
                            )
                elif isinstance(loop_node, ast.While):
                    if isinstance(loop_node.test, ast.Compare) and len(loop_node.test.ops) == 1:
                        left = loop_node.test.left
                        op = loop_node.test.ops[0]
                        comparator = loop_node.test.comparators[0]

                        loop_var = None
                        limit = None
                        is_increment = True

                        left_var = left.id if isinstance(left, ast.Name) else None
                        right_var = comparator.id if isinstance(comparator, ast.Name) else None

                        left_has_update = False
                        right_has_update = False
                        if left_var or right_var:
                            for child in ast.walk(loop_node):
                                if child == loop_node:
                                    continue
                                if isinstance(child, ast.AugAssign) and isinstance(
                                    child.target, ast.Name
                                ):
                                    if left_var and child.target.id == left_var:
                                        left_has_update = True
                                    if right_var and child.target.id == right_var:
                                        right_has_update = True
                                elif isinstance(child, ast.Assign):
                                    for target in child.targets:
                                        if isinstance(target, ast.Name):
                                            if left_var and target.id == left_var:
                                                left_has_update = True
                                            if right_var and target.id == right_var:
                                                right_has_update = True

                        if left_var and left_has_update:
                            loop_var = left_var
                            limit = ast.unparse(comparator).strip()
                            if isinstance(op, (ast.Lt, ast.LtE)):
                                is_increment = True
                            elif isinstance(op, (ast.Gt, ast.GtE)):
                                is_increment = False
                        elif right_var and right_has_update:
                            loop_var = right_var
                            limit = ast.unparse(left).strip()
                            if isinstance(op, (ast.Lt, ast.LtE)):
                                is_increment = False
                            elif isinstance(op, (ast.Gt, ast.GtE)):
                                is_increment = True

                        if loop_var:
                            start_val = self._find_initializer(loop_node, loop_var)
                            if start_val is None:
                                return

                            if is_increment:
                                expr = f"{start_val} <= {loop_var} <= {limit}"
                            else:
                                expr = f"{limit} <= {loop_var} <= {start_val}"

                            invariants.append(
                                Invariant(
                                    expression=expr,
                                    program_point=loop_point,
                                    kind=InvariantKind.RANGE,
                                    description=f"Index bound for loop variable {loop_var}",
                                )
                            )

            def _check_accumulators_and_sortedness(
                self,
                loop_node: ast.For | ast.AsyncFor | ast.While,
                loop_point: ProgramPoint,
            ) -> None:
                loop_var = None
                if isinstance(loop_node, (ast.For, ast.AsyncFor)):
                    loop_var = ast.unparse(loop_node.target).strip()
                elif isinstance(loop_node, ast.While) and isinstance(loop_node.test, ast.Compare):
                    if isinstance(loop_node.test.left, ast.Name):
                        loop_var = loop_node.test.left.id
                    elif isinstance(loop_node.test.comparators[0], ast.Name):
                        loop_var = loop_node.test.comparators[0].id

                loop_children = _get_loop_children(loop_node)

                for child in loop_children:
                    acc_name = None
                    op_kind = None
                    expr_node = None

                    if isinstance(child, ast.AugAssign) and isinstance(child.target, ast.Name):
                        acc_name = child.target.id
                        if isinstance(child.op, ast.Add):
                            op_kind = "sum"
                        elif isinstance(child.op, ast.Mult):
                            op_kind = "prod"
                        expr_node = child.value
                    elif (
                        isinstance(child, ast.Assign)
                        and len(child.targets) == 1
                        and isinstance(child.targets[0], ast.Name)
                    ):
                        target_name = child.targets[0].id
                        if isinstance(child.value, ast.BinOp):
                            bin_op = child.value
                            left_name = (
                                bin_op.left.id if isinstance(bin_op.left, ast.Name) else None
                            )
                            right_name = (
                                bin_op.right.id if isinstance(bin_op.right, ast.Name) else None
                            )

                            if left_name == target_name:
                                acc_name = target_name
                                expr_node = bin_op.right
                            elif right_name == target_name:
                                acc_name = target_name
                                expr_node = bin_op.left

                            if acc_name:
                                if isinstance(bin_op.op, ast.Add):
                                    op_kind = "sum"
                                elif isinstance(bin_op.op, ast.Mult):
                                    op_kind = "prod"

                    if (
                        acc_name
                        and op_kind
                        and expr_node
                        and loop_var
                        and isinstance(expr_node, ast.Subscript)
                    ):
                        slice_str = ast.unparse(expr_node.slice).strip()
                        if slice_str == loop_var:
                            coll_name = ast.unparse(expr_node.value).strip()
                            invariants.append(
                                Invariant(
                                    expression=(
                                        f"{acc_name} == {op_kind}({coll_name}[:{loop_var}])"
                                    ),
                                    program_point=loop_point,
                                    kind=InvariantKind.EQUALITY,
                                    description=f"Accumulator invariant for {acc_name}",
                                )
                            )

                    if isinstance(child, ast.Call) and isinstance(child.func, ast.Attribute):
                        attr_node = child.func
                        if isinstance(attr_node.value, ast.Name) and attr_node.attr in (
                            "append",
                            "insert",
                        ):
                            built_list = attr_node.value.id

                            has_ordering_check = False
                            for body_node in loop_children:
                                if isinstance(body_node, ast.Compare):
                                    operands = [body_node.left]
                                    operands.extend(body_node.comparators)

                                    for op_node in operands:
                                        if isinstance(op_node, ast.Subscript):
                                            sub_val = ast.unparse(op_node.value).strip()
                                            sub_slice = ast.unparse(op_node.slice).strip()
                                            if sub_val == built_list and sub_slice in (
                                                "-1",
                                                "len(" + built_list + ") - 1",
                                                "len(" + built_list + ")-1",
                                            ):
                                                has_ordering_check = True
                                                break
                                if has_ordering_check:
                                    break

                            if has_ordering_check:
                                invariants.append(
                                    Invariant(
                                        expression=f"is_sorted({built_list})",
                                        program_point=loop_point,
                                        kind=InvariantKind.ORDERING,
                                        description=f"Prefix-sortedness invariant for {built_list}",
                                    )
                                )

        visitor = InvariantVisitor(self)
        visitor.visit(tree)
        return invariants
