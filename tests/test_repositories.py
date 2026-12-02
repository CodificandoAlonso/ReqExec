"""Pruebas de los repositorios: SysML v2 API, OSLC RM y biblioteca SQLite (sin red)."""

import json
import os
import uuid

import pytest
from helpers import content

from reqexec.model import Verdict, VerificationResult
from reqexec.sources import SourceError
from reqexec.sources.library import RequirementLibrary
from reqexec.sources.oslc import OslcRmSource, parse_rdf, to_rdf
from reqexec.sources.sysml_api import SysmlApiSource, publish, urllib_get
from reqexec.sources.sysml_api import to_elements as sysml_api_dump

BASE = "https://mbse.example.com/api"


def by_id(records):
    """Contenido ordenado por id: la SysML v2 API no garantiza el orden de los elementos."""
    return sorted(content(records), key=lambda r: r["id"])


class FakeSysmlServer:
    """Servidor SysML v2 API & Services en memoria, con paginación por cabecera Link."""

    def __init__(self, elements, page=7):
        self.elements = elements
        self.page = page
        self.calls = []

    def __call__(self, url):
        self.calls.append(url)
        if url == f"{BASE}/projects/P1":
            return {"@id": "P1", "@type": "Project", "defaultBranch": {"@id": "B-main"}}, {}
        if url == f"{BASE}/projects/P1/branches":
            return [{"@id": "B-main", "name": "main"}, {"@id": "B-dev", "name": "dev"}], {}
        if url.startswith(f"{BASE}/projects/P1/branches/"):
            return {"@id": url.rsplit("/", 1)[1], "head": {"@id": "C42"}}, {}
        if "/commits/C42/elements" in url:
            start = int(url.split("start=")[1]) if "start=" in url else 0
            chunk = self.elements[start : start + self.page]
            headers = {}
            if start + self.page < len(self.elements):
                nxt = f"{BASE}/projects/P1/commits/C42/elements?start={start + self.page}"
                headers["Link"] = f'<{nxt}>; rel="next"'
            return chunk, headers
        raise AssertionError(url)


@pytest.mark.req("RF-15")
def test_sysml_api_default_branch_and_pagination(amr_records):
    server = FakeSysmlServer(sysml_api_dump(amr_records))
    src = SysmlApiSource(base_url=BASE, project="P1", http=server)
    records = list(src.records())
    assert by_id(records) == by_id(amr_records)
    assert records[0].provenance.revision == "C42"
    pages = [c for c in server.calls if "/elements" in c]
    assert len(pages) > 3  # ha seguido la paginación
    assert "page%5Bsize%5D=500" in pages[0]


@pytest.mark.req("RF-15")
def test_sysml_api_named_branch_and_errors(amr_records):
    server = FakeSysmlServer(sysml_api_dump(amr_records))
    src = SysmlApiSource(base_url=BASE, project="P1", branch="dev", http=server)
    assert src.resolve_commit() == "C42"
    assert f"{BASE}/projects/P1/branches/B-dev" in server.calls
    with pytest.raises(SourceError, match="rama"):
        SysmlApiSource(base_url=BASE, project="P1", branch="x", http=server).resolve_commit()
    with pytest.raises(ValueError):
        SysmlApiSource()


@pytest.mark.req("RF-15")
def test_sysml_api_derived_text_and_literals(tmp_path):
    """Lee el atributo derivado ``text``, ``reqId`` y literales booleanos/enteros."""
    elements = [
        {
            "@id": "r",
            "@type": "RequirementDefinition",
            "reqId": "R-9",
            "text": ["Texto."],
            "ownedElement": [{"@id": "m"}],
        },
        {
            "@id": "m",
            "@type": "MetadataUsage",
            "metadataDefinition": {"@id": "d"},
            "ownedRelationship": [{"@id": "rel"}],
        },
        {"@id": "rel", "@type": "OwningMembership", "ownedRelatedElement": [{"@id": "f"}]},
        {"@id": "d", "@type": "MetadataDefinition", "declaredName": "ISO29148"},
        {"@id": "f", "@type": "ReferenceUsage", "name": "status", "ownedElement": [{"@id": "l"}]},
        {"@id": "l", "@type": "LiteralString", "value": "APPROVED"},
        {"@id": "x", "@type": "PartUsage", "declaredName": "ignored"},
    ]
    path = tmp_path / "dump.json"
    path.write_text(json.dumps({"elements": elements}), encoding="utf-8")
    (rec,) = SysmlApiSource(export_file=path).records()
    assert (rec.id, rec.text, rec.status.value) == ("R-9", "Texto.", "APPROVED")


