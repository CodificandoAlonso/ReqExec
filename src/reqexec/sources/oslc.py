"""Repositorio OSLC RM 2.0 (*Open Services for Lifecycle Collaboration – Requirements Mgmt*).

OSLC RM es el estándar OASIS para exponer requisitos de herramientas de gestión (IBM DOORS
Next, Polarion con su adaptador OSLC, Jama, Codebeamer…) como recursos RDF enlazables. Aquí se
implementa el *Query Capability* de OSLC Core 2.0: ``GET {query_base}?oslc.where=...`` con
``Accept: application/rdf+xml`` y ``OSLC-Core-Version: 2.0``, siguiendo ``oslc:nextPage``.

Correspondencia (vocabularios estándar):

- ``dcterms:identifier`` -> id;  ``dcterms:title`` -> title;  ``dcterms:description`` -> text
  (si falta, el título hace de enunciado);
- ``oslc_rm:decomposes`` / ``oslc_rm:elaboratedBy`` (sobre otro requisito) -> padre;
- propiedades del espacio de nombres ``https://w3id.org/reqexec/ns#`` (prefijo ``rx:``) con el
  nombre del campo canónico (``rx:status``, ``rx:pattern``, ``rx:goal``…) -> atributos y parte
  formal. Es la forma estándar en OSLC de añadir atributos propios (*resource shapes*).

Decisión: se analiza RDF/XML con ``xml.etree`` (sin ``rdflib``) porque OSLC 2.0 garantiza RDF/XML
y solo se necesitan descripciones planas. Si se adopta ``rdflib`` (RF-13), este lector puede
reescribirse sobre un grafo sin cambiar su interfaz.

Requisitos: RF-15
"""

from __future__ import annotations

import base64
import os
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterator
from pathlib import Path
from xml.etree import ElementTree as ET

from reqexec.canonical import Provenance, RequirementRecord, record_from_flat
from reqexec.sources.base import SourceError, check_unique

RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
DCTERMS = "http://purl.org/dc/terms/"
OSLC = "http://open-services.net/ns/core#"
OSLC_RM = "http://open-services.net/ns/rm#"
RX = "https://w3id.org/reqexec/ns#"

#: Función HTTP: url -> bytes del documento RDF/XML.
HttpGetBytes = Callable[[str], bytes]


def urllib_get_rdf(
    token: str | None = None,
    user: str | None = None,
    password: str | None = None,
    timeout: float = 30.0,
) -> HttpGetBytes:
    def get(url: str) -> bytes:
        headers = {"Accept": "application/rdf+xml", "OSLC-Core-Version": "2.0"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        elif user and password:
            basic = base64.b64encode(f"{user}:{password}".encode()).decode()
            headers["Authorization"] = f"Basic {basic}"
        request = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=timeout) as resp:
                return bytes(resp.read())
        except (urllib.error.URLError, TimeoutError) as exc:
            raise SourceError(f"OSLC RM: {url}: {exc}") from exc

    return get


def _text(el: ET.Element) -> str:
    """Texto de una propiedad, incluido ``rdf:parseType="Literal"`` (XHTML embebido)."""
    return " ".join("".join(el.itertext()).split())


def resolve_parents(flats: list[dict[str, str]]) -> None:
    """Sustituye las URI de los padres por sus identificadores (si están en la consulta).

    Se hace sobre **todas** las páginas a la vez: el padre puede venir en otra página.
    """
    about_to_id = {f["_about"]: f.get("id", "") for f in flats if f.get("_about")}
    for flat in flats:
        uris = flat.pop("_parents", "").split()
        ids = [about_to_id.get(u) or urllib.parse.unquote(u.rsplit(":", 1)[-1]) for u in uris]
        if ids and not flat.get("parent"):
            flat["parent"] = "; ".join(ids)


def parse_rdf(data: bytes, resolve: bool = True) -> tuple[list[dict[str, str]], str | None]:
    """Devuelve ``([descripción plana por requisito], url de la página siguiente)``."""
    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        raise SourceError(f"OSLC RM: RDF/XML inválido ({exc})") from exc
    next_page = None
    for node in root.iter():
        if node.tag == f"{{{OSLC}}}nextPage":
            next_page = node.get(f"{{{RDF}}}resource")
    nodes = []
    for node in root.iter():
        typed = node.tag == f"{{{OSLC_RM}}}Requirement"
        described = node.tag == f"{{{RDF}}}Description" and any(
            t.get(f"{{{RDF}}}resource") == f"{OSLC_RM}Requirement"
            for t in node.findall(f"{{{RDF}}}type")
        )
        if typed or described:
            nodes.append(node)
    flats = []
    for node in nodes:
        flat: dict[str, str] = {"_about": node.get(f"{{{RDF}}}about", "")}
        parents: list[str] = []
        for prop in node:
            ns, _, local = prop.tag[1:].partition("}")
            if ns == DCTERMS and local in ("identifier", "title", "description"):
                flat[{"identifier": "id", "title": "title", "description": "text"}[local]] = _text(
                    prop
                )
            elif ns == OSLC_RM and local in ("decomposes", "elaborates"):
                parents.append(prop.get(f"{{{RDF}}}resource", ""))
            elif ns == RX:  # campos canónicos (FLAT_FIELDS) o atributos propios
                flat[local] = _text(prop)
        if not flat.get("text") and flat.get("title"):
            flat["text"] = flat["title"]
        if parents:
            flat["_parents"] = " ".join(parents)
        flats.append(flat)
    if resolve:
        resolve_parents(flats)
    return flats, next_page


