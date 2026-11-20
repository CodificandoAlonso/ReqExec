"""Requisitos en hoja de cálculo: Excel (.xlsx, Office Open XML) y CSV (RFC 4180).

La hoja de cálculo es el formato más usado en la industria para intercambiar requisitos con
proveedores y clientes; el formato .xlsx es estándar (ECMA-376 / ISO/IEC 29500). Para no añadir
dependencias (regla del repositorio), lector y escritor usan solo la biblioteca estándar
(``zipfile`` + ``xml.etree``). Si en el futuro se necesitan fórmulas o estilos complejos,
basta con sustituir estas dos funciones por ``openpyxl`` sin tocar el resto.

Estructura de la hoja (plantilla en ``data/templates/requirements-template.xlsx``):

- Hoja ``Requirements`` (o ``Requisitos``; si no existe, la primera hoja).
- Una fila de cabecera (se busca en las 10 primeras filas) con al menos ``ID`` y ``Text``.
- Columnas reconocidas: las de :data:`COLUMNS`, con alias en español e inglés. Las columnas
  desconocidas se conservan en ``attributes`` (round-trip sin pérdidas).
- La parte formal usa la notación de :mod:`reqexec.conditions`.

Requisitos: RF-14
"""

from __future__ import annotations

import csv
import io
import re
import unicodedata
import zipfile
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

from reqexec.canonical import (
    FLAT_FIELDS,
    Provenance,
    RequirementRecord,
    record_from_flat,
    record_to_flat,
)
from reqexec.sources.base import SourceError, check_unique

#: Columnas de la plantilla: campo canónico -> (cabecera, ancho, ayuda).
COLUMNS: dict[str, tuple[str, int, str]] = {
    "id": ("ID", 14, "Identificador único y estable (p. ej. REQ-OP-001)"),
    "text": ("Text", 60, "Enunciado en lenguaje natural (ISO/IEC/IEEE 29148, 5.2.5)"),
    "title": ("Title", 24, "Título corto (opcional)"),
    "type": ("Type", 14, "FUNCTIONAL, PERFORMANCE, INTERFACE, OPERATIONAL, SAFETY…"),
    "priority": ("Priority", 11, "CRITICAL, HIGH, MEDIUM, LOW"),
    "status": ("Status", 12, "DRAFT, PROPOSED, APPROVED, BASELINED, REJECTED, DEPRECATED"),
    "verification_method": ("Verification Method", 14, "INSPECTION, ANALYSIS, DEMONSTRATION, TEST"),
    "rationale": ("Rationale", 30, "Justificación de negocio"),
    "source": ("Source", 16, "Parte interesada o documento de origen"),
    "owner": ("Owner", 14, "Responsable"),
    "parent": ("Parent", 14, "Id(s) del requisito padre, separados por ';'"),
    "tags": ("Tags", 14, "Etiquetas separadas por ';'"),
    "pattern": ("Pattern", 20, "CAPABILITY, SAFETY, STATE_INVARIANT, ACTION_PROHIBITION…"),
    "ears": ("EARS", 40, "Reformulación EARS (Mavin et al., IEEE RE 2009)"),
    "mission": ("Mission", 12, "Id de la misión (CAPABILITY) que restringe"),
    "goal": ("Goal", 34, "CAPABILITY: p. ej. part_location(p1) = s2; inspected(p1)"),
    "forbidden": ("Forbidden", 34, "SAFETY: estado prohibido, p. ej. position = z1"),
    "invariant": ("Invariant", 16, "STATE_INVARIANT: p. ej. battery >= 20"),
    "action": ("Action", 12, "ACTION_PROHIBITION: acción del vocabulario"),
    "max_steps": ("Max Steps", 10, "STEP_BOUND: número máximo de acciones"),
    "interpretation": ("Interpretation", 40, "Interpretación formal y ambigüedades"),
}

