"""Grafo RDF de trazabilidad: requisito -> IR -> problema PDDL -> veredicto -> plan.

Vocabularios estándar: OSLC RM (``oslc_rm:Requirement``), OSLC QM (``oslc_qm:TestResult`` con
``oslc_qm:status``) y PROV-O (``prov:wasDerivedFrom`` entre cada paso). La IR, el problema y el
plan usan el espacio ``rx:`` propio. El grafo se valida con las formas SHACL de
``trace-shapes.ttl`` y la consulta SPARQL :data:`CHAIN` devuelve la cadena de un requisito.

Requisitos: RF-13
"""

from __future__ import annotations

from pathlib import Path

from pyshacl import validate as shacl_validate
from rdflib import RDF, Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, PROV
from rdflib.query import ResultRow

from reqexec.workspace import Workspace

RX = Namespace("urn:reqexec:ns#")
OSLC_RM = Namespace("http://open-services.net/ns/rm#")
OSLC_QM = Namespace("http://open-services.net/ns/qm#")
SHAPES = Path(__file__).with_name("trace-shapes.ttl")

CHAIN = """
SELECT ?req ?ir ?problem ?result ?status ?plan WHERE {
    ?req dcterms:identifier ?id .
    ?ir a rx:IR ; prov:wasDerivedFrom ?req .
    OPTIONAL { ?problem a rx:Problem ; prov:wasDerivedFrom ?ir . }
    ?result a oslc_qm:TestResult ; oslc_qm:status ?status ; prov:wasDerivedFrom ?from .
    FILTER (?from = ?ir || ?from = ?problem)
    OPTIONAL { ?result rx:evidence ?plan . }
}
"""


def node(kind: str, req_id: str) -> URIRef:
    return URIRef(f"urn:reqexec:{kind}:{req_id}")


def trace_graph(ws: Workspace) -> Graph:
    """El grafo de un espacio de trabajo; los requisitos sin verificar llegan hasta la IR."""
    g = Graph()
    for prefix, ns in (("rx", RX), ("oslc_rm", OSLC_RM), ("oslc_qm", OSLC_QM)):
        g.bind(prefix, ns)
    for rid, req in ws.requirements.items():
        r, ir = node("requirement", rid), node("ir", rid)
        g.add((r, RDF.type, OSLC_RM.Requirement))
        g.add((r, DCTERMS.identifier, Literal(rid)))
        g.add((r, DCTERMS.description, Literal(req.text)))
        g.add((ir, RDF.type, RX.IR))
        g.add((ir, PROV.wasDerivedFrom, r))
        g.add((ir, RX.pattern, Literal(req.pattern.value)))
        g.add((ir, RX.approved, Literal(req.approved)))
        result = ws.results.get(rid)
        if result is None:
            continue
        source = ir
        if result.problem_pddl:
            source = node("problem", rid)
            g.add((source, RDF.type, RX.Problem))
            g.add((source, PROV.wasDerivedFrom, ir))
            g.add((source, RX.pddl, Literal(result.problem_pddl)))
        res = node("result", rid)
        g.add((res, RDF.type, OSLC_QM.TestResult))
        g.add((res, OSLC_QM.status, Literal(result.verdict.value)))
        g.add((res, DCTERMS.description, Literal(result.explanation)))
        g.add((res, PROV.wasDerivedFrom, source))
        if result.plan:
            plan = node("plan", rid)
            g.add((plan, RDF.type, RX.Plan))
            g.add((plan, PROV.wasDerivedFrom, source))
            g.add((plan, RX.validated, Literal(result.plan_validated)))
            g.add((plan, RX.steps, Literal("\n".join(result.plan))))
            g.add((res, RX.evidence, plan))
    return g


def validate(g: Graph) -> tuple[bool, str]:
    """Valida el grafo con SHACL: (sin violaciones, informe en texto)."""
    conforms, _, text = shacl_validate(g, shacl_graph=str(SHAPES))
    return bool(conforms), str(text)


def chain(g: Graph, req_id: str) -> dict[str, str]:
    """La cadena completa de un requisito con la consulta SPARQL :data:`CHAIN`."""
    ns = {"rx": RX, "oslc_qm": OSLC_QM, "prov": PROV, "dcterms": DCTERMS}
    found = g.query(CHAIN, initNs=ns, initBindings={"id": Literal(req_id)})
    rows = [r for r in found if isinstance(r, ResultRow)]
    return {k: str(v) for k, v in rows[0].asdict().items()} if rows else {}
