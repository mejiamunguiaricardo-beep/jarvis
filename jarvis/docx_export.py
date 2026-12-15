"""Create a styled Word document from Jarvis Markdown using only stdlib."""

from __future__ import annotations

import re
import zipfile
from datetime import date
from html import escape
from io import BytesIO

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def _run(text: str, *, bold: bool = False, color: str = "263746", size: int = 22) -> str:
    props = f'<w:rFonts w:ascii="Aptos" w:hAnsi="Aptos"/><w:color w:val="{color}"/><w:sz w:val="{size}"/>'
    if bold:
        props += "<w:b/>"
    return f'<w:r><w:rPr>{props}</w:rPr><w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


def _paragraph(text: str, *, style: str = "Normal", align: str = "left",
               before: int = 0, after: int = 140, bold: bool = False,
               color: str = "263746", size: int = 22, page_break: bool = False) -> str:
    ppr = f'<w:pStyle w:val="{style}"/><w:spacing w:before="{before}" w:after="{after}" w:line="300" w:lineRule="auto"/><w:jc w:val="{align}"/>'
    if page_break:
        return f'<w:p><w:pPr>{ppr}</w:pPr><w:r><w:br w:type="page"/></w:r></w:p>'
    # Preserve simple Markdown emphasis in Word without interpreting raw markup.
    pieces = re.split(r'(\*\*.+?\*\*)', text)
    runs = "".join(_run(piece[2:-2] if piece.startswith("**") and piece.endswith("**") else piece,
                         bold=bold or (piece.startswith("**") and piece.endswith("**")),
                         color=color, size=size)
                  for piece in pieces if piece)
    return f'<w:p><w:pPr>{ppr}</w:pPr>{runs}</w:p>'


