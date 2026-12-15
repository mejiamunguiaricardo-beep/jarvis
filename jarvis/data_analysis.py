"""Análisis local de archivos CSV/Excel para Jarvis.

Lee una tabla pequeña, infiere tipos, calcula totales/promedios, detecta
márgenes cuando existen columnas de ingresos y costos, y genera una gráfica
PNG. Todo ocurre en la máquina: el archivo no se envía a internet.
"""
from __future__ import annotations

import csv
import io
import math
import re
import statistics
from collections import Counter
from pathlib import Path

MAX_BYTES = 5_000_000
MAX_ROWS = 20_000
MAX_COLUMNS = 60
SUPPORTED_EXTENSIONS = {".csv", ".tsv", ".txt", ".tab", ".xlsx", ".xlsm"}
_MONEY_TOKENS = (
    "precio", "venta", "ingreso", "factur", "costo", "coste", "gasto",
    "compra", "monto", "importe", "total", "margen", "utilidad", "presupuesto",
)
_PRICE_TOKENS = ("precio", "venta", "ingreso", "factur", "monto", "importe")
_COST_TOKENS = ("costo", "coste", "gasto", "compra")
_QUANTITY_TOKENS = ("cantidad", "unidades", "qty", "units", "piezas", "volumen")


class DataError(ValueError):
    """Error de validación del archivo de datos."""


def _safe_filename(filename: str) -> str:
    name = re.split(r"[\\/]", str(filename or ""))[-1].strip()
    name = re.sub(r"[\r\n\t]+", " ", name)
    return name[:160] or "datos"


