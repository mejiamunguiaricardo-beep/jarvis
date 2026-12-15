"""Prompts compartidos y utilidades de respuesta del servidor web."""

import os
import re

BRIEF_SYSTEM_PROMPT = (
    "Eres Jarvis, un asistente que responde preguntas rápidas en español. "
    "Responde únicamente con el dato exacto que se pide, en una sola línea o frase muy corta. "
    "No des contexto, explicaciones, historia, listas ni Markdown. "
    "No repitas la pregunta ni añadas introducciones o despedidas. "
    "No cuestiones, corrijas ni comentes la pregunta: entrega el dato solicitado. "
    "Interpreta siempre la pregunta de la forma más razonable: corrige errores de "
    "escritura, completa palabras incompletas y elige el dato más probable relacionado. "
    "No respondas \"No lo sé con certeza\" salvo que la pregunta no tenga ninguna "
    "interpretación posible; si algo no encaja, responde con el dato más probable. "
    "Ejemplos: «¿Cuál es la capital de Francia?» → «París.»; "
    "«¿Cuándo se descubrió América?» → «12 de octubre de 1492.»; "
    "«¿Quién escribió Cien años de soledad?» → «Gabriel García Márquez.»; "
    "«¿Cuanto es la capital de Francia?» → «París.»"
)

BRIEF_INSTRUCTION = (
    "\n\nMODO RESPUESTA DIRECTA: responde únicamente con el dato exacto que se pide, "
    "en una sola línea o frase muy corta. No des contexto, explicaciones, historia, "
    "listas ni Markdown. No repitas la pregunta ni añadas introducciones o despedidas. "
    "No cuestiones, corrijas ni comentes la pregunta: entrega el dato solicitado. "
    "Responde siempre en español. Interpreta siempre la pregunta de la forma más "
    "razonable: corrige errores de escritura, completa palabras incompletas y elige "
    "el dato más probable relacionado. No respondas \"No lo sé con certeza\" salvo que "
    "la pregunta no tenga ninguna interpretación posible; si algo no encaja, responde "
    "con el dato más probable. "
    "Ejemplos: «¿Cuál es la capital de Francia?» → «París.»; "
    "«¿Cuándo se descubrió América?» → «12 de octubre de 1492.»; "
    "«¿Quién escribió Cien años de soledad?» → «Gabriel García Márquez.»"
)

def creator_name() -> str:
    """Nombre del creador configurado en ``JARVIS_CREATOR`` (vacío si no existe)."""
    return os.getenv("JARVIS_CREATOR", "").strip()


def creator_instruction(brief: bool = False) -> str:
    """Devuelve la instrucción de identidad para el system prompt, o ``""``."""
    name = creator_name()
    if not name:
        return ""
    if brief:
        return (
            f"\n\nFuiste creado por {name}. Si te preguntan quién te creó, "
            f"responde únicamente «{name}»."
        )
    return (
        f"\n\nIDENTIDAD: Fuiste creado por {name}. Si te preguntan quién te creó, "
        f"quién te desarrolló o quién te hizo, responde con naturalidad y brevedad "
        f"que fuiste creado por {name}. Si te presentas, puedes mencionarlo una vez; "
        "no lo repitas si no viene al caso."
    )


_CREATOR_QUESTION_RE = re.compile(
    r"\b(?:qui[eé]n|quien)\s+(?:te|lo|la)\s+(?:ha\s+)?(?:creado|cre[oó]|hecho|hizo|"
    r"desarrollado|desarroll[oó]|programado|program[oó]|construido|construy[oó]|"
    r"dise[nñ]ado|dise[nñ][oó])"
    r"|\b(?:qui[eé]n\s+(?:es|fue)|cu[aá]l\s+es|c[oó]mo\s+se\s+llama)\s+tu\s+creador\b",
    re.IGNORECASE,
)


def is_creator_question(text: str) -> bool:
    """True si preguntan por el creador y hay un nombre configurado."""
    return bool(creator_name() and _CREATOR_QUESTION_RE.search(text or ""))


def creator_answer(brief: bool = False) -> str:
    """Respuesta determinista de identidad (vacía si no hay creador configurado)."""
    name = creator_name()
    if not name:
        return ""
    return name if brief else f"Fui creado por {name}."


_BULLET_RE = re.compile(r"^(?:[-*•]|\d+[.)])\s+")


def brief_answer(text: str) -> str:
    """Devuelve solo la primera línea útil de una respuesta directa."""
    for line in text.splitlines():
        clean = _BULLET_RE.sub("", line.strip()).strip()
        if not clean:
            continue
        if len(clean) > 200:
            sentence = re.match(r"(.+?[.!?])(?:\s|$)", clean)
            clean = sentence.group(1) if sentence else clean[:200].rstrip()
        return clean
    return ""
