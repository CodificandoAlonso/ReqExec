"""Pruebas de los formatos estándar: equivalencia entre formatos, ida y vuelta y casos reales."""

import zipfile

import pytest
from helpers import AMR, content

from reqexec.examples import build_examples
from reqexec.sources import SourceError, export_records, load_records, open_source
from reqexec.sources.reqif import ReqIFSource, write_reqif
from reqexec.sources.sysml import SysmlTextSource, library_text, parse_sysml, to_sysml
from reqexec.sources.tabular import ExcelSource, normalize_header, read_xlsx_rows

FORMATS = [
    "requirements.xlsx",
    "requirements.csv",
    "requirements.reqif",
    "requirements.sysml",
    "requirements.rdf",
    "requirements.sysml-api.json",
]


@pytest.mark.req("RF-12", "RF-14", "RF-15")
@pytest.mark.parametrize("name", FORMATS)
def test_every_format_yields_the_same_records(name, amr_records):
    """Prueba de equivalencia: los 6 ficheros de ejemplo describen los mismos 8 requisitos."""
    records = load_records(str(AMR / name))
    assert content(records) == content(amr_records)
    assert all(r.provenance and r.provenance.native_id for r in records)


@pytest.mark.req("RF-05", "RF-14", "RF-16")
@pytest.mark.parametrize("name", FORMATS)
def test_every_format_reaches_the_oracle_verdict(name):
    """De punta a punta: importar desde cada formato estándar y verificar el contraejemplo."""
    from reqexec.bridge import import_records
    from reqexec.workspace import Workspace

    ws = Workspace("amr-cell")
    import_records(ws, load_records(str(AMR / name)), policy="source")
    assert ws.verify("REQ-OP-004").verdict.value == "VIOLATED"


@pytest.mark.req("RF-11", "RF-12", "RF-14")
@pytest.mark.parametrize("suffix", [".xlsx", ".csv", ".reqif", ".sysml", ".rdf", ".db"])
def test_export_and_reimport(tmp_path, amr_records, suffix):
    path = tmp_path / f"out{suffix}"
    export_records(amr_records, path)
    assert content(load_records(str(path))) == content(amr_records)


def _members(path):
    """Contenido de un .xlsx miembro a miembro: la compresión deflate depende de la zlib."""
    with zipfile.ZipFile(path) as z:
        return {n: z.read(n) for n in z.namelist()}


@pytest.mark.req("RF-14")
def test_examples_are_reproducible(tmp_path):
    """Regenerar los ejemplos da el mismo contenido que el del repositorio (salida estable)."""
    from reqexec.examples import REPO_ROOT

    for path in build_examples(tmp_path):
        reference = REPO_ROOT / path.relative_to(tmp_path)
        if path.suffix == ".xlsx":
            assert _members(path) == _members(reference), path.name
        else:
            assert path.read_bytes() == reference.read_bytes(), path.name


# --- hoja de cálculo ------------------------------------------------------------------------


def _xlsx_with_shared_strings(path):
    """Un .xlsx como lo guarda Excel: cadenas compartidas, título encima y cabecera en español."""
    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    strings = [
        "Especificación AMR",
        "Identificador",
        "Enunciado",
        "Estado",
        "Patrón",
        "Meta",
        "R-1",
        "Llegar a S2",
        "Aprobado",
        "CAPABILITY",
        "position = s2",
    ]
    sst = "".join(f"<si><t>{s}</t></si>" for s in strings)
    rows = (
        '<row r="1"><c r="A1" t="s"><v>0</v></c></row>'
        '<row r="3"><c r="A3" t="s"><v>1</v></c><c r="B3" t="s"><v>2</v></c>'
        '<c r="C3" t="s"><v>3</v></c><c r="D3" t="s"><v>4</v></c><c r="E3" t="s"><v>5</v></c>'
        '<c r="G3" t="inlineStr"><is><t>Max Pasos</t></is></c></row>'
        '<row r="4"><c r="A4" t="s"><v>6</v></c><c r="B4" t="s"><v>7</v></c>'
        '<c r="C4" t="s"><v>8</v></c><c r="D4" t="s"><v>9</v></c><c r="E4" t="s"><v>10</v></c>'
        '<c r="G4"><v>12.0</v></c></row>'
    )
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr(
            "xl/workbook.xml",
            f'<workbook xmlns="{ns}" xmlns:r="{rel}"><sheets>'
            '<sheet name="Hoja1" sheetId="1" r:id="rId1"/></sheets></workbook>',
        )
        zf.writestr(
            "xl/_rels/workbook.xml.rels",
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/'
            'relationships"><Relationship Id="rId1" Target="worksheets/sheet1.xml" '
            'Type="x"/></Relationships>',
        )
        zf.writestr("xl/sharedStrings.xml", f'<sst xmlns="{ns}">{sst}</sst>')
        zf.writestr(
            "xl/worksheets/sheet1.xml",
            f'<worksheet xmlns="{ns}"><sheetData>{rows}</sheetData></worksheet>',
        )


