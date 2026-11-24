"""ReqIF 1.2 (OMG *Requirements Interchange Format*, formal/16-07-01): lectura y escritura.

ReqIF es el formato estándar de intercambio entre herramientas de gestión de requisitos (IBM
DOORS / DOORS Next, Siemens Polarion, Jama Connect, PTC Codebeamer, Eclipse RMF…), así que es
la vía natural para cargar requisitos desde la «base de datos» corporativa sin integración
a medida: se exporta un módulo a .reqif/.reqifz y se importa aquí.

Correspondencia de atributos (en orden de preferencia). Se siguen los nombres recomendados
por la *ReqIF Implementation Guide* (ProSTEP iViP) y, para lo demás, un espacio de nombres
propio y explícito:

=====================  ==============================================================
Campo canónico         Atributo ReqIF (``LONG-NAME`` de la ATTRIBUTE-DEFINITION)
=====================  ==============================================================
id                     ``ReqIF.ForeignID`` (si falta: LONG-NAME o IDENTIFIER del objeto)
text                   ``ReqIF.Text`` (XHTML o cadena)
title                  ``ReqIF.Name`` o ``ReqIF.ChapterName``
type                   ``ReqIF.Category``
resto de ISO 29148     ``ISO29148.<Campo>``   p. ej. ``ISO29148.Priority``
parte formal (IR)      ``ReqExec.<Campo>``    p. ej. ``ReqExec.Pattern``, ``ReqExec.Goal``
otros atributos        se conservan con su LONG-NAME en ``attributes``
=====================  ==============================================================

Además se aceptan nombres habituales de DOORS (``Object Text``, ``Object Heading``…) y los alias
de la hoja de cálculo. Las relaciones ``SPEC-RELATION`` cuyo tipo contiene «deriv», «parent»
o «refine» se convierten en enlaces de trazabilidad hacia el padre.

La salida del escritor valida contra el XSD oficial de ReqIF (comprobado en desarrollo con
``lxml`` y el esquema publicado por la OMG; ver README).

Requisitos: RF-12
"""

from __future__ import annotations

import hashlib
import re
import zipfile
from collections.abc import Iterable, Iterator
from datetime import UTC, datetime
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape, quoteattr

from reqexec.canonical import (
    FORMAL_FIELDS,
    META_FIELDS,
    LinkKind,
    Priority,
    Provenance,
    RequirementRecord,
    RequirementType,
    Status,
    VerificationMethod,
    record_from_flat,
    record_to_flat,
)
from reqexec.model import Pattern
from reqexec.sources.base import SourceError, check_unique
from reqexec.sources.tabular import normalize_header

NS = "http://www.omg.org/spec/ReqIF/20110401/reqif.xsd"
XHTML_NS = "http://www.w3.org/1999/xhtml"
_R = f"{{{NS}}}"

#: LONG-NAME estándar o propio -> campo canónico.
_STANDARD = {
    "reqif.foreignid": "id",
    "reqif.text": "text",
    "reqif.name": "title",
    "reqif.chaptername": "title",
    "reqif.category": "type",
    "object text": "text",
    "object heading": "title",
    "absolute number": "id",
}
_TO_LONG_NAME = {"id": "ReqIF.ForeignID", "text": "ReqIF.Text", "title": "ReqIF.Name"}
_TO_LONG_NAME["type"] = "ReqIF.Category"


def _camel(field: str) -> str:
    return "".join(p.capitalize() for p in field.split("_"))


for _f in META_FIELDS:
    if _f not in ("title", "type", "parent"):
        _TO_LONG_NAME[_f] = f"ISO29148.{_camel(_f)}"
for _f in FORMAL_FIELDS:
    _TO_LONG_NAME[_f] = f"ReqExec.{_camel(_f)}"
_FROM_PREFIXED = {v.lower(): k for k, v in _TO_LONG_NAME.items()}

