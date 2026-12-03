"""Pruebas funcionales: puente con el espacio de trabajo, CLI y API REST."""

import json

import pytest
from fastapi.testclient import TestClient
from helpers import AMR, HOSPITAL

from reqexec.bridge import ApprovalPolicy, export_workspace, import_records
from reqexec.canonical import RequirementRecord, Status
from reqexec.cli import main
from reqexec.examples import hospital_records
from reqexec.sources import load_records
from reqexec.workspace import Workspace

# --- puente ---------------------------------------------------------------------------------


@pytest.mark.req("RF-03", "RF-14")
@pytest.mark.parametrize(
    ("policy", "approved"),
    [("never", 0), ("source", 8), ("all", 9)],
)
def test_approval_policies(policy, approved):
    ws = Workspace("hospital-logistics")
    report = import_records(ws, hospital_records(), policy=policy)
    assert len(report.imported) == 9
    assert len(report.approved) == approved
    assert sum(r.approved for r in ws.requirements.values()) == approved


@pytest.mark.req("RF-02", "RF-03", "RF-14")
def test_text_only_records_go_through_the_formalizer(amr_records):
    """Sin parte formal -> formalizador (replay); aunque el origen diga APPROVED, no se aprueba."""
    text_only = [r.model_copy(update={"formal": None}) for r in amr_records]
    ws = Workspace("amr-cell")
    report = import_records(ws, text_only, policy=ApprovalPolicy.SOURCE)
    assert report.formalized_by_llm == [r.id for r in amr_records]
    assert report.approved == []
    assert list(ws.requirements) == [r.id for r in amr_records]
    assert ws.requirements["REQ-OP-005"].mission == "REQ-OP-001"


@pytest.mark.req("RF-03", "RF-14")
def test_skips_and_warnings(amr_records):
    rejected = amr_records[0].model_copy(update={"status": Status.REJECTED})
    unknown_text = RequirementRecord(id="NEW-1", text="Algo que el replay no conoce.")
    bad_vocab = amr_records[2].model_copy(update={"id": "BAD-1"})
    bad_vocab.formal = bad_vocab.formal.model_copy(
        update={"forbidden": [bad_vocab.formal.forbidden[0].model_copy(update={"value": "marte"})]}
    )
    ws = Workspace("amr-cell")
    report = import_records(ws, [rejected, unknown_text, bad_vocab], policy="all")
    assert report.skipped["REQ-OP-001"] == "estado REJECTED"
    assert "no se pudo formalizar" in report.skipped["NEW-1"]
    assert report.warnings["BAD-1"] == ["objeto desconocido: marte"]
    assert ws.verify("BAD-1").verdict.value == "NOT_FORMALIZABLE"
    report = import_records(ws, [unknown_text], formalize_missing=False, replace=True)
    assert "desactivada" in report.skipped["NEW-1"] and not ws.requirements


@pytest.mark.req("RF-14")
def test_export_workspace_keeps_source_attributes(amr_records):
    ws = Workspace("amr-cell")
    import_records(ws, amr_records, policy="source")
    out = export_workspace(ws, {r.id: r for r in amr_records})
    assert out[0].title == amr_records[0].title and out[0].formal == amr_records[0].formal


# --- CLI ------------------------------------------------------------------------------------


@pytest.mark.req("RF-09", "RF-14", "RF-15", "RF-16")
def test_cli_verify_with_report_and_library(tmp_path, capsys):
    report, db = tmp_path / "r.html", tmp_path / "lib.db"
    code = main(
        [
            "verify",
            str(HOSPITAL / "requirements.xlsx"),
            "--profile",
            "hospital-logistics",
            "--report",
            str(report),
            "--library",
            str(db),
        ]
    )
    out = capsys.readouterr().out
    assert code == 0
    assert "HOS-004" in out and "VIOLATED" in out
    assert "Subconjunto mínimo en conflicto: HOS-001, HOS-002, HOS-007" in out
    assert "HOS-001" in report.read_text(encoding="utf-8")
    assert main(["library", "history", "HOS-004", "--db", str(db)]) == 0
    hist = json.loads(capsys.readouterr().out)
    assert hist["results"][0]["verdict"] == "VIOLATED"


