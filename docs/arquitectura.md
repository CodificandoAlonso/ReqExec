# Arquitectura

## Flujo

```mermaid
flowchart LR
  DOC[Descripción, documentos<br/>y requisitos] --> PR[Propuesta de perfil<br/>profiler.py<br/>LLM]
  PR --> HP{Revisión<br/>humana}
  HP --> D
  T[Requisito en<br/>lenguaje natural] --> F[Formalizador<br/>llm.py<br/>Copilot SDK / replay]
  F --> IR[IR tipada<br/>model.py]
  IR --> H{Aprobación<br/>humana}
  H --> C[Compilador<br/>UniversalDomain.build_problem]
  D[(Perfil<br/>domains/*/profile.yaml<br/>+ núcleo ontology/)] --> C
  C --> P[Problema PDDL]
  P --> PL[Planificador<br/>planner.py<br/>Fast Downward / pyperplan]
  PL --> V[Verificador<br/>verifier.py]
  V --> R[Veredicto + plan validado]
  R --> UI[API / web / informe]
```

Frontera clave (ADR-001): a la izquierda de la IR hay IA generativa (no determinista); a la
derecha, todo es determinista. Solo cruza la frontera una IR validada y aprobada.

El paso 0 (ADR-011) es opcional y se aplica a un dominio nuevo. El LLM lee la descripción del
sistema, los documentos de la empresa y los requisitos, y propone el perfil
(`domains/<nombre>/profile.yaml`). La regla es la misma que con la IR: el borrador se valida
contra el núcleo y nadie lo usa hasta que una persona lo acepta.

El paso 0 también se dispara durante el trabajo. Cuando el formalizador marca un requisito como
NOT_FORMALIZABLE, rellena `domain_gap` si la causa es que al dominio le falta algo modelable (un
objeto, una zona, una capacidad...). La web pide entonces al LLM las adiciones al perfil actual
(`POST /api/domain/extension`) y una persona las revisa. Al aprobarlas, los requisitos se
conservan porque el perfil solo crece, y los que no cabían se vuelven a formalizar
(`POST /api/profiles` con `keep`). La IR también se puede retocar conversando con la IA
(`POST /api/requirements/{id}/refine`): cada petición se reenvía junto con la IR actual y el
resultado vuelve a quedar pendiente de aprobación.

## Módulos (`src/reqexec/`)

| Módulo | Responsabilidad |
|---|---|
| `model.py` | IR (`Requirement`, `Condition`, `Invariant`), patrones y veredictos |
| `planner.py` | Llama a los planificadores vía unified-planning y valida el plan |
| `verifier.py` | Veredicto por patrón; consistencia y subconjunto mínimo en conflicto |
| `llm.py` | Formalizador: prompt, Copilot SDK (BYOK) y modo replay |
| `profiler.py` | Paso 0: lee documentos (.pdf, .docx, .txt, .md) y pide al LLM un borrador de perfil |
| `workspace.py` | Requisitos de un perfil y su ciclo de vida (formalizar, aprobar, verificar) |
| `report.py` | Informe HTML autocontenido (fuentes incrustadas), listo para imprimir |
| `evidence.py` | Mapa del escenario y traza del plan para la web, con cualquier dominio |
| `api.py` | API REST (FastAPI) y web (`web/index.html`) |
| `canonical.py`, `conditions.py` | Registro canónico (ISO/IEC/IEEE 29148 + IR) y notación compacta de condiciones |
| `bridge.py` | Registros → `Workspace` con política de aprobación; espacio de trabajo → registros |
| `sources/` | Orígenes por URI: Excel/CSV, ReqIF, SysML v2 textual, SysML v2 API, OSLC RM, biblioteca SQLite |
| `ontology/` | Dominio: núcleo (`core.yaml`, `core-v1.pddl`, OWL) + perfil; vocabulario, validación e IR → problema PDDL |
| `examples.py` | Genera los ejemplos en todos los formatos desde `examples/` (`reqexec examples`) |
| `data/` | Plantilla Excel, JSON Schema, esquema SQL y biblioteca de metadatos SysML |
| `cli.py` | `reqexec demo/verify/formalize/convert/library/profiles/ontology/template/schema/examples/serve` |

## Patrones y semántica de los veredictos

