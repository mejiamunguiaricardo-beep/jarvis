"""Calculadora aritmética segura y detección de operaciones en lenguaje natural.

No usa ``eval``: solo acepta números, operadores básicos, paréntesis y unas
pocas funciones (``sqrt``, ``abs``, ``round``, ``pi``, ``e``). El objetivo es
resolver operaciones exactas sin que el modelo pequeño invente el resultado.
"""

from __future__ import annotations

import ast
import math
import re
import unicodedata
from dataclasses import dataclass

MAX_LENGTH = 160
MAX_EXPONENT = 100
MAX_ABS_RESULT = 1e15
MAX_NODES = 60

_ALLOWED_FUNCTIONS = {"sqrt", "abs", "round"}
_ALLOWED_NAMES = {"pi": math.pi, "e": math.e}
_FILLER_WORDS = {
    "a", "al", "calcula", "calculame", "calcular", "cual", "cuanto", "cuanta",
    "da", "dan", "de", "del", "dime", "el", "equivalen", "equivale", "es",
    "exacta", "exacto", "favor", "haz", "hazme", "la", "las", "los", "mas",
    "matematica", "menos", "operacion", "por", "que", "rapido", "resuelve",
    "resolver", "resultado", "seria", "solo", "son", "total", "un", "una",
    "valor", "y",
}


@dataclass(frozen=True)
class Calculation:
    """Resultado exacto de una operación detectada."""

    expression: str
    value: float

    @property
    def answer(self) -> str:
        return format_number(self.value)


def _fix_number(token: str) -> str:
    """Convierte un número en formato español/inglés a formato Python."""
    if "," in token and "." in token:
        if token.rfind(",") > token.rfind("."):
            return token.replace(".", "").replace(",", ".")
        return token.replace(",", "")
    if "," in token:
        if re.fullmatch(r"\d{1,3}(?:,\d{3})+", token):
            return token.replace(",", "")
        return token.replace(",", ".")
    if "." in token and re.fullmatch(r"\d{1,3}(?:\.\d{3})+", token):
        return token.replace(".", "")
    return token


def _normalize(expression: str) -> str:
    expr = unicodedata.normalize("NFKC", expression).strip()
    expr = expr.replace("×", "*").replace("·", "*").replace("÷", "/")
    expr = re.sub(r"(?<=\d)\s*[xX]\s*(?=\d)", "*", expr)
    expr = re.sub(r"√\s*(\d+(?:[.,]\d+)?)", r"sqrt(\1)", expr)
    expr = expr.replace("√", "sqrt")
    expr = expr.replace("^", "**")
    expr = re.sub(r"\d[\d.,]*\d|\d", lambda match: _fix_number(match.group(0)), expr)
    return expr.strip().rstrip("=?").strip()


def _eval_node(node: ast.AST) -> float:
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise ValueError("Solo se permiten números.")
        return float(node.value)
    if isinstance(node, ast.Name):
        if node.id not in _ALLOWED_NAMES:
            raise ValueError("Nombre no permitido.")
        return float(_ALLOWED_NAMES[node.id])
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = _eval_node(node.operand)
        return value if isinstance(node.op, ast.UAdd) else -value
    if isinstance(node, ast.BinOp):
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        if isinstance(node.op, ast.Add):
            result = left + right
        elif isinstance(node.op, ast.Sub):
            result = left - right
        elif isinstance(node.op, ast.Mult):
            result = left * right
        elif isinstance(node.op, ast.Div):
            if right == 0:
                raise ValueError("No se puede dividir entre cero.")
            result = left / right
        elif isinstance(node.op, ast.FloorDiv):
            if right == 0:
                raise ValueError("No se puede dividir entre cero.")
            result = left // right
        elif isinstance(node.op, ast.Mod):
            if right == 0:
                raise ValueError("No se puede dividir entre cero.")
            result = left % right
        elif isinstance(node.op, ast.Pow):
            if abs(right) > MAX_EXPONENT:
                raise ValueError("Exponente demasiado grande.")
            try:
                result = left**right
            except (OverflowError, ZeroDivisionError) as exc:
                raise ValueError("La potencia no es válida.") from exc
        else:
            raise ValueError("Operador no permitido.")
        if not math.isfinite(result) or abs(result) > MAX_ABS_RESULT:
            raise ValueError("El resultado es demasiado grande.")
        return float(result)
    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in _ALLOWED_FUNCTIONS:
            raise ValueError("Función no permitida.")
        if node.keywords:
            raise ValueError("No se permiten argumentos con nombre.")
        args = [_eval_node(arg) for arg in node.args]
        if node.func.id in {"sqrt", "abs"} and len(args) != 1:
            raise ValueError("Número de argumentos no válido.")
        if node.func.id == "round":
            if not 1 <= len(args) <= 2:
                raise ValueError("Número de argumentos no válido.")
            if len(args) == 2:
                return float(round(args[0], int(args[1])))
            return float(round(args[0]))
        if node.func.id == "sqrt":
            try:
                return float(math.sqrt(args[0]))
            except (ValueError, TypeError) as exc:
                raise ValueError("La raíz no es válida.") from exc
        if node.func.id == "abs":
            return float(abs(args[0]))
        raise ValueError("Función no permitida.")
    raise ValueError("Expresión no permitida.")


