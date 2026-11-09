"""Acceso a los planificadores a través de unified-planning (UPF).

Usa Fast Downward (instalado por pip) y, si no está disponible, pyperplan. Todo plan se
valida con el validador de UPF antes de usarse como evidencia.

Requisitos: RF-05, RF-06, RNF-02
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from unified_planning.engines import PlanGenerationResultStatus as Status
from unified_planning.engines import ValidationResultStatus
from unified_planning.io import PDDLReader
from unified_planning.shortcuts import OneshotPlanner, PlanValidator, get_environment

get_environment().credits_stream = None  # sin banners de UPF en la salida

SATISFICING = ("fast-downward", "pyperplan")
OPTIMAL = ("fast-downward-opt", "pyperplan-opt")
TIMEOUT_S = 60.0

_SOLVED = {Status.SOLVED_SATISFICING, Status.SOLVED_OPTIMALLY}
_UNSOLVABLE = {Status.UNSOLVABLE_PROVEN}


@dataclass
class PlanOutcome:
    status: Literal["solved", "unsolvable", "unknown"]
    planner: str
    plan: list[str] = field(default_factory=list)
    validated: bool = False
    detail: str = ""


def solve(domain_pddl: str, problem_pddl: str, optimal: bool = True) -> PlanOutcome:
    """Busca un plan (óptimo por defecto). ``unsolvable`` solo si se demuestra que no existe."""
    problem = PDDLReader().parse_problem_string(domain_pddl, problem_pddl)
    last_error = ""
    for name in OPTIMAL if optimal else SATISFICING:
        try:
            with OneshotPlanner(name=name) as planner:
                result = planner.solve(problem, timeout=TIMEOUT_S)
        except Exception as exc:  # motor no instalado en esta plataforma
            last_error = f"{name}: {exc}"
            continue
        if result.status in _SOLVED and result.plan is not None:
            with PlanValidator(name="sequential_plan_validator") as validator:
                valid = validator.validate(problem, result.plan).status
            if valid != ValidationResultStatus.VALID:
                return PlanOutcome("unknown", name, detail="el validador rechaza el plan")
            steps = [_pddl_action(a) for a in result.plan.actions]  # type: ignore[attr-defined]
            return PlanOutcome("solved", name, steps, validated=True)
        if result.status in _UNSOLVABLE:
            return PlanOutcome("unsolvable", name)
        if result.status == Status.INTERNAL_ERROR:  # el motor falló: se prueba el siguiente
            last_error = f"{name}: {result.status.name}"
            continue
        return PlanOutcome("unknown", name, detail=str(result.status))
    return PlanOutcome("unknown", "none", detail=last_error or "sin planificador disponible")


def _pddl_action(action_instance: object) -> str:
    ai = action_instance
    args = " ".join(str(p) for p in ai.actual_parameters)  # type: ignore[attr-defined]
    return f"({ai.action.name}{' ' + args if args else ''})"  # type: ignore[attr-defined]
