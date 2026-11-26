"""Ejemplos: los requisitos de la demo en todos los formatos, generados desde una única fuente.

La fuente de verdad son los ficheros que ya existen en el repositorio
(``examples/amr-cell/requirements.yaml`` + ``llm-cache.yaml``): de ellos se construyen los
registros canónicos y se escriben ``examples/amr-cell/requirements.{xlsx,csv,reqif,sysml,rdf}``
y el volcado de la SysML v2 API. Así los ejemplos nunca divergen del oráculo de la demo, y las
pruebas comprueban que **todos los formatos producen los mismos registros** (prueba de
equivalencia entre formatos).

Uso: ``reqexec examples`` o ``make examples``.

Requisitos: RF-14
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

from reqexec.canonical import (
    LinkKind,
    Priority,
    RequirementRecord,
    RequirementType,
    Status,
    TraceLink,
    VerificationMethod,
)
from reqexec.model import Requirement
from reqexec.sources.sysml_api import to_elements

REPO_ROOT = Path(__file__).resolve().parents[2]
AMR_DIR = REPO_ROOT / "examples" / "amr-cell"
HOSPITAL_DIR = REPO_ROOT / "examples" / "hospital-logistics"
DEMO_REQS = AMR_DIR / "requirements.yaml"
DEMO_CACHE = AMR_DIR / "llm-cache.yaml"
FIXED_TIME = datetime(2026, 1, 1, tzinfo=UTC)

#: Atributos de ciclo de vida de la demo (no estaban en el YAML original).
_META: dict[str, dict[str, Any]] = {
    "REQ-OP-001": {
        "type": RequirementType.FUNCTIONAL,
        "priority": Priority.CRITICAL,
        "title": "Misión de entrega",
        "source": "Jefe de célula",
    },
    "REQ-OP-003": {
        "type": RequirementType.OPERATIONAL,
        "priority": Priority.HIGH,
        "title": "Batería mínima 20 %",
        "parent": "REQ-OP-001",
    },
    "REQ-SAF-002": {
        "type": RequirementType.SAFETY,
        "priority": Priority.CRITICAL,
        "title": "Zona restringida",
        "source": "ISO 3691-4",
    },
    "REQ-OP-004": {
        "type": RequirementType.SAFETY,
        "priority": Priority.HIGH,
        "title": "Solo piezas inspeccionadas",
        "source": "Calidad",
    },
    "REQ-OP-005": {
        "type": RequirementType.OPERATIONAL,
        "priority": Priority.MEDIUM,
        "title": "Batería mínima 60 %",
        "parent": "REQ-OP-001",
    },
    "REQ-OP-006": {
        "type": RequirementType.OPERATIONAL,
        "priority": Priority.MEDIUM,
        "title": "Sin carga en misión",
        "parent": "REQ-OP-001",
    },
    "REQ-OP-007": {
        "type": RequirementType.PERFORMANCE,
        "priority": Priority.MEDIUM,
        "title": "Misión en ≤ 10 acciones",
        "parent": "REQ-OP-001",
    },
    "REQ-UX-001": {
        "type": RequirementType.USABILITY,
        "priority": Priority.LOW,
        "title": "Interfaz intuitiva",
        "source": "Operarios",
    },
}


def demo_records() -> list[RequirementRecord]:
    """Los 8 requisitos de la demo como registros canónicos (formalizados y aprobados)."""
    entries = yaml.safe_load(DEMO_REQS.read_text(encoding="utf-8"))
    cache = {
        " ".join(e["text"].lower().split()): e
        for e in yaml.safe_load(DEMO_CACHE.read_text(encoding="utf-8"))
    }
    records = []
    for entry in entries:
        ir = cache[" ".join(entry["text"].lower().split())]
        req = Requirement.model_validate({**ir, "id": entry["id"], "text": entry["text"]})
        meta = dict(_META.get(entry["id"], {}))
        parent = meta.pop("parent", None)
        links = [TraceLink(kind=LinkKind.DERIVES_FROM, target=parent)] if parent else []
        records.append(
            RequirementRecord.from_requirement(
                req,
                status=Status.APPROVED,
                verification_method=(
                    VerificationMethod.INSPECTION
                    if req.pattern.value == "NOT_FORMALIZABLE"
                    else VerificationMethod.ANALYSIS
                ),
                owner="equipo-reqexec",
                links=links,
                **meta,
            )
        )
    return records


HOSPITAL_SOURCE = HOSPITAL_DIR / "requirements.yaml"


def hospital_rows() -> list[dict[str, Any]]:
    return list(yaml.safe_load(HOSPITAL_SOURCE.read_text(encoding="utf-8")))


def hospital_records() -> list[RequirementRecord]:
    """Requisitos del perfil hospital-logistics (sin la columna de oráculo ``expected``)."""
    from reqexec.canonical import record_from_flat

    return [
        record_from_flat({k: v for k, v in row.items() if k != "expected"})
        for row in hospital_rows()
    ]


def hospital_expected() -> dict[str, str]:
    return {row["id"]: row["expected"] for row in hospital_rows()}


def build_examples(root: Path = REPO_ROOT) -> list[Path]:
    """Escribe los ejemplos en todos los formatos bajo ``root`` (por defecto, el repositorio),
    con las mismas rutas relativas que en el repositorio. Salida reproducible (fecha fija)."""
    from reqexec.ontology.owl import core_turtle
    from reqexec.sources.oslc import to_rdf
    from reqexec.sources.reqif import write_reqif
    from reqexec.sources.sysml import library_text, write_sysml
    from reqexec.sources.tabular import write_requirements_csv, write_requirements_xlsx

    amr = root / AMR_DIR.relative_to(REPO_ROOT)
    hos = root / HOSPITAL_DIR.relative_to(REPO_ROOT)
    pkg = root / Path(__file__).resolve().parent.relative_to(REPO_ROOT)
    paths = {
        "xlsx": amr / "requirements.xlsx",
        "csv": amr / "requirements.csv",
        "reqif": amr / "requirements.reqif",
        "sysml": amr / "requirements.sysml",
        "rdf": amr / "requirements.rdf",
        "json": amr / "requirements.sysml-api.json",
        "lib": pkg / "data" / "sysml" / "ReqExecLibrary.sysml",
        "hxlsx": hos / "requirements.xlsx",
        "hreqif": hos / "requirements.reqif",
        "template": pkg / "data" / "templates" / "requirements-template.xlsx",
        "owl": pkg / "ontology" / "core.ttl",
        "schema": pkg / "data" / "schema" / "requirement-record.schema.json",
    }
    for path in paths.values():
        path.parent.mkdir(parents=True, exist_ok=True)
    records = demo_records()
    write_requirements_xlsx(paths["xlsx"], records, vocabulary_rows("amr-cell"))
    write_requirements_csv(paths["csv"], records)
    write_reqif(paths["reqif"], records, title="AMR cell requirements", timestamp=FIXED_TIME)
    write_sysml(paths["sysml"], records, package="AmrCellRequirements")
    paths["rdf"].write_text(to_rdf(records), encoding="utf-8")
    paths["json"].write_text(
        json.dumps(to_elements(records, "AmrCellRequirements"), indent=1, ensure_ascii=False)
        + "\n",
        "utf-8",
    )
    paths["lib"].write_text(library_text(), encoding="utf-8")
    hospital = hospital_records()
    write_requirements_xlsx(paths["hxlsx"], hospital, vocabulary_rows("hospital-logistics"))
    write_reqif(paths["hreqif"], hospital, title="Hospital logistics", timestamp=FIXED_TIME)
    write_requirements_xlsx(paths["template"], [], vocabulary_rows("amr-cell"))
    # Artefactos generados del núcleo: OWL (Turtle) y JSON Schema del registro canónico.
    paths["owl"].write_text(core_turtle(), encoding="utf-8")
    paths["schema"].write_text(
        json.dumps(RequirementRecord.model_json_schema(), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return list(paths.values())


def vocabulary_rows(profile: str) -> list[list[str]]:
    """Filas de la hoja de ayuda con el vocabulario de un perfil (para quien rellena la hoja)."""
    from reqexec.ontology import load_profile

    domain = load_profile(profile)
    vocab = domain.vocabulary
    rows = [["Perfil", profile, domain.profile.get("description", "")]]
    rows += [["Variable", k, v.get("description", "")] for k, v in vocab["variables"].items()]
    rows += [
        ["Invariante", k, v.get("description", "")]
        for k, v in vocab.get("invariant_variables", {}).items()
    ]
    rows += [["Acción", k, v.get("description", "")] for k, v in vocab["actions"].items()]
    rows += [
        ["Objeto", k, f"{v['class']}: {v.get('description', '')}"]
        for k, v in domain.profile["individuals"].items()
    ]
    return rows