#: Campos que se exportan como enumeración ReqIF (las herramientas los muestran como listas).
ENUM_FIELDS: dict[str, list[str]] = {
    "type": [e.value for e in RequirementType],
    "priority": [e.value for e in Priority],
    "status": [e.value for e in Status],
    "verification_method": [e.value for e in VerificationMethod],
    "pattern": [e.value for e in Pattern],
}


def field_for(long_name: str) -> str:
    """Campo canónico para un LONG-NAME de atributo ReqIF."""
    key = long_name.strip().lower()
    if key in _STANDARD:
        return _STANDARD[key]
    if key in _FROM_PREFIXED:
        return _FROM_PREFIXED[key]
    return normalize_header(long_name)


# --- lectura --------------------------------------------------------------------------------


def _xhtml_text(node: ET.Element | None) -> str:
    """Texto plano de un fragmento XHTML (párrafos y saltos de línea respetados)."""
    if node is None:
        return ""
    parts: list[str] = []

    def walk(el: ET.Element) -> None:
        tag = el.tag.split("}")[-1]
        if tag in ("br",):
            parts.append("\n")
        if el.text:
            parts.append(el.text)
        for child in el:
            walk(child)
            if child.tail:
                parts.append(child.tail)
        if tag in ("p", "div", "li") and parts and not parts[-1].endswith("\n"):
            parts.append("\n")

    for child in node:
        walk(child)
    lines = (" ".join(line.split()) for line in "".join(parts).split("\n"))
    return "\n".join(line for line in lines if line)


def _ref(el: ET.Element, path: str) -> str:
    node = el.find(path)
    return (node.text or "").strip() if node is not None else ""


class ReqIFSource:
    """Origen ReqIF (``.reqif`` o ``.reqifz``). Lee todas las ``SPECIFICATION`` del fichero."""

    format = "reqif"

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def _root(self) -> ET.Element:
        try:
            if self.path.suffix.lower() == ".reqifz":
                with zipfile.ZipFile(self.path) as zf:
                    name = next((n for n in zf.namelist() if n.lower().endswith(".reqif")), None)
                    if name is None:
                        raise SourceError(f"{self.path}: el .reqifz no contiene ningún .reqif")
                    return ET.fromstring(zf.read(name))
            return ET.parse(self.path).getroot()
        except (ET.ParseError, OSError, zipfile.BadZipFile) as exc:
            raise SourceError(f"{self.path}: ReqIF ilegible ({exc})") from exc

    def records(self) -> Iterator[RequirementRecord]:
        root = self._root()
        if root.tag != f"{_R}REQ-IF":
            raise SourceError(f"{self.path}: el elemento raíz no es REQ-IF ({root.tag})")
        content = root.find(f"{_R}CORE-CONTENT/{_R}REQ-IF-CONTENT")
        if content is None:
            raise SourceError(f"{self.path}: falta CORE-CONTENT/REQ-IF-CONTENT")
        attr_names = {
            d.get("IDENTIFIER", ""): d.get("LONG-NAME") or d.get("IDENTIFIER") or ""
            for d in content.iter()
            if d.tag.startswith(f"{_R}ATTRIBUTE-DEFINITION-")
        }
        enum_names = {
            e.get("IDENTIFIER", ""): e.get("LONG-NAME", "") for e in content.iter(f"{_R}ENUM-VALUE")
        }
        rel_types = {
            t.get("IDENTIFIER", ""): (t.get("LONG-NAME") or "").lower()
            for t in content.iter(f"{_R}SPEC-RELATION-TYPE")
        }
        objects: dict[str, dict[str, str]] = {}
        for obj in content.iter(f"{_R}SPEC-OBJECT"):
            ident = obj.get("IDENTIFIER", "")
            values: dict[str, str] = {}
            for val in obj.findall(f"{_R}VALUES/*"):
                definition = val.find(f"{_R}DEFINITION/*")
                if definition is None:
                    continue
                name = attr_names.get((definition.text or "").strip(), "")
                kind = val.tag.removeprefix(f"{_R}ATTRIBUTE-VALUE-")
                if kind == "XHTML":
                    text = _xhtml_text(val.find(f"{_R}THE-VALUE"))
                elif kind == "ENUMERATION":
                    refs = val.findall(f"{_R}VALUES/{_R}ENUM-VALUE-REF")
                    text = "; ".join(enum_names.get((r.text or "").strip(), "") for r in refs)
                else:
                    text = val.get("THE-VALUE", "")
                values[field_for(name)] = text
            values.setdefault("id", obj.get("LONG-NAME") or ident)
            values["_identifier"] = ident
            objects[ident] = values
        parents: dict[str, list[str]] = {}
        for rel in content.iter(f"{_R}SPEC-RELATION"):
            kind = rel_types.get(_ref(rel, f"{_R}TYPE/{_R}SPEC-RELATION-TYPE-REF"), "")
            if any(k in kind for k in ("deriv", "parent", "refine")):
                src = _ref(rel, f"{_R}SOURCE/{_R}SPEC-OBJECT-REF")
                dst = _ref(rel, f"{_R}TARGET/{_R}SPEC-OBJECT-REF")
                if src in objects and dst in objects:
                    parents.setdefault(src, []).append(objects[dst]["id"])
        order = [
            _ref(h, f"{_R}OBJECT/{_R}SPEC-OBJECT-REF") for h in content.iter(f"{_R}SPEC-HIERARCHY")
        ]
        order += [k for k in objects if k not in order]
        records = []
        for ident in dict.fromkeys(order):
            found = objects.get(ident)
            if not found or not found.get("text"):
                continue  # títulos de capítulo u objetos sin enunciado
            values = dict(found)
            values.pop("_identifier")
            if ident in parents and not values.get("parent"):
                values["parent"] = "; ".join(parents[ident])
            prov = Provenance(format=self.format, uri=str(self.path), native_id=ident)
            try:
                records.append(record_from_flat(values, prov))
            except ValueError as exc:
                raise SourceError(f"{self.path}, objeto {ident}: {exc}") from exc
        return iter(check_unique(records, self.path))


