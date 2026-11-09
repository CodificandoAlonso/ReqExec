"""Verificador: decide el veredicto de cada requisito con el planificador como oráculo.

Semántica de los veredictos:

- CAPABILITY: hay plan -> SATISFIED (el plan es la evidencia); no hay -> UNREACHABLE.
- SAFETY: se busca un plan hasta el estado prohibido. Hay plan -> VIOLATED (contraejemplo);
  el motor demuestra que no hay -> SATISFIED. Con ``of: "*"`` («ningún objeto…») se comprueba
  el estado prohibido de cada objeto del tipo; basta uno alcanzable para VIOLATED.
- STATE_INVARIANT / ACTION_PROHIBITION / STEP_BOUND: se planifica su misión con la
  restricción. Hay plan -> SATISFIED; no hay -> UNREACHABLE (la misión es imposible así).
- Conjunto de requisitos: todas las misiones y restricciones a la vez; si no hay plan, se
  devuelve un subconjunto mínimo en conflicto.

Ningún veredicto depende del LLM: solo de la IR aprobada, el dominio y el planificador.

Requisitos: RF-05, RF-06, RF-07, RNF-02
"""

from __future__ import annotations

from collections.abc import Iterable

from reqexec import planner
from reqexec.model import (
    CONSTRAINT_PATTERNS,
    ConsistencyResult,
    Pattern,
    Requirement,
    Verdict,
    VerificationResult,
)
from reqexec.ontology.universal import UniversalDomain


