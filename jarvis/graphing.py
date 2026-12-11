"""Gráficas PNG locales de funciones matemáticas (matplotlib, sin shell).

La expresión se parsea con el parser seguro de ``jarvis.calculus`` (sin eval,
con whitelist de funciones) y se evalúa con numpy/lambdify. No ejecuta código
del usuario: solo rangos numéricos acotados y una figura en memoria.
"""
from __future__ import annotations

import importlib.util
import io
import math
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .calculus import parse_expression

GRAPH_AVAILABLE = importlib.util.find_spec("matplotlib") is not None
MAX_POINTS = 1200
MAX_SPAN = 1_000_000.0

_INTENT_RE = re.compile(
    r"(?:graficar?|dibuja(?:r)?(?:\s+la\s+gr[áa]fica|\s+el\s+gr[áa]fico)?"
    r"|(?:haz|genera|crea)(?:me)?\s+una\s+gr[áa]fica(?:\s+de)?)"
    r"\s+(?:de\s+|la\s+funci[óo]n\s+|f\s*\(\s*[a-z]\s*\)\s*=\s*)?(.+)",
    re.IGNORECASE,
)
_RANGE_RE = re.compile(r"\s+de\s+(-?\d+(?:\.\d+)?)\s+a\s+(-?\d+(?:\.\d+)?)\s*[.)]?\s*$",
                       re.IGNORECASE)


@dataclass(frozen=True)
class GraphRequest:
    expression: str
    variable: str | None = None
    xmin: float = -10.0
    xmax: float = 10.0


def detect_graph_request(text: str) -> GraphRequest | None:
    """Detecta «grafica x^2 de -5 a 5» y similares; None si no hay intención."""
    if not isinstance(text, str) or not text.strip():
        return None
    match = _INTENT_RE.search(text.strip())
    if not match:
        return None
    expression = match.group(1).strip().strip("\"'`")
    xmin, xmax = -10.0, 10.0
    range_match = _RANGE_RE.search(expression)
    if range_match:
        xmin = float(range_match.group(1))
        xmax = float(range_match.group(2))
        expression = expression[:range_match.start()].strip()
    expression = expression.rstrip(" .").strip("\"'`")
    if not expression or len(expression) > 500:
        return None
    return GraphRequest(expression=expression, xmin=xmin, xmax=xmax)


def _as_float(value: object, name: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"`{name}` debe ser un número.")
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError) as exc:
        raise ValueError(f"`{name}` debe ser un número.") from exc
    if not math.isfinite(number):
        raise ValueError(f"`{name}` debe ser un número finito.")
    return number


def render_plot(expression: str, variable: str | None = None,
                xmin: float = -10.0, xmax: float = 10.0,
                engine: str | None = None) -> bytes:
    """Renderiza f(x) como PNG (matplotlib por defecto o gnuplot)."""
    engine_name = (engine or os.getenv("JARVIS_PLOT_ENGINE") or "matplotlib").strip().lower()
    if engine_name == "gnuplot":
        return render_plot_gnuplot(expression, variable=variable, xmin=xmin, xmax=xmax)
    if engine_name != "matplotlib":
        raise ValueError("Motor de gráfica no reconocido (matplotlib|gnuplot).")
    if not GRAPH_AVAILABLE:
        raise RuntimeError("matplotlib no está instalado (pip install -r requirements.txt).")
    text = (expression or "").strip()
    if not text or len(text) > 500:
        raise ValueError("La expresión está vacía o es demasiado larga.")
    low = _as_float(xmin, "xmin")
    high = _as_float(xmax, "xmax")
    if low >= high or (high - low) > MAX_SPAN:
        raise ValueError("El rango debe cumplir xmin < xmax (amplitud razonable).")
    parsed = parse_expression(text)
    # Ecuación tipo y = x^2 o x^2 = y: se grafica el lado de la función.
    if hasattr(parsed, "lhs") and hasattr(parsed, "rhs"):
        lhs, rhs = parsed.lhs, parsed.rhs
        parsed = rhs if getattr(lhs, "is_Symbol", False) else (lhs - rhs)
    free = sorted(parsed.free_symbols, key=lambda symbol: str(symbol))
    if variable:
        symbol = next((s for s in free if str(s) == variable), None)
        import sympy as sp

        var = symbol if symbol is not None else sp.Symbol(variable)
    elif len(free) == 1:
        var = free[0]
    elif len(free) > 1:
        raise ValueError("Solo se puede graficar una función de una variable.")
    else:
        import sympy as sp

        var = sp.Symbol("x")

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    import sympy as sp

    func = sp.lambdify(var, parsed, modules="numpy")
    xs = np.linspace(low, high, MAX_POINTS)
    with np.errstate(all="ignore"):
        ys = np.asarray(func(xs), dtype=float)
    if ys.ndim == 0:
        ys = np.full(xs.shape, float(ys))
    ys = np.where(np.isfinite(ys), ys, np.nan)
    finite = ys[np.isfinite(ys)]
    if finite.size == 0:
        raise ValueError("La función no tiene valores finitos en ese rango.")
    figure, axis = plt.subplots(figsize=(8, 5), dpi=150)
    try:
        axis.plot(xs, ys, color="#2563eb", linewidth=2)
        axis.grid(True, alpha=0.3)
        axis.axhline(0, color="#888888", linewidth=0.8)
        axis.axvline(0, color="#888888", linewidth=0.8)
        axis.set_xlabel(str(var))
        axis.set_ylabel(f"f({var})")
        axis.set_title(f"f({var}) = {text.replace('**', '^')}")
        lo, hi = np.percentile(finite, [0.1, 99.9])
        if hi > lo:
            margin = 0.08 * (hi - lo)
            axis.set_ylim(lo - margin, hi + margin)
        buffer = io.BytesIO()
        figure.savefig(buffer, format="png", bbox_inches="tight")
        return buffer.getvalue()
    finally:
        plt.close(figure)


