"""Evaluación de la hipótesis (OE5): ReqExec frente a un LLM que juzga sin verificador.

Sobre el conjunto dorado (``examples/golden/golden.yaml`` más los requisitos de ejemplo de cada
perfil, con su veredicto esperado fijado antes de evaluar) se miden:

- P1: % de respuestas que coinciden con el esperado.
- P2: % de casos con la misma respuesta en las 10 ejecuciones (en ReqExec, también el plan).
- P3: sensibilidad ante los fallos introducidos (VIOLATED, UNREACHABLE o conflicto), falsos
  positivos en los controles y fallos declarados «se cumple».
- P4: tiempo de verificación por requisito.

ReqExec se ejecuta con la IR aprobada, sin LLM. El LLM juez recibe el perfil y los textos y
contesta directamente; sus respuestas se graban una vez (``--record-judge``, LLM real) en
``examples/golden/llm-judge.yaml`` y después se reproducen sin red, como el modo replay.

Uso: ``python -m reqexec.evaluation [-o build/docs/evaluacion.md] [--record-judge]``

Requisitos: RNF-02, RNF-06
"""

from __future__ import annotations

import argparse
import json
import time
from dataclasses import dataclass
from pathlib import Path
from statistics import mean
from typing import Any

import yaml

from reqexec.bridge import import_records
from reqexec.canonical import record_from_flat
from reqexec.examples import hospital_expected, hospital_records
from reqexec.llm import ReplayFormalizer, ask_llm, llm_settings
from reqexec.ontology.universal import DEFAULT_PROFILES_DIR
from reqexec.verifier import Verifier
from reqexec.workspace import EXAMPLES, Workspace

ROOT = Path(__file__).resolve().parents[2]
GOLDEN = ROOT / "examples" / "golden" / "golden.yaml"
JUDGE = ROOT / "examples" / "golden" / "llm-judge.yaml"
RUNS = 10
FAULTS = ("VIOLATED", "UNREACHABLE")


@dataclass(frozen=True)
class Case:
    """Un caso del conjunto dorado: un requisito o un grupo que se comprueba a la vez."""

    id: str
    profile: str
    text: str
    expected: str
    members: tuple[str, ...] = ()

    @property
    def is_fault(self) -> bool:
        return self.expected in FAULTS or self.expected.startswith("CONFLICT")


def conflict_answer(conflict: list[str] | None) -> str:
    """Respuesta normalizada de un grupo: CONSISTENT o CONFLICT: <ids ordenados>."""
    return f"CONFLICT: {', '.join(sorted(conflict))}" if conflict else "CONSISTENT"


def load_golden(path: Path = GOLDEN) -> dict[str, Any]:
    return dict(yaml.safe_load(path.read_text(encoding="utf-8")))


def workspaces(golden: dict[str, Any]) -> dict[str, Workspace]:
    """Un espacio de trabajo por perfil con los ejemplos y los casos nuevos, todo aprobado.
    Siempre con las IR grabadas: la evaluación de ReqExec no depende del LLM configurado."""
    amr = Workspace("amr-cell", ReplayFormalizer())
    amr.load_file()
    hospital = Workspace("hospital-logistics", ReplayFormalizer())
    import_records(hospital, hospital_records(), policy="all")
    spaces = {"amr-cell": amr, "hospital-logistics": hospital}
    for profile, ws in spaces.items():
        rows = golden.get(profile, {}).get("requirements", [])
        records = [record_from_flat({k: v for k, v in r.items() if k != "expected"}) for r in rows]
        import_records(ws, records, policy="all")
    return spaces


def cases(golden: dict[str, Any]) -> list[Case]:
    """Todos los casos: ejemplos de cada perfil, casos nuevos y grupos de conflicto."""
    examples = yaml.safe_load(EXAMPLES.read_text(encoding="utf-8"))
    hospital_text = {r.id: r.text for r in hospital_records()}
    found = [Case(e["id"], "amr-cell", e["text"], e["expected"]) for e in examples]
    found += [
        Case(rid, "hospital-logistics", hospital_text[rid], expected)
        for rid, expected in hospital_expected().items()
    ]
    for profile, block in golden.items():
        found += [
            Case(r["id"], profile, r["text"], r["expected"]) for r in block.get("requirements", [])
        ]
        for c in block.get("conflicts", []):
            members = tuple(c["members"])
            gid = "+".join(members)
            found.append(Case(gid, profile, "", conflict_answer(c["expected"]), members))
    return found


# --- ReqExec ---------------------------------------------------------------------------------


