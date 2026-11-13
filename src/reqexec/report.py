"""Informe HTML autocontenido con los requisitos, su IR, el veredicto y la evidencia.

Usa el mismo sistema visual que la web (paleta y fuentes). Las fuentes se incrustan en
base64 para que el fichero se pueda abrir, compartir e imprimir sin red.

Requisitos: RF-09
"""

from __future__ import annotations

import base64
from datetime import UTC, datetime
from functools import cache
from html import escape
from pathlib import Path

from reqexec.model import ConsistencyResult, Requirement, VerificationResult
from reqexec.workspace import Workspace

FONTS = Path(__file__).parent / "web" / "fonts"
FONT_FACES = {"Inter": "inter", "JetBrains Mono": "jetbrains-mono"}

VERDICTS = {
    "SATISFIED": ("Se cumple", "Hay un plan que lo demuestra o lo prohibido es imposible."),
    "VIOLATED": ("Se incumple", "Existe un contraejemplo: un plan que lleva a lo prohibido."),
    "UNREACHABLE": ("Inalcanzable", "La misión no puede completarse con estas restricciones."),
    "UNKNOWN": ("Sin concluir", "El planificador no llegó a una conclusión."),
    "NOT_FORMALIZABLE": ("No formalizable", "No se puede verificar con este dominio."),
    "PENDING": ("Sin verificar", "Aún no se ha verificado (o no está aprobado)."),
}
PATTERNS = {
    "CAPABILITY": "Capacidad",
    "SAFETY": "Seguridad",
    "STATE_INVARIANT": "Invariante",
    "ACTION_PROHIBITION": "Acción prohibida",
    "STEP_BOUND": "Límite de pasos",
    "NOT_FORMALIZABLE": "No formalizable",
}
PROBLEMS = {"VIOLATED", "UNREACHABLE"}