#: Alias de cabecera (normalizados) -> campo canónico.
_ALIASES = {
    "identificador": "id",
    "req_id": "id",
    "requirement_id": "id",
    "texto": "text",
    "enunciado": "text",
    "statement": "text",
    "requisito": "text",
    "requirement": "text",
    "titulo": "title",
    "name": "title",
    "nombre": "title",
    "tipo": "type",
    "category": "type",
    "categoria": "type",
    "prioridad": "priority",
    "estado": "status",
    "verification": "verification_method",
    "verificacion": "verification_method",
    "metodo_de_verificacion": "verification_method",
    "justificacion": "rationale",
    "origen": "source",
    "fuente": "source",
    "propietario": "owner",
    "responsable": "owner",
    "padre": "parent",
    "parent_id": "parent",
    "derives_from": "parent",
    "etiquetas": "tags",
    "patron": "pattern",
    "mision": "mission",
    "meta": "goal",
    "objetivo": "goal",
    "prohibido": "forbidden",
    "estado_prohibido": "forbidden",
    "invariante": "invariant",
    "accion": "action",
    "accion_prohibida": "action",
    "max_pasos": "max_steps",
    "maximo_de_acciones": "max_steps",
    "interpretacion": "interpretation",
}

SHEET_NAMES = ("requirements", "requisitos")
_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
_REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def normalize_header(header: str) -> str:
    """``"Método de verificación"`` -> ``"verification_method"``; desconocidas, en snake_case."""
    text = unicodedata.normalize("NFKD", str(header)).encode("ascii", "ignore").decode()
    key = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    if key in COLUMNS:
        return key
    for field, (label, _, _) in COLUMNS.items():
        if key == re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_"):
            return field
    return _ALIASES.get(key, key)


def rows_to_records(
    rows: list[list[str]], origin: str, fmt: str, header_search: int = 10
) -> list[RequirementRecord]:
    """Convierte filas (la cabecera incluida) en registros canónicos."""
    header_idx = next(
        (
            i
            for i, row in enumerate(rows[:header_search])
            if {"id", "text"} <= {normalize_header(c) for c in row if c}
        ),
        None,
    )
    if header_idx is None:
        raise SourceError(f"{origin}: no se encuentra la cabecera (se necesitan 'ID' y 'Text')")
    fields = [normalize_header(c) if c else "" for c in rows[header_idx]]
    records = []
    for n, row in enumerate(rows[header_idx + 1 :], start=header_idx + 2):
        values = dict(zip(fields, row, strict=False))
        if not any(str(v).strip() for v in values.values()):
            continue  # fila vacía
        if not str(values.get("id", "")).strip():
            raise SourceError(f"{origin}, fila {n}: falta el identificador")
        prov = Provenance(format=fmt, uri=origin, native_id=f"row:{n}")
        try:
            records.append(record_from_flat(values, prov))
        except ValueError as exc:
            raise SourceError(f"{origin}, fila {n}: {exc}") from exc
    return check_unique(records, origin)


# --- lector .xlsx (biblioteca estándar) -----------------------------------------------------


def _col_index(ref: str) -> int:
    letters = re.match(r"[A-Z]+", ref)
    n = 0
    for ch in letters.group(0) if letters else "A":
        n = n * 26 + ord(ch) - 64
    return n - 1


def read_xlsx_rows(path: Path, sheet: str | None = None) -> list[list[str]]:
    """Filas de una hoja como listas de texto. Admite cadenas compartidas e *inline*."""
    try:
        zf = zipfile.ZipFile(path)
    except (zipfile.BadZipFile, FileNotFoundError) as exc:
        raise SourceError(f"{path}: no es un .xlsx válido ({exc})") from exc
    with zf:
        shared: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in root.findall("m:si", _NS):
                shared.append("".join(t.text or "" for t in si.iter(f"{{{_NS['m']}}}t")))
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        targets = {r.get("Id"): r.get("Target", "") for r in rels}
        sheets = [
            (s.get("name", ""), targets.get(s.get(f"{{{_REL_NS}}}id")))
            for s in wb.findall("m:sheets/m:sheet", _NS)
        ]
        if not sheets:
            raise SourceError(f"{path}: el libro no tiene hojas")
        wanted = (sheet.lower(),) if sheet else SHEET_NAMES
        name, target = next((s for s in sheets if s[0].lower() in wanted), sheets[0])
        if sheet and name.lower() != sheet.lower():
            raise SourceError(f"{path}: no existe la hoja {sheet!r}")
        target = (target or "").lstrip("/")
        member = target if target.startswith("xl/") else f"xl/{target}"
        ws = ET.fromstring(zf.read(member))
    rows: list[list[str]] = []
    for row in ws.findall("m:sheetData/m:row", _NS):
        # Excel omite las filas vacías: se respetan los números de fila reales (atributo r)
        # para que los mensajes de error («fila N») coincidan con lo que ve el usuario.
        number = int(row.get("r", len(rows) + 1))
        while len(rows) < number - 1:
            rows.append([])
        cells: dict[int, str] = {}
        for c in row.findall("m:c", _NS):
            kind, ref = c.get("t", "n"), c.get("r", "A1")
            if kind == "inlineStr":
                value = "".join(t.text or "" for t in c.iter(f"{{{_NS['m']}}}t"))
            else:
                v = c.find("m:v", _NS)
                raw = v.text if v is not None and v.text is not None else ""
                if kind == "s" and raw:
                    value = shared[int(raw)]
                elif kind == "b":
                    value = "true" if raw == "1" else "false"
                elif kind == "n" and re.fullmatch(r"-?\d+\.0+", raw):
                    value = raw.split(".")[0]
                else:
                    value = raw
            cells[_col_index(ref)] = value
        if cells:
            width = max(cells) + 1
            rows.append([cells.get(i, "") for i in range(width)])
        else:
            rows.append([])
    return rows