class FakeSysmlWriter:
    """Recibe los POST de :func:`publish` como lo haría la API (proyecto y *commit*)."""

    def __init__(self):
        self.posts = []

    def __call__(self, url, body):
        self.posts.append((url, body))
        return {"@id": "P1"} if url.endswith("/projects") else {"@id": "C42"}

    def elements(self):
        (_, commit) = self.posts[1]
        return [change["payload"] for change in commit["change"]]


@pytest.mark.req("RF-15")
def test_sysml_api_publish_round_trip(amr_records):
    """Publicar y volver a leer del servidor da los mismos requisitos."""
    writer = FakeSysmlWriter()
    assert publish(BASE + "/", amr_records, name="Demo", http=writer) == ("P1", "C42")
    (url, project), (curl, commit) = writer.posts
    assert (url, project) == (f"{BASE}/projects", {"@type": "Project", "name": "Demo"})
    assert curl == f"{BASE}/projects/P1/commits" and commit["@type"] == "Commit"
    # la API exige UUID: no queda ningún identificador local
    for change in commit["change"]:
        assert change["@type"] == "DataVersion"
        assert change["identity"]["@id"] == change["payload"]["@id"]
        uuid.UUID(change["payload"]["@id"])
    assert "req-0" not in json.dumps(commit)
    server = FakeSysmlServer(writer.elements())
    records = list(SysmlApiSource(base_url=BASE, project="P1", http=server).records())
    assert by_id(records) == by_id(amr_records)


@pytest.mark.req("RF-15")
def test_cli_publish_prints_import_uri(monkeypatch, capsys):
    from reqexec.cli import main
    from reqexec.sources import sysml_api

    writer = FakeSysmlWriter()
    monkeypatch.setattr(sysml_api, "urllib_post", lambda token=None: writer)
    assert main(["publish", "examples/amr-cell/requirements.sysml", "http://h:9000/"]) == 0
    assert capsys.readouterr().out.strip() == "sysmlv2+http://h:9000?project=P1"


@pytest.mark.req("RF-15")
def test_sysml_api_http_errors_are_source_errors(monkeypatch):
    monkeypatch.setenv("REQEXEC_SYSML_API_TIMEOUT", "1")
    with pytest.raises(SourceError, match="SysML v2 API"):
        urllib_get()("http://127.0.0.1:9/projects")  # puerto sin servicio


@pytest.mark.req("RF-15")
@pytest.mark.skipif(
    not os.environ.get("REQEXEC_SYSML_API_URL"),
    reason="sin servidor SysML v2 API (make sysml-api y REQEXEC_SYSML_API_URL)",
)
def test_sysml_api_real_server(amr_records):
    """Contra un servidor real (la Pilot Implementation de ``make sysml-api``)."""
    base = os.environ["REQEXEC_SYSML_API_URL"]
    project, commit = publish(base, amr_records, name="ReqExecTest")
    records = list(SysmlApiSource(base_url=base, project=project).records())
    assert by_id(records) == by_id(amr_records)
    assert records[0].provenance.revision == commit


# --- OSLC RM --------------------------------------------------------------------------------


@pytest.mark.req("RF-15")
def test_oslc_paging_and_parents(amr_records):
    first, second = amr_records[:4], amr_records[4:]
    page1 = to_rdf(first).replace(
        "</rdf:RDF>",
        '<oslc:ResponseInfo rdf:about="q"><oslc:nextPage rdf:resource="https://rm/q?page=2"/>'
        "</oslc:ResponseInfo></rdf:RDF>",
    )
    pages = {"https://rm/q?": page1.encode(), "https://rm/q?page=2": to_rdf(second).encode()}

    def http(url):
        key = url.split("oslc.")[0] if "oslc." in url else url
        return pages[key]

    src = OslcRmSource(query_base="https://rm/q", http=http)
    records = list(src.records())
    assert content(records) == content(amr_records)