CSS = """
:root{--bg:#fff;--surface:#F3F5F8;--line:#D9DEE6;--line-strong:#B4BECC;--ink:#1A2950;
--muted:#55627A;--accent:#3473B7;--ok:#2E7D5B;--bad:#97394F;--warn:#8A6A2E;
--sans:"Inter",system-ui,-apple-system,"Segoe UI",sans-serif;
--mono:"JetBrains Mono",ui-monospace,Menlo,Consolas,monospace}
*{box-sizing:border-box}
html{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{margin:0;background:var(--bg);color:var(--ink);font:1rem/1.55 var(--sans)}
h1,h2{margin:0;font-weight:600;letter-spacing:-.01em}
h1{font-size:1.9rem}h2{font-size:1.25rem}
p{margin:0}p,dd,li,td{overflow-wrap:break-word}
a{color:var(--accent)}
.wrap{max-width:1040px;margin:0 auto;padding:0 1.5rem}
.muted,.label{color:var(--muted)}.label{font-size:.875rem}

/* Cabecera */
.cover{border-bottom:1px solid var(--line);padding:1.2rem 0 2rem}
.topline{display:flex;align-items:center;gap:.7rem;justify-content:space-between;flex-wrap:wrap}
.brand{font-weight:700;font-size:1.0625rem}
.print{font:inherit;font-size:.9375rem;font-weight:500;color:var(--ink);background:var(--bg);
border:1px solid var(--line-strong);border-radius:6px;padding:.45rem .9rem;cursor:pointer;
text-decoration:none;display:inline-block}
.print:hover{background:var(--surface)}
.cover h1{margin:2rem 0 .6rem}
.desc{color:var(--muted);max-width:70ch}
.meta-line{display:flex;flex-wrap:wrap;gap:.4rem 2rem;margin-top:1rem;font-size:.9375rem}
.meta-line b{font-weight:600}

/* Secciones */
section{margin:2.4rem 0}
.sec-head{display:flex;align-items:baseline;gap:1rem;margin-bottom:.8rem;flex-wrap:wrap}
.summary{font-size:1.0625rem}.summary b{font-weight:600}
.bar{display:flex;height:10px;border-radius:5px;overflow:hidden;background:var(--line);
margin:1rem 0 .6rem}
.bar span{display:block;height:100%}
.legend{display:flex;flex-wrap:wrap;gap:.4rem 1.2rem;font-size:.875rem;color:var(--muted)}
.legend i{width:.7em;height:.7em;border-radius:50%;display:inline-block;margin-right:.35em}
.cons{border-left:4px solid var(--line-strong);background:var(--surface);border-radius:6px;
padding:.8rem 1rem}
.cons-SATISFIED{border-color:var(--ok)}.cons-VIOLATED{border-color:var(--bad)}
.cons-UNKNOWN{border-color:var(--warn)}
.cons p+p{margin-top:.3rem}

/* Veredictos */
.v{font-weight:600;white-space:nowrap}
.v::before{content:"";display:inline-block;width:.5em;height:.5em;border-radius:50%;
background:currentColor;margin-right:.4em;vertical-align:.1em}
.SATISFIED{color:var(--ok)}.VIOLATED,.UNREACHABLE{color:var(--bad)}.UNKNOWN{color:var(--warn)}
.NOT_FORMALIZABLE,.PENDING{color:var(--muted)}
.dot-SATISFIED{background:var(--ok)}.dot-VIOLATED,.dot-UNREACHABLE{background:var(--bad)}
.dot-UNKNOWN{background:var(--warn)}.dot-NOT_FORMALIZABLE{background:#9AA6B8}
.dot-PENDING{background:#C9D1DC}
.pill{color:var(--muted)}

/* Índice */
table{width:100%;border-collapse:collapse}
th{font-size:.875rem;font-weight:600;color:var(--muted);text-align:left;padding:0 .8rem .5rem}
td{padding:.7rem .8rem;border-top:1px solid var(--line);vertical-align:top}
td.id{font-family:var(--mono);font-weight:600;white-space:nowrap;font-size:.875rem}

/* Requisitos */
.req{padding:1.4rem 0;border-top:1px solid var(--line);break-inside:avoid}
.req-head{display:flex;gap:.4rem 1rem;align-items:baseline;flex-wrap:wrap;font-size:.9375rem}
.req-head .id{font-family:var(--mono);font-weight:600}
.state{color:var(--muted)}
.req-text{font-size:1.2rem;font-weight:500;margin:.5rem 0 .8rem;line-height:1.45}
dl.meta{display:grid;grid-template-columns:max-content minmax(0,1fr);gap:.35rem 1rem;margin:0;
font-size:.9375rem}
dl.meta dd{margin:0}
.explain{margin:.9rem 0 0;font-size:1.0625rem}
.evidence{margin-top:1rem}
.evidence-head{display:flex;gap:.8rem;align-items:baseline;flex-wrap:wrap;margin-bottom:.4rem}
.ok-chip{font-size:.875rem;color:var(--ok)}.warn-chip{font-size:.875rem;color:var(--bad)}
ol.plan{margin:0;padding-left:2rem;font-family:var(--mono);font-size:.8125rem}
ol.plan li{padding:.1rem 0;overflow-wrap:anywhere}
details{margin-top:.8rem}
summary{cursor:pointer;font-weight:500;font-size:.9375rem}
pre{font-family:var(--mono);font-size:.8125rem;line-height:1.55;background:var(--surface);
border:1px solid var(--line);padding:.8rem 1rem;border-radius:6px;overflow:auto;max-height:26rem;
margin:.6rem 0 0}
footer{border-top:1px solid var(--line);margin-top:3rem;padding:1.4rem 0 3rem;color:var(--muted);
font-size:.875rem}

@media (max-width:720px){
dl.meta{grid-template-columns:minmax(0,1fr)}
thead,td:nth-child(3){display:none}table,tbody,td{display:block}
tr{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:.4rem .8rem;padding:.8rem 0;
border-top:1px solid var(--line)}td{border:0;padding:0}td:nth-child(2){grid-column:1/-1;order:3}}
@media print{
body{font-size:12.5px}.print,details{display:none}
.cover{padding:0 0 1.5rem}section{margin:1.6rem 0}a{text-decoration:none;color:inherit}}
"""


