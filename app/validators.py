"""Validation and dependency analysis for the variable registry."""

import ast
import math
from pathlib import Path
from typing import Any, Iterable


ALLOWED_EXPRESSION_FUNCTIONS = {
    "sin", "cos", "tan", "exp", "log", "sqrt", "abs", "min", "max", "sign"
}
ALLOWED_EXPRESSION_NAMES = {"t", "pi"}
ALLOWED_EXPRESSION_BINARY_OPERATORS = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow)
ALLOWED_EXPRESSION_UNARY_OPERATORS = (ast.UAdd, ast.USub)


class RegistryValidationError(ValueError):
    """A user-readable validation error."""


def load_registry(path: str | Path | None = None) -> list[dict[str, Any]]:
    """Load and validate the JSON variable registry."""
    import json

    registry_path = Path(path) if path else Path(__file__).resolve().parent.parent / "variables.json"
    with registry_path.open("r", encoding="utf-8") as handle:
        registry = json.load(handle)
    if not isinstance(registry, list):
        raise RegistryValidationError("Registry root must be a JSON array.")

    by_id: dict[str, dict[str, Any]] = {}
    by_symbol: dict[str, dict[str, Any]] = {}
    required = {"id", "symbol", "label", "unit", "default", "soft_min", "soft_max", "group", "mode"}
    allowed_modes = {"CONSTANT", "FUNCTION_OF_TIME", "FUNCTION_OF_STATE/OTHER_VARIABLES", "DERIVED", "DIFFERENTIAL"}

    for variable in registry:
        if not isinstance(variable, dict):
            raise RegistryValidationError("Every registry entry must be an object.")
        missing = required - variable.keys()
        if missing:
            raise RegistryValidationError(
                f"Variable is missing fields: {', '.join(sorted(missing))}"
            )
        variable_id = variable["id"]
        symbol = variable["symbol"]
        if not isinstance(variable_id, str) or not variable_id:
            raise RegistryValidationError("Variable id must be a non-empty string.")
        if variable_id in by_id:
            raise RegistryValidationError(f"Duplicate variable id: {variable_id}")
        if not isinstance(symbol, str) or not symbol:
            raise RegistryValidationError(f"Variable {variable_id}: symbol must be a non-empty string.")
        if symbol in by_symbol:
            raise RegistryValidationError(f"Duplicate variable symbol: {symbol}")
        if variable["mode"] not in allowed_modes:
            raise RegistryValidationError(
                f"Variable {variable_id}: unsupported mode {variable['mode']}"
            )
        by_id[variable_id] = variable
        by_symbol[symbol] = variable

    for variable in registry:
        if variable["mode"] in {"FUNCTION_OF_TIME", "FUNCTION_OF_STATE/OTHER_VARIABLES", "DERIVED"}:
            expression = variable.get("expression")
            if not isinstance(expression, str) or not expression.strip():
                raise RegistryValidationError(
                    f"Variable {variable['id']}: expression is required in {variable['mode']} mode."
                )
            validate_expression(expression, registry)
        if variable["mode"] == "DIFFERENTIAL":
            expression = variable.get("expression")
            if expression is not None:
                validate_expression(expression, registry)

    detect_cycle(registry)
    return registry


def validate_expression(
    expression: str,
    registry: Iterable[dict[str, Any]] | None = None,
) -> None:
    """Parse an expression and allow only the strict calculus expression grammar."""
    if not isinstance(expression, str) or not expression.strip():
        raise RegistryValidationError("Expression cannot be empty.")
    expression_for_ast = expression.replace("^", "**")

    registry_list = list(registry) if registry is not None else []
    allowed_names = set(ALLOWED_EXPRESSION_NAMES)
    allowed_names.update(ALLOWED_EXPRESSION_FUNCTIONS)
    allowed_names.update(variable["id"] for variable in registry_list)
    allowed_names.update(variable["symbol"] for variable in registry_list)

    try:
        tree = ast.parse(expression_for_ast, mode="eval")
    except SyntaxError as exc:
        raise RegistryValidationError(f"Invalid expression syntax: {exc.msg}") from exc

    for node in ast.walk(tree):
        if isinstance(node, ast.Expression):
            continue
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
                raise RegistryValidationError("Only numeric constants are allowed.")
            if not math.isfinite(float(node.value)):
                raise RegistryValidationError("Numeric constants must be finite.")
        elif isinstance(node, ast.Name):
            if node.id not in allowed_names:
                raise RegistryValidationError(f"Name '{node.id}' is not allowed.")
        elif isinstance(node, ast.BinOp):
            if not isinstance(node.op, ALLOWED_EXPRESSION_BINARY_OPERATORS):
                raise RegistryValidationError("This binary operator is not allowed.")
        elif isinstance(node, ast.UnaryOp):
            if not isinstance(node.op, ALLOWED_EXPRESSION_UNARY_OPERATORS):
                raise RegistryValidationError("This unary operator is not allowed.")
        elif isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name):
                raise RegistryValidationError("Only named function calls are allowed.")
            if node.func.id not in ALLOWED_EXPRESSION_FUNCTIONS:
                raise RegistryValidationError(
                    f"Function '{node.func.id}' is not allowed."
                )
            if not 1 <= len(node.args) <= 2:
                raise RegistryValidationError(
                    f"Function '{node.func.id}' has an unsupported argument count."
                )
        elif isinstance(node, (ast.Load, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.UAdd, ast.USub)):
            continue
        else:
            raise RegistryValidationError(
                f"Expression element '{type(node).__name__}' is not allowed."
            )


