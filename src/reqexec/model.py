"""Modelo de datos: la IR (representación intermedia) de un requisito y los resultados.

La IR es lo único que produce el LLM. Es un objeto tipado y validado; a partir de ella todo
es determinista (compilación a PDDL, planificación y veredicto).

Requisitos: RF-02, RF-03
"""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class Pattern(StrEnum):
    """Patrones de requisito que el sistema sabe verificar."""

    CAPABILITY = "CAPABILITY"  # "el sistema debe poder alcanzar X" (una misión)
    SAFETY = "SAFETY"  # "nunca debe ocurrir X" (estado prohibido)
    STATE_INVARIANT = "STATE_INVARIANT"  # "durante la misión, batería >= N %"
    ACTION_PROHIBITION = "ACTION_PROHIBITION"  # "durante la misión, no se puede hacer A"
    STEP_BOUND = "STEP_BOUND"  # "la misión se completa en como máximo N acciones"
    NOT_FORMALIZABLE = "NOT_FORMALIZABLE"  # fuera del fragmento verificable


#: Patrones que restringen una misión (necesitan el campo ``mission``).
CONSTRAINT_PATTERNS = {Pattern.STATE_INVARIANT, Pattern.ACTION_PROHIBITION, Pattern.STEP_BOUND}


ANY = "*"  #: en una condición SAFETY, ``of: "*"`` = cualquier objeto del tipo


class Condition(BaseModel):
    """Una condición sobre una variable de estado del dominio, p. ej. part_location(p1) == s2."""

    variable: str = Field(description="Variable de estado del vocabulario del dominio")
    of: str | None = Field(
        default=None,
        description='Objeto al que se refiere (si aplica). En SAFETY, "*" = cualquier objeto',
    )
    value: str | bool = Field(description="Valor: un objeto del dominio o true/false")


class Invariant(BaseModel):
    """Invariante numérica, p. ej. battery >= 20 (%)."""

    variable: str = "battery"
    op: Literal[">=", ">", "<=", "<"]
    value: int = Field(ge=0, le=100)


class Requirement(BaseModel):
    """IR de un requisito. Los campos usados dependen del patrón."""

    id: str
    text: str = Field(description="Texto original en lenguaje natural")
    pattern: Pattern
    ears: str | None = Field(default=None, description="Reformulación EARS del requisito")
    mission: str | None = Field(
        default=None, description="Id del requisito CAPABILITY al que restringe (si aplica)"
    )
    goal: list[Condition] = Field(default_factory=list, description="CAPABILITY")
    forbidden: list[Condition] = Field(default_factory=list, description="SAFETY")
    invariant: Invariant | None = Field(default=None, description="STATE_INVARIANT")
    action: str | None = Field(default=None, description="ACTION_PROHIBITION")
    max_steps: int | None = Field(default=None, ge=1, description="STEP_BOUND")
    rationale: str | None = Field(default=None, description="Justificación o ambigüedades")
    domain_gap: str | None = Field(
        default=None, description="Qué le falta al dominio para formalizarlo (NOT_FORMALIZABLE)"
    )
    approved: bool = Field(default=False, description="Aprobada por una persona")

    @model_validator(mode="after")
    def _fields_match_pattern(self) -> Requirement:
        missing = {
            Pattern.CAPABILITY: not self.goal,
            Pattern.SAFETY: not self.forbidden,
            Pattern.STATE_INVARIANT: self.invariant is None,
            Pattern.ACTION_PROHIBITION: not self.action,
            Pattern.STEP_BOUND: self.max_steps is None,
        }.get(self.pattern, False)
        if missing:
            raise ValueError(f"al patrón {self.pattern} le falta su campo obligatorio")
        if self.pattern in CONSTRAINT_PATTERNS and not self.mission:
            raise ValueError(f"el patrón {self.pattern} necesita 'mission'")
        return self


class Verdict(StrEnum):
    SATISFIED = "SATISFIED"  # se cumple (con plan de evidencia o prueba de imposibilidad)
    VIOLATED = "VIOLATED"  # se encontró un contraejemplo
    UNREACHABLE = "UNREACHABLE"  # la misión no puede cumplirse (bajo las restricciones)
    UNKNOWN = "UNKNOWN"  # el motor no pudo concluir
    NOT_FORMALIZABLE = "NOT_FORMALIZABLE"  # el requisito no es verificable con este dominio


class VerificationResult(BaseModel):
    """Veredicto con su evidencia."""

    requirement_ids: list[str]
    verdict: Verdict
    explanation: str
    plan: list[str] = Field(default_factory=list, description="Plan o contraejemplo validado")
    plan_validated: bool = False
    planner: str | None = None
    problem_pddl: str | None = None


class ConsistencyResult(BaseModel):
    """Resultado de comprobar un conjunto de requisitos a la vez."""

    consistent: bool | None
    explanation: str
    conflict: list[str] = Field(default_factory=list, description="Subconjunto mínimo en conflicto")
    plan: list[str] = Field(default_factory=list)
