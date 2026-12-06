# ReqExec: requisitos ejecutables verificados por planificación

Proyecto 3 de *Digitalización de Ingeniería de Sistemas Complejos* (Máster en Ciencia y
Tecnología Informática, UC3M, 2026).

ReqExec convierte requisitos en lenguaje natural de un sistema ciberfísico en **veredictos
reproducibles con evidencia**. Un LLM (GitHub Copilot SDK) traduce cada requisito a una
representación intermedia (IR) tipada; una persona la aprueba; un núcleo determinista la
compila a PDDL y un planificador decide: **se cumple** (con un plan de ejemplo validado),
**se viola** (con un contraejemplo), **es imposible** o **no es formalizable**. Además detecta
conjuntos de requisitos incompatibles y señala el subconjunto mínimo en conflicto.

Caso demostrador: un robot móvil autónomo (AMR) que recoge una pieza, la inspecciona y la
entrega en una célula de fabricación (`domains/amr-cell/`).

## Puesta en marcha

Requisitos: Python 3.12+, [uv](https://docs.astral.sh/uv/), make y (para desplegar) Docker.

```bash
make install    # dependencias en .venv (instala uv si falta)
make demo       # verifica los requisitos de ejemplo en consola y genera build/report.html
make run        # API + web en http://127.0.0.1:8000  (Inicio: abre una demo)
make demo-live  # demo 3 en consola: dominio y requisitos desde documentos (LLM real)
make demo-sysml # requisitos desde un repositorio SysML v2 real (Pilot Implementation, Docker)
make eval       # evaluación de la hipótesis (P1–P4) con el conjunto dorado
make check      # lint, tipos, pruebas con cobertura y trazabilidad (lo mismo que la CI)
make all        # comando único: instala, comprueba, documenta, construye la imagen,
                # la despliega en Docker y comprueba que responde
make help       # todos los objetivos
```

La API está documentada en `http://127.0.0.1:8000/docs` (OpenAPI).

## Recorrido de la demo

La web (`make run`) empieza en **Inicio**, donde se abre un proyecto: una de las tres demos, un
proyecto vacío sobre un dominio existente o un dominio nuevo propuesto por la IA. Un proyecto es
un dominio con sus requisitos; abrir otro descarta los requisitos del actual. Después hay tres
vistas: **Dominio** (el modelo del sistema y su mapa), **Requisitos** (lista a la izquierda y
detalle con la evidencia a la derecha) e **Informe** (el informe de verificación, listo para
imprimir o guardar en PDF, con un enlace para volver).

Atajos útiles al presentar: <kbd>P</kbd> activa el **modo presentación** (letra más grande; se
recuerda entre recargas, o abre `http://127.0.0.1:8000/?presentacion`), <kbd>?</kbd> abre la
guía rápida y <kbd>←</kbd> <kbd>→</kbd> recorren la evidencia paso a paso. La barra superior dice
si hay un LLM real configurado; sin él, la demo 3 y el dominio nuevo con IA aparecen
deshabilitados.

| Demo | Entrada | LLM |
|---|---|---|
| 1 · Célula AMR | `examples/amr-cell/requirements.yaml` | IR grabadas (sin red) |
| 2 · Hospital | `examples/hospital-logistics/requirements.xlsx`, con la IR ya revisada | no hace falta |
| 3 · Almacén | `examples/warehouse/`: descripción `.md`, normas `.pdf`, procedimiento `.docx` y requisitos `.reqif` solo en texto | real: propone el perfil y formaliza |

**Demo 1**, paso a paso:

1. Abre «Demo 1 · Célula AMR»: 8 requisitos del robot, ya formalizados y aprobados. La vista
   **Dominio** enseña el mapa de la célula: la zona Z1 tiene la puerta abierta y no es accesible.
2. **Verificar todo**: se cumplen todos salvo REQ-OP-004 («no se entregan piezas sin
   inspeccionar»), que falla a propósito: nada en el dominio impide soltar la pieza sin
   inspeccionarla. Al seleccionarlo, su contraejemplo de 5 pasos se reproduce en el mapa.
   REQ-UX-001 («la interfaz debe ser intuitiva») sale no formalizable: el sistema no inventa.
3. **Comprobar consistencia**: REQ-OP-001 + REQ-OP-005 + REQ-OP-006 no se pueden cumplir a la
   vez (no se puede mantener la batería ≥ 60 % sin cargar). La lista los marca y «Ver solo
   estos» los filtra.
4. **Nuevo requisito** y **Formalizar con IA**: el requisito queda seleccionado con su IR abierta
   para aprobarla y verificarlo. En «Cómo lo ha entendido la IA» se le pueden pedir retoques en
   lenguaje natural. Si la IA dice que el requisito no cabe porque al dominio le falta algo
   (por ejemplo «llevar la pieza P2 de S1 a S2»), propone sola la ampliación en el propio
   requisito: qué añade, explicado en frases, y el diff del YAML plegado. Al aprobarla, el
   requisito se vuelve a formalizar y sigue el flujo. Sin LLM real solo se
   formalizan los textos grabados de los ejemplos (abajo) y estas dos funciones aparecen
   deshabilitadas.
   En [`examples/amr-cell/requisitos-para-probar-la-ia.md`](examples/amr-cell/requisitos-para-probar-la-ia.md)
   hay textos para probarlo: formalizables, formalizables tras ampliar el dominio y no
   formalizables, con el veredicto esperado de cada uno.

**Demo 3**, el uso real con un dominio nuevo y nada preescrito:

1. Abre «Demo 3 · Almacén desde documentos». El LLM lee la descripción, los documentos y los
   requisitos y propone el dominio: zonas, palés, pesaje y precintado, la cámara frigorífica
   restringida y la batería. Tarda unos 30 s.
2. Revisa el YAML en la vista **Dominio**, corrígelo si hace falta y pulsa **Aceptar y abrir**.
   Queda guardado en `domains/warehouse/profile.yaml`.
3. En **Requisitos**, pulsa **Cargar los requisitos del ejemplo almacén**. El LLM formaliza los
   7 requisitos (1–2 min) y quedan pendientes de aprobación. Revisa cada IR y apruébala.
4. **Verificar todo** y **Comprobar consistencia**. Con el perfil que se probó: WH-006
   (8 acciones) es imposible porque el plan óptimo necesita 9, WH-001 + WH-006 están en
   conflicto, y WH-004 («ningún palé sin pesar», formalizado con `of: "*"`) tiene contraejemplo
   porque nada impide dejar PAL-1 en expedición sin pesar.

Lo mismo con tus propios ficheros: «Nuevo dominio con IA» acepta cualquier descripción,
documentos y requisitos, y puede ampliar un dominio existente. En consola:

```bash
uv run reqexec propose-profile --name mi-dominio --requirements reqs.xlsx \
    --system descripcion.md --docs normas.pdf manual.docx [--base amr-cell] -o build/mi/profile.yaml
uv run reqexec verify reqs.xlsx --profile build/mi/profile.yaml
```

Si la demo 3 tiene que ir sin red, ejecuta `make demo-live` una vez antes con red. Guarda el
perfil y las IR en `build/warehouse/`, y después se puede repetir sin red:
`REQEXEC_LLM_PROVIDER=replay REQEXEC_LLM_CACHE=build/warehouse/llm-cache.yaml uv run reqexec verify
examples/warehouse/requirements.reqif --profile build/warehouse/profile.yaml --policy all`.

## Formatos estándar, repositorios y otros dominios

Los requisitos también se leen y escriben en **Excel/CSV** (plantilla con listas), **ReqIF 1.2**,
**SysML v2** textual, la **SysML v2 API**, **OSLC RM 2.0** y una **biblioteca SQLite** con líneas
base, todo con un modelo canónico basado en ISO/IEC/IEEE 29148. Los dominios se describen como
**perfiles** de un núcleo ontológico alineado con IEEE 1872: `domains/amr-cell/profile.yaml` es
la célula de la demo y `domains/hospital-logistics` es un segundo dominio. Detalle en
[`docs/arquitectura.md`](docs/arquitectura.md).

```bash
uv run reqexec verify examples/amr-cell/requirements.reqif --profile amr-cell
uv run reqexec verify examples/hospital-logistics/requirements.xlsx --profile hospital-logistics \
    --report build/hospital.html --library build/requirements.db
uv run reqexec convert examples/amr-cell/requirements.xlsx build/amr.sysml
uv run reqexec template build/plantilla.xlsx --profile hospital-logistics
uv run reqexec library add examples/amr-cell/requirements.reqif --db build/reqs.db
uv run reqexec library baseline CDR-1 --db build/reqs.db
uv run reqexec verify "sqlite:///build/reqs.db?baseline=CDR-1"
uv run reqexec profiles                       # perfiles disponibles
uv run reqexec serve --profile hospital-logistics
```

### Desde un repositorio SysML v2 real

`make demo-sysml` levanta en Docker la *Pilot Implementation* de la **SysML v2 API & Services**
(la implementación de referencia de la OMG, con PostgreSQL: `compose.sysml-api.yml`), publica en
ella los requisitos de la célula AMR y los verifica **leyéndolos del servidor**:

```bash
make sysml-api                                   # servidor en http://127.0.0.1:9000
uv run reqexec publish examples/amr-cell/requirements.sysml http://127.0.0.1:9000 --name Demo
#   -> sysmlv2+http://127.0.0.1:9000?project=<id>
uv run reqexec verify "sysmlv2+http://127.0.0.1:9000?project=<id>"
REQEXEC_SYSML_API_URL=http://127.0.0.1:9000 uv run pytest -k real_server   # prueba real
make sysml-api-stop
```

Cualquier herramienta que implemente la API sirve igual (`REQEXEC_SYSML_API_TOKEN` para el
token y `REQEXEC_SYSML_API_TIMEOUT` si el servidor es lento).

En la API: `POST /api/import?format=xlsx|csv|reqif|sysml|sysml-api|oslc-rm&policy=never|source|all`
(fichero en el cuerpo), `GET /api/export/{xlsx|csv|reqif|sysml|oslc-rm}`, `GET /api/profiles`,
`PUT /api/profile`, `GET /api/ontology` y `POST /api/import-uri` (desactivada salvo
`REQEXEC_ALLOW_URI_IMPORT=1`). Con `policy=source` solo se aprueba lo que ya está aprobado en el
origen y trae su parte formal; lo que formaliza el LLM nunca se aprueba solo.

## IA generativa (GitHub Copilot SDK)

Por defecto el formalizador usa **respuestas grabadas** (`REQEXEC_LLM_PROVIDER=replay`), así
que todo funciona sin red. Para usar un LLM real:

```bash
# Con una cuenta de GitHub Copilot
export REQEXEC_LLM_PROVIDER=copilot GH_TOKEN=<token>
# O con clave propia (BYOK): openai | anthropic | azure
export REQEXEC_LLM_PROVIDER=anthropic REQEXEC_LLM_MODEL=<modelo> REQEXEC_LLM_API_KEY=<clave>
export REQEXEC_LLM_BASE_URL=<url>    # opcional (Azure, servidores compatibles con OpenAI)
export REQEXEC_LLM_RECORD=1          # opcional: graba las respuestas en build/llm-cache.yaml
make run
```

La primera llamada descarga el *runtime* del SDK (unos 150 MB); la imagen Docker ya lo trae.

## Estado

El estado de cada requisito está en [`docs/requisitos.md`](docs/requisitos.md) y lo que queda
por hacer en [`docs/ROADMAP.md`](docs/ROADMAP.md). La CI de `main` ejecuta
`make check` y `make all` en cada cambio.

## Estructura

```
src/reqexec/          código (un módulo por responsabilidad, ver docs/arquitectura.md)
  sources/            Excel/CSV, ReqIF, SysML v2, SysML v2 API, OSLC RM y biblioteca SQLite
  ontology/           dominio universal: núcleo ontológico, PDDL núcleo y perfiles
  data/               plantilla Excel, JSON Schema, esquema SQL y biblioteca SysML
  web/index.html      la web de la demo
  web/fonts/          fuentes de la web e informe (OFL), servidas en local para ir sin red
domains/amr-cell/     perfil de la célula AMR
domains/hospital-logistics/  perfil del segundo dominio
examples/amr-cell/    requisitos de ejemplo (YAML con veredicto esperado y en todos los formatos)
examples/hospital-logistics/  requisitos del segundo dominio con su oráculo
tests/                pruebas unitarias, funcionales y de API
scripts/              matriz de trazabilidad (make trace)
docs/                 requisitos, arquitectura, ADR, proceso, hoja de ruta y archivo
.github/workflows/    ci.yml (CI) y release.yml (CD)
Makefile              comando único y tareas
Dockerfile            imagen de la API + web
```

## Documentación

Publicada en **<https://codificandoalonso.github.io/ReqExec/>** (se regenera en cada push a
`main`; en local, `make site`).