def _decode_text(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise DataError("No pude leer el archivo como texto. Guarda el CSV en UTF-8.")


def _read_csv(data: bytes) -> list[list[str]]:
    text = _decode_text(data)
    if not text.strip():
        raise DataError("El archivo está vacío.")
    try:
        dialect = csv.Sniffer().sniff(text[:8192], delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    rows: list[list[str]] = []
    for row in csv.reader(io.StringIO(text), dialect):
        if not row or all(not str(cell).strip() for cell in row):
            continue
        rows.append([str(cell).strip() for cell in row[:MAX_COLUMNS]])
        if len(rows) > MAX_ROWS:
            break
    if len(rows) > MAX_ROWS:
        raise DataError(f"El archivo supera las {MAX_ROWS} filas. Divídelo en partes.")
    return rows


def _read_excel(data: bytes) -> list[list[str]]:
    try:
        from openpyxl import load_workbook
    except ImportError as exc:
        raise DataError(
            "Para leer Excel instala openpyxl (pip install openpyxl) "
            "o guarda el archivo como CSV."
        ) from exc
    try:
        workbook = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    except Exception as exc:  # noqa: BLE001 - openpyxl lanza errores variados
        raise DataError("No pude abrir el Excel. Revisa que no esté dañado.") from exc
    rows: list[list[str]] = []
    try:
        sheet = workbook.active
        for row in sheet.iter_rows(values_only=True):
            values = ["" if cell is None else str(cell).strip() for cell in row[:MAX_COLUMNS]]
            if not any(values):
                continue
            rows.append(values)
            if len(rows) > MAX_ROWS:
                break
    finally:
        workbook.close()
    if len(rows) > MAX_ROWS:
        raise DataError(f"El archivo supera las {MAX_ROWS} filas. Divídelo en partes.")
    return rows


def _read_rows(filename: str, data: bytes) -> list[list[str]]:
    if not data:
        raise DataError("El archivo está vacío.")
    if len(data) > MAX_BYTES:
        raise DataError(f"El archivo supera los {MAX_BYTES // 1_000_000} MB.")
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise DataError("Formato no soportado. Usa CSV, TSV o Excel (.xlsx/.xlsm).")
    rows = _read_excel(data) if suffix in {".xlsx", ".xlsm"} else _read_csv(data)
    if not rows:
        raise DataError("El archivo no contiene filas.")
    return rows


def _to_number(value: str) -> float | None:
    text = str(value or "").strip()
    if not text or text.lower() in {"na", "n/a", "null", "none", "-", "—"}:
        return None
    text = (text.replace("$", "").replace("€", "").replace("£", "")
            .replace("MXN", "").replace("USD", "").replace("EUR", "").strip())
    percent = text.endswith("%")
    if percent:
        text = text[:-1].strip()
    text = text.replace(" ", "").replace("\u00a0", "")
    if not text:
        return None
    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        parts = text.split(",")
        if len(parts) == 2 and 1 <= len(parts[1]) <= 2:
            text = parts[0] + "." + parts[1]
        else:
            text = text.replace(",", "")
    if text.count(".") > 1:
        text = text.replace(".", "")
    try:
        number = float(text)
    except ValueError:
        return None
    if not math.isfinite(number):
        return None
    return number / 100 if percent else number


def _clean_header(value: str, index: int) -> str:
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    text = text.replace("|", "/").replace("\r", " ").replace("\n", " ")
    return text or f"Columna {index + 1}"


def _headers_and_rows(rows: list[list[str]]) -> tuple[list[str], list[list[str]]]:
    width = max(len(row) for row in rows)
    for row in rows:
        row.extend([""] * (width - len(row)))
    first = rows[0]
    non_empty = [cell for cell in first if cell.strip()]
    numeric_like = sum(1 for cell in non_empty if _to_number(cell) is not None)
    has_header = not non_empty or numeric_like / len(non_empty) < 0.7
    if has_header:
        headers = [_clean_header(cell, index) for index, cell in enumerate(first)]
        data_rows = rows[1:]
    else:
        headers = [f"Columna {index + 1}" for index in range(width)]
        data_rows = rows
    # Nombres únicos para no confundir columnas repetidas.
    seen: dict[str, int] = {}
    unique_headers = []
    for header in headers:
        count = seen.get(header, 0) + 1
        seen[header] = count
        unique_headers.append(header if count == 1 else f"{header} ({count})")
    if not data_rows:
        raise DataError("El archivo solo tiene encabezados, no filas de datos.")
    return unique_headers, data_rows


def _format_number(value: float | None, *, money: bool = False, currency: str = "") -> str:
    if value is None or not math.isfinite(value):
        return "—"
    text = f"{value:,.2f}"
    text = text.replace(",", "\u0000").replace(".", ",").replace("\u0000", ".")
    if text.endswith(",00"):
        text = text[:-3]
    return f"{currency} {text}".strip() if money and currency else text


def _format_percent(value: float | None) -> str:
    if value is None or not math.isfinite(value):
        return "—"
    return f"{value:.1f} %".replace(".", ",")


def _cell(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\r", " ").replace("\n", " ").strip()


def _column_profile(headers: list[str], rows: list[list[str]]) -> list[dict]:
    columns = []
    for index, header in enumerate(headers):
        raw = [row[index] for row in rows]
        non_empty = [value for value in raw if value.strip()]
        numeric = [number for value in non_empty if (number := _to_number(value)) is not None]
        is_numeric = bool(non_empty) and len(numeric) >= max(1, math.ceil(len(non_empty) * 0.6))
        column = {
            "index": index,
            "name": header,
            "non_empty": len(non_empty),
            "missing": len(raw) - len(non_empty),
            "numeric": is_numeric,
            "unique": len(set(non_empty)),
        }
        if is_numeric:
            column.update({
                "values": numeric,
                "sum": math.fsum(numeric),
                "mean": statistics.fmean(numeric),
                "min": min(numeric),
                "max": max(numeric),
                "median": statistics.median(numeric),
            })
        else:
            column["top"] = Counter(non_empty).most_common(5)
        columns.append(column)
    return columns


def _margin(columns: list[dict], rows: list[list[str]]) -> dict | None:
    price = next((column for column in columns if any(token in column["name"].lower() for token in _PRICE_TOKENS)), None)
    cost = next((column for column in columns if any(token in column["name"].lower() for token in _COST_TOKENS)), None)
    if not price or not cost or price is cost or not price["numeric"] or not cost["numeric"]:
        return None
    quantity = next(
        (column for column in columns
         if column["numeric"] and any(token in column["name"].lower() for token in _QUANTITY_TOKENS)),
        None,
    )
    revenue = 0.0
    costs = 0.0
    units_total = 0.0
    pairs = 0
    for row in rows:
        selling = _to_number(row[price["index"]])
        spending = _to_number(row[cost["index"]])
        if selling is None or spending is None:
            continue
        units = _to_number(row[quantity["index"]]) if quantity else 1.0
        if units is None or units < 0:
            continue
        revenue += selling * units
        costs += spending * units
        units_total += units
        pairs += 1
    if not pairs:
        return None
    result = revenue - costs
    return {
        "revenue": revenue,
        "costs": costs,
        "margin": result,
        "margin_percent": (result / revenue * 100) if revenue else None,
        "rows": pairs,
        "units": units_total,
        "price_column": price["name"],
        "cost_column": cost["name"],
        "quantity_column": quantity["name"] if quantity else None,
    }


def _is_money(column: dict) -> bool:
    name = column["name"].lower()
    return any(token in name for token in _MONEY_TOKENS)


def _chart(headers: list[str], rows: list[list[str]], columns: list[dict]) -> bytes | None:
    numeric = [column for column in columns if column["numeric"] and column["non_empty"]]
    if not numeric:
        return None
    quantity = next(
        (column for column in numeric
         if any(token in column["name"].lower() for token in _QUANTITY_TOKENS)),
        None,
    )
    money = [
        column for column in numeric
        if _is_money(column) and not any(token in column["name"].lower() for token in _COST_TOKENS)
    ]
    target = money[0] if money else numeric[0]
    factor = quantity if quantity is not None and quantity is not target else None
    category = next(
        (column for column in columns
         if not column["numeric"] and 2 <= column["unique"] <= 12 and column["non_empty"]),
        None,
    )
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:  # noqa: BLE001 - la gráfica es opcional
        return None

    figure, axes = plt.subplots(figsize=(8, 4.5), dpi=140)
    figure.patch.set_facecolor("white")
    axes.set_facecolor("#f8fbfc")
    try:
        if category:
            totals: dict[str, float] = {}
            for row in rows:
                label = row[category["index"]].strip() or "(vacío)"
                number = _to_number(row[target["index"]])
                units = _to_number(row[factor["index"]]) if factor else 1.0
                if number is not None and units is not None and units >= 0:
                    totals[label] = totals.get(label, 0.0) + number * units
            items = sorted(totals.items(), key=lambda item: item[1], reverse=True)[:12]
            labels = [label.replace("$", "") for label, _ in items]
            values = [value for _, value in items]
            axes.bar(labels, values, color="#2b8fa8", edgecolor="#7beaff", linewidth=0.5)
            suffix = f" (× {factor['name']})" if factor else ""
            axes.set_title(
                f"{target['name']}{suffix} por {category['name']}".replace("$", ""),
                color="#123e58",
            )
            axes.tick_params(axis="x", rotation=35, labelsize=8)
        else:
            if factor:
                values = []
                for row in rows[:1000]:
                    number = _to_number(row[target["index"]])
                    units = _to_number(row[factor["index"]])
                    if number is not None and units is not None and units >= 0:
                        values.append(number * units)
            else:
                values = target["values"][:1000]
            axes.plot(range(1, len(values) + 1), values, color="#2586a3", linewidth=1.8)
            suffix = f" (× {factor['name']})" if factor else ""
            axes.set_title(f"{target['name']}{suffix}".replace("$", ""), color="#123e58")
            axes.set_xlabel("Fila")
        axes.grid(True, alpha=0.25)
        axes.spines[["top", "right"]].set_visible(False)
        figure.tight_layout()
        buffer = io.BytesIO()
        figure.savefig(buffer, format="png", facecolor="white")
        return buffer.getvalue()
    finally:
        plt.close(figure)


def analyze_table(filename: str, data: bytes, currency: str = "") -> dict:
    """Analiza una tabla y devuelve un informe Markdown y una gráfica PNG opcional."""
    name = _safe_filename(filename)
    rows = _read_rows(name, data)
    headers, data_rows = _headers_and_rows(rows)
    columns = _column_profile(headers, data_rows)
    margin = _margin(columns, data_rows)
    chart = _chart(headers, data_rows, columns)
    currency = (currency or "").strip()

    missing = sum(column["missing"] for column in columns)
    total_cells = len(headers) * len(data_rows)
    numeric_columns = [column for column in columns if column["numeric"]]
    lines = [
        f"# Análisis de datos: {name}",
        "",
        f"**Filas:** {len(data_rows)} · **Columnas:** {len(headers)}"
        + (f" · **Moneda:** {currency}" if currency else ""),
        "",
        "## Resumen",
        f"- El archivo contiene **{len(data_rows)}** filas y **{len(headers)}** columnas.",
    ]
    if numeric_columns:
        names = ", ".join(column["name"] for column in numeric_columns[:8])
        lines.append(f"- Columnas numéricas: {names}.")
    if margin:
        basis = f"{_cell(margin['price_column'])} − {_cell(margin['cost_column'])}"
        if margin.get("quantity_column"):
            basis += f", × {_cell(margin['quantity_column'])}"
        lines.append(
            "- **Margen detectado** ("
            f"{basis}): "
            f"**{_format_number(margin['margin'], money=True, currency=currency)}** "
            f"({_format_percent(margin['margin_percent'])})."
        )
        lines.append(
            f"- Ingresos considerados: {_format_number(margin['revenue'], money=True, currency=currency)}; "
            f"costos: {_format_number(margin['costs'], money=True, currency=currency)}."
        )
        if margin.get("quantity_column"):
            lines.append(
                f"- Unidades consideradas: {_format_number(margin['units'])} "
                f"(columna {_cell(margin['quantity_column'])})."
            )
    lines.extend(["", "## Columnas", "| Columna | Tipo | No vacíos | Faltantes |", "| --- | --- | ---: | ---: |"])
    for column in columns:
        lines.append(
            f"| {_cell(column['name'])} | {'numérica' if column['numeric'] else 'texto'} | "
            f"{column['non_empty']} | {column['missing']} |"
        )
    if numeric_columns:
        lines.extend([
            "",
            "## Estadísticas numéricas",
            "| Columna | Suma | Promedio | Mínimo | Máximo |",
            "| --- | ---: | ---: | ---: | ---: |",
        ])
        for column in numeric_columns:
            money = _is_money(column)
            lines.append(
                f"| {_cell(column['name'])} | "
                f"{_format_number(column['sum'], money=money, currency=currency)} | "
                f"{_format_number(column['mean'], money=money, currency=currency)} | "
                f"{_format_number(column['min'], money=money, currency=currency)} | "
                f"{_format_number(column['max'], money=money, currency=currency)} |"
            )
    frequent = [column for column in columns if not column["numeric"] and column["unique"] >= 2]
    if frequent:
        lines.extend(["", "## Valores frecuentes"])
        for column in frequent[:6]:
            values = ", ".join(
                f"{_cell(value)} ({count})" for value, count in column["top"][:5]
            )
            lines.append(f"- **{_cell(column['name'])}**: {values}")
    empty_columns = [column["name"] for column in columns if column["missing"]]
    lines.extend(["", "## Calidad de datos"])
    if total_cells:
        lines.append(
            f"- Celdas vacías: {missing} de {total_cells} "
            f"({_format_percent(missing / total_cells * 100)})."
        )
    if empty_columns:
        lines.append(f"- Columnas con faltantes: {', '.join(_cell(name) for name in empty_columns[:8])}.")
    else:
        lines.append("- No se encontraron celdas vacías.")
    lines.extend([
        "",
        "> Análisis generado localmente; el archivo no se envió a internet. "
        "Puedes guardar el informe como Word o PDF; la gráfica se incluye en el PDF.",
    ])
    return {
        "filename": name,
        "rows": len(data_rows),
        "columns": len(headers),
        "answer": "\n".join(lines),
        "chart_png": chart,
        "margin": margin,
    }
