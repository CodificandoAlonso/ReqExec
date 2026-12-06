"""Pruebas del grafo RDF de trazabilidad validado con SHACL (RF-13)."""

import pytest
from rdflib import Literal

from reqexec.cli import main
from reqexec.trace import OSLC_QM, chain, node, trace_graph, validate
from reqexec.workspace import Workspace


@pytest.fixture(scope="module")
def graph():
    ws = Workspace()
    ws.load_file()
    ws.verify_all()
    ws.add("el robot nunca debe entrar a S2", "REQ-NEW")  # sin aprobar: llega solo a la IR
    return trace_graph(ws)


@pytest.mark.req("RF-13")
def test_demo_graph_conforms_to_shacl(graph):
    conforms, report = validate(graph)
    assert conforms, report


@pytest.mark.req("RF-13")
def test_sparql_returns_the_whole_chain(graph):
    c = chain(graph, "REQ-OP-004")
    assert c["status"] == "VIOLATED"
    assert c["problem"] == str(node("problem", "REQ-OP-004"))
    assert c["plan"] == str(node("plan", "REQ-OP-004"))
    nf = chain(graph, "REQ-UX-001")  # no formalizable: del IR al veredicto, sin problema
    assert nf["status"] == "NOT_FORMALIZABLE" and "problem" not in nf
    assert chain(graph, "REQ-NEW") == {}


@pytest.mark.req("RF-13")
def test_broken_graph_fails_shacl(graph):
    g = graph + graph  # copia
    g.set((node("result", "REQ-OP-001"), OSLC_QM.status, Literal("MAYBE")))
    conforms, report = validate(g)
    assert not conforms and "MAYBE" in report


@pytest.mark.req("RF-13")
def test_cli_exports_turtle(tmp_path):
    out = tmp_path / "trace.ttl"
    assert main(["verify", "--trace", str(out), "--report", str(tmp_path / "r.html")]) == 0
    assert "oslc_qm:TestResult" in out.read_text(encoding="utf-8")