@pytest.mark.req("RF-15")
def test_oslc_rdf_description_form():
    rdf = b"""<?xml version="1.0"?>
<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"
         xmlns:dcterms="http://purl.org/dc/terms/" xmlns:oslc_rm="http://open-services.net/ns/rm#">
  <rdf:Description rdf:about="https://rm/req/1">
    <rdf:type rdf:resource="http://open-services.net/ns/rm#Requirement"/>
    <dcterms:identifier>RM-1</dcterms:identifier>
    <dcterms:title>Solo titulo</dcterms:title>
  </rdf:Description>
  <oslc_rm:Requirement rdf:about="https://rm/req/2">
    <dcterms:identifier>RM-2</dcterms:identifier>
    <dcterms:description rdf:parseType="Literal"><div xmlns="http://www.w3.org/1999/xhtml">
      Texto <b>rico</b></div></dcterms:description>
    <oslc_rm:decomposes rdf:resource="https://rm/req/1"/>
  </oslc_rm:Requirement>
</rdf:RDF>"""
    flats, nxt = parse_rdf(rdf)
    assert nxt is None
    assert flats[0]["text"] == "Solo titulo"
    assert flats[1]["text"] == "Texto rico" and flats[1]["parent"] == "RM-1"
    with pytest.raises(SourceError):
        parse_rdf(b"<<")


# --- biblioteca -----------------------------------------------------------------------------


@pytest.mark.req("RF-15")
def test_library_revisions_baselines_and_evidence(tmp_path, amr_records):
    db = tmp_path / "lib.db"
    with RequirementLibrary(db) as lib:
        assert all(r.created for r in lib.put_all(amr_records, author="ana"))
        assert not any(r.created for r in lib.put_all(amr_records))  # idempotente
        assert lib.create_baseline("B1", "Revisión de diseño") == len(amr_records)
        changed = amr_records[0].model_copy(update={"text": "Texto revisado."})
        assert lib.put(changed).revision == 2
        res = VerificationResult(
            requirement_ids=[changed.id],
            verdict=Verdict.SATISFIED,
            explanation="ok",
            plan=["(a)"],
            plan_validated=True,
        )
        assert lib.save_results([res], "amr-cell") == 1
        with pytest.raises(SourceError, match="inmutables"):
            lib.create_baseline("B1")
        assert [h["revision"] for h in lib.history(changed.id)] == [1, 2]
        assert lib.results(changed.id)[0]["verdict"] == "SATISFIED"
        assert lib.get(changed.id, 1).text == amr_records[0].text
        with pytest.raises(KeyError):
            lib.get("nope")
        assert lib.baselines()[0]["name"] == "B1"
    with RequirementLibrary(db) as lib:
        latest = list(lib.records())
    with RequirementLibrary(db, baseline="B1") as lib:
        frozen = list(lib.records())
    assert [r.id for r in latest] == [r.id for r in amr_records]  # orden de alta
    assert latest[0].text == "Texto revisado." and frozen[0].text == amr_records[0].text
    assert latest[0].provenance.revision == "2"
    with (
        RequirementLibrary(db, baseline="B9") as lib,
        pytest.raises(SourceError, match="línea base"),
    ):
        list(lib.records())


@pytest.mark.req("RF-15")
def test_library_migrates_schema_v1(tmp_path):
    db = tmp_path / "old.db"
    with RequirementLibrary(db) as lib:  # se simula una biblioteca creada con el esquema 1
        lib.db.execute("ALTER TABLE verification_result ADD COLUMN domain_version TEXT")
        lib.db.execute("DELETE FROM schema_version")
        lib.db.execute("INSERT INTO schema_version(version) VALUES (1)")
        lib.db.commit()
    with RequirementLibrary(db) as lib:
        cols = [r[1] for r in lib.db.execute("PRAGMA table_info(verification_result)")]
        assert "domain_version" not in cols
        assert lib.db.execute("SELECT MAX(version) FROM schema_version").fetchone()[0] == 2