def _table(rows: list[list[str]]) -> str:
    if not rows:
        return ""
    column_count = max(len(row) for row in rows)
    width = max(1, 9360 // column_count)
    borders = '<w:tblBorders><w:top w:val="single" w:sz="5" w:color="B8C8D3"/><w:left w:val="single" w:sz="5" w:color="B8C8D3"/><w:bottom w:val="single" w:sz="5" w:color="B8C8D3"/><w:right w:val="single" w:sz="5" w:color="B8C8D3"/><w:insideH w:val="single" w:sz="4" w:color="D3DDE4"/><w:insideV w:val="single" w:sz="4" w:color="D3DDE4"/></w:tblBorders>'
    grid_cols = "".join(f'<w:gridCol w:w="{width}"/>' for _ in range(column_count))
    xml = f'<w:tbl><w:tblPr><w:tblW w:w="9360" w:type="dxa"/><w:tblLayout w:type="fixed"/>{borders}<w:tblCellMar><w:top w:w="100" w:type="dxa"/><w:left w:w="120" w:type="dxa"/><w:bottom w:w="100" w:type="dxa"/><w:right w:w="120" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>{grid_cols}</w:tblGrid>'
    for row_index, row in enumerate(rows):
        xml += "<w:tr>"
        if row_index == 0:
            xml += '<w:trPr><w:tblHeader/></w:trPr>'
        for cell_index in range(column_count):
            text = row[cell_index] if cell_index < len(row) else ""
            shading = '<w:shd w:fill="DCEAF2"/>' if row_index == 0 else ""
            xml += f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>{shading}</w:tcPr>{_paragraph(text, after=0, bold=row_index == 0, size=20)}</w:tc>'
        xml += "</w:tr>"
    return xml + "</w:tbl>"


def _markdown_body(content: str) -> tuple[str, str]:
    lines = [line.rstrip() for line in content.replace("\r\n", "\n").split("\n")]
    first = next((i for i, line in enumerate(lines) if line.strip()), None)
    if first is None:
        return "Documento de Jarvis", ""
    title_index = None
    title = "Documento de Jarvis"
    for line_index, line in enumerate(lines):
        match = re.match(r"^\s*#{1,6}\s+(.+)$", line.strip())
        if match:
            candidate = match.group(1).strip("* `")
            if candidate.lower() not in {"portada", "contenido", "índice"}:
                title_index = line_index
                title = candidate
                break
    if title_index is None:
        title_index = first
        title = re.sub(r"^#{1,6}\s*", "", lines[first].strip()).strip("* `")
        if len(title) > 160 or title.lower().startswith(("claro", "aquí tienes", "con gusto")):
            title_index = None
            title = "Documento de Jarvis"
    body_lines = lines[title_index + 1:] if title_index is not None else lines
    body = []
    index = 0
    while index < len(body_lines):
        line = body_lines[index].strip()
        if not line or re.fullmatch(r"[-*_]{3,}", line):
            index += 1
            continue
        if line.startswith("|") and "|" in line[1:]:
            source_rows = []
            while index < len(body_lines) and body_lines[index].strip().startswith("|"):
                cells = [cell.strip() for cell in body_lines[index].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
                    source_rows.append(cells)
                index += 1
            body.append(_table(source_rows))
            continue
        heading = re.match(r"^(#{1,6})\s+(.+)$", line)
        if heading:
            level = min(len(heading.group(1)), 3)
            heading_text = heading.group(2).strip("* `")
            if heading_text.lower() != "portada":
                sizes = {1: 30, 2: 26, 3: 23}
                body.append(_paragraph(heading_text, style=f"Heading{level}", before=240, after=100,
                                       bold=True, color="164B68", size=sizes[level]))
            index += 1
            continue
        bullet = re.match(r"^(?:[-*+]\s+|\d+[.)]\s+)(.+)$", line)
        if bullet:
            number = re.match(r"\d+", line)
            marker = "• " if number is None else f"{number.group(0)}. "
            body.append(_paragraph(marker + bullet.group(1), after=60))
            index += 1
            continue
        paragraph_lines = [line]
        index += 1
        while index < len(body_lines) and body_lines[index].strip() and not body_lines[index].lstrip().startswith(("#", "|", "- ", "* ", "+ ")):
            paragraph_lines.append(body_lines[index].strip())
            index += 1
        body.append(_paragraph(" ".join(paragraph_lines), after=160))
    return title or "Documento de Jarvis", "".join(body)


def _brand_text(brand: dict | None, key: str, limit: int = 160) -> str:
    if not isinstance(brand, dict):
        return ""
    value = brand.get(key)
    if not isinstance(value, str):
        return ""
    return re.sub(r"\s+", " ", value).strip()[:limit]


def build_docx(markdown: str, brand: dict | None = None) -> bytes:
    """Return a polished, editable .docx byte stream from Markdown text.

    `brand` es opcional: nombre de empresa, sector y moneda del perfil local.
    Solo se usa para la portada y el encabezado; nunca se inventan datos.
    """
    title, body = _markdown_body(markdown)
    safe_title = title[:160]
    company = _brand_text(brand, "company", 120)
    sector = _brand_text(brand, "sector", 120)
    cover_brand = ""
    if company:
        cover_brand += _paragraph(company, align="center", after=80, bold=True,
                                  color="123E58", size=26)
    if sector:
        cover_brand += _paragraph(sector, align="center", after=140,
                                  color="547080", size=18)
    document = (
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><w:body>'
        + _paragraph(safe_title, align="center", before=2200 if cover_brand else 2400,
                     after=180, bold=True, color="123E58", size=38)
        + cover_brand
        + _paragraph("INFORME PROFESIONAL", align="center", after=1500 if cover_brand else 1800,
                     color="2586A3", size=18)
        + _paragraph(f"Preparado el {date.today().strftime('%d/%m/%Y')}",
                     align="center", after=200, color="637887", size=20)
        + _paragraph("", page_break=True)
        + body
        + '<w:sectPr><w:headerReference w:type="default" r:id="rId2"/><w:footerReference w:type="default" r:id="rId3"/><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1260" w:right="1440" w:bottom="1260" w:left="1440" w:header="600" w:footer="600" w:gutter="0"/></w:sectPr>'
        + '</w:body></w:document>'
    )
    styles = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
              '<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Aptos" w:hAnsi="Aptos"/><w:lang w:val="es-MX"/></w:rPr></w:rPrDefault>'
              '<w:pPrDefault><w:pPr><w:spacing w:after="140" w:line="300" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
              '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
              + "".join(f'<w:style w:type="paragraph" w:styleId="Heading{i}"><w:name w:val="heading {i}"/><w:basedOn w:val="Normal"/><w:uiPriority w:val="{i}"/><w:qFormat/></w:style>' for i in range(1, 4))
              + '</w:styles>')
    header_name = escape((company or "JARVIS").upper()[:120])
    header = ('<w:hdr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
              '<w:p><w:pPr><w:pBdr><w:bottom w:val="single" w:sz="6" w:color="39A6BF" w:space="5"/></w:pBdr></w:pPr>'
              '<w:r><w:rPr><w:color w:val="547080"/><w:sz w:val="16"/></w:rPr><w:t>'
              + header_name + '  ·  INFORME</w:t></w:r></w:p></w:hdr>')
    footer = ('<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
              '<w:p><w:pPr><w:jc w:val="center"/></w:pPr><w:r><w:rPr><w:color w:val="71828C"/><w:sz w:val="16"/></w:rPr><w:t>Generado localmente  ·  Página </w:t></w:r>'
              '<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>')
    content_types = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                     '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                     '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                     '<Default Extension="xml" ContentType="application/xml"/>'
                     '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                     '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
                     '<Override PartName="/word/header1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"/>'
                     '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/></Types>')
    root_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                 '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                 '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
    doc_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
                '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/header" Target="header1.xml"/>'
                '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/></Relationships>')
    output = BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as package:
        package.writestr("[Content_Types].xml", content_types)
        package.writestr("_rels/.rels", root_rels)
        package.writestr("word/document.xml", document)
        package.writestr("word/styles.xml", styles)
        package.writestr("word/header1.xml", header)
        package.writestr("word/footer1.xml", footer)
        package.writestr("word/_rels/document.xml.rels", doc_rels)
    return output.getvalue()
