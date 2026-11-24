"""Modelo canónico de requisito, independiente del formato de origen.

Todos los formatos y repositorios (Excel, CSV, ReqIF, SysML v2, OSLC RM, biblioteca SQLite)
se traducen a :class:`RequirementRecord` y desde él a la IR de ReqExec
(:class:`reqexec.model.Requirement`). Así, añadir un formato nuevo solo exige escribir un
lector a este modelo; el resto del sistema no cambia (patrón *canonical data model*).

Atributos: se toman de ISO/IEC/IEEE 29148:2018 («Requirements engineering»), que enumera los
atributos que debe gestionar un requisito: identificación, enunciado, prioridad, estado,
método de verificación, justificación, origen, propietario y trazabilidad. La parte formal
(``formal``) es la IR de ReqExec sin los campos de ciclo de vida, de modo que un requisito
que ya llega formalizado desde la herramienta corporativa no necesita pasar por el LLM.

Decisiones (ver ``docs/ADR-008``):

- Los enumerados aceptan sinónimos en español e inglés y mayúsculas/minúsculas arbitrarias,
  porque en una empresa los datos vienen de hojas rellenadas a mano.
- ``attributes`` conserva cualquier atributo desconocido (round-trip sin pérdidas).
- ``content_hash`` identifica el contenido (sin procedencia), y es la base del versionado de
  la biblioteca y de la detección de cambios entre importaciones.

Requisitos: RF-14
"""

from __future__ import annotations

import hashlib
import json
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field, field_validator

from reqexec.conditions import (
    format_conditions,
    format_invariant,
    parse_conditions,
    parse_invariant,
)
from reqexec.model import Condition, Invariant, Pattern, Requirement

# --- enumerados ISO/IEC/IEEE 29148 ----------------------------------------------------------


class RequirementType(StrEnum):
    """Tipos de requisito (ISO/IEC/IEEE 29148:2018, cláusula 5.2)."""

    FUNCTIONAL = "FUNCTIONAL"
    PERFORMANCE = "PERFORMANCE"
    INTERFACE = "INTERFACE"
    OPERATIONAL = "OPERATIONAL"
    SAFETY = "SAFETY"
    SECURITY = "SECURITY"
    USABILITY = "USABILITY"
    CONSTRAINT = "CONSTRAINT"