@pytest.mark.req("RF-14")
def test_excel_as_saved_by_excel(tmp_path):
    path = tmp_path / "excel.xlsx"
    _xlsx_with_shared_strings(path)
    (rec,) = load_records(str(path))
    assert rec.id == "R-1" and rec.text == "Llegar a S2" and rec.status.value == "APPROVED"
    assert rec.formal.goal[0].value == "s2"
    assert rec.formal.max_steps == 12  # 12.0 numérico -> 12
    assert read_xlsx_rows(path)[1] == []  # fila 2 vacía conservada


@pytest.mark.req("RF-14")
def test_header_aliases():
    assert normalize_header("Método de verificación") == "verification_method"
    assert normalize_header("Max Steps") == "max_steps"
    assert normalize_header("EARS") == "ears"
    assert normalize_header("Safety Integrity") == "safety_integrity"


@pytest.mark.req("RF-14")
def test_spreadsheet_errors(tmp_path):
    csv = tmp_path / "bad.csv"
    csv.write_text("foo;bar\n1;2\n", encoding="utf-8")
    with pytest.raises(SourceError, match="cabecera"):
        load_records(str(csv))
    csv.write_text("ID;Text\nR1;a\nR1;b\n", encoding="utf-8")
    with pytest.raises(SourceError, match="duplicado"):
        load_records(str(csv))
    csv.write_text("ID;Text;Pattern;Goal\nR1;a;CAPABILITY;position =\n", encoding="utf-8")
    with pytest.raises(SourceError, match="fila 2"):
        load_records(str(csv))
    with pytest.raises(SourceError):
        list(ExcelSource(csv).records())
    with pytest.raises(SourceError, match="hoja"):
        list(ExcelSource(AMR / "requirements.xlsx", sheet="Nope").records())


# --- ReqIF ----------------------------------------------------------------------------------