@cache
def _font_css() -> str:
    """``@font-face`` con las fuentes de la web incrustadas (vacío si no están)."""
    faces = []
    for family, name in FONT_FACES.items():
        path = FONTS / f"{name}.woff2"
        if path.is_file():
            data = base64.b64encode(path.read_bytes()).decode("ascii")
            faces.append(
                f'@font-face{{font-family:"{family}";font-weight:100 900;font-display:swap;'
                f'src:url(data:font/woff2;base64,{data}) format("woff2")}}'
            )
    return "\n".join(faces)


def _key(res: VerificationResult | None) -> str:
    return res.verdict.value if res else "PENDING"


def _verdict(key: str) -> str:
    label, tip = VERDICTS[key]
    return f'<span class="v {key}" title="{escape(tip)}">{escape(label)}</span>'


def _pattern(req: Requirement) -> str:
    value = req.pattern.value
    return f'<span class="pill" title="{escape(value)}">{escape(PATTERNS.get(value, value))}</span>'


def _summary(ws: Workspace) -> str:
    keys = [_key(ws.results.get(r.id)) for r in ws.requirements.values()]
    total = len(keys) or 1
    approved = sum(r.approved for r in ws.requirements.values())
    line = (
        f"<b>{len(keys)}</b> requisitos · <b>{approved}</b> aprobados · "
        f'<b class="SATISFIED">{keys.count("SATISFIED")}</b> se cumplen · '
        f'<b class="VIOLATED">{sum(k in PROBLEMS for k in keys)}</b> con problemas'
    )
    present = [k for k in VERDICTS if k in keys]
    bar = "".join(
        f'<span class="dot-{k}" style="width:{100 * keys.count(k) / total:.2f}%" '
        f'title="{escape(VERDICTS[k][0])}: {keys.count(k)}"></span>'
        for k in present
    )
    legend = "".join(
        f'<span><i class="dot-{k}"></i>{escape(VERDICTS[k][0])} · {keys.count(k)}</span>'
        for k in present
    )
    return (
        f'<p class="summary">{line}</p><div class="bar">{bar}</div>'
        f'<div class="legend">{legend}</div>'
    )


def _consistency(cons: ConsistencyResult) -> str:
    if cons.consistent is None:
        key, label = "UNKNOWN", "Sin concluir"
    else:
        key, label = (
            ("SATISFIED", "Consistente") if cons.consistent else ("VIOLATED", "Hay conflicto")
        )
    conflict = (
        f"<p><b>Subconjunto mínimo en conflicto:</b> {escape(', '.join(cons.conflict))}</p>"
        if cons.conflict
        else ""
    )
    return (
        f'<div class="cons cons-{key}"><p><b>Consistencia del conjunto:</b> '
        f'<span class="v {key}">{label}</span></p><p>{escape(cons.explanation)}</p>{conflict}</div>'
    )


def _index(ws: Workspace) -> str:
    rows = "".join(
        f'<tr><td class="id"><a href="#{escape(r.id)}">{escape(r.id)}</a></td>'
        f"<td>{escape(r.text)}</td><td>{_pattern(r)}</td>"
        f"<td>{_verdict(_key(ws.results.get(r.id)))}</td></tr>"
        for r in ws.requirements.values()
    )
    return (
        "<table><thead><tr><th>Id</th>"
        f"<th>Requisito</th><th>Patrón</th><th>Veredicto</th></tr></thead><tbody>{rows}"
        "</tbody></table>"
    )


