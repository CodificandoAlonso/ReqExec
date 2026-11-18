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
- **RF-13 (grafo RDF)** sigue pendiente; el núcleo ya se exporta a OWL y OSLC a RDF/XML, así que
  el grafo de trazabilidad puede construirse sobre estos artefactos.