def validate_value(variable: dict[str, Any], value: Any) -> list[str]:
    """Validate a live value, returning human-readable warnings/errors."""
    errors: list[str] = []
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return [f"{variable['label']} must be a number."]
    if not math.isfinite(float(value)):
        return [f"{variable['label']} cannot be NaN or infinite."]

    value = float(value)
    variable_id = variable["id"]
    if variable_id in {"wing_area"} and value <= 0:
        errors.append("Wing area must be greater than zero.")
    if variable_id in {"mass"} and value <= 0:
        errors.append("Mass must be greater than zero.")
    if variable_id in {"wingspan"} and value <= 0:
        errors.append("Wingspan must be greater than zero.")
    if variable_id in {"scale_height"} and value == 0:
        errors.append("Air-density scale height cannot be zero.")
    if variable_id in {"alpha"} and "stall_angle" in variable:
        if value > variable["stall_angle"]:
            errors.append("Angle of attack exceeds the stall angle.")
    if value < variable["soft_min"] or value > variable["soft_max"]:
        errors.append(
            f"{variable['label']} is outside the soft range "
            f"[{variable['soft_min']}, {variable['soft_max']}]."
        )
    return errors


def build_dependency_graph(
    registry: Iterable[dict[str, Any]],
) -> tuple[dict[str, set[str]], dict[str, str]]:
    """Map each variable id to its dependencies and return id-to-canonical-name."""
    variables = list(registry)
    ids = {variable["id"] for variable in variables}
    symbols = {variable["symbol"]: variable["id"] for variable in variables}
    graph: dict[str, set[str]] = {variable["id"]: set() for variable in variables}

    for variable in variables:
        expressions: list[str] = []
        if variable.get("expression"):
            expressions.append(variable["expression"])
        expressions.extend(
            piece["expression"]
            for piece in variable.get("pieces", [])
            if isinstance(piece, dict) and isinstance(piece.get("expression"), str)
        )
        for expression in expressions:
            validate_expression(expression, variables)
            tree = ast.parse(expression, mode="eval")
            for node in ast.walk(tree):
                if isinstance(node, ast.Name) and node.id not in ALLOWED_EXPRESSION_NAMES:
                    if node.id in ids:
                        graph[variable["id"]].add(node.id)
                    elif node.id in symbols:
                        graph[variable["id"]].add(symbols[node.id])
                    else:
                        raise RegistryValidationError(
                            f"Variable {variable['id']}: unknown dependency '{node.id}'."
                        )
    return graph, symbols


def topological_order(registry: Iterable[dict[str, Any]]) -> list[str]:
    """Return a dependency-first order, or raise an actionable cycle error."""
    graph, _ = build_dependency_graph(registry)
    remaining = {variable_id: set(dependencies) for variable_id, dependencies in graph.items()}
    order: list[str] = []

    while remaining:
        ready = sorted(
            variable_id
            for variable_id, dependencies in remaining.items()
            if not dependencies
        )
        if not ready:
            cycle_members = sorted(
                variable_id
                for variable_id, dependencies in remaining.items()
                if dependencies
            )
            raise RegistryValidationError(
                "Circular variable reference detected: " + ", ".join(cycle_members)
            )
        for variable_id in ready:
            order.append(variable_id)
            del remaining[variable_id]
        for dependencies in remaining.values():
            dependencies.difference_update(ready)
    return order


def detect_cycle(registry: Iterable[dict[str, Any]]) -> None:
    """Public cycle-check helper."""
    topological_order(registry)