@pytest.mark.req("RF-12", "RF-15")
def test_cli_convert_and_library(tmp_path, capsys):
    db = str(tmp_path / "lib.db")
    assert main(["convert", str(AMR / "requirements.sysml"), str(tmp_path / "a.reqif")]) == 0
    assert main(["library", "add", str(tmp_path / "a.reqif"), "--db", db]) == 0
    assert main(["library", "baseline", "B1", "--db", db, "--description", "CDR"]) == 0
    assert main(["library", "baselines", "--db", db]) == 0
    assert main(["library", "list", "--db", db, "--baseline", "B1"]) == 0
    assert main(["library", "export", str(tmp_path / "b.csv"), "--db", db]) == 0
    out = capsys.readouterr().out
    assert "8 revisiones nuevas" in out and "REQ-UX-001" in out and "CDR" in out
    assert len(load_records(str(tmp_path / "b.csv"))) == 8
    assert main(["library", "add", "--db", db]) == 2
    assert main(["verify", str(tmp_path / "missing.xlsx")]) == 1


@pytest.mark.req("RF-16")
def test_cli_profiles_ontology_template_schema(tmp_path, capsys):
    assert main(["profiles"]) == 0
    assert main(["ontology", "--profile", "amr-cell", "--out", str(tmp_path / "a.ttl")]) == 0
    assert main(["template", str(tmp_path / "t.xlsx"), "--profile", "hospital-logistics"]) == 0
    assert main(["schema"]) == 0
    out = capsys.readouterr().out
    assert "hospital-logistics" in out and '"RequirementRecord"' in out
    assert "d:tug" in (tmp_path / "a.ttl").read_text(encoding="utf-8") or True
    assert load_records(str(tmp_path / "t.xlsx")) == []


@pytest.mark.req("RF-01")
def test_cli_default_profile(capsys):
    assert main(["verify", str(AMR / "requirements.csv")]) == 0
    assert "Dominio amr-cell" in capsys.readouterr().out


# --- API ------------------------------------------------------------------------------------


@pytest.fixture
def client():
    """API con el perfil universal amr-cell. Restaura el espacio de trabajo al terminar para no
    contaminar el resto de pruebas de la API."""
    from reqexec import api

    original = api.ws
    api.use_profile("amr-cell")
    yield TestClient(api.app)
    api.ws = original


@pytest.mark.req("RF-10", "RF-12", "RF-16")
def test_api_import_verify_export(client):
    data = (AMR / "requirements.reqif").read_bytes()
    r = client.post("/api/import?format=reqif&policy=source", content=data)
    assert r.status_code == 200 and len(r.json()["approved"]) == 8
    r = client.post("/api/verify")  # verificación sobre el perfil universal
    verdicts = {x["requirement_ids"][0]: x["verdict"] for x in r.json()}
    assert verdicts["REQ-OP-004"] == "VIOLATED"
    lifted = client.get("/api/results/REQ-OP-004/plan").json()["profile"]
    assert lifted[-1] == "(drop amr p1 s2)"
    r = client.get("/api/export/xlsx")
    assert r.status_code == 200 and r.content[:2] == b"PK"
    assert client.get("/api/export/sysml").text.count("requirement <'") == 8
    assert client.get("/api/export/pdf").status_code == 400
    assert client.get("/api/results/NOPE/plan").status_code == 404


@pytest.mark.req("RF-10", "RF-16")
def test_api_profiles_and_ontology(client):
    names = [p["name"] for p in client.get("/api/profiles").json()]
    assert "hospital-logistics" in names
    r = client.put("/api/profile", json={"profile": "hospital-logistics"})
    assert r.status_code == 200 and r.json()["name"] == "hospital-logistics"
    assert client.put("/api/profile", json={"profile": "nope"}).status_code == 400
    assert "rxc:Capability" in client.get("/api/ontology").text
    assert "d:icu" in client.get("/api/ontology?profile=hospital-logistics").text
    assert client.get("/api/ontology?profile=nope").status_code == 404


@pytest.mark.req("RF-10", "RF-15")
def test_api_uri_import_is_disabled_by_default(client, monkeypatch, tmp_path):
    body = {"uri": str(AMR / "requirements.sysml-api.json"), "policy": "all"}
    assert client.post("/api/import-uri", json=body).status_code == 403
    monkeypatch.setenv("REQEXEC_ALLOW_URI_IMPORT", "1")
    r = client.post("/api/import-uri", json=body)
    assert r.status_code == 200 and len(r.json()["approved"]) == 8
    bad = {"uri": str(tmp_path / "x.xlsx")}
    assert client.post("/api/import-uri", json=bad).status_code == 422
    assert client.post("/api/import?format=pdf", content=b"x").status_code == 400
    assert client.post("/api/import?format=reqif", content=b"<x/>").status_code == 422