# --- escritor .xlsx (biblioteca estándar, salida reproducible) ------------------------------

_FIXED_DATE = (1980, 1, 1, 0, 0, 0)  # fecha fija en el zip: misma entrada, mismos bytes


def _col_letter(i: int) -> str:
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def _sheet_xml(
    rows: list[list[str]],
    widths: list[int] | None = None,
    validations: dict[int, list[str]] | None = None,
    header: bool = True,
) -> str:
    out = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        f'<worksheet xmlns="{_NS["m"]}" xmlns:r="{_REL_NS}">',
    ]
    if header:
        out.append(
            '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" '
            'activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
        )
    if widths:
        out.append("<cols>")
        out += [
            f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>'
            for i, w in enumerate(widths, start=1)
        ]
        out.append("</cols>")
    out.append("<sheetData>")
    for r, row in enumerate(rows, start=1):
        style = ' s="1"' if header and r == 1 else ' s="2"'
        cells = "".join(
            f'<c r="{_col_letter(c)}{r}" t="inlineStr"{style}><is><t xml:space="preserve">'
            f"{escape(str(v))}</t></is></c>"
            for c, v in enumerate(row)
            if str(v) != ""
        )
        out.append(f'<row r="{r}">{cells}</row>')
    out.append("</sheetData>")
    if header and rows:
        out.append(f'<autoFilter ref="A1:{_col_letter(len(rows[0]) - 1)}{max(len(rows), 2)}"/>')
    if validations:
        out.append(f'<dataValidations count="{len(validations)}">')
        for col, values in validations.items():
            letter = _col_letter(col)
            formula = escape('"' + ",".join(values) + '"')
            out.append(
                f'<dataValidation type="list" allowBlank="1" showErrorMessage="1" '
                f'sqref="{letter}2:{letter}5000"><formula1>{formula}</formula1></dataValidation>'
            )
        out.append("</dataValidations>")
    out.append("</worksheet>")
    return "".join(out)


_STYLES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    f'<styleSheet xmlns="{_NS["m"]}">'
    '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font>'
    '<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font></fonts>'
    '<fills count="3"><fill><patternFill patternType="none"/></fill>'
    '<fill><patternFill patternType="gray125"/></fill>'
    '<fill><patternFill patternType="solid"><fgColor rgb="FF1F4E79"/></patternFill></fill></fills>'
    '<borders count="1"><border/></borders>'
    '<cellStyleXfs count="1"><xf/></cellStyleXfs>'
    '<cellXfs count="3"><xf/>'
    '<xf fontId="1" fillId="2" applyFont="1" applyFill="1"/>'
    '<xf applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf></cellXfs>'
    "</styleSheet>"
)


def write_xlsx(path: Path, sheets: list[tuple[str, str]]) -> None:
    """Escribe un .xlsx con las hojas ``[(nombre, xml_de_la_hoja)]``."""
    names = "".join(
        f'<sheet name="{escape(n)}" sheetId="{i}" r:id="rId{i}"/>'
        for i, (n, _) in enumerate(sheets, start=1)
    )
    rels = "".join(
        f'<Relationship Id="rId{i}" Type="{_REL_NS}/worksheet" Target="worksheets/sheet{i}.xml"/>'
        for i in range(1, len(sheets) + 1)
    )
    n = len(sheets) + 1
    rels += f'<Relationship Id="rId{n}" Type="{_REL_NS}/styles" Target="styles.xml"/>'
    overrides = "".join(
        f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/'
        'vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        for i in range(1, len(sheets) + 1)
    )
    files = {
        "[Content_Types].xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/'
            'vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/'
            'vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/styles.xml" ContentType="application/'
            'vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
            f"{overrides}</Types>"
        ),
        "_rels/.rels": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Id="rId1" Type="{_REL_NS}/officeDocument" Target="xl/workbook.xml"/>'
            "</Relationships>"
        ),
        "xl/workbook.xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<workbook xmlns="{_NS["m"]}" xmlns:r="{_REL_NS}"><sheets>{names}</sheets></workbook>'
        ),
        "xl/_rels/workbook.xml.rels": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f"{rels}</Relationships>"
        ),
        "xl/styles.xml": _STYLES,
    }
    for i, (_, xml) in enumerate(sheets, start=1):
        files[f"xl/worksheets/sheet{i}.xml"] = xml
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, content in files.items():
            info = zipfile.ZipInfo(name, date_time=_FIXED_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, content.encode("utf-8"))