class OslcRmSource:
    """Requisitos desde un *Query Capability* OSLC RM 2.0 o desde un fichero RDF/XML."""

    format = "oslc-rm"

    def __init__(
        self,
        query_base: str | None = None,
        where: str | None = None,
        file: str | Path | None = None,
        page_size: int = 200,
        http: HttpGetBytes | None = None,
    ):
        if not query_base and not file:
            raise ValueError("OslcRmSource necesita query_base o file")
        self.query_base = query_base
        self.where = where
        self.file = Path(file) if file else None
        self.page_size = page_size
        self.http = http or urllib_get_rdf(
            os.environ.get("REQEXEC_OSLC_TOKEN"),
            os.environ.get("REQEXEC_OSLC_USER"),
            os.environ.get("REQEXEC_OSLC_PASSWORD"),
        )

    def first_url(self) -> str:
        assert self.query_base
        query = {"oslc.select": "*", "oslc.paging": "true", "oslc.pageSize": self.page_size}
        if self.where:
            query["oslc.where"] = self.where
        sep = "&" if "?" in self.query_base else "?"
        return f"{self.query_base}{sep}{urllib.parse.urlencode(query)}"

    def records(self) -> Iterator[RequirementRecord]:
        pages: list[bytes] = []
        if self.file:
            try:
                pages.append(self.file.read_bytes())
            except OSError as exc:
                raise SourceError(f"{self.file}: {exc}") from exc
        else:
            url: str | None = self.first_url()
            seen: set[str] = set()
            while url and url not in seen:
                seen.add(url)
                data = self.http(url)
                pages.append(data)
                _, url = parse_rdf(data)
        origin = str(self.file or self.query_base)
        flats = [f for data in pages for f in parse_rdf(data, resolve=False)[0]]
        resolve_parents(flats)
        records = []
        for flat in flats:
            about = flat.pop("_about")
            if not flat.get("id"):
                raise SourceError(f"OSLC RM: {about} no tiene dcterms:identifier")
            prov = Provenance(format=self.format, uri=origin, native_id=about or None)
            try:
                records.append(record_from_flat(flat, prov))
            except ValueError as exc:
                raise SourceError(f"OSLC RM, {about}: {exc}") from exc
        return iter(check_unique(records, origin))


def to_rdf(records: list[RequirementRecord], base: str = "urn:reqexec:requirement:") -> str:
    """Serializa a RDF/XML con la misma forma que devuelve un servidor OSLC RM 2.0."""
    from xml.sax.saxutils import escape, quoteattr

    from reqexec.canonical import record_to_flat

    out = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<rdf:RDF xmlns:rdf="{RDF}" xmlns:dcterms="{DCTERMS}" xmlns:oslc="{OSLC}"',
        f'         xmlns:oslc_rm="{OSLC_RM}" xmlns:rx="{RX}">',
    ]
    for rec in records:
        flat = record_to_flat(rec)
        about = quoteattr(base + urllib.parse.quote(rec.id))
        out.append(f"  <oslc_rm:Requirement rdf:about={about}>")
        out.append(f"    <dcterms:identifier>{escape(rec.id)}</dcterms:identifier>")
        if rec.title:
            out.append(f"    <dcterms:title>{escape(rec.title)}</dcterms:title>")
        out.append(f"    <dcterms:description>{escape(rec.text)}</dcterms:description>")
        for parent in (p.strip() for p in flat.pop("parent", "").split(";")):
            if parent:  # el padre puede estar en otra página o en otro módulo
                res = quoteattr(base + urllib.parse.quote(parent))
                out.append(f"    <oslc_rm:decomposes rdf:resource={res}/>")
        for key, value in flat.items():
            if key in ("id", "text", "title") or not value:
                continue
            out.append(f"    <rx:{key}>{escape(value)}</rx:{key}>")
        out.append("  </oslc_rm:Requirement>")
    out.append("</rdf:RDF>")
    return "\n".join(out) + "\n"