DOORS_LIKE = """<?xml version="1.0" encoding="UTF-8"?>
<REQ-IF xmlns="http://www.omg.org/spec/ReqIF/20110401/reqif.xsd"
        xmlns:xhtml="http://www.w3.org/1999/xhtml">
 <THE-HEADER><REQ-IF-HEADER IDENTIFIER="h"><CREATION-TIME>2026-01-01T00:00:00Z</CREATION-TIME>
  <REQ-IF-TOOL-ID>DOORS</REQ-IF-TOOL-ID><REQ-IF-VERSION>1.0</REQ-IF-VERSION>
  <SOURCE-TOOL-ID>DOORS</SOURCE-TOOL-ID><TITLE>t</TITLE></REQ-IF-HEADER></THE-HEADER>
 <CORE-CONTENT><REQ-IF-CONTENT>
  <SPEC-TYPES>
   <SPEC-OBJECT-TYPE IDENTIFIER="T" LAST-CHANGE="2026-01-01T00:00:00Z"><SPEC-ATTRIBUTES>
    <ATTRIBUTE-DEFINITION-STRING IDENTIFIER="A1" LONG-NAME="Absolute Number"
      LAST-CHANGE="2026-01-01T00:00:00Z"/>
    <ATTRIBUTE-DEFINITION-XHTML IDENTIFIER="A2" LONG-NAME="Object Text"
      LAST-CHANGE="2026-01-01T00:00:00Z"/>
    <ATTRIBUTE-DEFINITION-ENUMERATION IDENTIFIER="A3" LONG-NAME="Estado"
      LAST-CHANGE="2026-01-01T00:00:00Z"/>
   </SPEC-ATTRIBUTES></SPEC-OBJECT-TYPE>
   <SPEC-RELATION-TYPE IDENTIFIER="RT" LONG-NAME="Is derived from"
     LAST-CHANGE="2026-01-01T00:00:00Z"/>
  </SPEC-TYPES>
  <DATATYPES><DATATYPE-DEFINITION-ENUMERATION IDENTIFIER="E" LAST-CHANGE="2026-01-01T00:00:00Z">
   <SPECIFIED-VALUES><ENUM-VALUE IDENTIFIER="EV1" LONG-NAME="Aprobado"
     LAST-CHANGE="2026-01-01T00:00:00Z"/></SPECIFIED-VALUES>
  </DATATYPE-DEFINITION-ENUMERATION></DATATYPES>
  <SPEC-OBJECTS>
   <SPEC-OBJECT IDENTIFIER="H" LAST-CHANGE="2026-01-01T00:00:00Z"><VALUES>
    <ATTRIBUTE-VALUE-STRING THE-VALUE="0"><DEFINITION>
     <ATTRIBUTE-DEFINITION-STRING-REF>A1</ATTRIBUTE-DEFINITION-STRING-REF></DEFINITION>
    </ATTRIBUTE-VALUE-STRING></VALUES></SPEC-OBJECT>
   <SPEC-OBJECT IDENTIFIER="O2" LAST-CHANGE="2026-01-01T00:00:00Z"><VALUES>
    <ATTRIBUTE-VALUE-STRING THE-VALUE="SYS-2"><DEFINITION>
     <ATTRIBUTE-DEFINITION-STRING-REF>A1</ATTRIBUTE-DEFINITION-STRING-REF></DEFINITION>
    </ATTRIBUTE-VALUE-STRING>
    <ATTRIBUTE-VALUE-XHTML><DEFINITION>
     <ATTRIBUTE-DEFINITION-XHTML-REF>A2</ATTRIBUTE-DEFINITION-XHTML-REF></DEFINITION>
     <THE-VALUE><xhtml:div><xhtml:p>El robot <xhtml:b>nunca</xhtml:b> entra</xhtml:p>
      <xhtml:p>en Z1.</xhtml:p></xhtml:div></THE-VALUE></ATTRIBUTE-VALUE-XHTML>
    <ATTRIBUTE-VALUE-ENUMERATION><DEFINITION>
     <ATTRIBUTE-DEFINITION-ENUMERATION-REF>A3</ATTRIBUTE-DEFINITION-ENUMERATION-REF>
     </DEFINITION><VALUES><ENUM-VALUE-REF>EV1</ENUM-VALUE-REF></VALUES>
    </ATTRIBUTE-VALUE-ENUMERATION></VALUES></SPEC-OBJECT>
   <SPEC-OBJECT IDENTIFIER="O1" LAST-CHANGE="2026-01-01T00:00:00Z"><VALUES>
    <ATTRIBUTE-VALUE-STRING THE-VALUE="SYS-1"><DEFINITION>
     <ATTRIBUTE-DEFINITION-STRING-REF>A1</ATTRIBUTE-DEFINITION-STRING-REF></DEFINITION>
    </ATTRIBUTE-VALUE-STRING>
    <ATTRIBUTE-VALUE-XHTML><DEFINITION>
     <ATTRIBUTE-DEFINITION-XHTML-REF>A2</ATTRIBUTE-DEFINITION-XHTML-REF></DEFINITION>
     <THE-VALUE><xhtml:div>Seguridad de la célula</xhtml:div></THE-VALUE>
    </ATTRIBUTE-VALUE-XHTML></VALUES></SPEC-OBJECT>
  </SPEC-OBJECTS>
  <SPEC-RELATIONS><SPEC-RELATION IDENTIFIER="R" LAST-CHANGE="2026-01-01T00:00:00Z">
   <TYPE><SPEC-RELATION-TYPE-REF>RT</SPEC-RELATION-TYPE-REF></TYPE>
   <SOURCE><SPEC-OBJECT-REF>O2</SPEC-OBJECT-REF></SOURCE>
   <TARGET><SPEC-OBJECT-REF>O1</SPEC-OBJECT-REF></TARGET></SPEC-RELATION></SPEC-RELATIONS>
  <SPECIFICATIONS><SPECIFICATION IDENTIFIER="S" LAST-CHANGE="2026-01-01T00:00:00Z"><CHILDREN>
   <SPEC-HIERARCHY IDENTIFIER="S0" LAST-CHANGE="2026-01-01T00:00:00Z">
    <OBJECT><SPEC-OBJECT-REF>H</SPEC-OBJECT-REF></OBJECT></SPEC-HIERARCHY>
   <SPEC-HIERARCHY IDENTIFIER="S1" LAST-CHANGE="2026-01-01T00:00:00Z">
    <OBJECT><SPEC-OBJECT-REF>O1</SPEC-OBJECT-REF></OBJECT><CHILDREN>
    <SPEC-HIERARCHY IDENTIFIER="S2" LAST-CHANGE="2026-01-01T00:00:00Z">
     <OBJECT><SPEC-OBJECT-REF>O2</SPEC-OBJECT-REF></OBJECT></SPEC-HIERARCHY></CHILDREN>
   </SPEC-HIERARCHY></CHILDREN></SPECIFICATION></SPECIFICATIONS>
 </REQ-IF-CONTENT></CORE-CONTENT>
</REQ-IF>
"""


