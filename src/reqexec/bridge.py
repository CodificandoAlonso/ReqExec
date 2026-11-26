"""Puente entre los registros canónicos y el espacio de trabajo de ReqExec.

Importar = convertir cada :class:`RequirementRecord` en la IR de ReqExec y meterla en un
:class:`reqexec.workspace.Workspace`:

- Si el registro **trae parte formal** (columnas de la plantilla, atributos ``ReqExec.*`` de
  ReqIF, metadatos ``@ReqExecIR`` de SysML v2…), se usa tal cual: no se llama al LLM. Así se
  respeta el trabajo de formalización ya revisado en la herramienta corporativa.
- Si **no la trae**, se formaliza con el formalizador del espacio de trabajo (LLM o replay),
  después de los formalizados, para que el LLM vea ya las misiones disponibles.
- Los registros ``REJECTED``/``DEPRECATED`` no se importan.

**Aprobación (regla 2 del núcleo: nada se verifica sin aprobar).** La política es explícita:

- ``never`` (por defecto): todo entra pendiente de aprobación humana en ReqExec.
- ``source``: se aprueban los que ya están ``APPROVED``/``BASELINED`` en el origen **y**
  traen parte formal (una persona aprobó esa IR en la herramienta de origen). Lo formalizado
  aquí por el LLM nunca se aprueba solo.
- ``all``: aprueba todo (solo para demos y pruebas; queda registrado en el informe).

Requisitos: RF-01, RF-03, RF-14
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from enum import StrEnum

from reqexec.canonical import INACTIVE_STATES, RequirementRecord
from reqexec.llm import FormalizationError
from reqexec.model import Pattern, Requirement
from reqexec.workspace import Workspace


class ApprovalPolicy(StrEnum):
    NEVER = "never"
    SOURCE = "source"
    ALL = "all"


@dataclass
class ImportReport:
    """Qué ha pasado con cada registro (para la CLI, la API y la auditoría)."""

    imported: list[str] = field(default_factory=list)
    approved: list[str] = field(default_factory=list)
    formalized_by_llm: list[str] = field(default_factory=list)
    skipped: dict[str, str] = field(default_factory=dict)
    warnings: dict[str, list[str]] = field(default_factory=dict)

    def as_dict(self) -> dict[str, object]:
        return {
            "imported": self.imported,
            "approved": self.approved,
            "formalized_by_llm": self.formalized_by_llm,
            "skipped": self.skipped,
            "warnings": self.warnings,
        }


def import_records(
    ws: Workspace,
    records: Iterable[RequirementRecord],
    policy: ApprovalPolicy | str = ApprovalPolicy.NEVER,
    formalize_missing: bool = True,
    replace: bool = False,
) -> ImportReport:
    """Carga registros en ``ws``. Con ``replace=True`` vacía antes el espacio de trabajo."""
    policy = ApprovalPolicy(policy)
    report = ImportReport()
    records = list(records)
    if replace:
        ws.requirements.clear()
        ws.results.clear()
        ws.chats.clear()
    pending: list[RequirementRecord] = []
    for rec in records:
        if rec.status in INACTIVE_STATES:
            report.skipped[rec.id] = f"estado {rec.status.value}"
            continue
        if rec.formal is None:
            pending.append(rec)
            continue
        try:
            req = rec.to_requirement(approved=False)
        except ValueError as exc:
            report.skipped[rec.id] = f"parte formal incoherente: {exc}"
            continue
        _store(ws, req, rec, policy, report, by_llm=False)
    for rec in pending:
        if not formalize_missing:
            report.skipped[rec.id] = "sin parte formal (formalización desactivada)"
            continue
        try:
            req = ws.formalizer.formalize(rec.id, rec.text, _missions(ws))
        except FormalizationError as exc:
            report.skipped[rec.id] = f"no se pudo formalizar: {exc}"
            continue
        _store(ws, req, rec, policy, report, by_llm=True)
    # Orden del origen (los formalizados por LLM se añadieron al final).
    order = {r.id: i for i, r in enumerate(records)}
    ws.requirements = dict(
        sorted(ws.requirements.items(), key=lambda kv: order.get(kv[0], len(order)))
    )
    return report


def _missions(ws: Workspace) -> list[Requirement]:
    return [r for r in ws.requirements.values() if r.pattern == Pattern.CAPABILITY]


def _store(
    ws: Workspace,
    req: Requirement,
    rec: RequirementRecord,
    policy: ApprovalPolicy,
    report: ImportReport,
    by_llm: bool,
) -> None:
    problems = ws.domain.check(req) if req.pattern != Pattern.NOT_FORMALIZABLE else []
    if problems:
        report.warnings[req.id] = problems
    approve = policy == ApprovalPolicy.ALL or (
        policy == ApprovalPolicy.SOURCE and rec.approved_in_source and not by_llm
    )
    ws.requirements[req.id] = req.model_copy(update={"approved": approve})
    ws.results.pop(req.id, None)
    ws.chats.pop(req.id, None)
    report.imported.append(req.id)
    if approve:
        report.approved.append(req.id)
    if by_llm:
        report.formalized_by_llm.append(req.id)


def export_workspace(
    ws: Workspace, base: dict[str, RequirementRecord] | None = None
) -> list[RequirementRecord]:
    """Registros canónicos del espacio de trabajo (IR actual + atributos de ``base``)."""
    out = []
    for req in ws.requirements.values():
        rec = RequirementRecord.from_requirement(req)
        if base and req.id in base:
            original = base[req.id]
            rec = original.model_copy(update={"formal": rec.formal, "status": rec.status})
        out.append(rec)
    return out