- **Presentación de la defensa:** [`presentacion/ReqExec.pdf`](presentacion/ReqExec.pdf)
  (LaTeX, `make slides`) y [guion de la demo](presentacion/guion-demo.md).
- [Requisitos del sistema](docs/requisitos.md) y [arquitectura](docs/arquitectura.md)
- [Decisiones de arquitectura (ADR)](docs/adr/README.md)
- [Hoja de ruta: qué queda por hacer](docs/ROADMAP.md)
- [Proceso Scrum](docs/proceso/README.md)
- Generada con `make docs` en `build/docs/`: matriz de trazabilidad, métricas de calidad,
  OpenAPI e informe de la demo.
- [Plan inicial v3 (archivado)](docs/archivo/plan-v3.md): estado del arte, útil para la memoria.

Para contribuir (personas y agentes de IA): [CLAUDE.md](CLAUDE.md).

## Entrega

`make package` genera `dist/<grupo>.tgz` con todo el repositorio (`make package GRUPO=nombre`).
Cada push a `main` publica en GHCR la imagen que ha pasado `make all`, con las etiquetas `:main`
y `:sha-<commit>`. Al etiquetar `vX.Y.Z`, `release.yml` publica `:vX.Y.Z` y `:latest` y una
release con el `.tgz`.

```bash
docker run -p 8000:8000 ghcr.io/codificandoalonso/reqexec:main
```

## GitHub

`main` está protegida: los cambios entran por rama y *pull request*, con la comprobación
`check (lint, tipos, pruebas, trazabilidad)` en verde. Los sprints se planifican en el
[planificador de sprints](https://github.com/users/CodificandoAlonso/projects/3) (GitHub Project): cada sprint es una iteración con sus fechas y
cada historia de usuario (HU-xx) u objetivo específico (OE1–OE5), una fila con su estado,
responsable, fechas, requisitos y rama. Las ramas y los commits llevan el identificador de su
historia. El registro de cada sprint está en [`docs/proceso/`](docs/proceso/README.md).

## Equipo

| Rol | Persona |
|---|---|
| Product Owner | @Ragarr |
| Scrum Master / líder | @seniorbeto |
| Desarrollo | @CodificandoAlonso, @lopsal-1331, @Arturo-Hernanz-CM |
