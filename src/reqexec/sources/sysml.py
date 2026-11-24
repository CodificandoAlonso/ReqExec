"""SysML v2 textual (OMG SysML 2.0 / KerML 1.0): lectura y escritura de requisitos.

SysML v2 es el estándar de modelado de sistemas de la OMG (adopción final en 2025) y el destino
natural de los requisitos en una organización que hace MBSE. Un requisito es un
``requirement`` (uso) o un ``requirement def`` (definición); su identificador va en el
*short name* (``<'REQ-OP-001'>``, que SysML v2 expone como ``reqId``) y su enunciado en el
comentario ``doc``. Los atributos de ISO/IEC/IEEE 29148 y la parte formal de ReqExec se
guardan como *metadata* tipada con dos ``metadata def`` publicadas en
``data/sysml/ReqExecLibrary.sysml``::

    requirement <'REQ-OP-001'> REQ_OP_001 {
        doc /* El robot tiene que poder llevar la pieza P1 de S1 a S2 ... */
        @ISO29148 { status = "APPROVED"; verificationMethod = "ANALYSIS"; }
        @ReqExecIR { pattern = "CAPABILITY"; goal = "part_location(p1) = s2; inspected(p1)"; }
    }

Decisión: **no** se implementa un analizador completo de SysML v2 (la gramática KerML/SysML
tiene cientos de producciones). El lector reconoce el subconjunto que usan los requisitos
(paquetes, ``requirement``/``requirement def``, ``doc``, ``subject``, metadatos ``@X {...}`` o
``metadata X {...}`` y requisitos anidados) e ignora con seguridad todo lo demás, saltando
bloques equilibrados. Para validar los ficheros generados contra la gramática completa, se
recomienda la *Pilot Implementation* de la OMG en la CI (ver README).

Requisitos: RF-11, RF-14
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path

from reqexec.canonical import (
    FORMAL_FIELDS,
    META_FIELDS,
    Provenance,
    RequirementRecord,
    record_from_flat,
    record_to_flat,
)
from reqexec.sources.base import SourceError, check_unique

#: Campo canónico -> nombre del atributo en los ``metadata def`` (camelCase de SysML).
SYSML_NAMES: dict[str, str] = {
    f: (f.split("_")[0] + "".join(p.capitalize() for p in f.split("_")[1:]))
    for f in [*META_FIELDS, *FORMAL_FIELDS]
}
SYSML_NAMES["type"] = "reqType"  # 'type' es palabra reservada en KerML
FROM_SYSML = {v: k for k, v in SYSML_NAMES.items()}
META_ISO = "ISO29148"
META_IR = "ReqExecIR"

# --- léxico ---------------------------------------------------------------------------------

_TOKEN = re.compile(
    r"""
    (?P<ws>\s+)
  | (?P<note>//\*.*?\*/|//[^\n]*)
  | (?P<block>/\*.*?\*/)
  | (?P<string>"(?:\\.|[^"\\])*")
  | (?P<qname>'(?:\\.|[^'\\])*')
  | (?P<number>\d+(?:\.\d+)?)
  | (?P<name>[A-Za-z_][A-Za-z0-9_]*)
  | (?P<sym>::>|:>>|::|:>|==|[{}();<>=:@,.\[\]#~*+\-/!?|&$%^])
    """,
    re.VERBOSE | re.DOTALL,
)


@dataclass
class Token:
    kind: str
    value: str
    line: int


def tokenize(text: str) -> list[Token]:
    tokens: list[Token] = []
    pos, line = 0, 1
    while pos < len(text):
        match = _TOKEN.match(text, pos)
        if not match:
            raise SourceError(f"línea {line}: carácter inesperado {text[pos]!r}")
        kind = match.lastgroup or ""
        value = match.group(0)
        if kind == "block":
            prev = tokens[-1] if tokens else None
            kind = "doc" if prev and prev.kind == "name" and prev.value == "doc" else "comment"
            value = _comment_body(value)
        if kind not in ("ws", "note", "comment"):
            if kind == "string":
                value = _unescape(value[1:-1])
            elif kind == "qname":
                value = value[1:-1].replace("\\'", "'")
            tokens.append(Token(kind, value, line))
        line += match.group(0).count("\n")
        pos = match.end()
    return tokens


_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "b": "\b", "f": "\f"}


def _unescape(body: str) -> str:
    """Secuencias de escape de las cadenas KerML (``\\"``, ``\\n``, ``\\\\``…)."""
    return re.sub(r"\\(.)", lambda m: _ESCAPES.get(m.group(1), m.group(1)), body)


def _comment_body(raw: str) -> str:
    """Texto de un ``/* ... */`` sin los asteriscos de margen (como hace la especificación)."""
    lines = raw[2:-2].split("\n")
    cleaned = [re.sub(r"^\s*\*\s?", "", ln) if i else ln for i, ln in enumerate(lines)]
    return "\n".join(cleaned).strip()


# --- análisis sintáctico (subconjunto) ------------------------------------------------------


@dataclass
class _Req:
    short: str | None
    name: str | None
    kind: str  # "requirement" o "requirement def"
    line: int
    package: str
    parent: str | None = None
    doc: str = ""
    values: dict[str, str] = field(default_factory=dict)


class _Parser:
    def __init__(self, tokens: list[Token]):
        self.t = tokens
        self.i = 0
        self.found: list[_Req] = []

    def peek(self, k: int = 0) -> Token | None:
        j = self.i + k
        return self.t[j] if j < len(self.t) else None

    def is_(self, value: str, k: int = 0) -> bool:
        tok = self.peek(k)
        return tok is not None and tok.value == value and tok.kind in ("name", "sym")

    def skip_block(self) -> None:
        """Avanza hasta después del ``}`` que cierra el ``{`` actual."""
        depth = 0
        while self.i < len(self.t):
            tok = self.t[self.i]
            self.i += 1
            if tok.kind == "sym" and tok.value == "{":
                depth += 1
            elif tok.kind == "sym" and tok.value == "}":
                depth -= 1
                if depth == 0:
                    return

    def body(self, package: str, owner: _Req | None) -> None:
        """Recorre el cuerpo hasta ``}`` (o el final) buscando requisitos y metadatos."""
        while self.i < len(self.t):
            tok = self.t[self.i]
            if tok.kind == "sym" and tok.value == "}":
                self.i += 1
                return
            if tok.kind == "name" and tok.value == "package":
                self.i += 1
                name = self._name_until("{;")
                if self.is_("{"):
                    self.i += 1
                    self.body(f"{package}::{name}" if package else name, None)
                continue
            if tok.kind == "name" and tok.value == "requirement":
                self._requirement(package, owner)
                continue
            if owner is not None and tok.kind == "name" and tok.value == "doc":
                nxt = self.peek(1)
                if nxt is not None and nxt.kind == "doc":
                    owner.doc = owner.doc or nxt.value
                    self.i += 2
                    continue
            if owner is not None and (
                (tok.kind == "sym" and tok.value == "@")
                or (tok.kind == "name" and tok.value == "metadata" and not self.is_("def", 1))
            ):
                self._metadata(owner)
                continue
            if owner is not None and tok.kind == "name" and tok.value == "subject":
                self.i += 1
                subject = self._name_until(";{")
                owner.values.setdefault("subject", subject)
                if self.is_("{"):
                    self.skip_block()
                continue
            if tok.kind == "sym" and tok.value == "{":
                self.i += 1
                self.body(package, owner)  # bloque anónimo o de otro elemento
                continue
            self.i += 1

    def _name_until(self, stops: str) -> str:
        """Primer nombre de la declaración; consume hasta (sin incluir) un carácter de parada."""
        name = ""
        while self.i < len(self.t) and not (
            self.t[self.i].kind == "sym" and self.t[self.i].value in stops
        ):
            tok = self.t[self.i]
            if not name and tok.kind in ("name", "qname"):
                name = tok.value
            self.i += 1
        return name

    def _requirement(self, package: str, owner: _Req | None) -> None:
        start = self.t[self.i]
        self.i += 1
        kind = "requirement"
        if self.is_("def"):
            kind = "requirement def"
            self.i += 1
        short = name = None
        typed = False
        while self.i < len(self.t) and not (self.is_("{") or self.is_(";")):
            tok = self.t[self.i]
            if tok.kind == "sym" and tok.value == "<" and short is None:
                short = self.t[self.i + 1].value
                self.i += 3  # < nombre >
                continue
            if tok.kind == "sym" and tok.value in (":", ":>", ":>>", "::>"):
                typed = True
            elif tok.kind in ("name", "qname") and name is None and not typed:
                name = tok.value
            self.i += 1
        req = _Req(
            short, name, kind, start.line, package, owner.short or owner.name if owner else None
        )
        if self.is_("{"):
            self.i += 1
            self.body(package, req)
        else:
            self.i += 1
        self.found.append(req)

    def _metadata(self, owner: _Req) -> None:
        self.i += 1  # '@' o 'metadata'
        meta = self._name_until("{;")
        meta = meta.split("::")[-1]
        if not self.is_("{"):
            self.i += 1
            return
        self.i += 1
        while self.i < len(self.t) and not self.is_("}"):
            # [ref] [:>> | redefines] nombre = valor ;
            while self.is_("ref") or self.is_(":>>") or self.is_("redefines"):
                self.i += 1
            key_tok = self.peek()
            if key_tok and key_tok.kind == "name" and self.is_("=", 1):
                value_tok = self.peek(2)
                if value_tok is not None:
                    owner.values[f"{meta}.{key_tok.value}"] = value_tok.value
                self.i += 3
                continue
            if self.is_("{"):
                self.skip_block()
                continue
            self.i += 1
        self.i += 1  # '}'


def parse_sysml(text: str) -> list[_Req]:
    parser = _Parser(tokenize(text))
    parser.body("", None)
    found = sorted(parser.found, key=lambda r: r.line)
    return found


class SysmlTextSource:
    """Origen ``.sysml`` (uno o varios ficheros): un registro por ``requirement`` con ``doc``."""

    format = "sysml"

    def __init__(self, *paths: str | Path):
        self.paths = [Path(p) for p in paths]

    def records(self) -> Iterator[RequirementRecord]:
        records = []
        for path in self.paths:
            try:
                text = path.read_text(encoding="utf-8")
            except OSError as exc:
                raise SourceError(f"{path}: {exc}") from exc
            try:
                found = parse_sysml(text)
            except SourceError as exc:
                raise SourceError(f"{path}: {exc}") from exc
            for req in found:
                if not req.doc:
                    continue  # definiciones abstractas o requisitos sin enunciado
                ident = req.short or req.name
                flat: dict[str, str] = {"id": ident or "", "text": req.doc}
                for key, value in req.values.items():
                    meta, _, attr = key.partition(".")
                    if meta in (META_ISO, META_IR) and attr in FROM_SYSML:
                        flat[FROM_SYSML[attr]] = value
                    else:
                        flat[key] = value
                if req.parent and not flat.get("parent"):
                    flat["parent"] = req.parent
                if req.name and req.short and req.name != _sysml_name(req.short):
                    # nombre de modelo distinto del derivado del id: se conserva
                    flat.setdefault("sysml_name", req.name)
                prov = Provenance(
                    format=self.format,
                    uri=str(path),
                    native_id=f"{req.package}::{req.name or ident}".lstrip(":"),
                )
                try:
                    records.append(record_from_flat(flat, prov))
                except ValueError as exc:
                    raise SourceError(f"{path}, línea {req.line}: {exc}") from exc
        return iter(check_unique(records, ", ".join(map(str, self.paths))))


# --- escritura ------------------------------------------------------------------------------


def _sysml_name(ident: str) -> str:
    name = re.sub(r"\W", "_", ident)
    return name if re.match(r"[A-Za-z_]", name) else f"_{name}"


def _string(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def to_sysml(records: Iterable[RequirementRecord], package: str = "Requirements") -> str:
    """Genera un paquete SysML v2 textual con un ``requirement`` por registro."""
    out = [
        "// Generado por reqexec. SysML v2 (OMG), notación textual.",
        "// Metadatos tipados en ReqExecLibrary.sysml (data/sysml/).",
        f"package {_sysml_name(package)} {{",
        "    private import ReqExecLibrary::*;",
        "",
    ]
    for rec in records:
        flat = record_to_flat(rec)
        doc = rec.text.replace("*/", "* /")
        out.append(f"    requirement <'{rec.id}'> {_sysml_name(rec.id)} {{")
        doc_lines = doc.split("\n")
        if len(doc_lines) == 1:
            out.append(f"        doc /* {doc} */")
        else:
            out.append("        doc")
            out.append("        /*")
            out += [f"         * {ln}" for ln in doc_lines]
            out.append("         */")
        for meta, fields in ((META_ISO, META_FIELDS), (META_IR, FORMAL_FIELDS)):
            items = [(SYSML_NAMES[f], flat[f]) for f in fields if flat.get(f)]
            if not items:
                continue
            out.append(f"        @{meta} {{")
            for key, value in items:
                literal = value if key == "maxSteps" else _string(value)
                out.append(f"            {key} = {literal};")
            out.append("        }")
        out.append("    }")
        out.append("")
    out.append("}")
    return "\n".join(out) + "\n"


def write_sysml(
    path: Path, records: Iterable[RequirementRecord], package: str | None = None
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(to_sysml(records, package or path.stem), encoding="utf-8")


LIBRARY = """\
// Biblioteca de metadatos de ReqExec para SysML v2 (OMG).
// ISO29148: atributos de requisito de ISO/IEC/IEEE 29148:2018.
// ReqExecIR: parte formal verificable por planificación (IR de ReqExec).
package ReqExecLibrary {
    private import ScalarValues::*;

    metadata def ISO29148 {
        doc /* Atributos de requisito según ISO/IEC/IEEE 29148:2018. */
%s
    }

    metadata def ReqExecIR {
        doc /* Representación intermedia verificable (patrón + condiciones), ver reqexec.model. */
%s
    }
}
"""


def library_text() -> str:
    def attrs(fields: list[str]) -> str:
        return "\n".join(
            f"        attribute {SYSML_NAMES[f]} : {'Integer' if f == 'max_steps' else 'String'};"
            for f in fields
        )

    return LIBRARY % (attrs(META_FIELDS), attrs(FORMAL_FIELDS))