def _evidence(res: VerificationResult) -> str:
    if not res.plan:
        return ""
    check = (
        '<span class="ok-chip">plan validado</span>'
        if res.plan_validated
        else '<span class="warn-chip">plan sin validar</span>'
    )
    steps = "".join(f"<li>{escape(step)}</li>" for step in res.plan)
    planner = f'<span class="label">{escape(res.planner)}</span>' if res.planner else ""
    kind = "Contraejemplo" if res.verdict.value in PROBLEMS else "Plan"
    return (
        f'<div class="evidence"><div class="evidence-head"><b>{kind} de {len(res.plan)} pasos</b>'
        f'{check}{planner}</div><ol class="plan">{steps}</ol></div>'
    )


def _requirement(req: Requirement, res: VerificationResult | None) -> str:
    ir = req.model_dump_json(indent=2, exclude_none=True)
    state = "Aprobado" if req.approved else "Pendiente de aprobar"
    rationale = (
        f'<dt class="muted">Interpretación</dt><dd>{escape(req.rationale)}</dd>'
        if req.rationale
        else ""
    )
    parts = [
        f'<article class="req" id="{escape(req.id)}"><div class="req-head">'
        f'<span class="id">{escape(req.id)}</span>{_pattern(req)}{_verdict(_key(res))}'
        f'<span class="state">{state}</span></div>',
        f'<p class="req-text">{escape(req.text)}</p>',
        f'<dl class="meta"><dt class="muted">EARS</dt><dd>{escape(req.ears or "-")}</dd>'
        f"{rationale}</dl>",
    ]
    if res:
        parts.append(f'<p class="explain">{escape(res.explanation)}</p>{_evidence(res)}')
        if res.problem_pddl:
            parts.append(
                "<details><summary>Problema PDDL generado</summary>"
                f"<pre>{escape(res.problem_pddl)}</pre></details>"
            )
    parts.append(
        f"<details><summary>IR (JSON)</summary><pre>{escape(ir)}</pre></details></article>"
    )
    return "".join(parts)


def render_report(ws: Workspace, back: str | None = None) -> str:
    """Informe completo. Con ``back`` (servido por la web) lleva un enlace de vuelta."""
    now = datetime.now(UTC).strftime("%d/%m/%Y %H:%M UTC")
    description = str(ws.domain.spec.get("description", "") or "")
    details = (
        "".join(_requirement(r, ws.results.get(r.id)) for r in ws.requirements.values())
        or '<p class="muted">No hay requisitos en el espacio de trabajo.</p>'
    )
    back_link = f'<a class="print" href="{escape(back)}">Volver a ReqExec</a> ' if back else ""
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Informe de verificación · ReqExec</title>
<style>{_font_css()}{CSS}</style></head><body>
<header class="cover"><div class="wrap">
  <div class="topline"><div class="brand">ReqExec</div>
    <div>{back_link}<button class="print" onclick="window.print()">Imprimir / PDF</button></div>
  </div>
  <h1>Informe de verificación</h1>
  {f'<p class="desc">{escape(description)}</p>' if description else ""}
  <div class="meta-line">
    <span><span class="label">Dominio</span> <b>{escape(ws.domain.name)}</b></span>
    <span><span class="label">Requisitos</span> <b>{len(ws.requirements)}</b></span>
    <span><span class="label">Generado</span> <b>{now}</b></span>
  </div>
</div></header>
<main class="wrap">
  <section><div class="sec-head"><h2>Resumen</h2></div>{_summary(ws)}</section>
  <section>{_consistency(ws.consistency())}</section>
  <section><div class="sec-head"><h2>Índice</h2>
    <span class="label">Pulsa un id para ir a su detalle.</span></div>{_index(ws)}</section>
  <section><div class="sec-head"><h2>Detalle y evidencias</h2></div>{details}</section>
  <footer>Generado por ReqExec. La IA solo propone la formalización (IR); una persona la aprueba y
    el veredicto lo calcula un planificador de forma determinista: el mismo requisito da siempre el
    mismo veredicto.</footer>
</main>
</body></html>
"""