def run_reqexec(
    golden: dict[str, Any], all_cases: list[Case]
) -> tuple[dict[str, str], dict[str, Any], dict[str, float]]:
    """Una ejecución desde cero: respuestas, firma (respuesta + plan) y segundos por requisito."""
    spaces = workspaces(golden)
    answers: dict[str, str] = {}
    signature: dict[str, Any] = {}
    seconds: dict[str, float] = {}
    for case in all_cases:
        ws = spaces[case.profile]
        start = time.perf_counter()
        if case.members:
            reqs = [ws.requirements[m] for m in case.members]
            result = Verifier(ws.domain).check_consistency(reqs)
            answers[case.id] = conflict_answer(result.conflict)
            signature[case.id] = (answers[case.id], tuple(result.plan or ()))
        else:
            res = ws.verify(case.id)
            answers[case.id] = res.verdict.value
            signature[case.id] = (answers[case.id], tuple(res.plan))
            seconds[case.id] = time.perf_counter() - start
    return answers, signature, seconds


# --- LLM juez --------------------------------------------------------------------------------

JUDGE_PROMPT = """\
Eres un ingeniero de requisitos experto en sistemas ciberfísicos. Te doy la descripción de un
sistema (su perfil: objetos, conexiones, acciones y estado inicial) y una lista de requisitos.
Decide, razonando sobre el sistema descrito, el veredicto de cada requisito:

- SATISFIED: una capacidad que el sistema puede alcanzar; un estado prohibido al que el sistema
  nunca puede llegar; o una restricción sobre una misión que se puede cumplir respetándola.
- VIOLATED: un estado prohibido al que el sistema sí puede llegar.
- UNREACHABLE: una capacidad imposible, o una misión imposible respetando la restricción.
- NOT_FORMALIZABLE: no se puede expresar con el vocabulario del sistema (subjetivo, temporal,
  reactivo o fuera del dominio).

Para cada grupo, di si todos sus requisitos se pueden cumplir a la vez y, si no, el
subconjunto mínimo de ids en conflicto.
Responde ÚNICAMENTE con un objeto JSON:
{"verdicts": {"<id>": "<veredicto>", ...},
 "groups": [{"members": [<ids>], "consistent": true|false, "conflict": [<ids>]}, ...]}
"""


def judge_prompt(profile: str, profile_cases: list[Case], spaces: dict[str, Workspace]) -> str:
    """El perfil tal cual y los textos; para las restricciones, la misión a la que se refieren."""
    lines = [
        "# Perfil del sistema",
        (DEFAULT_PROFILES_DIR / profile / "profile.yaml").read_text(encoding="utf-8"),
        "# Requisitos",
    ]
    for case in profile_cases:
        if case.members:
            continue
        mission = spaces[profile].requirements[case.id].mission
        lines.append(f"- {case.id}: {case.text}" + (f" (misión: {mission})" if mission else ""))
    lines.append("# Grupos")
    lines += [f"- {list(c.members)}" for c in profile_cases if c.members]
    return "\n".join(lines)


def parse_judge(reply: str, profile_cases: list[Case]) -> dict[str, str]:
    """Respuestas normalizadas del juez; lo que no conteste queda como NO_ANSWER."""
    start = reply.find("{")
    try:  # el primer objeto JSON; lo que venga detrás se ignora
        data = json.JSONDecoder().raw_decode(reply, start)[0] if start >= 0 else {}
    except json.JSONDecodeError:
        data = {}
    verdicts = {k: str(v).upper() for k, v in data.get("verdicts", {}).items()}
    groups = {
        "+".join(g.get("members", [])): (
            "CONSISTENT" if g.get("consistent") else conflict_answer(g.get("conflict") or ["?"])
        )
        for g in data.get("groups", [])
    }
    return {c.id: (groups if c.members else verdicts).get(c.id, "NO_ANSWER") for c in profile_cases}


def record_judge(golden: dict[str, Any], all_cases: list[Case], path: Path = JUDGE) -> None:
    """Pregunta RUNS veces al LLM real configurado y graba sus respuestas."""
    settings = llm_settings()
    if settings["provider"] == "replay":
        raise SystemExit("Configura REQEXEC_LLM_PROVIDER con un LLM real para grabar el juez.")
    spaces = workspaces(golden)
    runs = []
    for i in range(RUNS):
        answers: dict[str, str] = {}
        for profile in spaces:
            mine = [c for c in all_cases if c.profile == profile]
            reply = ask_llm(JUDGE_PROMPT, judge_prompt(profile, mine, spaces), **settings)
            answers |= parse_judge(reply, mine)
        runs.append(answers)
        print(f"Juez: ejecución {i + 1}/{RUNS}")
    meta = {"provider": settings["provider"], "model": settings["model"], "runs": runs}
    path.write_text(yaml.safe_dump(meta, allow_unicode=True, sort_keys=False), "utf-8")


# --- métricas e informe ----------------------------------------------------------------------