@pytest.mark.req("RF-12")
def test_reqif_from_doors_like_export(tmp_path):
    path = tmp_path / "doors.reqif"
    path.write_text(DOORS_LIKE, encoding="utf-8")
    records = list(ReqIFSource(path).records())
    assert [r.id for r in records] == ["SYS-1", "SYS-2"]  # orden de la jerarquía, sin títulos
    sys2 = records[1]
    assert sys2.text == "El robot nunca entra\nen Z1."
    assert sys2.status.value == "APPROVED"
    assert sys2.parent == "SYS-1"
    assert sys2.formal is None  # sin parte formal: la formalizará el LLM


@pytest.mark.req("RF-12")
def test_reqifz_and_errors(tmp_path, amr_records):
    reqif = tmp_path / "a.reqif"
    write_reqif(reqif, amr_records)
    z = tmp_path / "a.reqifz"
    with zipfile.ZipFile(z, "w") as zf:
        zf.write(reqif, "a.reqif")
    assert content(load_records(str(z))) == content(amr_records)
    bad = tmp_path / "bad.reqif"
    bad.write_text("<nope/>", encoding="utf-8")
    with pytest.raises(SourceError, match="REQ-IF"):
        load_records(str(bad))
    bad.write_text("<<<", encoding="utf-8")
    with pytest.raises(SourceError, match="ilegible"):
        load_records(str(bad))


@pytest.mark.req("RF-12")
def test_reqif_ids_are_valid_xml_ids(tmp_path):
    from reqexec.canonical import RequirementRecord

    weird = [RequirementRecord(id="1/REQ#1", text="a < b & c")]
    path = tmp_path / "w.reqif"
    write_reqif(path, weird)
    assert 'IDENTIFIER="_so-1_REQ_1"' in path.read_text(encoding="utf-8")
    assert load_records(str(path))[0].text == "a < b & c"


# --- SysML v2 -------------------------------------------------------------------------------

