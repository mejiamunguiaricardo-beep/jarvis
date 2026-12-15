"""Plantillas administrativas y contexto de empresa para Jarvis.

Las plantillas no generan texto por sí solas: preparan una petición estructurada
para que el modelo la complete. Así el usuario revisa y adapta los datos antes
de convertir el resultado en Word o PDF.
"""
from __future__ import annotations

BRAND_FIELDS = ("company", "sector", "position", "currency")

_COMMON_NOTE = (
    "Usa el nombre, sector, puesto y moneda que aparecen en mi perfil si están "
    "disponibles. No inventes datos fiscales, cifras, fechas ni nombres: si falta "
    "algo imprescindible, pídelo o marca [dato pendiente]."
)

BUSINESS_TEMPLATES = (
    {
        "id": "cotizacion",
        "name": "Cotización",
        "description": "Precio y condiciones para un cliente",
        "prompt": (
            "Redacta una cotización profesional en Markdown para un cliente.\n\n"
            "Datos disponibles:\n"
            "- Cliente: [nombre o empresa]\n"
            "- Producto o servicio: [descripción]\n"
            "- Cantidad: [cantidad]\n"
            "- Precio unitario: [precio]\n"
            "- Vigencia: [días]\n"
            "- Condiciones de pago y entrega: [condiciones]\n\n"
            "Estructura: datos del emisor, datos del cliente, tabla de conceptos "
            "(cantidad, descripción, precio unitario, importe), subtotal, impuestos, "
            "total, vigencia, condiciones y observaciones. " + _COMMON_NOTE
        ),
    },
    {
        "id": "minuta",
        "name": "Minuta de reunión",
        "description": "Acuerdos, responsables y fechas",
        "prompt": (
            "Redacta una minuta de reunión profesional en Markdown.\n\n"
            "Datos disponibles:\n"
            "- Fecha y hora: [fecha y hora]\n"
            "- Lugar o videollamada: [lugar]\n"
            "- Asistentes: [nombres y puestos]\n"
            "- Objetivo: [objetivo]\n"
            "- Temas tratados: [temas]\n"
            "- Acuerdos: [acuerdos]\n\n"
            "Estructura: encabezado, asistentes, objetivo, temas tratados, tabla de "
            "acuerdos con responsable y fecha compromiso, pendientes y fecha de la "
            "próxima reunión. " + _COMMON_NOTE
        ),
    },
    {
        "id": "informe",
        "name": "Informe ejecutivo",
        "description": "Hallazgos, riesgos y recomendaciones",
        "prompt": (
            "Redacta un informe ejecutivo en Markdown para la dirección de una empresa.\n\n"
            "Contexto: [área, periodo y objetivo del informe]\n"
            "Datos o cifras disponibles: [datos]\n\n"
            "Estructura: resumen ejecutivo de máximo 8 líneas, contexto, hallazgos, "
            "indicadores en tabla, riesgos, recomendaciones priorizadas y próximos pasos "
            "con responsable y plazo. " + _COMMON_NOTE
        ),
    },
    {
        "id": "proveedores",
        "name": "Comparativa de proveedores",
        "description": "Criterios, tabla y recomendación",
        "prompt": (
            "Elabora una comparativa de proveedores en Markdown.\n\n"
            "Proveedores: [proveedor A], [proveedor B], [proveedor C]\n"
            "Producto o servicio: [descripción]\n"
            "Criterios y datos disponibles: [precio, plazo, calidad, garantía, condiciones]\n\n"
            "Estructura: criterios ponderados, tabla comparativa, ventajas y riesgos de "
            "cada opción, recomendación justificada y condiciones a negociar. "
            + _COMMON_NOTE
        ),
    },
    {
        "id": "foda",
        "name": "Análisis FODA",
        "description": "Diagnóstico y acciones prioritarias",
        "prompt": (
            "Elabora un análisis FODA en Markdown para [empresa o área].\n\n"
            "Contexto: [sector, tamaño, mercado y situación actual]\n"
            "Datos disponibles: [datos]\n\n"
            "Estructura: matriz FODA en tabla, estrategias cruzadas (FO, FA, DO, DA) y "
            "tres acciones prioritarias con impacto, esfuerzo y responsable sugerido. "
            + _COMMON_NOTE
        ),
    },
    {
        "id": "correo",
        "name": "Correo profesional",
        "description": "Mensaje breve y claro",
        "prompt": (
            "Redacta un correo profesional en español y entrega el resultado en Markdown.\n\n"
            "Destinatario: [nombre y relación]\n"
            "Motivo: [motivo del correo]\n"
            "Petición o información: [detalle]\n"
            "Plazo: [fecha]\n"
            "Tono: [formal, cordial, firme]\n\n"
            "Incluye asunto, saludo, contexto breve, petición concreta, plazo y cierre. "
            "No inventes compromisos ni datos. " + _COMMON_NOTE
        ),
    },
    {
        "id": "contrato",
        "name": "Resumen de contrato",
        "description": "Obligaciones, plazos y riesgos",
        "prompt": (
            "Resume el siguiente contrato en Markdown. Pega el texto después de este mensaje.\n\n"
            "Estructura: partes, objeto, obligaciones de cada parte, plazos, pagos, "
            "terminación, confidencialidad, riesgos y puntos a revisar. Aclara al final "
            "que este resumen es informativo y no sustituye la revisión de un abogado. "
            "No inventes cláusulas que no aparezcan en el texto."
        ),
    },
)

_TEMPLATES_BY_ID = {template["id"]: template for template in BUSINESS_TEMPLATES}


def list_templates() -> list[dict]:
    """Devuelve una copia de las plantillas disponibles."""
    return [dict(template) for template in BUSINESS_TEMPLATES]


def template_by_id(template_id: str) -> dict | None:
    template = _TEMPLATES_BY_ID.get(str(template_id or "").strip().lower())
    return dict(template) if template else None


def brand_from_profile(profile: dict | None) -> dict[str, str]:
    """Extrae solo los campos de empresa que se pueden mostrar en documentos."""
    if not isinstance(profile, dict):
        return {}
    brand = {}
    for key in BRAND_FIELDS:
        value = profile.get(key)
        if isinstance(value, str) and value.strip():
            brand[key] = value.strip()[:160]
    return brand


def brand_label(brand: dict | None) -> str:
    """Etiqueta breve «Empresa · Sector» para encabezados."""
    if not isinstance(brand, dict):
        return ""
    company = (brand.get("company") or "").strip()
    sector = (brand.get("sector") or "").strip()
    if company and sector:
        return f"{company} · {sector}"
    return company or sector
