"""Notación compacta de condiciones, común a todos los formatos (Excel, CSV, ReqIF, SysML v2).

Una celda de Excel o un atributo ReqIF no pueden contener JSON cómodamente, así que la parte
formal de un requisito (``goal``, ``forbidden``, ``invariant``) se escribe en una notación
textual mínima, legible por una persona e inequívoca para la máquina:

    part_location(p1) = s2; inspected(p1)          ->  dos condiciones (conjunción)
    position = z1 and not inspected(p1)            ->  ``and`` equivale a ``;``
    battery >= 60                                  ->  invariante numérica (STATE_INVARIANT)

Gramática (EBNF)::

    conditions := condition { (";" | "and" | salto de línea) condition }
    condition  := ["not"] variable ["(" object ")"] [("=" | "==") value]
    value      := "true" | "false" | object
    invariant  := variable ("<=" | ">=" | "<" | ">") entero ["%"]

Sin valor explícito, la condición booleana vale ``true``; con ``not`` vale ``false``. El
formateo es canónico (misma IR -> mismo texto), de modo que las exportaciones son estables y
se pueden comparar con ``diff`` en revisiones de configuración.

Requisitos: RF-14
"""

from __future__ import annotations

import re

from reqexec.model import Condition, Invariant

_IDENT = r"[A-Za-z_][\w\-.]*"
_COND = re.compile(
    rf"^(?P<neg>not\s+)?(?P<var>{_IDENT})\s*(?:\(\s*(?P<of>{_IDENT}|\*)?\s*\))?"
    rf"\s*(?:={{1,2}}\s*(?P<value>{_IDENT}))?$",
    re.IGNORECASE,
)
_INV = re.compile(rf"^(?P<var>{_IDENT})\s*(?P<op>>=|<=|>|<)\s*(?P<value>\d+)\s*%?$")
_SPLIT = re.compile(r";|\n|\s+and\s+", re.IGNORECASE)


class NotationError(ValueError):
    """El texto no sigue la notación de condiciones."""


def parse_conditions(text: str | None) -> list[Condition]:
    """Convierte ``"part_location(p1) = s2; inspected(p1)"`` en una lista de ``Condition``."""
    if not text or not text.strip():
        return []
    conditions = []
    for chunk in _SPLIT.split(text):
        chunk = chunk.strip()
        if not chunk:
            continue
        match = _COND.match(chunk)
        if not match:
            raise NotationError(f"condición mal formada: {chunk!r}")
        raw = match.group("value")
        value: str | bool
        if raw is None:
            value = True
        elif raw.lower() in ("true", "false"):
            value = raw.lower() == "true"
        else:
            value = raw
        if match.group("neg"):
            if not isinstance(value, bool):
                raise NotationError(f"'not' solo se aplica a condiciones booleanas: {chunk!r}")
            value = not value
        conditions.append(Condition(variable=match.group("var"), of=match.group("of"), value=value))
    return conditions


def format_conditions(conditions: list[Condition]) -> str:
    """Inversa de :func:`parse_conditions`, con forma canónica."""
    parts = []
    for c in conditions:
        head = f"{c.variable}({c.of})" if c.of else c.variable
        if c.value is True:
            parts.append(head)
        elif c.value is False:
            parts.append(f"not {head}")
        else:
            parts.append(f"{head} = {c.value}")
    return "; ".join(parts)


def parse_invariant(text: str | None) -> Invariant | None:
    """Convierte ``"battery >= 60"`` (o ``"battery >= 60 %"``) en un ``Invariant``."""
    if not text or not text.strip():
        return None
    match = _INV.match(text.strip())
    if not match:
        raise NotationError(f"invariante mal formada: {text!r} (esperado p. ej. 'battery >= 20')")
    return Invariant(
        variable=match.group("var"),
        op=match.group("op"),  # type: ignore[arg-type]  # validado por la regex
        value=int(match.group("value")),
    )


def format_invariant(inv: Invariant | None) -> str:
    return f"{inv.variable} {inv.op} {inv.value}" if inv else ""
