"""Exportación del núcleo y de un perfil a OWL 2 (Turtle), sin dependencias.

Sirve para la interoperabilidad semántica: abrir el dominio en Protégé, alinearlo con otras
ontologías (CORA/IEEE 1872, SOSA/SSN, BFO) o cargarlo en un triplestore junto al grafo de
trazabilidad (RF-13). La fuente de verdad sigue siendo YAML; el Turtle se genera.

- Clases del núcleo -> ``owl:Class`` en ``rxc:``; sus alineamientos -> ``rxc:alignedWith``
  (anotación con la referencia textual, p. ej. ``"ieee1872_cora:Robot"``).
- Propiedades de estado -> ``owl:ObjectProperty`` / ``owl:DatatypeProperty`` con dominio y rango.
- Perfil -> subclases (``rdfs:subClassOf``), individuos (``owl:NamedIndividual``) y hechos del
  escenario (``rxc:connectedTo``, ``rxc:offers``, ``rxc:locatedAt``…).

Requisitos: RF-16
"""

from __future__ import annotations

import re
from typing import Any

from reqexec.ontology.universal import UniversalDomain, load_core

PREFIXES = """\
@prefix owl:  <http://www.w3.org/2002/07/owl#> .
@prefix rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd:  <http://www.w3.org/2001/XMLSchema#> .
@prefix rxc:  <{core_iri}> .
"""


def _lit(text: Any) -> str:
    s = str(text).replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")
    return f'"{s}"'


def _local(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_]", "_", name)


def _camel(name: str) -> str:
    head, *rest = name.split("_")
    return head + "".join(p.capitalize() for p in rest)


def core_turtle(core: dict[str, Any] | None = None) -> str:
    core = core or load_core()
    out = [PREFIXES.format(core_iri=core["iri"])]
    out.append(f"<{core['iri'].rstrip('#')}> a owl:Ontology ;")
    out.append(f"    owl:versionInfo {_lit(core['version'])} ;")
    out.append(f"    rdfs:label {_lit('ReqExec universal core')} .\n")
    out.append("rxc:alignedWith a owl:AnnotationProperty ;")
    out.append(f"    rdfs:comment {_lit('Alineamiento propuesto con una ontología externa')} .\n")
    for name, spec in core["classes"].items():
        out.append(f"rxc:{name} a owl:Class ;")
        for key, ref in spec.get("aligns", {}).items():
            out.append(f"    rxc:alignedWith {_lit(f'{key}:{ref}')} ;")
        out.append(f"    rdfs:comment {_lit(spec.get('description', ''))} .\n")
    for name, spec in core["properties"].items():
        boolean = spec["range"] == "boolean"
        kind = "owl:DatatypeProperty" if boolean else "owl:ObjectProperty"
        rng = "xsd:boolean" if boolean else f"rxc:{spec['range']}"
        out.append(f"rxc:{_camel(name)} a {kind} ;")
        out.append(f"    rdfs:domain rxc:{spec['domain']} ; rdfs:range {rng} ;")
        out.append(f"    rdfs:comment {_lit(spec.get('description', ''))} .\n")
    for name, spec in core["resources"].items():
        out.append(f"rxc:{_camel(name)} a owl:DatatypeProperty ;")
        out.append(f"    rdfs:domain rxc:{spec['domain']} ; rdfs:range xsd:integer ;")
        out.append(f"    rdfs:comment {_lit(spec.get('description', ''))} .\n")
    for name in ("connectedTo", "offers", "locatedAt"):
        out.append(f"rxc:{name} a owl:ObjectProperty .")
    out.append("rxc:restricted a owl:DatatypeProperty ; rdfs:range xsd:boolean .")
    return "\n".join(out) + "\n"


def profile_turtle(domain: UniversalDomain) -> str:
    """Núcleo + perfil (TBox de dominio y ABox del escenario) en un único documento."""
    p = domain.profile
    base = f"https://w3id.org/reqexec/profile/{domain.name}#"
    out = [core_turtle(domain.core), f"@prefix d: <{base}> .\n"]
    for name, spec in p.get("classes", {}).items():
        parent = spec["subclass_of"]
        parent_ref = f"rxc:{parent}" if parent in domain.core["classes"] else f"d:{parent}"
        out.append(f"d:{_local(name)} a owl:Class ; rdfs:subClassOf {parent_ref} ;")
        out.append(f"    rdfs:comment {_lit(spec.get('description', ''))} .")
    out.append("")
    for name, spec in p.get("individuals", {}).items():
        out.append(f"d:{_local(name)} a owl:NamedIndividual , d:{_local(spec['class'])} ;")
        out.append(f"    rdfs:comment {_lit(spec.get('description', ''))} .")
    sc = domain.scenario
    out.append("")
    for a, b in sc.get("connections", []):
        out.append(f"d:{_local(a)} rxc:connectedTo d:{_local(b)} .")
    for loc, caps in sc.get("offers", {}).items():
        for c in caps:
            out.append(f"d:{_local(loc)} rxc:offers d:{_local(c)} .")
    for item, st in sc.get("items", {}).items():
        if st.get("at"):
            out.append(f"d:{_local(item)} rxc:locatedAt d:{_local(st['at'])} .")
    for agent, st in sc.get("agents", {}).items():
        out.append(f"d:{_local(agent)} rxc:locatedAt d:{_local(st['at'])} .")
    for loc in sc.get("restricted", []):
        out.append(f"d:{_local(loc)} rxc:restricted true .")
    return "\n".join(out) + "\n"