class Verifier:
    def __init__(self, domain: UniversalDomain):
        self.domain = domain

    # --- un requisito -------------------------------------------------------------------

    def verify(self, req: Requirement, others: Iterable[Requirement] = ()) -> VerificationResult:
        """Verifica ``req``. ``others`` sirve para encontrar la misión de una restricción."""
        if req.pattern == Pattern.NOT_FORMALIZABLE:
            why = req.rationale or "el requisito no se puede expresar con el dominio"
            return self._result(req, Verdict.NOT_FORMALIZABLE, f"No formalizable: {why}")
        if not req.approved:
            return self._result(req, Verdict.UNKNOWN, "La IR no está aprobada: no se verifica.")
        problems = self.domain.check(req)
        if problems:
            return self._result(req, Verdict.NOT_FORMALIZABLE, "; ".join(problems))
        if req.pattern == Pattern.CAPABILITY:
            return self._verify_capability(req)
        if req.pattern == Pattern.SAFETY:
            return self._verify_safety(req)
        mission = {r.id: r for r in others}.get(req.mission or "")
        if mission is None or mission.pattern != Pattern.CAPABILITY:
            return self._result(
                req, Verdict.UNKNOWN, f"No se encuentra la misión {req.mission!r} (CAPABILITY)."
            )
        return self._verify_constraint(req, mission)

    def _problem(self, goal: list[str], name: str) -> str:
        return self.domain.build_problem(goal, name=name)

    def _verify_capability(self, req: Requirement) -> VerificationResult:
        goal = [self.domain.atom(c) for c in req.goal]
        problem = self._problem(goal, req.id)
        out = planner.solve(self.domain.pddl, problem)
        verdict, text = {
            "solved": (Verdict.SATISFIED, f"La misión es alcanzable en {len(out.plan)} acciones."),
            "unsolvable": (Verdict.UNREACHABLE, "El planificador demuestra que es inalcanzable."),
        }.get(out.status, (Verdict.UNKNOWN, f"El planificador no concluye ({out.detail})."))
        return self._result(req, verdict, text, out, problem)

    def _verify_safety(self, req: Requirement) -> VerificationResult:
        undecided = None
        cases = self.domain.expand_any(req.forbidden)
        for conds in cases:  # un caso por objeto si hay «*»; si no, uno solo
            problem = self._problem([self.domain.atom(c) for c in conds], req.id)
            out = planner.solve(self.domain.pddl, problem)
            if out.status == "solved":
                who = f" (con {conds[0].of})" if len(cases) > 1 else ""
                text = f"Contraejemplo{who}: el sistema llega al estado prohibido en"
                return self._result(
                    req, Verdict.VIOLATED, f"{text} {len(out.plan)} pasos.", out, problem
                )
            if out.status != "unsolvable":
                undecided = (out, problem)
        if undecided:
            return self._result(req, Verdict.UNKNOWN, "El planificador no concluye.", *undecided)
        text = "El planificador demuestra que el estado prohibido es inalcanzable."
        if len(cases) > 1:
            text += f" Comprobado para {len(cases)} objetos."
        return self._result(req, Verdict.SATISFIED, text, out, problem)

    def _verify_constraint(self, req: Requirement, mission: Requirement) -> VerificationResult:
        ok, out, problem = self._solve_set([mission], [req])
        if ok is True:
            n = len(out.plan)
            text = f"La misión {mission.id} se cumple respetando la restricción ({n} acciones)."
            return self._result(req, Verdict.SATISFIED, text, out, problem, [mission.id])
        if ok is False:
            text = f"La misión {mission.id} es imposible respetando esta restricción."
            if out.status == "solved":  # STEP_BOUND: existe plan, pero es demasiado largo
                text += f" El plan óptimo necesita {len(out.plan)} acciones."
            return self._result(req, Verdict.UNREACHABLE, text, out, problem, [mission.id])
        return self._result(req, Verdict.UNKNOWN, "El planificador no concluye.", out, problem)

    # --- conjuntos ----------------------------------------------------------------------

    def check_consistency(self, reqs: Iterable[Requirement]) -> ConsistencyResult:
        """Comprueba si las misiones y restricciones aprobadas se pueden cumplir a la vez."""
        reqs = [r for r in reqs if r.approved and not self.domain.check(r)]
        missions = [r for r in reqs if r.pattern == Pattern.CAPABILITY]
        ids = {m.id for m in missions}
        constraints = [r for r in reqs if r.pattern in CONSTRAINT_PATTERNS and r.mission in ids]
        if not missions:
            return ConsistencyResult(
                consistent=None,
                explanation="No hay misiones aprobadas que comprobar.",
            )
        ok, out, _ = self._solve_set(missions, constraints)
        if ok is None:
            return ConsistencyResult(
                consistent=None,
                explanation="El planificador no concluye.",
            )
        if ok:
            return ConsistencyResult(
                consistent=True,
                explanation=f"Todas las misiones se cumplen a la vez ({len(out.plan)} acciones).",
                plan=out.plan,
            )
        conflict = self._minimal_conflict(missions + constraints)
        return ConsistencyResult(
            consistent=False,
            explanation="Los requisitos no se pueden cumplir a la vez.",
            conflict=[r.id for r in conflict],
        )

    def _minimal_conflict(self, members: list[Requirement]) -> list[Requirement]:
        """Algoritmo de borrado: quita cada requisito si sin él sigue habiendo conflicto."""
        core = list(members)
        for r in list(members):
            trial = [x for x in core if x is not r]
            missions = [x for x in trial if x.pattern == Pattern.CAPABILITY]
            ids = {m.id for m in missions}
            constraints = [x for x in trial if x.pattern != Pattern.CAPABILITY and x.mission in ids]
            if missions and self._solve_set(missions, constraints)[0] is False:
                core = [x for x in trial if x in missions or x in constraints]
        return core

    def _solve_set(
        self, missions: list[Requirement], constraints: list[Requirement]
    ) -> tuple[bool | None, planner.PlanOutcome, str]:
        """True = hay plan que cumple todo; False = imposible; None = no se sabe."""
        goal = sorted({self.domain.atom(c) for m in missions for c in m.goal})
        name = "-".join(r.id for r in [*missions, *constraints])
        problem = self.domain.build_problem(goal, constraints, name=name)
        if not self.domain.initial_levels_allowed(constraints):
            out = planner.PlanOutcome("unsolvable", "none", detail="estado inicial no permitido")
            return False, out, problem
        bounds = [r.max_steps for r in constraints if r.pattern == Pattern.STEP_BOUND]
        out = planner.solve(self.domain.pddl, problem)
        if out.status == "unsolvable":
            return False, out, problem
        if out.status == "solved":
            ok = not bounds or len(out.plan) <= min(b for b in bounds if b is not None)
            return ok, out, problem
        return None, out, problem

    def _result(
        self,
        req: Requirement,
        verdict: Verdict,
        explanation: str,
        out: planner.PlanOutcome | None = None,
        problem: str | None = None,
        extra_ids: list[str] | None = None,
    ) -> VerificationResult:
        return VerificationResult(
            requirement_ids=[req.id, *(extra_ids or [])],
            verdict=verdict,
            explanation=explanation,
            plan=out.plan if out else [],
            plan_validated=out.validated if out else False,
            planner=out.planner if out else None,
            problem_pddl=problem,
        )