def requirements_sheet(records: Iterable[RequirementRecord]) -> str:
    """Hoja ``Requirements`` con validación de listas en las columnas de enumerados."""
    from reqexec.canonical import Priority, RequirementType, Status, VerificationMethod
    from reqexec.model import Pattern

    fields = list(COLUMNS)
    rows = [[COLUMNS[f][0] for f in fields]]
    extra: list[str] = []
    flats = [record_to_flat(r) for r in records]
    for flat in flats:
        extra += [k for k in flat if k not in COLUMNS and k not in extra]
    rows[0] += extra
    for flat in flats:
        rows.append([flat.get(f, "") for f in fields + extra])
    enums = {
        "type": [e.value for e in RequirementType],
        "priority": [e.value for e in Priority],
        "status": [e.value for e in Status],
        "verification_method": [e.value for e in VerificationMethod],
        "pattern": [e.value for e in Pattern],
    }
    validations = {fields.index(k): v for k, v in enums.items()}
    widths = [COLUMNS[f][1] for f in fields] + [16] * len(extra)
    return _sheet_xml(rows, widths, validations)


def help_sheet(vocabulary: list[list[str]] | None = None) -> str:
    rows = [["Column", "Field", "Help"]]
    rows += [[label, field, help_] for field, (label, _, help_) in COLUMNS.items()]
    rows += [
        [],
        ["Notación de condiciones", "", "var(objeto) = valor; var(objeto); not var(objeto)"],
    ]
    rows += [["Invariante", "", "variable >= N  (también >, <=, <)"]]
    if vocabulary:
        rows += [[], ["Vocabulario del dominio", "", ""], *vocabulary]
    return _sheet_xml(rows, [22, 22, 80])


def write_requirements_xlsx(
    path: Path,
    records: Iterable[RequirementRecord],
    vocabulary: list[list[str]] | None = None,
) -> None:
    """Exporta requisitos a .xlsx con la estructura de la plantilla."""
    write_xlsx(
        path, [("Requirements", requirements_sheet(records)), ("Help", help_sheet(vocabulary))]
    )


# --- orígenes -------------------------------------------------------------------------------


class ExcelSource:
    """Origen .xlsx. ``sheet`` permite elegir la hoja (por defecto ``Requirements``)."""

    format = "xlsx"

    def __init__(self, path: str | Path, sheet: str | None = None):
        self.path = Path(path)
        self.sheet = sheet

    def records(self) -> Iterator[RequirementRecord]:
        rows = read_xlsx_rows(self.path, self.sheet)
        yield from rows_to_records(rows, str(self.path), self.format)


class CsvSource:
    """Origen CSV (UTF-8, con o sin BOM; separador ',', ';' o tabulador detectado solo)."""

    format = "csv"

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def records(self) -> Iterator[RequirementRecord]:
        try:
            text = self.path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as exc:
            raise SourceError(f"{self.path}: {exc}") from exc
        try:
            dialect: Any = csv.Sniffer().sniff(text[:4096], delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        rows = list(csv.reader(io.StringIO(text), dialect))
        yield from rows_to_records(rows, str(self.path), self.format)


def write_requirements_csv(path: Path, records: Iterable[RequirementRecord]) -> None:
    flats = [record_to_flat(r) for r in records]
    extra = sorted({k for f in flats for k in f if k not in FLAT_FIELDS})
    fields = list(COLUMNS) + extra
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow([COLUMNS[f][0] if f in COLUMNS else f for f in fields])
        for flat in flats:
            writer.writerow([flat.get(f, "") for f in fields])
