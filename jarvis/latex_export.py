"""Exportación de Markdown a LaTeX (.tex), solo stdlib.

Convierte el informe en Markdown (el mismo contenido que va al Word) a un
documento LaTeX compilable con tectonic/TeX Live: título, secciones, listas,
tablas booktabs y fórmulas $...$ preservadas. Todo el texto recibido se
escapa; solo los fragmentos entre $ $ se consideran matemática del documento.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

_ESCAPES = {
    "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$",
    "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}",
    "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
}
_SKIP_TITLES = ("portada", "contenido", "índice", "indice")
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+)$")
_ORDERED_RE = re.compile(r"^\d+[.)]\s+(.+)$")
_TABLE_SEP_RE = re.compile(r"^\|?[\s:|-]+\|?$")


def escape_tex(text: str) -> str:
    """Escapa los caracteres especiales de LaTeX, carácter por carácter."""
    return "".join(_ESCAPES.get(ch, ch) for ch in text)


def _inline(text: str) -> str:
    parts = re.split(r"(`[^`]*`|\$[^$]+\$)", text)
    out: list[str] = []
    for part in parts:
        if len(part) >= 2 and part.startswith("`") and part.endswith("`"):
            out.append(r"\texttt{" + escape_tex(part[1:-1].strip()) + "}")
        elif len(part) >= 2 and part.startswith("$") and part.endswith("$"):
            out.append(part)  # matemática del propio documento
        else:
            escaped = escape_tex(part)
            escaped = re.sub(r"\*\*([^*]+)\*\*", r"\\textbf{\1}", escaped)
            escaped = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"\\textit{\1}", escaped)
            out.append(escaped)
    return "".join(out)


def _split_title(lines: list[str]) -> tuple[str, list[str], bool]:
    title = ""
    body: list[str] = []
    consumed = False
    for line in lines:
        match = _HEADING_RE.match(line.strip())
        if match and not consumed and len(match.group(1)) == 1:
            consumed = True
            candidate = match.group(2).strip()
            if candidate.lower() not in _SKIP_TITLES:
                title = candidate
            continue
        body.append(line)
    return title, body, consumed


def _cells(line: str) -> list[str]:
    parts = [cell.strip() for cell in line.strip().strip("|").split("|")]
    return parts


def _is_block_start(line: str) -> bool:
    stripped = line.strip()
    return bool(
        _HEADING_RE.match(stripped) or stripped.startswith("```")
        or stripped.startswith(("- ", "* ", "• ")) or _ORDERED_RE.match(stripped)
        or stripped.startswith("|")
    )


def _blocks(lines: list[str], shift_headings: bool = False) -> list[str]:
    out: list[str] = []
    i = 0
    while i < len(lines):
        stripped = lines[i].strip()
        if not stripped:
            i += 1
            continue
        if stripped.startswith("```"):
            i += 1
            code: list[str] = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i].replace(r"\end{verbatim}", ""))
                i += 1
            i += 1
            out.append("\\begin{verbatim}\n" + "\n".join(code) + "\n\\end{verbatim}")
            continue
        heading = _HEADING_RE.match(stripped)
        if heading:
            level = len(heading.group(1))
            if shift_headings:
                level = max(1, level - 1)
            command = ("section", "subsection", "subsubsection", "paragraph")[min(level, 4) - 1]
            out.append(f"\\{command}{{{_inline(heading.group(2).strip())}}}")
            i += 1
            continue
        if (stripped.startswith("|") and i + 1 < len(lines)
                and _TABLE_SEP_RE.match(lines[i + 1].strip())
                and "-" in lines[i + 1]):
            header = _cells(stripped)
            i += 2
            rows: list[list[str]] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                row = _cells(lines[i])
                rows.append((row + [""] * len(header))[:len(header)])
                i += 1
            spec = "l" * len(header)
            table = [f"\\begin{{tabular}}{{{spec}}}", "\\toprule",
                     " & ".join(_inline(cell) for cell in header) + r" \\", "\\midrule"]
            table += [" & ".join(_inline(cell) for cell in row) + r" \\" for row in rows]
            table += ["\\bottomrule", "\\end{tabular}"]
            out.append("\n".join(table))
            continue
        unordered = stripped.startswith(("- ", "* ", "• "))
        ordered = _ORDERED_RE.match(stripped)
        if unordered or ordered:
            items: list[str] = []
            while i < len(lines):
                item_line = lines[i].strip()
                item_match = _ORDERED_RE.match(item_line)
                if unordered and item_line.startswith(("- ", "* ", "• ")):
                    items.append(item_line[2:].strip())
                elif ordered and item_match:
                    items.append(item_match.group(1).strip())
                else:
                    break
                i += 1
            env = "enumerate" if ordered else "itemize"
            body = "\n".join(r"\item " + _inline(item) for item in items)
            out.append(f"\\begin{{{env}}}\n{body}\n\\end{{{env}}}")
            continue
        paragraph = [stripped]
        i += 1
        while i < len(lines) and lines[i].strip() and not _is_block_start(lines[i]):
            paragraph.append(lines[i].strip())
            i += 1
        out.append(_inline(" ".join(paragraph)))
    return out


def _brand_author(brand: dict | None) -> str:
    if not isinstance(brand, dict):
        return ""
    company = brand.get("company")
    sector = brand.get("sector")
    company = company.strip()[:120] if isinstance(company, str) else ""
    sector = sector.strip()[:120] if isinstance(sector, str) else ""
    if company and sector:
        return escape_tex(company) + r" \\ " + escape_tex(sector)
    return escape_tex(company or sector)


def build_tex(markdown: str, image_name: str | None = None,
              brand: dict | None = None) -> str:
    """Devuelve el documento LaTeX completo (.tex) a partir del Markdown."""
    if not isinstance(markdown, str) or not markdown.strip():
        raise ValueError("La respuesta está vacía para exportarla a LaTeX.")
    title, lines, title_consumed = _split_title(markdown.splitlines())
    if not title:
        for line in lines:
            if line.strip():
                title = line.strip().lstrip("#").strip()[:120]
                break
    if not title:
        title = "Informe generado por Jarvis"
    body = _blocks(lines, shift_headings=title_consumed)
    figure = ""
    if image_name:
        safe_image = re.sub(r"[^\w.-]+", "_", Path(image_name).name).strip("._")
        if safe_image.lower().endswith((".png", ".pdf", ".jpg", ".jpeg")):
            figure = (
                "\n\\begin{figure}[htbp]\n\\centering\n"
                f"\\includegraphics[width=\\linewidth]{{{safe_image}}}\n"
                "\\caption{Gráfica generada por Jarvis}\n\\end{figure}\n"
            )
    preamble = [
        r"\documentclass[11pt]{article}",
        r"\usepackage[utf8]{inputenc}",
        r"\usepackage[T1]{fontenc}",
        r"\usepackage[spanish]{babel}",
        r"\usepackage{lmodern}",
        r"\usepackage[a4paper,margin=2.5cm]{geometry}",
        r"\usepackage{amsmath,amssymb}",
        r"\usepackage{booktabs}",
        r"\usepackage{graphicx}",
        r"\usepackage[colorlinks=true]{hyperref}",
        "\\title{" + escape_tex(title) + "}",
        "\\author{" + _brand_author(brand) + "}",
        r"\date{\today}",
        r"\begin{document}",
        r"\maketitle",
    ]
    return "\n".join(preamble) + "\n\n" + "\n\n".join(body) + figure + "\n\\end{document}\n"


def find_tectonic() -> Path | None:
    """Busca el binario de Tectonic (env, PATH o instalación de usuario)."""
    explicit = os.getenv("TECTONIC_BIN")
    if explicit and Path(explicit).is_file():
        return Path(explicit)
    found = shutil.which("tectonic")
    if found:
        return Path(found)
    local = Path.home() / ".local" / "bin" / "tectonic"
    return local if local.is_file() else None


def build_pdf(markdown: str, image_bytes: bytes | None = None,
              image_name: str = "grafica.png", timeout: int = 180,
              brand: dict | None = None) -> bytes:
    """Compila el PDF con Tectonic en un temporal aislado y devuelve los bytes.

    Tectonic no ejecuta shell-escape (no implementa \\write18): compilar un
    .tex de origen desconocido no da acceso a comandos del sistema. Los
    paquetes LaTeX se descargan la primera vez y quedan en caché local.
    """
    binary = find_tectonic()
    if binary is None:
        raise RuntimeError(
            "Tectonic no está instalado (instala el binario o define TECTONIC_BIN).")
    safe_image = re.sub(r"[^\w.-]+", "_", Path(image_name).name).strip("._") or "grafica.png"
    tex = build_tex(markdown, image_name=safe_image if image_bytes else None, brand=brand)
    with tempfile.TemporaryDirectory(prefix="jarvis-tex-") as tmp:
        folder = Path(tmp)
        (folder / "documento.tex").write_text(tex, encoding="utf-8")
        if image_bytes:
            (folder / safe_image).write_bytes(image_bytes)
        try:
            process = subprocess.run(
                [str(binary), "documento.tex"], cwd=folder, capture_output=True,
                text=True, timeout=timeout, check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(f"Tectonic tardó más de {timeout} s compilando el PDF.") from exc
        pdf = folder / "documento.pdf"
        if process.returncode != 0 or not pdf.is_file():
            detail = " ".join(
                line.strip() for line in (process.stderr + process.stdout).splitlines()
                if line.strip())[-500:]
            raise RuntimeError(f"Tectonic no pudo compilar el PDF. {detail}".strip())
        return pdf.read_bytes()