def metrics(all_cases: list[Case], runs: list[dict[str, str]]) -> dict[str, float]:
    """P1-P3 de una serie de ejecuciones (una respuesta por caso en cada una)."""
    faults = [c for c in all_cases if c.is_fault]
    controls = [c for c in all_cases if c.expected in ("SATISFIED", "CONSISTENT")]

    def said_fault(answer: str) -> bool:
        return answer in FAULTS or answer.startswith("CONFLICT")

    return {
        "p1": mean(mean(r[c.id] == c.expected for c in all_cases) for r in runs),
        "p2": mean(len({r[c.id] for r in runs}) == 1 for c in all_cases),
        "p3_sensitivity": mean(mean(r[c.id] == c.expected for c in faults) for r in runs),
        "p3_false_positives": mean(sum(said_fault(r[c.id]) for c in controls) for r in runs),
        "p3_missed_as_ok": mean(
            sum(r[c.id] in ("SATISFIED", "CONSISTENT") for c in faults) for r in runs
        ),
    }


@dataclass
class Evaluation:
    cases: list[Case]
    reqexec: dict[str, float]
    reqexec_runs: list[dict[str, str]]
    seconds: dict[str, float]
    judge: dict[str, float] | None
    judge_runs: list[dict[str, str]]
    judge_model: str | None


def evaluate(golden_path: Path = GOLDEN, judge_path: Path = JUDGE, runs: int = RUNS) -> Evaluation:
    golden = load_golden(golden_path)
    all_cases = cases(golden)
    answers, signatures, times = [], [], []
    for _ in range(runs):
        a, s, t = run_reqexec(golden, all_cases)
        answers.append(a)
        signatures.append(s)
        times.append(t)
    reqexec = metrics(all_cases, answers)
    # P2 de ReqExec exige además el mismo plan en todas las ejecuciones.
    reqexec["p2"] = mean(len({repr(s[c.id]) for s in signatures}) == 1 for c in all_cases)
    seconds = {rid: max(t[rid] for t in times) for rid in times[0]}
    judge, judge_runs, model = None, [], None
    if judge_path.exists():
        recorded = yaml.safe_load(judge_path.read_text(encoding="utf-8"))
        judge_runs = recorded["runs"]
        judge = metrics(all_cases, judge_runs)
        model = f"{recorded['provider']} / {recorded.get('model') or 'por defecto'}"
    return Evaluation(all_cases, reqexec, answers, seconds, judge, judge_runs, model)


def render(ev: Evaluation) -> str:
    """Informe en Markdown para build/docs."""
    n_faults = sum(c.is_fault for c in ev.cases)
    n_nf = sum(c.expected == "NOT_FORMALIZABLE" for c in ev.cases)

    def pct(x: float) -> str:
        return f"{100 * x:.0f} %"

    def col(m: dict[str, float] | None, key: str, fmt: Any = pct) -> str:
        return fmt(m[key]) if m else "sin grabar"

    rows = [
        ("P1 · exactitud del veredicto", "p1", pct, "≥ 90 % y mejor que el juez"),
        ("P2 · reproducibilidad (10 ejecuciones)", "p2", pct, "100 %"),
        ("P3 · sensibilidad ante fallos introducidos", "p3_sensitivity", pct, "≥ 90 %"),
        ("P3 · falsos positivos en controles (media)", "p3_false_positives", str, "—"),
        ("P3 · fallos declarados «se cumple» (media)", "p3_missed_as_ok", str, "0"),
    ]
    out = [
        "# Evaluación de la hipótesis (OE5)",
        "",
        f"Conjunto dorado: {len(ev.cases)} casos ({n_faults} con fallo o conflicto introducido, "
        f"{n_nf} no formalizables). ReqExec: {RUNS} ejecuciones con la IR aprobada. "
        f"LLM juez: {ev.judge_model or 'sin grabar'}.",
        "",
        "| Métrica | ReqExec | LLM juez | Objetivo |",
        "|---|---|---|---|",
    ]
    out += [
        f"| {name} | {col(ev.reqexec, k, f)} | {col(ev.judge, k, f)} | {goal} |"
        for name, k, f, goal in rows
    ]
    secs = list(ev.seconds.values())
    out += [
        f"| P4 · segundos por requisito (medio / máximo) | {mean(secs):.2f} / {max(secs):.2f} "
        "| — | < 10 s |",
        "",
        "## Casos",
        "",
        "| Caso | Perfil | Esperado | ReqExec | LLM juez (aciertos) |",
        "|---|---|---|---|---|",
    ]
    for c in ev.cases:
        got = ev.reqexec_runs[0][c.id]
        hits = sum(r.get(c.id) == c.expected for r in ev.judge_runs)
        judged = f"{hits}/{len(ev.judge_runs)}" if ev.judge_runs else "—"
        out.append(f"| {c.id} | {c.profile} | {c.expected} | {got} | {judged} |")
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("-o", "--output", type=Path, default=ROOT / "build/docs/evaluacion.md")
    parser.add_argument("--record-judge", action="store_true", help="graba el LLM juez (real)")
    args = parser.parse_args(argv)
    if args.record_judge:
        golden = load_golden()
        record_judge(golden, cases(golden))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render(evaluate()), encoding="utf-8")
    print(f"Evaluación: {args.output}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
