"""Motor local de cálculo diferencial con SymPy.

Resuelve derivadas, límites, tangentes, puntos críticos, derivadas implícitas,
parciales, ecuaciones, integrales y series de Taylor. El resultado simbólico es
exacto; los pasos son una guía didáctica, no una prueba formal.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, replace
from typing import Any

try:
    import sympy as sp
    from sympy.parsing.sympy_parser import (
        convert_xor,
        implicit_multiplication_application,
        parse_expr,
        standard_transformations,
    )
except ImportError:  # pragma: no cover - se informa al usuario al usar la función
    sp = None  # type: ignore[assignment]
    parse_expr = None  # type: ignore[assignment]
    implicit_multiplication_application = None  # type: ignore[assignment]
    standard_transformations = None  # type: ignore[assignment]
    convert_xor = None  # type: ignore[assignment]

SYMPY_AVAILABLE = sp is not None
MAX_EXPRESSION = 500
MAX_ORDER = 10

_SYMBOL_NAMES = "xyzuvwabcnk"
_SAFE_GLOBALS: dict[str, Any] = {
    "__builtins__": {},
    "Symbol": getattr(sp, "Symbol", None),
    "Integer": getattr(sp, "Integer", None),
    "Float": getattr(sp, "Float", None),
    "Rational": getattr(sp, "Rational", None),
    "Function": getattr(sp, "Function", None),
    "Derivative": getattr(sp, "Derivative", None),
    "sin": getattr(sp, "sin", None),
    "cos": getattr(sp, "cos", None),
    "tan": getattr(sp, "tan", None),
    "cot": getattr(sp, "cot", None),
    "sec": getattr(sp, "sec", None),
    "csc": getattr(sp, "csc", None),
    "asin": getattr(sp, "asin", None),
    "acos": getattr(sp, "acos", None),
    "atan": getattr(sp, "atan", None),
    "sinh": getattr(sp, "sinh", None),
    "cosh": getattr(sp, "cosh", None),
    "tanh": getattr(sp, "tanh", None),
    "exp": getattr(sp, "exp", None),
    "log": getattr(sp, "log", None),
    "sqrt": getattr(sp, "sqrt", None),
    "Abs": getattr(sp, "Abs", None),
    "pi": getattr(sp, "pi", None),
    "E": getattr(sp, "E", None),
    "oo": getattr(sp, "oo", None),
}
if sp is not None:
    _SAFE_GLOBALS = {key: value for key, value in _SAFE_GLOBALS.items() if value is not None}
    _LOCAL: dict[str, Any] = {name: sp.Symbol(name, real=True) for name in _SYMBOL_NAMES}
    _LOCAL["e"] = sp.E
    _LOCAL["pi"] = sp.pi
    _TRANSFORMS: tuple[Any, ...] = standard_transformations + (implicit_multiplication_application, convert_xor)
else:  # pragma: no cover
    _LOCAL = {}
    _TRANSFORMS = ()

_OPERATION_LABELS = {
    "derivative": "Derivada",
    "implicit": "Derivada implícita",
    "limit": "Límite",
    "tangent": "Recta tangente",
    "normal": "Recta normal",
    "critical": "Puntos críticos",
    "solve": "Ecuación resuelta",
    "simplify": "Simplificación",
    "factor": "Factorización",
    "expand": "Expansión",
    "integrate": "Integral",
    "taylor": "Serie de Taylor",
    "evaluate": "Evaluación",
    "gradient": "Gradiente",
    "ode": "Ecuación diferencial",
    "inflection": "Puntos de inflexión",
    "asymptote": "Asíntotas",
    "definition": "Derivada por definición",
    "analysis": "Análisis de la función",
}


@dataclass(frozen=True)
class CalculusResult:
    """Resultado exacto de una operación de cálculo."""

    operation: str
    expression: str
    statement: str
    result: str
    steps: tuple[str, ...] = ()
    note: str = ""

    def to_markdown(self) -> str:
        lines = [f"**{self.operation}**", "", f"`{self.statement}`", "", f"**Resultado:** `{self.result}`"]
        if self.steps:
            lines += ["", "**Pasos**"]
            lines += [f"{index}. {step}" for index, step in enumerate(self.steps, 1)]
        if self.note:
            lines += ["", self.note]
        return "\n".join(lines)


def _require_sympy() -> None:
    if not SYMPY_AVAILABLE:
        raise ValueError(
            "El motor de cálculo no está instalado. Ejecuta: pip install 'sympy>=1.12'."
        )


def _plain(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


_SUPERSCRIPTS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺", "0123456789-+")


def _expand_superscripts(text: str) -> str:
    def replace(match: re.Match[str]) -> str:
        exponent = match.group(2).translate(_SUPERSCRIPTS)
        return f"{match.group(1)}^({exponent})"

    return re.sub(r"([A-Za-z0-9\)])([⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺]+)", replace, text)


def _normalize_expression(text: str) -> str:
    expression = _expand_superscripts(text).strip()
    expression = unicodedata.normalize("NFKC", expression)
    expression = expression.replace("−", "-").replace("–", "-").replace("—", "-")
    expression = expression.replace("×", "*").replace("·", "*")
    expression = expression.replace("√", "sqrt").replace("π", "pi").replace("∞", "oo")
    expression = re.sub(r"(?<=\d),(?=\d)", ".", expression)
    aliases = {
        "sen": "sin", "tg": "tan", "cotg": "cot", "arcsen": "asin",
        "arctg": "atan", "ln": "log",
    }
    for old, new in aliases.items():
        expression = re.sub(rf"\b{old}\b", new, expression, flags=re.IGNORECASE)
    expression = re.sub(
        r"\b(sin|cos|tan|cot|sec|csc|log|sqrt)\s*\^\s*(\d+)\s*\(([^()]*)\)",
        r"\1(\3)**\2", expression, flags=re.IGNORECASE,
    )
    expression = re.sub(
        r"\b(sin|cos|tan|cot|sec|csc|log|sqrt)\s*\^\s*(\d+)\s+([a-zA-Z]\w*)",
        r"\1(\3)**\2", expression, flags=re.IGNORECASE,
    )
    expression = expression.replace("^", "**")
    return re.sub(r"\s+", " ", expression).strip()


def _parse_expr(text: str):
    _require_sympy()
    expression = _normalize_expression(text).strip().strip(".;")
    if not expression or len(expression) > MAX_EXPRESSION:
        raise ValueError("La expresión está vacía o es demasiado larga.")
    lowered = expression.lower()
    forbidden = ("__", "import", "lambda", "open(", "exec(", "eval(", "os.", "sys.",
                 "subprocess", ";", "`")
    if any(token in lowered for token in forbidden):
        raise ValueError("La expresión contiene elementos no permitidos.")
    try:
        result = parse_expr(
            expression, transformations=_TRANSFORMS, local_dict=_LOCAL,
            global_dict=_SAFE_GLOBALS, evaluate=True,
        )
    except Exception as exc:  # noqa: BLE001 - se convierte en error de usuario
        raise ValueError(f"No pude interpretar «{text.strip()}». Usa sintaxis como x^2, sin(x), ln(x).") from exc
    free = {str(symbol) for symbol in result.free_symbols}
    if not free <= set(_SYMBOL_NAMES):
        raise ValueError("Solo se permiten variables x, y, z, t, u, v, w, a, b, c, n, k.")
    return result


def parse_expression(text: str):
    """Parser seguro reutilizable (mismo criterio que el motor de cálculo)."""
    return _parse_expr(text)


def _split_equation(text: str) -> tuple[str, str] | None:
    matches = list(re.finditer(r"(?<![<>=!])=(?!=)", text))
    if len(matches) != 1:
        return None
    index = matches[0].start()
    return text[:index], text[index + 1:]


def _parse_math(text: str):
    parts = _split_equation(text)
    if parts is None:
        return _parse_expr(text)
    return sp.Eq(_parse_expr(parts[0]), _parse_expr(parts[1]))


def _parse_point(text: str, variable: str) -> Any:
    point_text = text.strip().lower()
    point_text = re.sub(r"\b(?:por\s+la\s+)?(?:derecha|izquierda)\b", "", point_text)
    point_text = point_text.replace("infinito", "oo").replace("infinity", "oo")
    point_text = point_text.strip(" .,;?!¡¿")
    point = _parse_expr(point_text)
    if point.free_symbols:
        raise ValueError("El punto debe ser un número o una constante.")
    return point


def _symbol(name: str):
    name = (name or "x").strip().lower()
    if len(name) != 1 or name not in _SYMBOL_NAMES:
        raise ValueError("Variable no válida; usa x, y, z, t, u, v, w, a, b, c, n o k.")
    return _LOCAL[name]


def _format_number(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    text = f"{value:.10f}".rstrip("0").rstrip(".")
    return text.replace(".", ",")


def _format_set(obj) -> str:
    if obj is sp.S.EmptySet or obj == sp.S.EmptySet:
        return "∅"
    if obj == sp.S.Reals:
        return "ℝ"
    if isinstance(obj, sp.FiniteSet):
        if not obj:
            return "∅"
        ordered = sorted(obj, key=sp.default_sort_key)
        return "{" + ", ".join(_format(item) for item in ordered) + "}"
    if isinstance(obj, sp.Interval):
        left = "-∞" if obj.start == -sp.oo else _format(obj.start)
        right = "∞" if obj.end == sp.oo else _format(obj.end)
        opening = "(" if obj.left_open else "["
        closing = ")" if obj.right_open else "]"
        return f"{opening}{left}, {right}{closing}"
    if isinstance(obj, sp.Union):
        parts = sorted(obj.args, key=sp.default_sort_key)
        return " ∪ ".join(_format_set(part) for part in parts)
    if isinstance(obj, sp.Complement):
        return f"{_format_set(obj.args[0])} \\ {_format_set(obj.args[1])}"
    if isinstance(obj, sp.ImageSet):
        expression = _format(obj.lamda.expr).replace("_n", "n")
        variable = str(obj.lamda.variables[0]).replace("_n", "n")
        return "{" + f"{expression} | {variable} ∈ ℤ" + "}"
    return _format(obj)


def _format(obj) -> str:
    if isinstance(obj, str):
        return obj
    if obj is sp.zoo:
        return "no existe (±∞)"
    if obj is sp.nan:
        return "indefinido"
    if isinstance(obj, (sp.FiniteSet, sp.Interval, sp.Union, sp.Complement, sp.ImageSet)) or obj in {
        sp.S.Reals, sp.S.EmptySet,
    }:
        return _format_set(obj)
    if isinstance(obj, sp.Eq):
        return f"{_format(obj.lhs)} = {_format(obj.rhs)}"
    if isinstance(obj, bool):
        return "verdadero" if obj else "falso"
    if isinstance(obj, (int, float)):
        return _format_number(float(obj))
    if isinstance(obj, sp.Integer):
        return str(int(obj))
    if isinstance(obj, sp.Rational):
        return f"{int(obj.p)}/{int(obj.q)}"
    if isinstance(obj, sp.Float):
        return _format_number(float(obj))
    text = str(obj)
    text = text.replace("**", "^").replace("*", "·")
    text = re.sub(r"\bpi\b", "π", text)
    text = re.sub(r"\boo\b", "∞", text)
    text = re.sub(r"\blog\(", "ln(", text)
    text = re.sub(r"\bsqrt\(", "√(", text)
    text = re.sub(r"\bsin\(", "sen(", text)
    text = re.sub(r"\bexp\(([^()]*)\)", r"e^(\1)", text)
    text = re.sub(r"\b([a-zA-Z]+\([^()]*\))\^\(-(\d+)\)", r"1/\1^\2", text)
    text = re.sub(r"\b([a-zA-Z])\^\(-(\d+)\)", r"1/\1^\2", text)
    text = text.replace("E", "e")
    return text


def _simplify(expr):
    try:
        simplified = sp.simplify(expr)
    except Exception:  # noqa: BLE001 - mejor devolver algo que fallar
        simplified = expr
    if simplified.has(sp.zoo, sp.nan) and not expr.has(sp.zoo, sp.nan):
        simplified = expr
    try:
        if expr.is_rational_function() is True:
            factored = sp.factor(sp.cancel(expr))
            if len(str(factored)) < len(str(simplified)):
                simplified = factored
    except Exception:  # noqa: BLE001 - la factorización es opcional
        pass
    return simplified


def _derivative_rules(expr, variable: str) -> list[str]:
    rules: list[str] = []
    if expr.is_Add:
        rules.append("Regla de la suma: deriva cada término por separado.")
    if expr.is_Mul:
        if any(arg.is_Pow and arg.exp.is_negative for arg in expr.args):
            rules.append("Regla del cociente: (u/v)' = (u'·v − u·v')/v².")
        else:
            rules.append("Regla del producto: (u·v)' = u'·v + u·v'.")
    if expr.is_Pow:
        base, exponent = expr.as_base_exp()
        if exponent.is_number:
            rules.append("Regla de la potencia: d/dx[x^n] = n·x^(n−1).")
        else:
            rules.append("Regla de la potencia general y de la cadena.")
    if expr.is_Function:
        rules.append(f"Regla de la cadena para {expr.func.__name__}.")
    if expr.has(sp.sin, sp.cos, sp.tan):
        rules.append("Derivadas trigonométricas: (sen u)' = cos(u)·u', (cos u)' = −sen(u)·u'.")
    if expr.has(sp.exp):
        rules.append("Derivada exponencial: (e^u)' = e^u·u'.")
    if expr.has(sp.log):
        rules.append("Derivada logarítmica: (ln u)' = u'/u.")
    if not rules:
        rules.append("Aplica las reglas básicas de derivación.")
    return rules


def _results(operation: str, expression: str, statement: str, result,
             steps: list[str] | None = None, note: str = "") -> CalculusResult:
    return CalculusResult(
        operation=_OPERATION_LABELS.get(operation, operation),
        expression=expression,
        statement=statement,
        result=_format(result),
        steps=tuple(steps or ()),
        note=note,
    )


def _derivative(expression: str, variable: str = "x", order: int = 1,
                point: str | None = None) -> CalculusResult:
    var = _symbol(variable)
    expr = _parse_expr(expression)
    order = max(1, min(int(order), MAX_ORDER))
    raw = sp.diff(expr, var, order)
    value = _simplify(raw)
    steps = ["Identifica la función y la variable de derivación."]
    steps += _derivative_rules(expr, variable)
    if order > 1:
        steps.append(f"Repite la derivación {order} veces.")
    if str(raw) != str(value):
        steps.append(f"Derivada antes de simplificar: {_format(raw)}.")
    steps.append(f"Derivada simplificada: {_format(value)}.")
    if point is not None:
        point_value = _parse_point(point, variable)
        evaluated = _simplify(value.subs(var, point_value))
        steps.append(f"Evalúa la derivada en {variable} = {_format(point_value)}.")
        statement = f"d^{order}/d{variable}^{order} ({_format(expr)}) en {variable}={_format(point_value)}"
        return _results("derivative", expression, statement, evaluated, steps)
    if order == 1:
        statement = f"d/d{variable} ({_format(expr)})"
    else:
        statement = f"d^{order}/d{variable}^{order} ({_format(expr)})"
    return _results("derivative", expression, statement, value, steps)


def _implicit(expression: str, variable: str = "x") -> CalculusResult:
    independent = _symbol(variable)
    dependent_name = "y" if variable != "y" else "y"
    dependent = _symbol(dependent_name)
    parts = _split_equation(expression)
    if parts is not None:
        equation = sp.Eq(_parse_expr(parts[0]), _parse_expr(parts[1]))
        if equation is sp.false or equation is sp.true:
            raise ValueError("La ecuación implícita no es válida.")
        left, right = equation.lhs, equation.rhs
        body = left - right
        display = _format(equation)
    else:
        body = _parse_expr(expression)
        display = f"{_format(body)} = 0"
    if not body.has(dependent):
        raise ValueError("La derivada implícita necesita una variable dependiente y.")
    result = _simplify(sp.idiff(body, dependent, independent))
    steps = [
        f"Parte de la ecuación {display}.",
        f"Deriva ambos lados respecto a {variable}, tratando y como función de {variable}.",
        "Despeja dy/dx.",
        f"Resultado: dy/dx = {_format(result)}.",
    ]
    statement = f"dy/d{variable} para {display}"
    return _results("implicit", expression, statement, result, steps)


def _limit(expression: str, variable: str = "x", point: str = "0",
           direction: str = "+-") -> CalculusResult:
    var = _symbol(variable)
    expr = _parse_expr(expression)
    point_value = _parse_point(point, variable)
    direction = direction if direction in {"+", "-", "+-"} else "+-"
    value = sp.limit(expr, var, point_value, dir=direction)
    steps = [
        f"Sustituye {variable} = {_format(point_value)} en la expresión.",
        "Si aparece una indeterminación (0/0, ∞/∞, etc.), simplifica, factoriza o aplica L'Hôpital.",
        f"Límite calculado: {_format(value)}.",
    ]
    direction_text = {"+": " por la derecha", "-": " por la izquierda", "+-": ""}[direction]
    statement = f"límite de {_format(expr)} cuando {variable} → {_format(point_value)}{direction_text}"
    note = ""
    if value is sp.zoo:
        note = "El límite bilateral no existe: los límites laterales tienden a infinitos de signo opuesto."
    return _results("limit", expression, statement, value, steps, note=note)


def _tangent(expression: str, variable: str = "x", point: str = "0") -> CalculusResult:
    var = _symbol(variable)
    expr = _parse_expr(expression)
    point_value = _parse_point(point, variable)
    slope = _simplify(sp.diff(expr, var).subs(var, point_value))
    height = _simplify(expr.subs(var, point_value))
    line = _simplify(slope * (var - point_value) + height)
    steps = [
        f"Evalúa la función en {variable} = {_format(point_value)}: f({_format(point_value)}) = {_format(height)}.",
        f"Deriva y evalúa la pendiente: f'({_format(point_value)}) = {_format(slope)}.",
        f"Usa la forma punto-pendiente: y − f(a) = f'(a)·({variable} − a).",
        f"Simplifica: y = {_format(line)}.",
    ]
    statement = f"recta tangente a {_format(expr)} en {variable}={_format(point_value)}"
    return _results("tangent", expression, statement, sp.Eq(sp.Symbol("y"), line), steps)


def _normal(expression: str, variable: str = "x", point: str = "0") -> CalculusResult:
    var = _symbol(variable)
    expr = _parse_expr(expression)
    point_value = _parse_point(point, variable)
    slope = _simplify(sp.diff(expr, var).subs(var, point_value))
    height = _simplify(expr.subs(var, point_value))
    steps = [
        f"Evalúa la función en {variable} = {_format(point_value)}: f({_format(point_value)}) = {_format(height)}.",
        f"La pendiente tangente es f'({_format(point_value)}) = {_format(slope)}.",
        "La pendiente normal es el negativo del recíproco: m_n = −1/m_t.",
    ]
    statement = f"recta normal a {_format(expr)} en {variable}={_format(point_value)}"
    if slope == 0:
        steps.append(f"La tangente es horizontal; la normal es vertical: {variable} = {_format(point_value)}.")
        return _results("normal", expression, statement, sp.Eq(var, point_value), steps)
    normal_slope = _simplify(-1 / slope)
    line = _simplify(normal_slope * (var - point_value) + height)
    steps.append(f"Simplifica: y = {_format(line)}.")
    return _results("normal", expression, statement, sp.Eq(sp.Symbol("y"), line), steps)


def _critical(expression: str, variable: str = "x") -> CalculusResult:
    var = _symbol(variable)
    expr = _parse_expr(expression)
    first = sp.diff(expr, var)
    second = sp.diff(first, var)
    critical = sp.solveset(first, var, domain=sp.S.Reals)
    if isinstance(critical, sp.FiniteSet):
        points = sorted(critical, key=sp.default_sort_key)
    else:
        points = []
    classified: list[str] = []
    delta = sp.Rational(1, 1000)
    for point in points:
        left = first.subs(var, point - delta)
        right = first.subs(var, point + delta)
        try:
            left_value = float(sp.N(left))
            right_value = float(sp.N(right))
        except (TypeError, ValueError):
            left_value = right_value = 0.0
        if left_value < 0 < right_value:
            kind = "mínimo"
        elif left_value > 0 > right_value:
            kind = "máximo"
        else:
            kind = "no es extremo; posible inflexión"
        classified.append(f"{variable} = {_format(point)} ({kind})")
    if classified:
        result_text = "; ".join(classified)
    elif isinstance(critical, sp.FiniteSet) and not critical:
        result_text = "No hay puntos críticos reales."
    else:
        result_text = f"Puntos críticos: {_format(critical)}"
    steps = [
        f"Deriva: f'({variable}) = {_format(_simplify(first))}.",
        f"Iguala la derivada a cero y resuelve: {_format(critical)}.",
        f"Clasifica con el cambio de signo de f' y apóyate en f''({variable}) = {_format(_simplify(second))}.",
    ]
    statement = f"puntos críticos de {_format(expr)}"
    return _results("critical", expression, statement, result_text, steps,
                    note="La clasificación usa el criterio de la segunda derivada.")


def _solve(expression: str, variable: str = "x") -> CalculusResult:
    var = _symbol(variable)
    parts = _split_equation(expression)
    if parts is not None:
        equation = sp.Eq(_parse_expr(parts[0]), _parse_expr(parts[1]))
        if equation is sp.false:
            steps = ["La ecuación no tiene soluciones reales."]
            return _results("solve", expression, "ecuación sin solución real", "∅", steps,
                            note="No hay valores reales que cumplan la ecuación.")
        if equation is sp.true:
            steps = ["La ecuación es una identidad: se cumple para todo valor real."]
            return _results("solve", expression, "identidad", "Todos los reales", steps)
        body = equation.lhs - equation.rhs
        display = _format(equation)
    else:
        body = _parse_expr(expression)
        equation = sp.Eq(body, 0)
        display = f"{_format(body)} = 0"
    try:
        solutions = sp.solveset(body, var, domain=sp.S.Reals)
    except Exception:  # noqa: BLE001 - respaldo para ecuaciones difíciles
        solutions = sp.solve(body, var)
    steps = [
        f"Reescribe la ecuación como {display}.",
        f"Resuelve para {variable} en los números reales.",
        f"Soluciones: {_format(solutions)}.",
    ]
    statement = f"solución de {display}"
    return _results("solve", expression, statement, solutions, steps)


def _taylor(expression: str, variable: str = "x", point: str = "0", order: int = 5) -> CalculusResult:
    var = _symbol(variable)
    expr = _parse_expr(expression)
    point_value = _parse_point(point, variable)
    order = max(1, min(int(order), MAX_ORDER))
    series = sp.series(expr, var, point_value, order + 1).removeO()
    series = _simplify(series)
    steps = [
        f"Calcula las derivadas sucesivas de {_format(expr)} hasta orden {order}.",
        f"Evalúa cada derivada en {variable} = {_format(point_value)}.",
        "Sustituye en la fórmula de Taylor y simplifica.",
    ]
    statement = f"serie de Taylor de {_format(expr)} en {variable}={_format(point_value)} hasta orden {order}"
    return _results("taylor", expression, statement, series, steps)


def _integrate(expression: str, variable: str = "x") -> CalculusResult:
    var = _symbol(variable)
    expr = _parse_expr(expression)
    result = _simplify(sp.integrate(expr, var))
    steps = [
        "Identifica la integral inmediata o aplica sustitución, partes o fracciones simples.",
        f"Integra respecto a {variable}.",
        "Añade la constante de integración C.",
    ]
    statement = f"∫ {_format(expr)} d{variable}"
    return _results("integrate", expression, statement, f"{_format(result)} + C", steps)


def _evaluate(expression: str, variable: str = "x", point: str = "0") -> CalculusResult:
    var = _symbol(variable)
    expr = _parse_expr(expression)
    point_value = _parse_point(point, variable)
    result = _simplify(expr.subs(var, point_value))
    steps = [
        f"Sustituye {variable} = {_format(point_value)} en la expresión.",
        f"Resultado: {_format(result)}.",
    ]
    statement = f"{_format(expr)} en {variable}={_format(point_value)}"
    return _results("evaluate", expression, statement, result, steps)


def _gradient(expression: str, variables: str = "") -> CalculusResult:
    expr = _parse_expr(expression)
    names = [name.strip() for name in re.split(r"[,;\s]+", variables) if name.strip()]
    if not names:
        names = sorted({str(symbol) for symbol in expr.free_symbols}) or ["x"]
    for name in names:
        _symbol(name)
    partials = [_simplify(sp.diff(expr, _symbol(name))) for name in names]
    vector = "(" + ", ".join(_format(value) for value in partials) + ")"
    steps = [
        f"Calcula la derivada parcial de {_format(expr)} respecto a cada variable.",
        "Reúne las parciales en el vector gradiente.",
        f"∇f = {vector}.",
    ]
    statement = f"∇({_format(expr)})"
    return _results("gradient", expression, statement, vector, steps)


def _parse_ode_expr(text: str):
    _require_sympy()
    expression = _normalize_expression(text).strip().strip(".;")
    if not expression or len(expression) > MAX_EXPRESSION:
        raise ValueError("La ecuación está vacía o es demasiado larga.")
    if any(token in expression.lower() for token in ("__", "import", "lambda", "open(", "exec(", ";", "`")):
        raise ValueError("La ecuación contiene elementos no permitidos.")
    local = dict(_LOCAL)
    local["x"] = sp.Symbol("x", real=True)
    local["y"] = sp.Function("y")
    replacement = expression
    replacement = replacement.replace("d3y/dx3", "Derivative(y(x), (x, 3))")
    replacement = replacement.replace("d2y/dx2", "Derivative(y(x), (x, 2))")
    replacement = replacement.replace("dy/dx", "Derivative(y(x), x)")
    replacement = re.sub(r"(?<![A-Za-z])y('{1,4})", lambda m: (
        "Derivative(y(x), x)" if len(m.group(1)) == 1
        else f"Derivative(y(x), (x, {len(m.group(1))}))"
    ), replacement)
    replacement = re.sub(r"(?<![A-Za-z(])y(?!\s*\()", "y(x)", replacement)
    replacement = re.sub(r"(\d)(?=[A-Za-z(])", r"\1*", replacement)
    try:
        return parse_expr(replacement, transformations=_TRANSFORMS, local_dict=local,
                          global_dict=_SAFE_GLOBALS, evaluate=True)
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"No pude interpretar la ecuación «{text.strip()}».") from exc


def _ode(expression: str, initial_point: str | None = None,
         initial_value: str | None = None) -> CalculusResult:
    parts = _split_equation(expression)
    if parts is None:
        raise ValueError("La ecuación diferencial necesita un signo =.")
    equation = sp.Eq(_parse_ode_expr(parts[0]), _parse_ode_expr(parts[1]))
    function = sp.Function("y")
    ics = None
    if initial_point is not None and initial_value is not None:
        point = _parse_point(initial_point, "x")
        value = _parse_point(initial_value, "x")
        if point.free_symbols or value.free_symbols:
            raise ValueError("La condición inicial debe ser numérica.")
        ics = {function(point): value}
    try:
        solution = sp.dsolve(equation, function(sp.Symbol("x", real=True)), ics=ics)
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"No pude resolver la ecuación diferencial: {exc}") from exc
    steps = [
        f"Identifica la ecuación diferencial: {_format(equation)}.",
        "Resuelve con el método simbólico adecuado (separación, lineal, exacta, etc.).",
    ]
    if ics:
        steps.append("Aplica la condición inicial para calcular las constantes.")
    else:
        steps.append("La solución general incluye constantes C1, C2, …")
    statement = f"EDO {_format(equation)}"
    return _results("ode", expression, statement, solution, steps,
                    note="Solución simbólica; verifica el dominio y las condiciones iniciales.")


def _definition(expression: str, variable: str = "x") -> CalculusResult:
    var = _symbol(variable)
    expr = _parse_expr(expression)
    step = sp.Symbol("h", real=True)
    quotient = (expr.subs(var, var + step) - expr) / step
    simplified = _simplify(quotient)
    value = _simplify(sp.limit(quotient, step, 0))
    steps = [
        f"Aplica la definición: f'({variable}) = límite de [f({variable}+h) − f({variable})]/h cuando h → 0.",
        f"Sustituye f({variable}) = {_format(expr)} en el cociente incremental.",
        f"Simplifica el cociente: {_format(simplified)}.",
        "Calcula el límite cuando h → 0.",
    ]
    statement = f"d/d{variable} ({_format(expr)}) por definición"
    return _results("definition", expression, statement, value, steps)


def _limit_value(expr, var, point, direction: str = "+-"):
    try:
        return sp.limit(expr, var, point, dir=direction)
    except Exception:  # noqa: BLE001 - la asíntota es opcional
        return None


def _asymptotes(expression: str, variable: str = "x") -> CalculusResult:
    var = _symbol(variable)
    expr = _parse_expr(expression)
    found: list[str] = []
    steps = [f"Analiza el dominio y los límites de {_format(expr)}."]
    denominator = sp.denom(sp.cancel(expr))
    if denominator.has(var):
        try:
            roots = sp.solveset(denominator, var, domain=sp.S.Reals)
        except Exception:  # noqa: BLE001
            roots = sp.S.EmptySet
        if isinstance(roots, sp.FiniteSet):
            for root in sorted(roots, key=sp.default_sort_key):
                left = _limit_value(expr, var, root, "-")
                right = _limit_value(expr, var, root, "+")
                if (left is not None and left.is_infinite) or (right is not None and right.is_infinite):
                    label = f"{variable} = {_format(root)}"
                    if label not in found:
                        found.append(label)
                    steps.append(f"El denominador se anula en {label} y el límite es infinito: asíntota vertical.")
    horizontal: list[str] = []
    for direction in (-sp.oo, sp.oo):
        value = _limit_value(expr, var, direction)
        if value is not None and value.is_finite:
            label = f"y = {_format(value)}"
            if label not in horizontal:
                horizontal.append(label)
                steps.append(f"El límite cuando {variable} → {'−∞' if direction == -sp.oo else '∞'} es {_format(value)}: asíntota horizontal.")
    found.extend(horizontal)
    if not horizontal:
        slope = _limit_value(expr / var, var, sp.oo)
        if slope is not None and slope.is_finite and slope != 0:
            intercept = _limit_value(expr - slope * var, var, sp.oo)
            if intercept is not None and intercept.is_finite:
                line = _simplify(slope * var + intercept)
                found.append(f"y = {_format(line)}")
                steps.append("No hay asíntota horizontal; calcula la oblicua con m = límite f(x)/x y b = límite f(x) − m·x.")
    result_text = "; ".join(found) if found else "No hay asíntotas lineales."
    statement = f"asíntotas de {_format(expr)}"
    return _results("asymptote", expression, statement, result_text, steps,
                    note="Se buscan asíntotas verticales, horizontales y oblicuas lineales.")


def _inflection(expression: str, variable: str = "x") -> CalculusResult:
    var = _symbol(variable)
    expr = _parse_expr(expression)
    second = sp.diff(expr, var, 2)
    try:
        candidates = sp.solveset(second, var, domain=sp.S.Reals)
    except Exception:  # noqa: BLE001
        candidates = sp.S.EmptySet
    points = sorted(candidates, key=sp.default_sort_key) if isinstance(candidates, sp.FiniteSet) else []
    classified: list[str] = []
    delta = sp.Rational(1, 1000)
    for point in points:
        left = second.subs(var, point - delta)
        right = second.subs(var, point + delta)
        try:
            left_value = float(sp.N(left))
            right_value = float(sp.N(right))
        except (TypeError, ValueError):
            left_value = right_value = 0.0
        if left_value * right_value < 0:
            kind = "inflexión"
        elif left_value == 0 or right_value == 0:
            kind = "criterio no concluyente"
        else:
            kind = "no es inflexión: la concavidad no cambia"
        classified.append(f"{variable} = {_format(point)} ({kind})")
    if classified:
        result_text = "; ".join(classified)
    elif candidates == sp.S.EmptySet or (isinstance(candidates, sp.FiniteSet) and not candidates):
        result_text = "No hay puntos de inflexión reales."
    else:
        result_text = f"Posibles puntos de inflexión: {_format(candidates)}"
    steps = [
        f"Deriva dos veces: f''({variable}) = {_format(_simplify(second))}.",
        f"Iguala la segunda derivada a cero y resuelve: {_format(candidates)}.",
        "Comprueba si la segunda derivada cambia de signo a cada lado del punto.",
    ]
    statement = f"puntos de inflexión de {_format(expr)}"
    return _results("inflection", expression, statement, result_text, steps,
                    note="Un punto de inflexión requiere un cambio real de concavidad.")


def _analysis(expression: str, variable: str = "x") -> CalculusResult:
    var = _symbol(variable)
    expr = _parse_expr(expression)
    first = _simplify(sp.diff(expr, var))
    second = _simplify(sp.diff(expr, var, 2))
    try:
        increasing = _format_set(sp.solveset(first > 0, var, domain=sp.S.Reals))
    except Exception:  # noqa: BLE001
        increasing = "no calculable"
    try:
        decreasing = _format_set(sp.solveset(first < 0, var, domain=sp.S.Reals))
    except Exception:  # noqa: BLE001
        decreasing = "no calculable"
    try:
        concave_up = _format_set(sp.solveset(second > 0, var, domain=sp.S.Reals))
    except Exception:  # noqa: BLE001
        concave_up = "no calculable"
    try:
        concave_down = _format_set(sp.solveset(second < 0, var, domain=sp.S.Reals))
    except Exception:  # noqa: BLE001
        concave_down = "no calculable"
    critical = _critical(expression, variable)
    inflection = _inflection(expression, variable)
    result_text = (
        f"Crece en {increasing}; decrece en {decreasing}. "
        f"Cóncava hacia arriba en {concave_up}; cóncava hacia abajo en {concave_down}. "
        f"Puntos críticos: {critical.result.rstrip('.')}. "
        f"Puntos de inflexión: {inflection.result.rstrip('.')}."
    )
    steps = [
        f"Deriva: f'({variable}) = {_format(first)}; f''({variable}) = {_format(second)}.",
        "Resuelve f' > 0 y f' < 0 para los intervalos de crecimiento y decrecimiento.",
        "Resuelve f'' > 0 y f'' < 0 para la concavidad.",
        f"Puntos críticos: {critical.result}",
        f"Puntos de inflexión: {inflection.result}",
    ]
    statement = f"análisis de {_format(expr)}"
    return _results("analysis", expression, statement, result_text, steps,
                    note="Los intervalos son sobre los números reales; verifica los puntos fuera del dominio.")


def run_calculus(operation: str, expression: str, variable: str = "x",
                 point: str | None = None, order: int = 1) -> CalculusResult:
    """Ejecuta una operación concreta y devuelve el resultado exacto."""
    _require_sympy()
    operation = (operation or "").strip().lower()
    if operation == "derivative":
        return _derivative(expression, variable, order, point)
    if operation == "implicit":
        return _implicit(expression, variable)
    if operation == "limit":
        return _limit(expression, variable, point or "0")
    if operation == "tangent":
        return _tangent(expression, variable, point or "0")
    if operation == "normal":
        return _normal(expression, variable, point or "0")
    if operation == "critical":
        return _critical(expression, variable)
    if operation == "solve":
        return _solve(expression, variable)
    if operation == "simplify":
        expr = _parse_expr(expression)
        return _results("simplify", expression, f"simplificar {_format(expr)}",
                        _simplify(expr), ["Agrupa términos y aplica identidades algebraicas."])
    if operation == "factor":
        expr = _parse_expr(expression)
        return _results("factor", expression, f"factorizar {_format(expr)}",
                        sp.factor(expr), ["Busca factores comunes y patrones notables."])
    if operation == "expand":
        expr = _parse_expr(expression)
        return _results("expand", expression, f"expandir {_format(expr)}",
                        sp.expand(expr), ["Distribuye productos y potencias."])
    if operation == "integrate":
        return _integrate(expression, variable)
    if operation == "taylor":
        return _taylor(expression, variable, point or "0", order)
    if operation == "evaluate":
        return _evaluate(expression, variable, point or "0")
    if operation == "gradient":
        return _gradient(expression, variable)
    if operation == "ode":
        return _ode(expression)
    if operation == "inflection":
        return _inflection(expression, variable)
    if operation == "asymptote":
        return _asymptotes(expression, variable)
    if operation == "definition":
        return _definition(expression, variable)
    if operation == "analysis":
        return _analysis(expression, variable)
    raise ValueError("Operación no reconocida.")


def _clean_tail(tail: str) -> str:
    previous = None
    while previous != tail:
        previous = tail
        tail = re.sub(
            r"^\s*(?:de|del|la|el|los|las|que|parcial(?:es)?|"
            r"funci[oó]n|curva|gr[aá]fica|la\s+funci[oó]n|la\s+expresi[oó]n)\s+",
            "", tail, flags=re.IGNORECASE,
        )
    tail = re.sub(r"^(?:f\s*\(\s*[a-z]\s*\)|y)\s*=\s*", "", tail, flags=re.IGNORECASE)
    tail = re.sub(r"\s+(?:paso\s+a\s+paso|con\s+pasos|simplificad[ao]|por\s+favor)\s*$",
                  "", tail, flags=re.IGNORECASE)
    return tail.strip().strip(" .,:;?!¡¿")


def _order_from(text: str) -> int:
    plain = _plain(text)
    words = {"primera": 1, "segunda": 2, "tercera": 3, "cuarta": 4, "quinta": 5}
    for word, value in words.items():
        if re.search(rf"\b{word}\s+derivada\b", plain):
            return value
    match = re.search(r"orden\s+(\d+)", plain)
    if match:
        return max(1, min(int(match.group(1)), MAX_ORDER))
    match = re.search(r"(\d+)\s*(?:ª|a|ra|da)\s*derivada", plain)
    if match:
        return max(1, min(int(match.group(1)), MAX_ORDER))
    return 1


def _variable_from(text: str, default: str = "x") -> str:
    match = re.search(r"(?:respecto\s+(?:a|de)|con\s+respecto\s+a)\s+([a-z])\b",
                      text, re.IGNORECASE)
    if match:
        return match.group(1).lower()
    return default


def _point_from(text: str, variable: str) -> str | None:
    match = re.search(rf"\b{re.escape(variable)}\s*=\s*([^,;\)]+)", text, re.IGNORECASE)
    if match:
        return match.group(1)
    match = re.search(r"\ben\s+([-+]?\d+(?:[.,]\d+)?|pi(?:/\d+)?|e|oo)\b", text, re.IGNORECASE)
    return match.group(1) if match else None


def _detect_definition(text: str) -> CalculusResult | None:
    match = re.search(
        r"(?:derivada\s+)?(?:(?:por|usando|con)\s+(?:la\s+)?definici[oó]n|"
        r"usa(?:ndo)?\s+(?:la\s+)?definici[oó]n\s+de\s+derivada)"
        r"\s*(?:de\s+|para\s+)?(.+)",
        text, re.IGNORECASE,
    )
    if not match:
        return None
    expression = _clean_tail(match.group(1))
    if not expression:
        return None
    try:
        return _definition(expression, _variable_from(text))
    except ValueError:
        return None


def _detect_inflection(text: str) -> CalculusResult | None:
    match = re.search(r"(?:puntos?\s+de\s+inflexi[oó]n|inflexi[oó]n)\s+(?:de\s+)?"
                      r"(?:la\s+)?(?:funci[oó]n\s+)?(.+)", text, re.IGNORECASE)
    if not match:
        return None
    expression = _clean_tail(match.group(1))
    try:
        return _inflection(expression, _variable_from(text))
    except ValueError:
        return None


def _detect_asymptote(text: str) -> CalculusResult | None:
    match = re.search(r"as[ií]ntotas?\s+(?:(?:vertical(?:es)?|horizontal(?:es)?|oblicuas?)\s+)?"
                      r"(?:de\s+)?(?:la\s+)?(?:funci[oó]n\s+)?(.+)", text, re.IGNORECASE)
    if not match:
        return None
    expression = _clean_tail(match.group(1))
    try:
        return _asymptotes(expression, _variable_from(text))
    except ValueError:
        return None


def _detect_analysis(text: str) -> CalculusResult | None:
    match = re.search(
        r"(?:analiza|analizar|estudia|estudiar|an[aá]lisis(?:\s+completo)?\s+de)\s+"
        r"(?:completamente\s+)?(?:la\s+)?(?:funci[oó]n\s+|gr[aá]fica\s+)?(.+)",
        text, re.IGNORECASE,
    )
    if not match:
        match = re.search(
            r"(?:monoton[ií]a|intervalos?\s+de\s+crecimiento\s+y\s+decrecimiento|concavidad)\s+"
            r"(?:de\s+)?(?:la\s+)?(?:funci[oó]n\s+)?(.+)",
            text, re.IGNORECASE,
        )
    if not match:
        return None
    expression = _clean_tail(match.group(1))
    try:
        return _analysis(expression, _variable_from(text))
    except ValueError:
        return None


def _detect_derivative(text: str) -> CalculusResult | None:
    implicit_mode = bool(re.search(r"impl[ií]cita|dy\s*/\s*dx", text, re.IGNORECASE))
    if implicit_mode:
        match = re.search(r"(?:derivada\s+impl[ií]cita|dy\s*/\s*dx)\s*(?:de|del)?\s*(.+)",
                          text, re.IGNORECASE)
        if not match:
            return None
        expression = _clean_tail(match.group(1))
        expression = re.sub(r"^dy\s*/\s*dx\s*(?:de|del)?\s*", "", expression, flags=re.IGNORECASE)
        if not expression:
            return None
        try:
            return _implicit(expression, _variable_from(text))
        except ValueError:
            return None

    match = re.search(r"(?:d\s*/\s*d\s*([a-z])|∂\s*/\s*∂\s*([a-z]))", text, re.IGNORECASE)
    if match:
        variable = (match.group(1) or match.group(2)).lower()
        expression = _clean_tail(text[match.end():])
        expression = re.sub(r"^[\(\[\{]\s*(.+?)\s*[\)\]\}]$", r"\1", expression)
        if not expression:
            return None
        try:
            return _derivative(expression, variable)
        except ValueError:
            return None

    match = re.search(r"\b(?:derivada|deriva|diferenciar)\b", text, re.IGNORECASE)
    if not match:
        return None
    tail = text[match.end():]
    prefix_variable = re.match(
        r"^\s*(?:respecto\s+(?:a|de)|con\s+respecto\s+a)\s+[a-z]\s+(?:de\s+)?(.+)$",
        tail, flags=re.IGNORECASE,
    )
    if prefix_variable:
        tail = prefix_variable.group(1)
    else:
        tail = re.sub(r"\s+(?:respecto\s+(?:a|de)|con\s+respecto\s+a)\s+[a-z]\b.*$",
                      "", tail, flags=re.IGNORECASE)
    expression = _clean_tail(tail)
    if not expression:
        return None
    variable = _variable_from(text)
    point = _point_from(text, variable)
    if point:
        expression = re.sub(rf"\s+en\s+{re.escape(variable)}\s*=\s*[^,;\)]+.*$",
                            "", expression, flags=re.IGNORECASE)
    try:
        result = _derivative(expression, variable, _order_from(text), point)
    except ValueError:
        return None
    if "parcial" in _plain(text):
        result = replace(result, operation="Derivada parcial")
    return result


def _detect_limit(text: str) -> CalculusResult | None:
    match = re.search(r"(?:l[ií]mite|lim)\b", text, re.IGNORECASE)
    if not match:
        return None
    tail = text[match.end():].strip()
    tail = re.sub(r"^\s*(?:de|del|:)\s*", "", tail, flags=re.IGNORECASE)
    tail = re.sub(r"\s+(?:por\s+la\s+)?(?:derecha|izquierda)\s*$", "", tail, flags=re.IGNORECASE)
    expression = variable = point = None
    pattern_a = re.search(r"^(.*?)\s+(?:cuando|con)\s+([a-z])\s+(?:(?:tiende|tendiendo)\s+a|→|->)\s*(.+)$",
                          tail, re.IGNORECASE)
    pattern_b = re.search(r"^([a-z])\s*(?:→|->|(?:tiende|tendiendo)\s+a)\s*([^\s,;]+)\s+(?:de\s+)?(.+)$",
                          tail, re.IGNORECASE)
    pattern_c = re.search(r"^(.+?)\s*,\s*([a-z])\s*(?:→|->|(?:tiende|tendiendo)\s+a)\s*(.+)$",
                          tail, re.IGNORECASE)
    pattern_d = re.search(r"^cuando\s+([a-z])\s+(?:(?:tiende|tendiendo)\s+a|→|->)\s*(.+?)\s+(?:de\s+)?(.+)$",
                          tail, re.IGNORECASE)
    pattern_e = re.search(r"^(.+?)\s+en\s+([a-z])\s*=\s*(.+)$", tail, re.IGNORECASE)
    if pattern_d:
        variable, point, expression = pattern_d.group(1), pattern_d.group(2), pattern_d.group(3)
    elif pattern_a:
        expression, variable, point = pattern_a.group(1), pattern_a.group(2), pattern_a.group(3)
    elif pattern_b:
        variable, point, expression = pattern_b.group(1), pattern_b.group(2), pattern_b.group(3)
    elif pattern_c:
        expression, variable, point = pattern_c.group(1), pattern_c.group(2), pattern_c.group(3)
    elif pattern_e:
        expression, variable, point = pattern_e.group(1), pattern_e.group(2), pattern_e.group(3)
    if not expression or not variable or not point:
        return None
    direction = "+-"
    if re.search(r"derecha", text, re.IGNORECASE):
        direction = "+"
    elif re.search(r"izquierda", text, re.IGNORECASE):
        direction = "-"
    try:
        return _limit(_clean_tail(expression), variable, point, direction)
    except ValueError:
        return None


def _detect_tangent(text: str) -> CalculusResult | None:
    match = re.search(r"tangente\s+(?:a|de)\s+(.+?)\s+en\s+(.+)$", text, re.IGNORECASE)
    if not match:
        return None
    expression = _clean_tail(match.group(1))
    point_text = match.group(2).strip()
    variable = _variable_from(text)
    point_match = re.search(rf"\b{re.escape(variable)}\s*=\s*(.+)$", point_text)
    if point_match:
        point = point_match.group(1)
    else:
        point = point_text
    try:
        return _tangent(expression, variable, point)
    except ValueError:
        return None


def _detect_normal(text: str) -> CalculusResult | None:
    match = re.search(r"(?:recta\s+)?normal\s+(?:a|de)\s+(.+?)\s+en\s+(.+)$", text, re.IGNORECASE)
    if not match:
        return None
    expression = _clean_tail(match.group(1))
    point_text = match.group(2).strip()
    variable = _variable_from(text, "x")
    point_match = re.search(rf"\b{re.escape(variable)}\s*=\s*(.+)$", point_text)
    point = point_match.group(1) if point_match else point_text
    try:
        return _normal(expression, variable, point)
    except ValueError:
        return None


def _detect_critical(text: str) -> CalculusResult | None:
    match = re.search(r"(?:puntos?\s+cr[ií]ticos?|m[aá]ximos?\s+y\s+m[ií]nimos?|extremos?|optimiza(?:r)?)\s+(?:de\s+)?(.+)",
                      text, re.IGNORECASE)
    if not match:
        return None
    expression = _clean_tail(match.group(1))
    try:
        return _critical(expression, _variable_from(text))
    except ValueError:
        return None


def _detect_solve(text: str) -> CalculusResult | None:
    match = re.search(r"(?:resuelve|soluciona|ra[ií]ces\s+de|soluciones\s+de)\s+(?:la\s+(?:ecuaci[oó]n|inecuaci[oó]n)\s+)?(.+)",
                      text, re.IGNORECASE)
    if not match:
        return None
    expression = _clean_tail(match.group(1))
    if not re.search(r"[=0-9]", expression):
        return None
    try:
        return _solve(expression, _variable_from(text))
    except ValueError:
        return None


def _detect_simple(text: str, operation: str, pattern: str) -> CalculusResult | None:
    match = re.search(pattern, text, re.IGNORECASE)
    if not match:
        return None
    expression = _clean_tail(match.group(1))
    try:
        return run_calculus(operation, expression, _variable_from(text))
    except ValueError:
        return None


def _detect_taylor(text: str) -> CalculusResult | None:
    match = re.search(r"(taylor|maclaurin)\s+(?:de\s+)?(.+?)(?:\s+(?:en|alrededor\s+de)\s+(.+?))?"
                      r"(?:\s+(?:hasta\s+(?:el\s+)?orden|de\s+orden)\s+(\d+))?$",
                      text, re.IGNORECASE)
    if not match:
        return None
    expression = _clean_tail(match.group(2))
    point = "0"
    variable = _variable_from(text)
    if match.group(3):
        point_text = match.group(3).strip()
        point_match = re.search(rf"\b{re.escape(variable)}\s*=\s*(.+)$", point_text)
        point = point_match.group(1) if point_match else point_text
    if match.group(1).lower() == "maclaurin":
        point = "0"
    order = int(match.group(4)) if match.group(4) else 5
    try:
        return _taylor(expression, variable, point, order)
    except ValueError:
        return None


def _detect_gradient(text: str) -> CalculusResult | None:
    match = re.search(r"gradiente\s+(?:de\s+)?(.+)", text, re.IGNORECASE)
    if not match:
        return None
    expression = re.sub(r"\s+respecto\s+(?:a|de)\s+[a-z](?:\s*,\s*[a-z])*.*$",
                        "", match.group(1), flags=re.IGNORECASE)
    variables_match = re.search(r"respecto\s+(?:a|de)\s+([a-z](?:\s*,\s*[a-z])*)",
                                text, re.IGNORECASE)
    variables = variables_match.group(1) if variables_match else ""
    try:
        return _gradient(_clean_tail(expression), variables)
    except ValueError:
        return None


def _detect_ode(text: str) -> CalculusResult | None:
    plain = _plain(text)
    if "implicita" in plain or ("derivada" in plain and "ecuacion diferencial" not in plain
                                and "edo" not in plain):
        return None
    if not re.search(r"ecuaci[oó]n\s+diferencial|\bedo\b|dy\s*/\s*dx|(?<![A-Za-z])y\s*'",
                     text, re.IGNORECASE):
        return None
    match = re.search(r"(?:resuelve\s+)?(?:la\s+)?(?:ecuaci[oó]n\s+diferencial|edo)\s*(?:de\s+|:\s*)?(.+)",
                      text, re.IGNORECASE)
    expression = match.group(1) if match else text
    expression = re.sub(r"^\s*(?:resuelve|soluciona)\s+", "", expression, flags=re.IGNORECASE)
    initial = re.search(r"(?:con|dado|sujeta\s+a)\s+(?:la\s+)?(?:condici[oó]n(?:es)?\s+"
                        r"(?:inicial(?:es)?)?\s*)?y\s*\(([^)]+)\)\s*=\s*([^,;]+)",
                        expression, re.IGNORECASE)
    point = value = None
    if initial:
        point, value = initial.group(1), initial.group(2)
        expression = expression[:initial.start()] + expression[initial.end():]
        expression = re.sub(r"\b(?:con|dado|sujeta\s+a)\s*$", "", expression, flags=re.IGNORECASE)
    expression = expression.strip().strip(" .,:;?!¡¿")
    if "=" not in expression:
        return None
    try:
        return _ode(expression, point, value)
    except ValueError:
        return None


def solve_calculus(text: str) -> CalculusResult | None:
    """Detecta y resuelve un problema de cálculo escrito en español.

    Devuelve ``None`` si el mensaje no es un problema de cálculo reconocible.
    """
    if not isinstance(text, str) or not text.strip() or len(text) > 800 or not SYMPY_AVAILABLE:
        return None
    detectors = (
        _detect_ode,
        _detect_gradient,
        _detect_definition,
        _detect_inflection,
        _detect_asymptote,
        _detect_analysis,
        _detect_derivative,
        _detect_limit,
        _detect_tangent,
        _detect_normal,
        _detect_taylor,
        _detect_critical,
        _detect_solve,
    )
    for detector in detectors:
        result = detector(text)
        if result is not None:
            return result
    simple = (
        (r"(?:simplifica|reduce)\s+(.+)", "simplify"),
        (r"(?:factoriza|factorizar)\s+(.+)", "factor"),
        (r"(?:expande|expandir|desarrolla)\s+(.+)", "expand"),
        (r"(?:integra|integral\s+(?:de|indefinida\s+de))\s+(.+)", "integrate"),
    )
    for pattern, operation in simple:
        result = _detect_simple(text, operation, pattern)
        if result is not None:
            return result
    evaluate = re.search(r"(?:eval[uú]a|valor\s+de)\s+(.+?)\s+en\s+(.+)$", text, re.IGNORECASE)
    if evaluate:
        expression = _clean_tail(evaluate.group(1))
        point_text = evaluate.group(2).strip()
        variable = _variable_from(text)
        point_match = re.search(rf"\b{re.escape(variable)}\s*=\s*(.+)$", point_text)
        point = point_match.group(1) if point_match else point_text
        try:
            return _evaluate(expression, variable, point)
        except ValueError:
            return None
    return None