| Patrón | Ejemplo | Cómo se verifica | Veredictos |
|---|---|---|---|
| CAPABILITY | «Debe poder llevar P1 a S2 inspeccionada» | Plan hasta la meta | SATISFIED (plan) / UNREACHABLE |
| SAFETY | «Nunca entra en Z1 con la puerta abierta»; «ningún palé llega a expedición sin pesar» (`of: "*"`) | Plan hasta el estado prohibido (con `*`, uno por objeto del tipo) | VIOLATED (contraejemplo) / SATISFIED |
| STATE_INVARIANT | «Batería ≥ 20 % durante la misión» | Misión con niveles de batería restringidos | SATISFIED / UNREACHABLE |
| ACTION_PROHIBITION | «No cargar durante la misión» | Misión sin el hecho que habilita la acción | SATISFIED / UNREACHABLE |
| STEP_BOUND | «Misión en ≤ N acciones» | Plan óptimo de la misión, longitud ≤ N | SATISFIED / UNREACHABLE |
| NOT_FORMALIZABLE | «La interfaz debe ser intuitiva» | — | NOT_FORMALIZABLE |

**Consistencia:** se planifican todas las misiones y restricciones aprobadas a la vez. Si no
hay plan, un algoritmo de borrado devuelve un subconjunto mínimo en conflicto (en la demo,
REQ-OP-001 + REQ-OP-005 + REQ-OP-006: no se puede mantener la batería ≥ 60 % sin cargar).

## Añadir un dominio nuevo

Lo normal es un **perfil** del dominio universal: `domains/<nombre>/profile.yaml`, sin PDDL ni
código (ver «Dominio universal»). No hace falta escribirlo desde cero: `reqexec propose-profile`
(o «Nuevo dominio con IA» en la web) pide al LLM un borrador a partir de los
requisitos, una descripción del sistema y los documentos de la empresa. Con `--base <perfil>`
el LLM propone solo lo que falta y se fusiona con el perfil existente. Se usa con `reqexec verify <fichero> --profile <nombre>` o
`PUT /api/profile`, que abre un espacio de trabajo vacío: los requisitos de otro dominio usan otro
vocabulario y no se podrían verificar. Si el núcleo no basta para un dominio, se amplía el núcleo (ADR-012).

## Importación, formatos y dominio universal

```mermaid
flowchart LR
  subgraph Origenes["Orígenes (sources/)"]
    X[Excel / CSV] --> C
    R[ReqIF 1.2] --> C
    S[SysML v2 textual] --> C
    A[SysML v2 API & Services] --> C
    O[OSLC RM 2.0] --> C
    L[(Biblioteca SQLite)] --> C
  end
  C["RequirementRecord<br/>(ISO/IEC/IEEE 29148 + IR)"] --> B["bridge.import_records<br/>política de aprobación"]
  B -->|trae IR| W
  B -->|solo texto| F[Formalizador LLM / replay] --> W
  W["Workspace<br/>(perfil activo)"] --> V["Verifier"]
  subgraph Dominio["Dominio universal (ontology/ + domains/)"]
    K["core.yaml + core-v1.pddl"] --> U[UniversalDomain]
    P["domains/*/profile.yaml"] --> U
  end
  U --> V --> PL[unified-planning + Fast Downward] --> E[Veredicto + plan validado]
  E --> L
  C --> EX["Exportar: xlsx, csv, reqif, sysml, rdf, db"]
```

Principios (las reglas del núcleo de `CLAUDE.md`):

- El LLM **solo** produce IR; si el requisito ya trae parte formal, ni siquiera se llama.
- Nada se verifica sin aprobación; la aprobación heredada del origen es una política
  explícita (sección 7).
- Mismo input → mismo veredicto: el problema PDDL se construye de forma determinista a partir
  de la IR aprobada, el núcleo y el perfil.

## Formatos estándar de requisitos

### Modelo canónico

`RequirementRecord` (`canonical.py`, JSON Schema en `src/reqexec/data/schema/`):

| Campo | Origen normativo | Notas |
|---|---|---|
| `id`, `text` | ISO/IEC/IEEE 29148 (identificación única, enunciado) | `id` sin espacios; duplicados = error |
| `title`, `type`, `priority`, `status`, `verification_method`, `rationale`, `source`, `owner` | Atributos de requisito de ISO/IEC/IEEE 29148 | Enumerados con sinónimos ES/EN («Aprobado», «approved», «In review»…) |
| `links` | Trazabilidad (29148) | `DERIVES_FROM` (padre), `CONSTRAINS` (misión), `REFINES` |
| `tags`, `attributes` | — | Lo desconocido se conserva: ida y vuelta sin pérdidas |
| `formal` | IR de ReqExec | Patrón, EARS, misión, condiciones, invariante, acción, cota |
| `provenance` | — | Formato, URI, id nativo, revisión. No cuenta para el hash |

