# CLAUDE.md: guía para trabajar en ReqExec

Guía para el equipo y para cualquier asistente de IA (Claude Code, Copilot…). Léela entera
antes de cambiar nada; es corta a propósito.

## Qué es y cuál es el objetivo

ReqExec es la práctica final (proyecto 3) de *Digitalización de Ingeniería de Sistemas
Complejos*, UC3M. Convierte requisitos en lenguaje natural en veredictos verificables:

```
texto ──LLM (Copilot SDK)──▶ IR tipada ──aprobación humana──▶ PDDL ──planificador──▶ veredicto + plan validado
```

Lo que puntúa (enunciado): sistema verificado y funcional (aprobado), verificación final
(10 %), **votación del panel en la demo (30 %)**, **proceso, calidad e impacto (50 %)** y
evaluación 360º (10 %). El enunciado exige además: IA generativa (Copilot SDK u OpenSpec),
pruebas unitarias y funcionales automatizadas, pipeline de CI, métricas de calidad, CD,
Scrum en GitHub, despliegue automático en una máquina limpia, **un único comando** (`make all`)
y documentación versionada con trazabilidad Requisitos ↔ ADR ↔ Componentes ↔ Pruebas.

## Cómo trabajamos (léelo, es la decisión más importante)

- **Producto primero.** Queremos un producto pequeño que funcione bien y luzca en la demo. El
  proceso Scrum está en el [planificador de sprints](https://github.com/users/CodificandoAlonso/projects/3) (un GitHub Project: cada
  sprint es una iteración y cada historia HU-xx, una fila con responsable y fechas) y en
  `docs/proceso/`. No añadas historias por tu cuenta: se acuerdan en la planificación del sprint.
- **Simple antes que completo.** Descartamos el plan de 66 paquetes de trabajo, 7 workflows y
  un arnés de agentes porque no llevaba a un producto (ADR-007). **No añadas** workflows, scripts de
  proceso, carpetas vacías "para más adelante", capas de abstracción ni dependencias sin
  hablarlo con el equipo.
- **Qué hacer:** las tareas son las historias del planificador de sprints; cada una tiene
  responsable, rama y fechas.

## Puesta en marcha

```bash
make install   # uv sync (Python 3.12+; instala uv si falta)
make demo      # verificación de los ejemplos en consola
make demo-live # demo 3: el LLM propone el perfil y formaliza (necesita un LLM real)
make run       # web en http://127.0.0.1:8000
make eval      # evaluación de la hipótesis (P1–P4) con el conjunto dorado
make site      # web de la documentación en build/site (se publica en GitHub Pages)
make check     # OBLIGATORIO antes de cada push: lint, mypy, pytest (cobertura ≥ 80 %) y trazabilidad
make format    # arregla el formato
```

Todo funciona sin red: el LLM está en modo `replay` (respuestas grabadas) salvo que configures
`REQEXEC_LLM_PROVIDER` (ver README).

## Mapa del código

| Fichero | Qué hace |
|---|---|
| `src/reqexec/model.py` | IR (`Requirement`), patrones (`Pattern`) y veredictos (`Verdict`) |
| `src/reqexec/planner.py` | unified-planning: Fast Downward (óptimo) → pyperplan; valida el plan |
| `src/reqexec/verifier.py` | Veredicto por patrón; consistencia y subconjunto mínimo en conflicto |
| `src/reqexec/llm.py` | Formalizador: *prompt*, Copilot SDK (BYOK) y modo replay |
| `src/reqexec/profiler.py` | Paso 0: el LLM propone un borrador de perfil desde requisitos y documentos (`reqexec propose-profile`) |
| `src/reqexec/workspace.py` | Estado de un perfil: requisitos, aprobación y resultados |
| `src/reqexec/report.py` | Informe HTML |
| `src/reqexec/evidence.py` | Mapa del escenario y traza del plan para la web (cualquier dominio) |
| `src/reqexec/api.py` + `web/index.html` | API FastAPI y web de la demo (JS sin dependencias) |
| `src/reqexec/cli.py` | `reqexec demo/verify/formalize/convert/library/profiles/template/examples/serve…` |
| `src/reqexec/canonical.py`, `conditions.py` | Registro canónico (ISO/IEC/IEEE 29148 + IR) y notación de condiciones |
| `src/reqexec/bridge.py` | Registros → `Workspace` con política de aprobación (`never`/`source`/`all`) |
| `src/reqexec/sources/` | Orígenes por URI: Excel/CSV, ReqIF, SysML v2, SysML v2 API, OSLC RM, biblioteca SQLite |
| `src/reqexec/ontology/` | Dominio: núcleo (`core.yaml`, `core-v1.pddl`) + perfil; condición → átomo, validación e IR → problema PDDL (`UniversalDomain`) |
| `src/reqexec/trace.py`, `trace-shapes.ttl` | Grafo RDF de trazabilidad (OSLC RM/QM + PROV-O), validado con SHACL y consultado con SPARQL (`reqexec verify --trace`) |
| `src/reqexec/evaluation.py` | Evaluación de la hipótesis (OE5): P1–P4 de ReqExec frente a un LLM juez sobre el conjunto dorado (`make eval`) |
| `src/reqexec/examples.py` | Genera los ejemplos en todos los formatos (`make examples`); no se editan a mano |
| `domains/amr-cell/` | Perfil de la célula AMR de la demo |
| `domains/hospital-logistics/` | Perfil universal del segundo dominio |
| `examples/amr-cell/` | `requirements.yaml` (con el veredicto esperado de cada requisito), `llm-cache.yaml` y la demo en xlsx/csv/reqif/sysml/rdf/json (generados) |
| `examples/hospital-logistics/` | Requisitos del segundo dominio con su oráculo (`requirements.yaml`) |
| `examples/warehouse/` | Demo 3 (`make demo-live`, LLM real): descripción, documentos de empresa y requisitos solo en texto; sin perfil ni IR preescritos |
| `examples/golden/` | Conjunto dorado (`golden.yaml`, veredictos fijados antes de evaluar) y respuestas grabadas del LLM juez (`llm-judge.yaml`) |
| `tests/` | Pruebas; `test_examples.py` es el oráculo funcional de la demo |
| `scripts/trazabilidad.py` | Matriz Requisitos ↔ ADR ↔ Componentes ↔ Pruebas (`make trace`) |
| `Makefile`, `Dockerfile`, `.github/workflows/` | Comando único, imagen y CI/CD (`ci.yml`, que también publica la web, y `release.yml`) |
| `presentacion/` | Presentación de la defensa en LaTeX (`ReqExec.tex`, plantilla UC3M en el submódulo `plantillas/`; `make slides`) y guion de la demo |
| `mkdocs.yml`, `docs/index.md` | Web de la documentación (MkDocs Material); la portada explica cómo desplegar |
| `docs/` | `requisitos.md`, `arquitectura.md`, `adr/`, `proceso/`, `archivo/` |