def find_gnuplot() -> Path | None:
    """Busca el binario de gnuplot (env, PATH o entorno conda de usuario)."""
    explicit = os.getenv("GNUPLOT_BIN")
    if explicit and Path(explicit).is_file():
        return Path(explicit)
    found = shutil.which("gnuplot")
    if found:
        return Path(found)
    local = Path.home() / ".local" / "share" / "jarvis-tools" / "bin" / "gnuplot"
    return local if local.is_file() else None


def render_plot_gnuplot(expression: str, variable: str | None = None,
                        xmin: float = -10.0, xmax: float = 10.0) -> bytes:
    """Renderiza f(x) como PNG ejecutando gnuplot en un temporal aislado."""
    binary = find_gnuplot()
    if binary is None:
        raise RuntimeError("gnuplot no está instalado (pacman -S gnuplot o define GNUPLOT_BIN).")
    text = (expression or "").strip()
    if not text or len(text) > 500:
        raise ValueError("La expresión está vacía o es demasiado larga.")
    low = _as_float(xmin, "xmin")
    high = _as_float(xmax, "xmax")
    if low >= high or (high - low) > MAX_SPAN:
        raise ValueError("El rango debe cumplir xmin < xmax (amplitud razonable).")
    parsed = parse_expression(text)
    if hasattr(parsed, "lhs") and hasattr(parsed, "rhs"):
        lhs, rhs = parsed.lhs, parsed.rhs
        parsed = rhs if getattr(lhs, "is_Symbol", False) else (lhs - rhs)
    free = sorted(parsed.free_symbols, key=lambda symbol: str(symbol))
    if variable:
        symbol = next((s for s in free if str(s) == variable), None)
        import sympy as sp

        var = symbol if symbol is not None else sp.Symbol(variable)
    elif len(free) == 1:
        var = free[0]
    elif len(free) > 1:
        raise ValueError("Solo se puede graficar una función de una variable.")
    else:
        import sympy as sp

        var = sp.Symbol("x")

    import numpy as np
    import sympy as sp

    func = sp.lambdify(var, parsed, modules="numpy")
    xs = np.linspace(low, high, MAX_POINTS)
    with np.errstate(all="ignore"):
        ys = np.asarray(func(xs), dtype=float)
    if ys.ndim == 0:
        ys = np.full(xs.shape, float(ys))
    if not np.any(np.isfinite(ys)):
        raise ValueError("La función no tiene valores finitos en ese rango.")
    data_lines: list[str] = []
    for x_value, y_value in zip(xs, ys):
        if math.isfinite(float(y_value)):
            data_lines.append(f"{float(x_value):.10g} {float(y_value):.10g}")
        else:
            data_lines.append("")
    safe_title = text.replace("**", "^").replace("\\", "").replace('"', "'").replace("\n", " ")
    script = "\n".join([
        'set terminal pngcairo size 1200,750 enhanced font "sans,13"',
        'set output "grafica.png"',
        "set grid",
        f'set xlabel "{var}"',
        f'set ylabel "f({var})"',
        f'set title "f({var}) = {safe_title}"',
        f'plot "puntos.dat" using 1:2 with lines lw 2 linecolor rgb "#2563eb" '
        f'title "f({var}) = {safe_title}"',
        "",
    ])
    with tempfile.TemporaryDirectory(prefix="jarvis-gnuplot-") as tmp:
        folder = Path(tmp)
        (folder / "puntos.dat").write_text("\n".join(data_lines) + "\n", encoding="utf-8")
        (folder / "grafica.gp").write_text(script, encoding="utf-8")
        try:
            process = subprocess.run(
                [str(binary), "grafica.gp"], cwd=folder, capture_output=True,
                text=True, timeout=60, check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("gnuplot tardó más de 60 s en generar la gráfica.") from exc
        png = folder / "grafica.png"
        if process.returncode != 0 or not png.is_file():
            detail = " ".join(
                line.strip() for line in (process.stderr + process.stdout).splitlines()
                if line.strip())[-400:]
            raise RuntimeError(f"gnuplot no pudo generar la gráfica. {detail}".strip())
        return png.read_bytes()


def download_directory() -> Path:
    folder = Path.home() / "Descargas"
    if not folder.exists():
        folder = Path.home() / "Downloads"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def save_plot_png(data: bytes, expression: str) -> Path:
    """Guarda el PNG en Descargas sin sobrescribir (grafica_x_2.png, _2, …)."""
    slug = re.sub(r"[^\w]+", "_", (expression or "").strip(), flags=re.UNICODE).strip("_")
    slug = (slug or "funcion").strip("._")[:48] or "funcion"
    folder = download_directory()
    destination = folder / f"grafica_{slug}.png"
    counter = 2
    while destination.exists():
        destination = folder / f"grafica_{slug}_{counter}.png"
        counter += 1
    destination.write_bytes(data)
    return destination


def graph_markdown(request: GraphRequest) -> str:
    """Renderiza, guarda el PNG y devuelve la respuesta Markdown para el chat."""
    data = render_plot(request.expression, variable=request.variable,
                       xmin=request.xmin, xmax=request.xmax)
    path = save_plot_png(data, request.expression)
    return (
        f"## Gráfica de `{request.expression}`\n\n"
        f"Rango: de {request.xmin:g} a {request.xmax:g}. "
        f"Guardé el gráfico PNG en `{path}` ({len(data)} bytes)."
    )