class Priority(StrEnum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class Status(StrEnum):
    """Estado en el ciclo de vida del requisito en la herramienta de origen."""

    DRAFT = "DRAFT"
    PROPOSED = "PROPOSED"
    APPROVED = "APPROVED"
    BASELINED = "BASELINED"
    REJECTED = "REJECTED"
    DEPRECATED = "DEPRECATED"


#: Estados que significan «una persona lo ha aprobado» en la herramienta de origen.
APPROVED_STATES = {Status.APPROVED, Status.BASELINED}
#: Estados que no se importan para verificar.
INACTIVE_STATES = {Status.REJECTED, Status.DEPRECATED}


class VerificationMethod(StrEnum):
    """Métodos de verificación (ISO/IEC/IEEE 29148:2018, 6.5; INCOSE SE Handbook).

    La verificación por planificación de ReqExec es ``ANALYSIS`` (análisis formal).
    """

    INSPECTION = "INSPECTION"
    ANALYSIS = "ANALYSIS"
    DEMONSTRATION = "DEMONSTRATION"
    TEST = "TEST"


class LinkKind(StrEnum):
    DERIVES_FROM = "DERIVES_FROM"  # el requisito deriva de otro (padre)
    REFINES = "REFINES"
    CONSTRAINS = "CONSTRAINS"  # restricción sobre una misión (CAPABILITY)


_SYNONYMS: dict[str, str] = {
    # estado
    "BORRADOR": "DRAFT",
    "NEW": "DRAFT",
    "NUEVO": "DRAFT",
    "PROPUESTO": "PROPOSED",
    "IN REVIEW": "PROPOSED",
    "EN REVISION": "PROPOSED",
    "EN REVISIÓN": "PROPOSED",
    "APROBADO": "APPROVED",
    "ACCEPTED": "APPROVED",
    "ACEPTADO": "APPROVED",
    "BASELINE": "BASELINED",
    "EN LINEA BASE": "BASELINED",
    "EN LÍNEA BASE": "BASELINED",
    "RECHAZADO": "REJECTED",
    "OBSOLETO": "DEPRECATED",
    "OBSOLETE": "DEPRECATED",
    # prioridad
    "CRITICA": "CRITICAL",
    "CRÍTICA": "CRITICAL",
    "ALTA": "HIGH",
    "MUST": "HIGH",
    "MEDIA": "MEDIUM",
    "SHOULD": "MEDIUM",
    "BAJA": "LOW",
    "COULD": "LOW",
    # verificación
    "INSPECCION": "INSPECTION",
    "INSPECCIÓN": "INSPECTION",
    "ANALISIS": "ANALYSIS",
    "ANÁLISIS": "ANALYSIS",
    "DEMOSTRACION": "DEMONSTRATION",
    "DEMOSTRACIÓN": "DEMONSTRATION",
    "PRUEBA": "TEST",
    "ENSAYO": "TEST",
    # tipo
    "FUNCIONAL": "FUNCTIONAL",
    "RENDIMIENTO": "PERFORMANCE",
    "INTERFAZ": "INTERFACE",
    "OPERACIONAL": "OPERATIONAL",
    "SEGURIDAD": "SAFETY",
    "PROTECCION": "SECURITY",
    "PROTECCIÓN": "SECURITY",
    "CIBERSEGURIDAD": "SECURITY",
    "USABILIDAD": "USABILITY",
    "RESTRICCION": "CONSTRAINT",
    "RESTRICCIÓN": "CONSTRAINT",
}


def _normalize_enum(value: Any) -> Any:
    """Acepta ``"Aprobado"``, ``"approved"``, ``"In Review"``… y devuelve el valor canónico."""
    if value is None or isinstance(value, StrEnum):
        return value
    if isinstance(value, str):
        key = " ".join(value.strip().upper().replace("_", " ").split())
        if not key:
            return None
        return _SYNONYMS.get(key, key.replace(" ", "_"))
    return value


# --- parte formal y procedencia -------------------------------------------------------------


class FormalSpec(BaseModel):
    """La IR de ReqExec sin identificador, texto ni aprobación."""

    pattern: Pattern
    ears: str | None = None
    mission: str | None = None
    goal: list[Condition] = Field(default_factory=list)
    forbidden: list[Condition] = Field(default_factory=list)
    invariant: Invariant | None = None
    action: str | None = None
    max_steps: int | None = Field(default=None, ge=1)
    interpretation: str | None = Field(
        default=None, description="Interpretación formal (campo 'rationale' de la IR)"
    )

    @field_validator("pattern", mode="before")
    @classmethod
    def _pattern(cls, v: Any) -> Any:
        return _normalize_enum(v)


class Provenance(BaseModel):
    """De dónde viene el registro (no forma parte del contenido ni del hash)."""

    format: str = Field(description="xlsx, csv, reqif, sysml, sysml-api, oslc-rm, library…")
    uri: str | None = None
    native_id: str | None = Field(
        default=None, description="Id nativo en el origen (IDENTIFIER ReqIF, @id SysML, URI…)"
    )
    revision: str | None = None


class TraceLink(BaseModel):
    kind: LinkKind
    target: str


class RequirementRecord(BaseModel):
    """Requisito canónico (atributos de ISO/IEC/IEEE 29148 + parte formal opcional)."""

    id: str = Field(min_length=1, pattern=r"^\S+$", description="Identificador único y estable")
    text: str = Field(min_length=1, description="Enunciado en lenguaje natural")
    title: str | None = None
    type: RequirementType | None = None
    priority: Priority | None = None
    status: Status = Status.DRAFT
    verification_method: VerificationMethod | None = None
    rationale: str | None = Field(default=None, description="Justificación de negocio")
    source: str | None = Field(default=None, description="Parte interesada o documento origen")
    owner: str | None = None
    links: list[TraceLink] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    attributes: dict[str, str] = Field(
        default_factory=dict, description="Atributos adicionales del origen (sin pérdida)"
    )
    formal: FormalSpec | None = None
    provenance: Provenance | None = None

    @field_validator("type", "priority", "status", "verification_method", mode="before")
    @classmethod
    def _enums(cls, v: Any) -> Any:
        return _normalize_enum(v)

    @field_validator("status", mode="before")
    @classmethod
    def _status_default(cls, v: Any) -> Any:
        return v if v is not None else Status.DRAFT

    @property
    def parent(self) -> str | None:
        return next((ln.target for ln in self.links if ln.kind == LinkKind.DERIVES_FROM), None)

    @property
    def approved_in_source(self) -> bool:
        return self.status in APPROVED_STATES

    def content_hash(self) -> str:
        """SHA-256 del contenido canónico (sin procedencia). Mismo contenido, mismo hash."""
        data = self.model_dump(mode="json", exclude={"provenance"}, exclude_none=True)
        raw = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    # --- conversión a/desde la IR de ReqExec ---------------------------------------------

    def to_requirement(self, approved: bool = False) -> Requirement:
        """IR de ReqExec. Lanza ``ValueError`` si no hay parte formal o es incoherente."""
        if self.formal is None:
            raise ValueError(f"{self.id}: el requisito no trae parte formal")
        f = self.formal
        return Requirement(
            id=self.id,
            text=self.text,
            pattern=f.pattern,
            ears=f.ears,
            mission=f.mission,
            goal=f.goal,
            forbidden=f.forbidden,
            invariant=f.invariant,
            action=f.action,
            max_steps=f.max_steps,
            rationale=f.interpretation,
            approved=approved,
        )

    @classmethod
    def from_requirement(cls, req: Requirement, **attrs: Any) -> RequirementRecord:
        formal = FormalSpec(
            pattern=req.pattern,
            ears=req.ears,
            mission=req.mission,
            goal=req.goal,
            forbidden=req.forbidden,
            invariant=req.invariant,
            action=req.action,
            max_steps=req.max_steps,
            interpretation=req.rationale,
        )
        attrs.setdefault("status", Status.APPROVED if req.approved else Status.PROPOSED)
        attrs.setdefault("verification_method", VerificationMethod.ANALYSIS)
        links = list(attrs.pop("links", []))
        if req.mission:
            links.append(TraceLink(kind=LinkKind.CONSTRAINS, target=req.mission))
        return cls(id=req.id, text=req.text, formal=formal, links=links, **attrs)


# --- representación plana (columnas de Excel, atributos ReqIF, metadatos SysML) ------------

#: Campos de ciclo de vida (ISO/IEC/IEEE 29148) en la representación plana.
META_FIELDS = [
    "title",
    "type",
    "priority",
    "status",
    "verification_method",
    "rationale",
    "source",
    "owner",
    "parent",
    "tags",
]
#: Campos formales (IR) en la representación plana.
FORMAL_FIELDS = [
    "pattern",
    "ears",
    "mission",
    "goal",
    "forbidden",
    "invariant",
    "action",
    "max_steps",
    "interpretation",
]
FLAT_FIELDS = ["id", "text", *META_FIELDS, *FORMAL_FIELDS]


def _clean(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def record_from_flat(
    row: dict[str, Any], provenance: Provenance | None = None
) -> RequirementRecord:
    """Construye un registro desde un diccionario plano ``{campo: texto}``.

    Las claves que no son campos conocidos se guardan en ``attributes``. La parte formal solo
    se crea si hay ``pattern``.
    """
    flat = {k: _clean(v) for k, v in row.items() if k}
    get = lambda key: flat.get(key) or None  # noqa: E731  (atajo local legible)
    formal = None
    if get("pattern"):
        max_steps = get("max_steps")
        formal = FormalSpec(
            pattern=get("pattern"),  # type: ignore[arg-type]  # se normaliza en el validador
            ears=get("ears"),
            mission=get("mission"),
            goal=parse_conditions(get("goal")),
            forbidden=parse_conditions(get("forbidden")),
            invariant=parse_invariant(get("invariant")),
            action=get("action"),
            max_steps=int(max_steps) if max_steps else None,
            interpretation=get("interpretation"),
        )
    links = []
    for parent in (get("parent") or "").replace(",", ";").split(";"):
        if parent.strip():
            links.append(TraceLink(kind=LinkKind.DERIVES_FROM, target=parent.strip()))
    if formal and formal.mission:
        links.append(TraceLink(kind=LinkKind.CONSTRAINS, target=formal.mission))
    tags = [t.strip() for t in (get("tags") or "").replace(",", ";").split(";") if t.strip()]
    extra = {k: v for k, v in flat.items() if k not in FLAT_FIELDS and v}
    return RequirementRecord(
        id=flat.get("id", ""),
        text=flat.get("text", ""),
        title=get("title"),
        type=get("type"),  # type: ignore[arg-type]
        priority=get("priority"),  # type: ignore[arg-type]
        status=get("status"),  # type: ignore[arg-type]
        verification_method=get("verification_method"),  # type: ignore[arg-type]
        rationale=get("rationale"),
        source=get("source"),
        owner=get("owner"),
        links=links,
        tags=tags,
        attributes=extra,
        formal=formal,
        provenance=provenance,
    )


def record_to_flat(record: RequirementRecord) -> dict[str, str]:
    """Inversa de :func:`record_from_flat` (forma canónica; cadenas vacías si no hay dato)."""
    parents = [ln.target for ln in record.links if ln.kind == LinkKind.DERIVES_FROM]
    flat = {
        "id": record.id,
        "text": record.text,
        "title": record.title or "",
        "type": record.type.value if record.type else "",
        "priority": record.priority.value if record.priority else "",
        "status": record.status.value,
        "verification_method": (
            record.verification_method.value if record.verification_method else ""
        ),
        "rationale": record.rationale or "",
        "source": record.source or "",
        "owner": record.owner or "",
        "parent": "; ".join(parents),
        "tags": "; ".join(record.tags),
    }
    f = record.formal
    flat.update(
        {
            "pattern": f.pattern.value if f else "",
            "ears": (f.ears or "") if f else "",
            "mission": (f.mission or "") if f else "",
            "goal": format_conditions(f.goal) if f else "",
            "forbidden": format_conditions(f.forbidden) if f else "",
            "invariant": format_invariant(f.invariant) if f else "",
            "action": (f.action or "") if f else "",
            "max_steps": str(f.max_steps) if f and f.max_steps else "",
            "interpretation": (f.interpretation or "") if f else "",
        }
    )
    flat.update(record.attributes)
    return flat