def evaluate(expression: str) -> float:
    """Evalúa una expresión aritmética de forma segura."""
    expr = _normalize(expression)
    if not expr or len(expr) > MAX_LENGTH:
        raise ValueError("La expresión está vacía o es demasiado larga.")
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as exc:
        raise ValueError("La expresión no es válida.") from exc
    if sum(1 for _ in ast.walk(tree)) > MAX_NODES:
        raise ValueError("La expresión es demasiado compleja.")
    result = _eval_node(tree.body)
    if not math.isfinite(result) or abs(result) > MAX_ABS_RESULT:
        raise ValueError("El resultado es demasiado grande.")
    return result


def format_number(value: float) -> str:
    """Devuelve el número en formato español (miles con punto, decimal con coma)."""
    if not math.isfinite(value) or abs(value) > MAX_ABS_RESULT:
        raise ValueError("El resultado no se puede mostrar.")
    if float(value).is_integer():
        return f"{int(value):,}".replace(",", ".")
    text = f"{value:.10f}".rstrip("0").rstrip(".")
    if text in {"", "-0"}:
        if value == 0:
            return "0"
        text = f"{value:.6e}"
    integer, _, decimals = text.partition(".")
    integer = integer.replace(",", "")
    if decimals:
        sign = "-" if integer.startswith("-") else ""
        integer = integer.lstrip("-")
        grouped = f"{int(integer):,}".replace(",", ".")
        return f"{sign}{grouped},{decimals}"
    return text


def _plain(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def _only_filler(text: str) -> bool:
    words = re.findall(r"[a-z]+", _plain(text))
    return all(word in _FILLER_WORDS for word in words)


def _calculation(expression: str, value: float) -> Calculation | None:
    if not math.isfinite(value) or abs(value) > MAX_ABS_RESULT:
        return None
    return Calculation(expression.strip(), float(value))


def detect_calculation(text: str) -> Calculation | None:
    """Detecta una operación aritmética explícita y devuelve su resultado exacto.

    Es conservador: frases con contenido ajeno a la operación devuelven ``None``.
    """
    if not isinstance(text, str) or not text.strip() or len(text) > 300:
        return None
    raw = text.strip()
    if re.search(r"\b\d{1,4}[/-]\d{1,2}[/-]\d{1,4}\b", raw):
        return None

    percent = re.search(
        r"(\d+(?:[.,]\d+)?)\s*(?:%|por\s+ciento)\s*(?:de|del)\s*(\d+(?:[.,]\d+)?)",
        raw, re.IGNORECASE,
    )
    if percent and _only_filler(raw[:percent.start()] + raw[percent.end():]):
        try:
            value = evaluate(percent.group(1)) * evaluate(percent.group(2)) / 100
        except ValueError:
            return None
        return _calculation(f"{percent.group(1)}% de {percent.group(2)}", value)

    square_root = re.search(
        r"(?:ra[ií]z\s+cuadrada|√)\s*(?:de|del)?\s*(\d+(?:[.,]\d+)?)", raw, re.IGNORECASE
    )
    if square_root and _only_filler(raw[:square_root.start()] + raw[square_root.end():]):
        try:
            value = math.sqrt(evaluate(square_root.group(1)))
        except ValueError:
            return None
        return _calculation(f"√{square_root.group(1)}", value)

    power = re.search(
        r"(\d+(?:[.,]\d+)?)\s+(?:elevado\s+a|a\s+la)\s+(\d+)", raw, re.IGNORECASE
    )
    if power and _only_filler(raw[:power.start()] + raw[power.end():]):
        try:
            value = evaluate(f"{power.group(1)} ** {power.group(2)}")
        except ValueError:
            return None
        return _calculation(f"{power.group(1)} elevado a {power.group(2)}", value)

    word_ops = [
        (r"suma(?:r)?\s+(?:de\s+)?(\d+(?:[.,]\d+)?)\s+(?:y|mas|más)\s+(\d+(?:[.,]\d+)?)", "+"),
        (r"resta(?:r)?\s+(?:de\s+)?(\d+(?:[.,]\d+)?)\s+(?:menos|y)\s+(\d+(?:[.,]\d+)?)", "-"),
        (r"multiplica(?:r)?\s+(?:de\s+)?(\d+(?:[.,]\d+)?)\s+(?:por|y)\s+(\d+(?:[.,]\d+)?)", "*"),
        (r"divide(?:r)?\s+(?:de\s+)?(\d+(?:[.,]\d+)?)\s+(?:entre|por|y)\s+(\d+(?:[.,]\d+)?)", "/"),
    ]
    for pattern, operator in word_ops:
        match = re.search(pattern, raw, re.IGNORECASE)
        if match and _only_filler(raw[:match.start()] + raw[match.end():]):
            try:
                value = evaluate(f"{match.group(1)} {operator} {match.group(2)}")
            except ValueError:
                return None
            return _calculation(f"{match.group(1)} {operator} {match.group(2)}", value)

    prefix = re.match(
        r"^\s*(?:¿\s*)?(?:cu[aá]nto\s+(?:es|son)|calcula(?:me)?|resuelve|resultado\s+de|dime)"
        r"\s*[:\-]?\s*(.+)$",
        raw, re.IGNORECASE,
    )
    core = prefix.group(1) if prefix else raw
    core = core.strip().rstrip("?¿!¡. ").strip()
    normalized = _normalize(core)
    if not normalized or not re.search(r"\d", normalized) or not re.search(r"[+\-*/^%]|sqrt", normalized, re.IGNORECASE):
        return None
    try:
        value = evaluate(normalized)
    except ValueError:
        return None
    return _calculation(core, value)
