"""Backend opcional Maxima (CAS) para cálculo avanzado, vía subproceso batch.

La expresión se valida primero con el parser seguro de ``jarvis.calculus``
(sin eval, sin ``;``, sin nombres prohibidos) y solo después se traduce a
Maxima. No sustituye a SymPy: es un segundo motor para cuando el usuario o el
agente piden Maxima expresamente. Sin shell: ejecución por lista de argumentos
con timeout y script temporal.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from .calculus import parse_expression

OPERATIONS = ("derivative", "integrate", "limit", "solve", "simplify",
              "factor", "expand", "taylor")


def find_maxima() -> Path | None:
    """Busca el binario de Maxima (env, PATH o entorno conda de usuario)."""
    explicit = os.getenv("MAXIMA_BIN")
    if explicit and Path(explicit).is_file():
        return Path(explicit)
    found = shutil.which("maxima")
    if found:
        return Path(found)
    local = Path.home() / ".local" / "share" / "jarvis-tools" / "bin" / "maxima"
    return local if local.is_file() else None


MAXIMA_AVAILABLE = find_maxima() is not None


def _maxima_expr(text: str) -> str:
    """Traduce la expresión ya validada por SymPy a sintaxis Maxima."""
    return text.replace("**", "^").strip()


def _command(operation: str, expr: str, variable: str, point: str | None) -> str:
    if operation == "derivative":
        return f"diff(({expr}), {variable})"
    if operation == "integrate":
        return f"integrate(({expr}), {variable})"
    if operation == "limit":
        return f"limit(({expr}), {variable}, {point or 0})"
    if operation == "solve":
        return f"solve(({expr}), {variable})"
    if operation == "simplify":
        return f"radsimp(({expr}))"
    if operation == "factor":
        return f"factor(({expr}))"
    if operation == "expand":
        return f"expand(({expr}))"
    if operation == "taylor":
        return f"taylor(({expr}), {variable}, {point or 0}, 1)"
    raise ValueError("Operación no reconocida para Maxima.")


def run_maxima(operation: str, expression: str, variable: str = "x",
               point: str | None = None, timeout: int = 120) -> dict:
    """Ejecuta una operación en Maxima y devuelve resultado y código TeX."""
    binary = find_maxima()
    if binary is None:
        raise RuntimeError(
            "Maxima no está instalado (pacman -S maxima o define MAXIMA_BIN).")
    operation = (operation or "").strip().lower()
    if operation not in OPERATIONS:
        raise ValueError("Operación no reconocida para Maxima.")
    text = (expression or "").strip()
    if not text or len(text) > 500:
        raise ValueError("La expresión está vacía o es demasiado larga.")
    variable = (variable or "x").strip()
    if not re.fullmatch(r"[a-z]", variable):
        raise ValueError("La variable debe ser una sola letra minúscula.")
    # Validación de seguridad con el parser de SymPy (misma lista blanca).
    parse_expression(text)
    point_expr = None
    if point:
        point_expr = _maxima_expr(str(point).strip())
        parsed_point = parse_expression(str(point).strip())
        if parsed_point.free_symbols:
            raise ValueError("El punto debe ser un número o una constante.")
    expr = _maxima_expr(text)
    command = _command(operation, expr, variable, point_expr)
    script = (
        "display2d:false$\n"
        f"result : {command}$\n"
        'print("RESULT:", result)$\n'
        'print("TEX:", tex(result))$\n'
    )
    with tempfile.TemporaryDirectory(prefix="jarvis-maxima-") as tmp:
        script_file = Path(tmp) / "consulta.mac"
        script_file.write_text(script, encoding="utf-8")
        try:
            process = subprocess.run(
                [str(binary), "--very-quiet", "--disable-readline",
                 f"--batch={script_file}"],
                capture_output=True, text=True, timeout=timeout, check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(f"Maxima tardó más de {timeout} s en responder.") from exc
    output = process.stdout or ""
    result_match = re.search(r"^RESULT:\s*(.+)$", output, flags=re.MULTILINE)
    tex_match = re.search(r"\$\$(.+?)\$\$", output, flags=re.DOTALL)
    if not result_match:
        detail = " ".join(line.strip() for line in output.splitlines() if line.strip())[-400:]
        raise RuntimeError(f"Maxima no devolvió resultado. {detail}".strip())
    return {
        "operation": operation,
        "expression": text,
        "variable": variable,
        "result": result_match.group(1).strip(),
        "tex": tex_match.group(1).strip() if tex_match else "",
        "engine": "maxima",
    }