`content_hash()` (SHA-256 del contenido canónico) es la base del versionado de la biblioteca.

### Notación de condiciones

La parte formal se escribe igual en una celda de Excel, un atributo ReqIF o un metadato SysML:

```text
part_location(p1) = s2; inspected(p1)        conjunción («;», «and» o salto de línea)
position = z1 and not inspected(p1)          «not» = valor false
battery >= 60                                invariante (>=, >, <=, <; admite «%»)
```

### Excel / CSV

Plantilla: `src/reqexec/data/templates/requirements-template.xlsx` (o `reqexec template`).

- Hoja `Requirements` (también `Requisitos`; si no, la primera). La cabecera se busca en las
  10 primeras filas, así que se puede poner un título encima.
- Columnas: `ID`, `Text`, `Title`, `Type`, `Priority`, `Status`, `Verification Method`,
  `Rationale`, `Source`, `Owner`, `Parent`, `Tags`, `Pattern`, `EARS`, `Mission`, `Goal`,
  `Forbidden`, `Invariant`, `Action`, `Max Steps`, `Interpretation`. Se aceptan alias en
  español (`Identificador`, `Enunciado`, `Estado`, `Patrón`, `Meta`, `Método de
  verificación`…). Las columnas desconocidas van a `attributes`.
- Listas desplegables en los enumerados, cabecera fija y filtro; hoja `Help` con la ayuda de
  cada columna y el vocabulario del perfil.
- CSV: UTF-8 (con o sin BOM), separador `,` `;` o tabulador detectado automáticamente.
- Los errores citan la fila real de Excel (`amr.xlsx, fila 7: condición mal formada…`).

### ReqIF 1.2

| Campo | Atributo ReqIF (`LONG-NAME`) |
|---|---|
| id / text / title / type | `ReqIF.ForeignID` / `ReqIF.Text` (XHTML) / `ReqIF.Name` / `ReqIF.Category` |
| resto de 29148 | `ISO29148.Priority`, `ISO29148.Status`, `ISO29148.VerificationMethod`… |
| parte formal | `ReqExec.Pattern`, `ReqExec.Goal`, `ReqExec.Mission`… |
| padre / misión | `SPEC-RELATION` de tipo `DerivesFrom` / `Constrains` |

Al importar se aceptan también nombres de DOORS (`Object Text`, `Object Heading`, `Absolute
Number`), enumeraciones, XHTML con párrafos y negritas, relaciones cuyo tipo contenga
«deriv», «parent» o «refine», `.reqifz`, y se omiten los objetos sin enunciado (títulos de
capítulo). El orden es el de la jerarquía `SPEC-HIERARCHY`.

### SysML v2 textual

```sysml
package AmrCellRequirements {
    private import ReqExecLibrary::*;
    requirement <'REQ-OP-005'> REQ_OP_005 {
        doc /* La batería debe mantenerse por encima del 60 %. */
        @ISO29148 { status = "APPROVED"; priority = "MEDIUM"; parent = "REQ-OP-001"; }
        @ReqExecIR { pattern = "STATE_INVARIANT"; mission = "REQ-OP-001"; invariant = "battery >= 60"; }
    }
}
```

- El *short name* (`<'REQ-OP-005'>`) es el `reqId` de SysML v2; el `doc`, el enunciado.
- `ReqExecLibrary.sysml` (`src/reqexec/data/sysml/`) declara los `metadata def ISO29148` y `ReqExecIR`.
- El lector admite `requirement` y `requirement def`, `@X {…}` y `metadata X {…}`,
  `ref :>> x = …`, requisitos anidados (el exterior es el padre), `subject`, comentarios y
  notas, e ignora con seguridad el resto (partes, restricciones, acciones…).

## Repositorios: SysML v2 API, OSLC RM y biblioteca

Cualquier origen se abre con una URI (`src/reqexec/sources/__init__.py`):