SYSML = """
// Modelo escrito a mano, con construcciones que el lector debe ignorar
package Cell {
    private import ReqExecLibrary::*;
    part def AMR { attribute battery : Real; }
    /* comentario de bloque con requirement dentro: no cuenta */
    requirement def SafetyRequirement;            // definición sin doc: se ignora
    requirement <'SYS-1'> cellSafety : SafetyRequirement {
        doc
        /*
         * La célula debe ser segura.
         * En todo momento.
         */
        subject amr : AMR;
        metadata ISO29148 { status = "APPROVED"; ref :>> priority = "HIGH"; }
        requirement <'SYS-1.1'> noZ1 {
            doc /* El robot nunca entra en Z1 con la puerta "abierta". */
            @ReqExecIR { pattern = "SAFETY"; forbidden = "position = z1"; }
            require constraint { amr.position != z1 }
        }
    }
    requirement noShortName { doc /* Requisito sin short name. */ }
}
"""


@pytest.mark.req("RF-11", "RF-14")
def test_sysml_subset_parser(tmp_path):
    path = tmp_path / "m.sysml"
    path.write_text(SYSML, encoding="utf-8")
    records = list(SysmlTextSource(path).records())
    assert [r.id for r in records] == ["SYS-1", "SYS-1.1", "noShortName"]
    sys1, sys11, _ = records
    assert sys1.text == "La célula debe ser segura.\nEn todo momento."
    assert sys1.status.value == "APPROVED" and sys1.priority.value == "HIGH"
    assert sys1.attributes["subject"] == "amr"
    assert sys11.parent == "SYS-1"
    assert sys11.text == 'El robot nunca entra en Z1 con la puerta "abierta".'
    assert sys11.formal.forbidden[0].value == "z1"
    assert sys11.provenance.native_id == "Cell::noZ1"


@pytest.mark.req("RF-11")
def test_sysml_writer_escapes_and_library(amr_records):
    from reqexec.canonical import RequirementRecord

    rec = RequirementRecord(id="R-1", text="No */ cierres\nen dos líneas", rationale='Dice "sí"')
    text = to_sysml([rec, *amr_records])
    reqs = parse_sysml(text)
    assert reqs[0].doc == "No * / cierres\nen dos líneas"
    assert reqs[0].values["ISO29148.rationale"] == 'Dice "sí"'
    assert "metadata def ISO29148" in library_text()
    assert "attribute maxSteps : Integer;" in library_text()


@pytest.mark.req("RF-11")
def test_sysml_lexer_error(tmp_path):
    path = tmp_path / "bad.sysml"
    path.write_text("package P { requirement <'R'> r { doc /* x */ } } ` ", encoding="utf-8")
    with pytest.raises(SourceError, match="carácter inesperado"):
        load_records(str(path))


# --- selección por URI ----------------------------------------------------------------------


@pytest.mark.req("RF-15")
def test_open_source_dispatch(tmp_path):
    from reqexec.sources.oslc import OslcRmSource
    from reqexec.sources.sysml_api import SysmlApiSource

    src = open_source("sysmlv2+https://mbse.example.com/api?project=P1&branch=main")
    assert isinstance(src, SysmlApiSource)
    assert (src.base_url, src.project, src.branch) == ("https://mbse.example.com/api", "P1", "main")
    src = open_source(
        "oslc+https://rm.example.com/query?projectArea=X&where=dcterms:title%3D%22a%22"
    )
    assert isinstance(src, OslcRmSource)
    assert src.where == 'dcterms:title="a"'
    assert "projectArea=X" in src.first_url() and "oslc.where=" in src.first_url()
    with pytest.raises(SourceError, match="project"):
        open_source("sysmlv2+https://x/api")
    with pytest.raises(SourceError, match="esquema"):
        open_source("nope://x")
    with pytest.raises(SourceError, match="no existe"):
        open_source(str(tmp_path / "missing.xlsx"))
    (tmp_path / "a.txt").write_text("x", encoding="utf-8")
    with pytest.raises(SourceError, match="formato"):
        open_source(str(tmp_path / "a.txt"))
    with pytest.raises(SourceError, match="exportar"):
        export_records([], tmp_path / "a.txt")