## Reglas del núcleo (no las rompas)

1. **El LLM solo produce la IR.** Nada en `ontology/universal.py`, `planner.py` ni `verifier.py` llama al
   LLM ni usa red, hora o azar. Mismo input → mismo veredicto (RNF-02).
2. **Nada se verifica sin aprobar.** `Requirement.approved` empieza en `False`; editar una IR la
   desaprueba.
3. **Los veredictos esperados de `examples/amr-cell/requirements.yaml` son el oráculo.** Si
   cambias el dominio o la semántica y cambia un veredicto, actualiza el YAML a propósito y
   explícalo en la PR; nunca relajes una prueba para que pase.
4. **Las pruebas y la CI no usan red:** cualquier respuesta nueva del LLM que necesiten va a
   `examples/amr-cell/llm-cache.yaml`, escrita a mano o grabada a propósito con
   `REQEXEC_LLM_RECORD=1 REQEXEC_LLM_CACHE=examples/amr-cell/llm-cache.yaml` (sin
   `REQEXEC_LLM_CACHE`, la grabación va a `build/` y no toca el oráculo).
5. **Nunca subas credenciales.** Las claves van en variables de entorno o en `.env`
   (ignorado por git).

## Recetas frecuentes

- **Nuevo requisito de ejemplo:** añádelo a `examples/amr-cell/requirements.yaml` con su
  `expected`, y su IR en `llm-cache.yaml` (a mano o grabada a propósito, regla 4).
  Regenera los demás formatos con `make examples`. `make check` lo verifica.
- **Nuevo dominio:** un perfil `domains/<nombre>/profile.yaml` sobre el núcleo universal, sin
  PDDL ni código (ver `docs/arquitectura.md`, «Dominio universal»). El borrador lo propone el
  LLM con `reqexec propose-profile` (requisitos, descripción y documentos); revísalo antes de
  subirlo.
- **Nuevo patrón:** valor en `Pattern` y campos en `Requirement` (`model.py`) → compilación en
  `UniversalDomain.build_problem` (`ontology/universal.py`) → semántica en `Verifier.verify` → instrucciones en `SYSTEM_PROMPT`
  (`llm.py`) → tabla de `docs/arquitectura.md` → pruebas.
- **Nueva funcionalidad** (SysML v2, RDF, ReqIF…): un módulo nuevo en `src/reqexec/`, su ruta
  en `api.py`, y si se ve en la demo, su botón en `web/index.html`.
- **Cambiar el *prompt*:** `SYSTEM_PROMPT` y `build_prompt` en `llm.py`; pruébalo con un LLM
  real y vuelve a grabar las respuestas de los ejemplos.

## Trazabilidad (la pide el enunciado y la comprueba `make check`)

- Los requisitos del sistema están en `docs/requisitos.md` (`RF-xx`, `RNF-xx`), con su estado.
- Cada módulo cita los suyos en el docstring: `Requisitos: RF-04, RNF-02`.
- Cada prueba los marca: `@pytest.mark.req("RF-04")`.
- Cada ADR los cita en su cabecera: `- Requisitos: RF-02`.
- Al terminar un requisito, cambia su estado a `Hecho`: desde ese momento `make check` exige que
  tenga al menos una prueba. `make docs` genera la matriz en `build/docs/trazabilidad.md`.
- Una decisión de diseño importante va en un ADR nuevo en `docs/adr/` (copia uno existente).

## Git

- `main` está protegida: solo se cambia por *pull request*, nunca con push directo, y siempre en
  verde. Una rama por tarea: `feat/<tema>`, `fix/<tema>`, `docs/<tema>`
  (las sesiones de Claude Code en la nube usan `claude/<nombre>`).
- Commits en Conventional Commits, en inglés o en español pero coherentes dentro de la PR:
  `feat(verifier): add step bound pattern`, `docs: update roadmap`.
- Integra por *pull request* con la plantilla rellena; `make check` en verde antes de pedir
  revisión. PR pequeñas: una tarea, una PR.
- Commits hechos por Claude: mantener la línea `Co-Authored-By` que añade la herramienta.

## Estilo

- Python 3.12, tipado; `ruff` (línea de 100) y `mypy` mandan.
- Identificadores en inglés; docstrings, comentarios, textos de la web, mensajes y documentación
  en español.
- Prefiere funciones pequeñas y módulos planos. Sin dependencias nuevas sin acuerdo del equipo
  (y si se añade una: `uv add <paquete>` y se sube `uv.lock`).