| URI | Origen |
|---|---|
| `*.xlsx`, `*.csv`, `*.reqif`, `*.reqifz`, `*.sysml` (varios con `,`) | Ficheros |
| `*.json` | Volcado de elementos de la SysML v2 API |
| `*.rdf` | Respuesta OSLC RM guardada |
| `sysmlv2+https://host/api?project=P[&branch=main][&commit=C]` | Servidor SysML v2 API & Services |
| `oslc+https://host/rm/query?where=<oslc.where>[&otros]` | *Query Capability* OSLC RM 2.0 |
| `sqlite:///ruta.db[?baseline=B1]` o `*.db` | Biblioteca local |
| `<nombre>:…` | Plugin registrado en el *entry point* `reqexec.sources` |

**SysML v2 API & Services.** Proyecto → rama por defecto (o `branch`) → *commit* cabeza →
`GET …/commits/{c}/elements?page[size]=500`, siguiendo `Link: <…>; rel="next"`. Toma
`RequirementUsage`/`RequirementDefinition`: `reqId`/`declaredShortName`, `text` o la
`Documentation`, metadatos `ISO29148`/`ReqExecIR` (resolviendo `MetadataUsage` →
característica → `Literal*`) y el padre por propiedad (`owner`). Token:
`REQEXEC_SYSML_API_TOKEN` (cabecera `Bearer`) y espera `REQEXEC_SYSML_API_TIMEOUT` (60 s).
También escribe: `reqexec publish` crea un proyecto y sube los requisitos en un *commit*
(`POST /projects`, `POST /projects/{p}/commits` con un `DataVersion` por elemento e
identificadores UUID). Probado contra la *Pilot Implementation* de la OMG en Docker
(`make demo-sysml`, `compose.sysml-api.yml`): los requisitos vuelven del servidor sin pérdida
y dan los veredictos del oráculo. La API no garantiza el orden de los elementos, así que los
requisitos leídos de un servidor se ordenan por identificador. El servidor público de pruebas responde pero es
demasiado lento para la demo (más de un minuto por página de 10 elementos).

**OSLC RM 2.0.** `GET {query}?oslc.select=*&oslc.paging=true&oslc.where=…` con
`Accept: application/rdf+xml` y `OSLC-Core-Version: 2.0`; sigue `oslc:nextPage`. Lee
`oslc_rm:Requirement` (o `rdf:Description` tipado), `dcterms:identifier/title/description`
(incluido XHTML `parseType="Literal"`), `oslc_rm:decomposes` como padre (resuelto entre
páginas) y propiedades `rx:` (`https://w3id.org/reqexec/ns#`) para atributos y parte formal.
Credenciales: `REQEXEC_OSLC_TOKEN` o `REQEXEC_OSLC_USER` + `REQEXEC_OSLC_PASSWORD`.

**Biblioteca SQLite** (`src/reqexec/data/sql/library.sql`, SQL portable a PostgreSQL):

| Tabla | Contenido |
|---|---|
| `requirement` | Identidad estable y orden de alta |
| `requirement_version` | Revisiones inmutables (JSON canónico + hash + columnas consultables) |
| `baseline`, `baseline_item` | Líneas base inmutables con nombre |
| `trace_link` | Enlaces de trazabilidad de la última revisión |
| `verification_result` | Veredictos ligados a revisión y dominio |

`put` es idempotente (mismo hash → no crea revisión); `create_baseline` congela la última
revisión de cada requisito y no se puede repetir; `save_results` guarda la evidencia.

## Dominio universal

### Núcleo (`src/reqexec/ontology/core.yaml` + `core-v1.pddl`)

| Clase del núcleo | Tipo PDDL | Alineamiento propuesto |
|---|---|---|
| `Agent` | `agent` | CORA `Robot` (IEEE 1872), SUMO `Agent`, SOSA `Platform`, BFO *material entity* |
| `Location` | `location` | POS `PositionRegion` (IEEE 1872), BFO *site* |
| `Item` | `item` | SUMO `Artifact`, BFO *object* |
| `Capability` | `capability` | capacidad (IEEE 1872.2 AuR), tarea (IEEE 1872.1), modelos de capacidades/habilidades |
| `ResourceLevel` | `level` | nivel discretizado de un recurso (energía) |

