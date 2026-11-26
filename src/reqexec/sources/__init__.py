"""Orígenes y destinos de requisitos, seleccionados por URI.

Una sola función, :func:`open_source`, abre cualquier origen a partir de una cadena (lo que
escribe el usuario en la CLI o lo que llega por la API):

=====================================================  =====================================
URI                                                    Origen
=====================================================  =====================================
``reqs.xlsx`` / ``reqs.csv``                           Hoja de cálculo (plantilla)
``modulo.reqif`` / ``modulo.reqifz``                   ReqIF 1.2 (DOORS, Polarion, Jama…)
``modelo.sysml`` (varios separados por ``,``)          SysML v2 textual
``volcado.json``                                       Volcado de la SysML v2 API
``consulta.rdf``                                       Respuesta OSLC RM guardada
``sysmlv2+https://host/api?project=P[&commit=C]``      Servidor SysML v2 API & Services
``oslc+https://host/rm/query?where=...``               *Query Capability* OSLC RM 2.0
``sqlite:///ruta/biblioteca.db[?baseline=B1]``         Biblioteca local (o ``*.db``)
``<plugin>:<lo-que-sea>``                              Extensión por *entry point*
=====================================================  =====================================

Extensión sin tocar código: un paquete puede registrar un origen nuevo en el grupo de
*entry points* ``reqexec.sources`` (``nombre = modulo:fabrica``); la fábrica recibe la URI
completa y devuelve un :class:`RequirementSource`.

Requisitos: RF-12, RF-14, RF-15
"""

from __future__ import annotations

import urllib.parse
from collections.abc import Iterable
from importlib.metadata import entry_points
from pathlib import Path

from reqexec.canonical import RequirementRecord
from reqexec.sources.base import RequirementSource, SourceError
from reqexec.sources.library import RequirementLibrary
from reqexec.sources.oslc import OslcRmSource, to_rdf
from reqexec.sources.reqif import ReqIFSource, write_reqif
from reqexec.sources.sysml import SysmlTextSource, write_sysml
from reqexec.sources.sysml_api import SysmlApiSource
from reqexec.sources.tabular import (
    CsvSource,
    ExcelSource,
    write_requirements_csv,
    write_requirements_xlsx,
)

__all__ = [
    "RequirementSource",
    "SourceError",
    "open_source",
    "load_records",
    "export_records",
    "EXPORT_FORMATS",
]

ENTRY_POINT_GROUP = "reqexec.sources"


def _plugin(scheme: str) -> object | None:
    for ep in entry_points(group=ENTRY_POINT_GROUP):
        if ep.name == scheme:
            return ep.load()
    return None


def open_source(uri: str) -> RequirementSource:
    """Abre un origen a partir de su URI (ver tabla del módulo)."""
    parsed = urllib.parse.urlsplit(uri)
    scheme = parsed.scheme.lower()
    query = dict(urllib.parse.parse_qsl(parsed.query))
    if scheme.startswith("sysmlv2+"):
        base = urllib.parse.urlunsplit(
            (scheme.split("+", 1)[1], parsed.netloc, parsed.path, "", "")
        )
        if "project" not in query:
            raise SourceError("sysmlv2+…: falta el parámetro ?project=<id>")
        return SysmlApiSource(
            base_url=base,
            project=query["project"],
            commit=query.get("commit"),
            branch=query.get("branch"),
        )
    if scheme.startswith("oslc+"):
        where = query.pop("where", None)
        rest = urllib.parse.urlencode(query)
        base = urllib.parse.urlunsplit(
            (scheme.split("+", 1)[1], parsed.netloc, parsed.path, rest, "")
        )
        return OslcRmSource(query_base=base, where=where)
    if scheme == "sqlite":
        return RequirementLibrary(parsed.path, baseline=query.get("baseline"))
    if scheme and len(scheme) > 1 and scheme not in ("file",):  # 'c:' es una unidad Windows
        factory = _plugin(scheme)
        if factory is None:
            raise SourceError(f"esquema de URI desconocido: {scheme}:")
        source = factory(uri)  # type: ignore[operator]
        if not isinstance(source, RequirementSource):
            raise SourceError(f"el plugin {scheme!r} no devuelve un RequirementSource")
        return source
    raw = parsed.path if scheme == "file" else uri.split("?")[0]
    paths = [Path(p.strip()) for p in raw.split(",") if p.strip()]
    suffix = paths[0].suffix.lower() if paths else ""
    missing = [p for p in paths if not p.exists()]
    if missing:
        raise SourceError(f"no existe: {', '.join(map(str, missing))}")
    if suffix in (".xlsx", ".xlsm"):
        return ExcelSource(paths[0], sheet=query.get("sheet"))
    if suffix in (".csv", ".tsv"):
        return CsvSource(paths[0])
    if suffix in (".reqif", ".reqifz"):
        return ReqIFSource(paths[0])
    if suffix == ".sysml":
        return SysmlTextSource(*paths)
    if suffix == ".json":
        return SysmlApiSource(export_file=paths[0])
    if suffix in (".rdf", ".owl", ".xml"):
        return OslcRmSource(file=paths[0])
    if suffix in (".db", ".sqlite", ".sqlite3"):
        return RequirementLibrary(paths[0], baseline=query.get("baseline"))
    raise SourceError(f"formato no reconocido: {uri}")


def load_records(uri: str) -> list[RequirementRecord]:
    source = open_source(uri)
    try:
        return list(source.records())
    finally:
        if isinstance(source, RequirementLibrary):
            source.close()


#: Extensión de fichero -> formato de exportación.
EXPORT_FORMATS = {
    ".xlsx": "xlsx",
    ".csv": "csv",
    ".reqif": "reqif",
    ".sysml": "sysml",
    ".rdf": "oslc-rm",
    ".db": "library",
}


def export_records(records: Iterable[RequirementRecord], path: str | Path) -> str:
    """Exporta según la extensión de ``path``. Devuelve el formato usado."""
    path = Path(path)
    records = list(records)
    fmt = EXPORT_FORMATS.get(path.suffix.lower())
    if fmt == "xlsx":
        write_requirements_xlsx(path, records)
    elif fmt == "csv":
        write_requirements_csv(path, records)
    elif fmt == "reqif":
        write_reqif(path, records, title=path.stem)
    elif fmt == "sysml":
        write_sysml(path, records)
    elif fmt == "oslc-rm":
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(to_rdf(records), encoding="utf-8")
    elif fmt == "library":
        with RequirementLibrary(path) as lib:
            lib.put_all(records)
    else:
        raise SourceError(f"no sé exportar a {path.suffix!r}; usa {', '.join(EXPORT_FORMATS)}")
    return fmt