# --- escritura ------------------------------------------------------------------------------


def _xml_id(*parts: str) -> str:
    """IDENTIFIER válido como ``xsd:ID`` (NCName) y estable para el mismo contenido."""
    raw = "-".join(parts)
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", raw)
    return f"_{safe}" if not re.match(r"[A-Za-z_]", safe) else safe


def write_reqif(
    path: Path,
    records: Iterable[RequirementRecord],
    title: str = "ReqExec requirements",
    timestamp: datetime | None = None,
) -> None:
    """Exporta a ReqIF 1.2. Con ``timestamp`` fijo, la salida es byte a byte reproducible."""
    records = list(records)
    when = (timestamp or datetime.now(UTC)).strftime("%Y-%m-%dT%H:%M:%SZ")
    lc = f'LAST-CHANGE="{when}"'
    flats = [record_to_flat(r) for r in records]
    fields = ["id", "text", *META_FIELDS, *FORMAL_FIELDS]
    fields = [f for f in fields if f != "parent"]  # el padre va como SPEC-RELATION
    extra = sorted({k for fl in flats for k in fl if k not in fields and k != "parent"})
    long_names = {f: _TO_LONG_NAME[f] for f in fields} | {k: k for k in extra}
    digest = hashlib.sha256("|".join(r.id for r in records).encode()).hexdigest()[:12]

    out: list[str] = ['<?xml version="1.0" encoding="UTF-8"?>']
    out.append(f'<REQ-IF xmlns="{NS}" xmlns:xhtml="{XHTML_NS}">')
    out.append(
        f'<THE-HEADER><REQ-IF-HEADER IDENTIFIER="_header-{digest}">'
        f"<CREATION-TIME>{when}</CREATION-TIME><REQ-IF-TOOL-ID>reqexec</REQ-IF-TOOL-ID>"
        "<REQ-IF-VERSION>1.0</REQ-IF-VERSION><SOURCE-TOOL-ID>ReqExec</SOURCE-TOOL-ID>"
        f"<TITLE>{escape(title)}</TITLE></REQ-IF-HEADER></THE-HEADER>"
    )
    out.append("<CORE-CONTENT><REQ-IF-CONTENT><DATATYPES>")
    out.append(
        f'<DATATYPE-DEFINITION-STRING IDENTIFIER="_dt-string" LONG-NAME="T_String" '
        f'MAX-LENGTH="32000" {lc}/>'
    )
    out.append(f'<DATATYPE-DEFINITION-XHTML IDENTIFIER="_dt-xhtml" LONG-NAME="T_XHTML" {lc}/>')
    for field, values in ENUM_FIELDS.items():
        out.append(
            f'<DATATYPE-DEFINITION-ENUMERATION IDENTIFIER="_dt-{field}" '
            f'LONG-NAME="T_{_camel(field)}" {lc}><SPECIFIED-VALUES>'
        )
        for i, value in enumerate(values):
            out.append(
                f'<ENUM-VALUE IDENTIFIER="_ev-{field}-{value}" LONG-NAME="{value}" {lc}>'
                f'<PROPERTIES><EMBEDDED-VALUE KEY="{i}" OTHER-CONTENT=""/></PROPERTIES>'
                "</ENUM-VALUE>"
            )
        out.append("</SPECIFIED-VALUES></DATATYPE-DEFINITION-ENUMERATION>")
    out.append("</DATATYPES><SPEC-TYPES>")
    out.append(
        f'<SPEC-OBJECT-TYPE IDENTIFIER="_type-requirement" LONG-NAME="Requirement" {lc}>'
        "<SPEC-ATTRIBUTES>"
    )
    for field in fields + extra:
        ad = _xml_id("_ad", field)
        name = quoteattr(long_names[field])
        if field == "text":
            out.append(
                f'<ATTRIBUTE-DEFINITION-XHTML IDENTIFIER="{ad}" LONG-NAME={name} {lc}>'
                "<TYPE><DATATYPE-DEFINITION-XHTML-REF>_dt-xhtml"
                "</DATATYPE-DEFINITION-XHTML-REF></TYPE></ATTRIBUTE-DEFINITION-XHTML>"
            )
        elif field in ENUM_FIELDS:
            out.append(
                f'<ATTRIBUTE-DEFINITION-ENUMERATION IDENTIFIER="{ad}" LONG-NAME={name} '
                f'MULTI-VALUED="false" {lc}><TYPE><DATATYPE-DEFINITION-ENUMERATION-REF>'
                f"_dt-{field}</DATATYPE-DEFINITION-ENUMERATION-REF></TYPE>"
                "</ATTRIBUTE-DEFINITION-ENUMERATION>"
            )
        else:
            out.append(
                f'<ATTRIBUTE-DEFINITION-STRING IDENTIFIER="{ad}" LONG-NAME={name} {lc}>'
                "<TYPE><DATATYPE-DEFINITION-STRING-REF>_dt-string"
                "</DATATYPE-DEFINITION-STRING-REF></TYPE></ATTRIBUTE-DEFINITION-STRING>"
            )
    out.append("</SPEC-ATTRIBUTES></SPEC-OBJECT-TYPE>")
    out.append(f'<SPECIFICATION-TYPE IDENTIFIER="_type-spec" LONG-NAME="Specification" {lc}/>')
    out.append(f'<SPEC-RELATION-TYPE IDENTIFIER="_type-derives" LONG-NAME="DerivesFrom" {lc}/>')
    out.append(f'<SPEC-RELATION-TYPE IDENTIFIER="_type-constrains" LONG-NAME="Constrains" {lc}/>')
    out.append("</SPEC-TYPES><SPEC-OBJECTS>")
    for flat in flats:
        oid = _xml_id("_so", flat["id"])
        out.append(
            f'<SPEC-OBJECT IDENTIFIER="{oid}" LONG-NAME={quoteattr(flat["id"])} {lc}>'
            "<TYPE><SPEC-OBJECT-TYPE-REF>_type-requirement</SPEC-OBJECT-TYPE-REF></TYPE>"
            "<VALUES>"
        )
        for field in fields + extra:
            value = flat.get(field, "")
            if not value:
                continue
            ad = _xml_id("_ad", field)
            if field == "text":
                body = "".join(f"<xhtml:p>{escape(line)}</xhtml:p>" for line in value.split("\n"))
                out.append(
                    "<ATTRIBUTE-VALUE-XHTML><DEFINITION><ATTRIBUTE-DEFINITION-XHTML-REF>"
                    f"{ad}</ATTRIBUTE-DEFINITION-XHTML-REF></DEFINITION><THE-VALUE>"
                    f"<xhtml:div>{body}</xhtml:div></THE-VALUE></ATTRIBUTE-VALUE-XHTML>"
                )
            elif field in ENUM_FIELDS:
                out.append(
                    "<ATTRIBUTE-VALUE-ENUMERATION><DEFINITION>"
                    f"<ATTRIBUTE-DEFINITION-ENUMERATION-REF>{ad}"
                    "</ATTRIBUTE-DEFINITION-ENUMERATION-REF></DEFINITION><VALUES>"
                    f"<ENUM-VALUE-REF>_ev-{field}-{value}</ENUM-VALUE-REF></VALUES>"
                    "</ATTRIBUTE-VALUE-ENUMERATION>"
                )
            else:
                out.append(
                    f"<ATTRIBUTE-VALUE-STRING THE-VALUE={quoteattr(value)}><DEFINITION>"
                    f"<ATTRIBUTE-DEFINITION-STRING-REF>{ad}"
                    "</ATTRIBUTE-DEFINITION-STRING-REF></DEFINITION>"
                    "</ATTRIBUTE-VALUE-STRING>"
                )
        out.append("</VALUES></SPEC-OBJECT>")
    out.append("</SPEC-OBJECTS><SPEC-RELATIONS>")
    known = {r.id for r in records}
    for rec in records:
        for link in rec.links:
            if link.target not in known or link.kind == LinkKind.REFINES:
                continue
            rtype = "_type-derives" if link.kind == LinkKind.DERIVES_FROM else "_type-constrains"
            rid = _xml_id("_rel", rec.id, link.kind.value, link.target)
            out.append(
                f'<SPEC-RELATION IDENTIFIER="{rid}" {lc}><TYPE><SPEC-RELATION-TYPE-REF>'
                f"{rtype}</SPEC-RELATION-TYPE-REF></TYPE><SOURCE><SPEC-OBJECT-REF>"
                f"{_xml_id('_so', rec.id)}</SPEC-OBJECT-REF></SOURCE><TARGET>"
                f"<SPEC-OBJECT-REF>{_xml_id('_so', link.target)}</SPEC-OBJECT-REF>"
                "</TARGET></SPEC-RELATION>"
            )
    out.append("</SPEC-RELATIONS><SPECIFICATIONS>")
    out.append(
        f'<SPECIFICATION IDENTIFIER="_spec-{digest}" LONG-NAME={quoteattr(title)} {lc}>'
        "<TYPE><SPECIFICATION-TYPE-REF>_type-spec</SPECIFICATION-TYPE-REF></TYPE>"
        "<CHILDREN>"
    )
    for rec in records:
        out.append(
            f'<SPEC-HIERARCHY IDENTIFIER="{_xml_id("_sh", rec.id)}" {lc}><OBJECT>'
            f"<SPEC-OBJECT-REF>{_xml_id('_so', rec.id)}</SPEC-OBJECT-REF></OBJECT>"
            "</SPEC-HIERARCHY>"
        )
    out.append("</CHILDREN></SPECIFICATION></SPECIFICATIONS>")
    out.append("</REQ-IF-CONTENT></CORE-CONTENT></REQ-IF>")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