Propiedades de estado: `agent_location`, `item_location`, `holding`, `agent_free`,
`capability_done`; recurso: `energy_level`; acciones: `navigate`, `recharge`, `pick`,
`perform(capacidad)`, `place`. El PDDL núcleo es único, curado y multiagente.
`reqexec ontology` lo exporta a OWL 2 (`src/reqexec/ontology/core.ttl`).

### Perfiles (`domains/<nombre>/profile.yaml`)

Un perfil declara, sin PDDL ni código:

```yaml
name: drone-delivery            # carpeta domains/drone-delivery/
extends: reqexec-core
classes:
  Drone: { subclass_of: Agent }
  Parcel: { subclass_of: Item }
  Handover: { subclass_of: Capability }
individuals:
  d1: { class: Drone }
  hub: { class: Location }
  a: { class: Location }
  b: { class: Location }
  parcel1: { class: Parcel }
  handover: { class: Handover }
resource: { property: energy_level, levels: { e0: 0, e1: 25, e2: 50, e3: 75, e4: 100 } }
vocabulary:                      # lo que ven el LLM y la IR
  variables:
    drone_at: { core: agent_location, of: d1 }
    parcel_at: { core: item_location }
    handed_over: { core: capability_done, bind: { capability: handover } }
  invariant_variables: { battery: { core: energy_level, of: d1 } }
  actions:
    fly: { core: navigate }
    grab: { core: pick }
    release: { core: place }
    hand_over: { core: perform, bind: { capability: handover } }
scenario:                        # estado inicial
  agents: { d1: { at: hub, level: e4 } }
  items: { parcel1: { at: hub, pending: [handover] } }
  connections: [[hub, a], [a, b]]
  rechargers: [hub]
  offers: { b: [handover] }
  enabled: [recharge, handover]
```

Este ejemplo funciona tal cual (probado como tercer dominio: con `battery >= 50` la misión se
cumple; con `battery >= 75` es inalcanzable). Para usar perfiles de otra carpeta:
`REQEXEC_DOMAINS_DIR=/ruta/dominios reqexec verify reqs.csv --profile drone-delivery`.

Al cargarlo se valida contra el núcleo: clases e individuos, el tipo de cada individuo en cada
rol del escenario y que el vocabulario apunte a propiedades y acciones existentes. Un error
de perfil falla al cargar, con la lista de problemas.

La comprobación de la IR también es **tipada**: `part_location(amr) = s1` se rechaza porque
`amr` no es un `Item`.

### Los dos dominios de ejemplo

- `domains/amr-cell/profile.yaml`: la célula AMR de la demo. Los 8 requisitos dan el
  veredicto del oráculo `examples/amr-cell/requirements.yaml` y el conflicto mínimo
  REQ-OP-001 + 005 + 006. REQ-OP-004 falla a propósito: nada en el dominio impide entregar la
  pieza sin inspeccionar.
- `domains/hospital-logistics`: robot tractor de hospital, otro vocabulario (`drive`, `load`,
  `scan`, `seal`…), dos capacidades, jerarquía de clases de dos niveles, UCI restringida y 9
  requisitos con oráculo propio (`examples/hospital-logistics/requirements.yaml`).

## Aprobación al importar

| Política | Qué se aprueba | Uso |
|---|---|---|
| `never` | Nada: todo queda pendiente en ReqExec | Por defecto en la API y en Python |
| `source` | Lo que está `APPROVED`/`BASELINED` en el origen **y** trae su parte formal | Por defecto en la CLI |
| `all` | Todo | Solo demos y pruebas |

Lo formalizado por el LLM durante la importación **nunca** se aprueba solo. Los registros
`REJECTED`/`DEPRECATED` no se importan. Los avisos de vocabulario (objeto desconocido, tipo
incorrecto) se devuelven en el informe de importación.

## Decisiones de diseño

Detalle en ADR-008, ADR-009 y ADR-010.

| # | Decisión | Por qué | Alternativa descartada |
|---|---|---|---|
| 1 | Modelo canónico con atributos de ISO/IEC/IEEE 29148 | N lectores en vez de N×M conversores; atributos reconocidos por cualquier herramienta | Ampliar el YAML propio |
| 2 | Excel/CSV + ReqIF + SysML v2 como formatos de entrada | Cubren personas (hoja), herramientas RM (ReqIF) y MBSE (SysML v2) | JSON propio |
| 3 | Notación compacta de condiciones común a todos los formatos | La IR cabe en una celda o atributo y es legible; forma canónica estable | JSON embebido en celdas |
| 4 | Sin dependencias nuevas (stdlib para xlsx, XML, SQLite, HTTP) | Regla del repositorio; menos superficie | `openpyxl`, `reqif`, `rdflib`, SQLAlchemy (usados solo para *comprobar* la salida) |
| 5 | Lector SysML v2 de subconjunto | La gramática completa es enorme; se valida fuera con la Pilot Implementation | Analizador completo |
| 6 | SysML v2 API & Services + OSLC RM 2.0 como repositorios | Son los estándares de acceso de MBSE y de herramientas RM | Conectores propietarios por herramienta |
| 7 | Biblioteca SQLite con revisiones, líneas base y evidencias | Gestión de configuración y auditoría de V&V sin servidor | Ficheros sueltos |
| 8 | Política de aprobación explícita (`never`/`source`/`all`) | Respeta la regla 2 del núcleo sin duplicar revisiones | Reaprobar siempre |
| 9 | Importación por URI desactivada por defecto en la API | Evita SSRF y lectura de ficheros del servidor | Abierta |
| 10 | Núcleo ontológico + perfiles declarativos, alineado con IEEE 1872 | Un dominio nuevo es un YAML; el LLM y el compilador son los mismos | Un PDDL y un compilador por dominio |
| 11 | PDDL núcleo **curado** (no generado) | Mantiene ADR-002: ningún modelo sin revisión humana | Generar PDDL desde la ontología |
| 12 | Verificador por herencia que solo cambia la construcción del problema | Misma semántica y misma evidencia que el núcleo | Reimplementar el verificador |
| 13 | Equivalencia con amr-cell como criterio de aceptación | Garantiza que el núcleo universal no cambia veredictos | Confiar en revisión manual |

## Estado del arte en el que se apoya

Normas:

- ISO/IEC/IEEE 29148:2018, *Requirements engineering*. doi:10.1109/IEEESTD.2018.8559686
- IEEE 1872-2015, *Standard Ontologies for Robotics and Automation* (CORA).
  doi:10.1109/IEEESTD.2015.7084073
- IEEE 1872.2-2021, *Standard for Autonomous Robotics (AuR) Ontology*.
  doi:10.1109/IEEESTD.2022.9774339
- IEEE 1872.1-2024, *Standard for Robot Task Representation*. doi:10.1109/IEEESTD.2024.10557559
- OMG ReqIF 1.2; OMG SysML v2 / KerML 1.0 y *Systems Modeling API & Services* 1.0;
  OASIS OSLC Core y RM 2.0; ECMA-376 (Office Open XML); W3C OWL 2, SOSA/SSN.

Artículos (IEEE, últimos años) y cómo han influido:

| Referencia | Influencia en el diseño |
|---|---|
| Menghi, Tsigkanis, Pelliccione, Ghezzi, Berger, *Specification Patterns for Robotic Missions*, IEEE TSE 47(10), 2021. doi:10.1109/TSE.2019.2945329 | Los patrones de misión son independientes del dominio → el vocabulario también debe serlo (núcleo universal) |
| Olszewska et al., *Ontology for autonomous robotics*, IEEE RO-MAN 2017. doi:10.1109/ROMAN.2017.8172300 | Base de IEEE 1872.2: estratificación núcleo → dominio |
| Nabizada et al., *Integrating AI Planning Semantics into SysML System Models for Automated PDDL File Generation*, IEEE ETFA 2025. doi:10.1109/ETFA65518.2025.11205663 | Enlazar modelos de ingeniería (SysML) con planificación PDDL |
| Nabizada et al., *From Capability Models to Automated Planning: An AAS-Native Approach for Automatic PDDL Generation*, IEEE CASE 2026. doi:10.1109/CASE69030.2026.11704427 | Capacidades como concepto central del que se deriva el modelo de planificación (`Capability`, `perform`) |
| Köcher, Beers, Fay, *A Mapping Approach to Convert MTPs into a Capability and Skill Ontology*, IEEE ETFA 2022. doi:10.1109/ETFA52439.2022.9921639 | Capacidad ofrecida por un recurso/ubicación |
| da Silva, Van, Weiss, *Towards a Stateful Capability-Skill Ontology for Scheduling in Flexible Manufacturing Systems*, IEEE ETFA 2024. doi:10.1109/ETFA61755.2024.10710722 | Capacidades con estado (`done`/`not-done`) |
| Mazzoni et al., *Bridging Requirements and Design in MBSE: Leveraging SysML v2 for Automatic Verification*, IEEE ISSE 2025. doi:10.1109/ISSE65546.2025.11370115 | SysML v2 como portador de requisitos verificables |
| Dehn, Schnürer, Jacobs, Höpfner, *Generating SysML V2 Models from Natural Language Requirements Using LLMs*, IEEE ISSE 2025. doi:10.1109/ISSE65546.2025.11369988 | NL → SysML v2 con LLM; aquí el LLM solo produce IR y SysML v2 se genera de forma determinista |
| *AI-Based Formalization of Natural Language Requirements into SysML V2 for MBSE*, IEEE SoSE 2026. doi:10.1109/SOSE69681.2026.11622355 | Ídem |
| *Taming Cross-Tool Traceability in the Wild*, IEEE RE 2023. doi:10.1109/RE57278.2023.00031 | La trazabilidad entre herramientas es el problema real → formatos de intercambio estándar y procedencia por registro |
| *Fine-Grained Task Planning for Service Robots Based on Object Ontology Knowledge via LLMs*, IEEE RA-L 2024. doi:10.1109/LRA.2024.3412593 | Ontología de objetos como contexto del LLM para planificar (`describe()` del perfil) |
| Mavin et al., *Easy Approach to Requirements Syntax (EARS)*, IEEE RE 2009 | Campo `ears` del modelo canónico |

Nota honesta: las referencias se han localizado y comprobado por sus metadatos (Crossref /
IEEE Xplore: título, autores, DOI); no he tenido acceso al texto completo de todas, así que su
influencia se describe a nivel conceptual. Los alineamientos con CORA/AuR son propuestas: los
textos normativos IEEE son de pago y conviene revisarlos antes de declarar conformidad.

## Limitaciones

- **Conectores de red** probados con servidores simulados y un volcado JSON **sintético** de
  la SysML v2 API (construido con las propiedades de la especificación, no capturado de un
  servidor real). Antes de producción: probar contra la herramienta MBSE y contra DOORS Next
  (su autenticación Jazz/OAuth no está implementada; sí *Bearer* y *Basic*).
- **SysML v2**: lector de subconjunto; no valida semántica. Recomendado: validar los `.sysml`
  exportados con la *Pilot Implementation* de la OMG en la CI.
- **ReqIF**: el texto se importa como texto plano (sin formato XHTML ni imágenes); las líneas
  en blanco del enunciado no se conservan.
- **Hallazgo sobre la semántica del núcleo** (se respeta a propósito, no se ha cambiado): en la
  comprobación de consistencia, una cota de pasos (`STEP_BOUND`) de una misión se aplica al
  plan **conjunto** de todas las misiones. Con varias misiones (perfil hospital) aparece el
  conflicto HOS-001 + HOS-002 + HOS-007 aunque cada misión por separado cumpla su cota. Se
  propone al equipo decidir si la cota debe ser por misión.
- **Núcleo v1**: un único recurso por perfil, invariantes globales a todos los agentes, sin
  acciones temporales ni numéricas (PDDL 2.1). El cuantificador `of: "*"` solo existe en SAFETY
  («ningún objeto…»); no hay «todos los objetos» en misiones ni invariantes.
- **Web de la demo**: el mapa de evidencia (`/api/domain/map` y la traza de
  `/api/results/{id}/plan`) se dibuja con cualquier dominio, pero solo muestra el primer agente
  del escenario y coloca las zonas por capas (distancia al robot), sin evitar cruces en
  topologías grandes. Los nombres de más de 14 caracteres se recortan en el mapa (el nombre
  completo sale al pasar el ratón).
- **Propuesta de perfil**: cada documento se trunca a 20 000 caracteres y la propuesta necesita
  un LLM real (no hay modo replay; el YAML guardado hace de grabación).
- **Grafo de trazabilidad (RF-13)**: `reqexec verify --trace grafo.ttl` exporta la cadena
  requisito → IR → problema → veredicto → plan en Turtle (OSLC RM/QM y PROV-O), validada con las
  formas SHACL de `src/reqexec/trace-shapes.ttl`; `trace.chain` la recorre con SPARQL. No hay
  todavía ruta en la API ni botón en la web.
