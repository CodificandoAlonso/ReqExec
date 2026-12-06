# CodificandoAlonso/ReqExec

Títulos candidatos: 1) ReqExec

Área: Ingeniería de Requisitos

Tema: Verificación formal de requisitos mediante agentes de IA.

Síntoma: Los requisitos de un sistema ciberfísico están en texto. Sus incumplimientos y los conflictos entre ellos se descubren tarde, en revisión manual o en integración, y esa revisión no es reproducible.

Causa: El texto de un requisito es ambiguo y no tiene un vínculo ejecutable con un modelo del sistema; además, el recurso más a mano, pedir a un modelo de lenguaje que lo juzgue, no es determinista ni deja una evidencia que otra persona pueda comprobar.

Interés: Detectar incumplimientos y conflictos al escribir los requisitos, y no en integración, evita rehacer diseño y pruebas, y da al ingeniero un veredicto reproducible con evidencia (un plan o un contraejemplo) que se puede auditar.

Hipótesis: Si los requisitos se formalizan con un LLM a una representación tipada aprobada por una persona y se verifican con un planificador PDDL sobre un dominio curado, entonces la exactitud de los veredictos es mayor y reproducible (idéntica en 10 de 10 ejecuciones) (respecto a pedir a un LLM que juzgue directamente esos mismos requisitos, sin verificador simbólico), medida sobre un conjunto dorado de al menos 30 requisitos con incumplimientos y conflictos introducidos.

## Resumen

ReqExec es un sistema que convierte requisitos en lenguaje natural de un sistema ciberfísico en veredictos verificables. Un modelo de lenguaje traduce cada requisito a una representación intermedia tipada, que usa solo el vocabulario de un dominio curado, y una persona la aprueba. A partir de ahí todo es determinista: la representación se compila a PDDL y un planificador decide si el requisito se cumple, se viola, es inalcanzable o no es formalizable. Cada veredicto lleva un plan o un contraejemplo validado, y el sistema señala el subconjunto mínimo de requisitos en conflicto. El caso demostrador es un robot móvil autónomo en una célula de fabricación. La hipótesis se evaluará comparando la exactitud, la reproducibilidad y la detección de conflictos con las de un modelo de lenguaje que juzga sin verificador.

## Introducción

En el ámbito de la ingeniería de requisitos (ÁREA), los requisitos de un sistema ciberfísico se redactan en lenguaje natural y se verifican a mano: sus incumplimientos y los conflictos entre ellos se descubren tarde, en revisión manual o en integración, y esa revisión no es reproducible (SÍNTOMA). La raíz está en que el texto es ambiguo y no tiene un vínculo ejecutable con un modelo del sistema, y en que el recurso más a mano, pedir a un modelo de lenguaje que lo juzgue, no es determinista ni deja una evidencia que otra persona pueda comprobar (CAUSA). Por eso este trabajo se propone desarrollar un sistema que traduzca requisitos en lenguaje natural a una representación tipada aprobada por una persona y los verifique de forma determinista con un planificador PDDL, para detectar con evidencia ejecutable y trazable los incumplimientos y conflictos (OBJETIVO). La hipótesis es que esta combinación da veredictos más exactos y reproducibles que un modelo de lenguaje que juzga directamente los mismos requisitos (HIPÓTESIS).


Resolverlo importa porque un defecto de requisitos corregido al escribirlo suele costar menos que uno que llega a integración y obliga a rehacer diseño y pruebas [1], y porque en dominios con certificación se exige evidencia trazable de que cada requisito se ha comprobado (IMPORTANCIA DE RESOLVER EL PROBLEMA). Si nadie lo resuelve, los conflictos siguen apareciendo en fases tardías, con retrabajo, retrasos y sin evidencia reutilizable para auditar (CONSECUENCIAS DE NO RESOLVER EL PROBLEMA). Resolverlo permite detectar incumplimientos y conflictos al escribir los requisitos, con un veredicto reproducible y un plan o contraejemplo como evidencia, y medir esa mejora con métricas objetivas (BENEFICIOS DE RESOLVER EL PROBLEMA).


Los enfoques existentes se agrupan en tres familias: las plantillas y lenguajes controlados, que formalizan requisitos pero obligan a escribirlos ya en forma restringida; la traducción automática de texto a especificaciones formales o a PDDL con modelos de lenguaje, cuyo resultado suele ser sintácticamente válido pero poco fiable semánticamente [2]; y los asistentes de IA que revisan requisitos sin una verificación formal que respalde su respuesta (TRABAJOS EXISTENTES Y SUS LIMITACIONES). ReqExec propone que el modelo de lenguaje solo rellene una representación tipada sobre un dominio PDDL curado por el equipo, que una persona la apruebe y que un planificador, no el modelo, emita el veredicto con su evidencia (SOLUCIÓN PROPUESTA). La hipótesis se corroborará midiendo, sobre un conjunto dorado de requisitos del caso demostrador: 
- P1, el porcentaje de veredictos que coinciden con el oráculo
- P2, la reproducibilidad del veredicto en 10 ejecuciones
- P3, la sensibilidad y los falsos positivos en la detección de incumplimientos y conflictos introducidos
- P4, el tiempo por verificación (PARÁMETROS PARA CORROBORAR LA HIPÓTESIS).

## Objetivos

**Objetivo general:** Desarrollar un sistema que traduzca requisitos en lenguaje natural de un sistema ciberfísico a una representación tipada aprobada por una persona y los verifique de forma determinista con un planificador PDDL, para detectar, con evidencia ejecutable y trazable, los incumplimientos y conflictos que hoy se descubren tarde y de forma manual.

| ID | Objetivo específico | Resultado en el repositorio | Criterio de aceptación | Traza a |
|---|---|---|---|---|
| OE1 | Analizar y comparar trabajos sobre traducción de lenguaje natural a especificación formal y verificación de requisitos por planificación | Sección «Estado de la cuestión» de este documento; detalle en `docs/archivo/plan-v3.md` §2 | Se comparan ≥ 6 trabajos (≥ 3 artículos científicos y ≥ 1 herramienta abierta o industrial), todos con DOI o URL comprobados; se consultan ≥ 2 bases bibliográficas y se registran la cadena de búsqueda y la fecha; los 3 trabajos más cercanos se han leído completos; la tabla comparativa recoge enfoque, estándares, limitación frente a nuestro problema y referencia | Causa, trabajos existentes |
| OE2 | Diseñar la arquitectura que separa el LLM (no determinista) del núcleo determinista, la representación tipada y el dominio PDDL del caso demostrador | `docs/arquitectura.md`, `docs/adr/` (ADR-001 a ADR-013), esquema de la IR en `src/reqexec/model.py`, dominio en `domains/amr-cell/` | La arquitectura se documenta con un diagrama que muestra qué cruza la frontera entre ambas zonas; cada decisión de diseño relevante se registra como ADR con contexto, decisión y consecuencias, y cita los requisitos a los que responde; existe un esquema formal de la representación tipada, validable automáticamente, que cubre ≥ 5 patrones de requisito y la categoría «no formalizable»; el dominio PDDL del caso demostrador queda definido, versionado y revisado por todo el equipo | Causa, estándares |
| OE3 | Implementar el flujo requisito → representación tipada → aprobación → PDDL → veredicto con evidencia, con GitHub Copilot SDK, API y web | `src/reqexec/` (CLI, API y web), `make all`, CI en `.github/workflows/ci.yml` | Dado un requisito del caso demostrador, el sistema genera la representación, la presenta para su aprobación y, solo si está aprobada, devuelve un veredicto (se cumple, se viola, inalcanzable o no formalizable) con un plan o contraejemplo validado; ante un conjunto incompatible de requisitos señala un subconjunto mínimo en conflicto; el proveedor y el modelo de lenguaje se cambian sin modificar código; un único comando construye, prueba, despliega y ejecuta el sistema en una máquina limpia; las pruebas unitarias y funcionales se ejecutan automáticamente en CI con cobertura ≥ 80 % | Causa, hipótesis, P2 |
| OE4 | Integrar estándares de trazabilidad: exportar cada requisito aprobado a SysML v2 textual y registrar requisito → representación → problema → veredicto → plan en un grafo RDF validado con SHACL | SysML v2 en `src/reqexec/sources/sysml.py`; grafo RDF con SHACL y SPARQL en `src/reqexec/trace.py` | El SysML v2 generado de cada requisito aprobado es válido según el validador elegido por el equipo; el grafo valida con SHACL sin violaciones; una consulta SPARQL devuelve la cadena completa de trazabilidad de cualquier requisito | Causa, estándares |
| OE5 | Evaluar la hipótesis midiendo P1 a P4 frente a un LLM que juzga sin verificador | Conjunto dorado en `examples/golden/`, `src/reqexec/evaluation.py` y `make eval` | Existe un conjunto dorado de ≥ 30 requisitos (≥ 10 con incumplimiento o conflicto introducido y ≥ 5 no formalizables) con su veredicto esperado fijado antes de ejecutar la evaluación; P1 ≥ 90 % y superior a la referencia; P2 = 10/10; P3: sensibilidad ≥ 90 % y ningún requisito incumplido declarado «se cumple» cuando la representación aprobada es correcta; P4 < 10 s por requisito; el procedimiento y los datos permiten repetir la medición | Hipótesis, P1–P4 |

## Estado de la cuestión

Fuentes: IEEE Xplore, arXiv y SpringerLink. Todas las referencias se han comprobado por su DOI
(Crossref) o su página de arXiv el 6 de diciembre de 2026.
<!-- COMPLETAR (equipo): añadir la cadena de búsqueda y la fecha de consulta (propuesta:
("natural language" OR LLM) AND (requirements OR specification) AND (PDDL OR planning OR
"temporal logic" OR "SysML v2") AND (verification OR formalization), octubre de 2026), e indicar
los 3 trabajos más cercanos leídos completos (propuesta: [2], [3] y [9]). -->

| Trabajo | Enfoque | Estándares | Limitación respecto a nuestro problema | Referencia |
|---|---|---|---|---|
| LLM+P (Liu et al., 2023) | El LLM traduce la tarea a un problema PDDL y un planificador clásico la resuelve | PDDL | Resuelve tareas; no verifica requisitos ni emite un veredicto de cumplimiento | [3] |
| Guan et al. (NeurIPS 2023) | El LLM construye el dominio PDDL y una persona corrige sus errores | PDDL | Construye modelos; no es V&V de requisitos | [4] |
| Planetarium (Zuo et al., NAACL 2025) | Benchmark de traducción de texto a PDDL con equivalencia semántica | PDDL | Demuestra el problema (con GPT-4o, el 94,4 % del PDDL es resoluble pero solo el 24,8 % es correcto); no propone un verificador | [2] |
| Text2World (Hu et al., 2025) | Benchmark de generación de dominios PDDL con LLM | PDDL | Mide la calidad del modelo generado; no aborda requisitos | [5] |
| nl2spec (Cosler et al., CAV 2023) | El LLM traduce lenguaje natural a LTL con una persona en el bucle | LTL | Sin ejecución, evidencia ni trazabilidad a estándares | [6] |
| Logic-LM (Pan et al., EMNLP 2023) | El LLM formaliza y un solver simbólico razona | FOL, CSP, SAT | Razonamiento lógico general, no requisitos de sistemas | [7] |
| SysMBench (Jin et al., 2025) | Benchmark de generación de modelos SysML v2 desde requisitos | SysML v2 | Genera el modelo; no verifica el comportamiento | [8] |
| Dehn et al. (IEEE ISSE 2025) | El LLM genera modelos SysML v2 desde requisitos en lenguaje natural | SysML v2 | El resultado final lo produce el LLM: ni determinismo ni veredicto | [9] |
| Nabizada et al. (IEEE ETFA 2025) | Semántica de planificación en modelos SysML para generar PDDL | SysML, PDDL | Parte de modelos, no de requisitos en texto; sin veredicto | [10] |
| FRET (NASA), herramienta abierta | Requisitos en lenguaje estructurado (FRETish) → lógica temporal y realizabilidad | LTL | Obliga a escribir en un lenguaje restringido; sin LLM | [11] |
| StrictDoc, herramienta abierta | Requisitos como texto versionado con trazabilidad | ReqIF | Trazabilidad sin verificación formal | [12] |

Conclusión: los trabajos LLM + PDDL miden si una tarea se resuelve, no si un requisito se cumple;
nadie garantiza que la traducción del LLM represente la intención, y las herramientas de
trazabilidad no verifican. ReqExec cubre ese hueco con un vocabulario cerrado, la aprobación
humana de la representación y un veredicto determinista con evidencia trazable. El análisis
completo está en [`docs/archivo/plan-v3.md`](https://github.com/CodificandoAlonso/ReqExec/blob/main/docs/archivo/plan-v3.md), sección 2.

## Propuesta

ReqExec separa la parte no determinista (el LLM) de la determinista (el verificador), y solo
cruza la frontera una representación aprobada por una persona (ADR-001):

1. **Formalización.** Un LLM, a través del GitHub Copilot SDK (con la cuenta de Copilot o con
   clave propia), traduce cada requisito a una IR tipada con seis patrones (capacidad, seguridad,
   invariante, acción prohibida, límite de pasos y no formalizable), usando solo el vocabulario
   del dominio.
2. **Aprobación humana.** Nada se verifica sin aprobar; editar una IR la desaprueba (ADR-004).
3. **Verificación.** La IR aprobada se compila de forma determinista a un problema PDDL sobre un
   núcleo ontológico universal y el perfil declarativo del dominio (ADR-010), y un planificador
   (Fast Downward o pyperplan) emite el veredicto: se cumple, se viola, es inalcanzable o no es
   formalizable. Todo plan o contraejemplo se valida antes de mostrarse, y ante requisitos
   incompatibles se señala el subconjunto mínimo en conflicto.
4. **Trazabilidad.** Los requisitos entran y salen en formatos estándar (Excel/CSV, ReqIF,
   SysML v2, OSLC RM) y la cadena requisito → IR → problema → veredicto → plan se registra en un
   grafo RDF validado con SHACL.

El sistema se usa desde una web, una API REST y una CLI, y se despliega con un único comando
(`make all`). Detalle en la [arquitectura](arquitectura.md).

## Validación de la propuesta

- **Caso de estudio:** un robot móvil autónomo que recoge, inspecciona y entrega una pieza en una
  célula de fabricación (`domains/amr-cell/`), más un segundo dominio de logística hospitalaria.
- **Conjunto de datos:** un conjunto dorado de 37 casos (12 con incumplimiento o conflicto
  introducido y 6 no formalizables), con el veredicto esperado fijado antes de evaluar
  (`examples/golden/golden.yaml`).
- **Referencia:** un LLM (GitHub Copilot) que juzga los mismos requisitos sin verificador, con el
  mismo perfil del dominio.
- **Procedimiento:** `make eval` ejecuta ReqExec 10 veces con la IR aprobada y compara sus
  respuestas, y las 10 grabadas del LLM juez, con el veredicto esperado. Es repetible sin red.
- **Resultados** ([evaluación completa](generado/evaluacion.md)):

| Parámetro | Umbral | ReqExec | LLM juez |
|---|---|---|---|
| P1 · exactitud del veredicto | ≥ 90 % y mejor que la referencia | 100 % | 88 % |
| P2 · reproducibilidad en 10 ejecuciones | 10/10 | 100 % | 70 % |
| P3 · sensibilidad ante fallos introducidos | ≥ 90 % | 100 % | 74 % |
| P3 · incumplimientos declarados «se cumple» | 0 | 0 | 2,9 por ejecución |
| P4 · tiempo por requisito | < 10 s | 0,13 s de media | — |

La hipótesis se corrobora sobre este conjunto.

## Estándares implicados

| Estándar | Para qué se usa |
|---|---|
| ISO/IEC/IEEE 29148:2018 [13] | Atributos del modelo canónico de requisitos (tipo, prioridad, estado, método de verificación…) |
| EARS [14] | Redacción normalizada de cada requisito en la IR (campo `ears`) |
| IEEE 1872-2015 (CORA) [15] | Estructura del núcleo ontológico del dominio (agentes, ubicaciones, objetos, capacidades) |
| PDDL | Problemas de planificación que deciden el veredicto |
| OMG SysML v2 y Systems Modeling API | Exportación de requisitos aprobados y lectura desde un repositorio SysML v2 |
| OMG ReqIF 1.2 | Importación y exportación de requisitos con herramientas corporativas |
| OASIS OSLC RM / QM 2.0 | Lectura de repositorios de requisitos y vocabulario del grafo de trazabilidad |
| W3C OWL, RDF, SHACL, SPARQL, PROV-O | Exportación de la ontología; grafo de trazabilidad, su validación y su consulta |
| ECMA-376 (Office Open XML) | Plantilla Excel de requisitos |
| OpenAPI, REST, JSON | API del sistema |

## Declaración de uso de IA

- **En el producto:** el formalizador y la propuesta de perfiles de dominio usan un LLM a través
  del GitHub Copilot SDK. Sus respuestas se graban para que las pruebas y la CI no dependan de él.
- **En el desarrollo:** se ha usado un asistente de programación con IA (Claude Code, de
  Anthropic) para implementar módulos y pruebas, revisar y maquetar la documentación y la web, y
  preparar la evaluación. GitHub Copilot hace además de LLM juez en la evaluación.
- La hipótesis, los objetivos, el conjunto dorado y las decisiones de diseño son del equipo. Todo
  cambio pasa por `make check` y por una revisión antes de integrarse.
<!-- COMPLETAR (equipo): añadir cualquier otro uso (búsqueda de sinónimos, resúmenes de
artículos, revisión de redacción…) y la herramienta. -->

## Referencias

1. B. Boehm y V. R. Basili, «Software Defect Reduction Top 10 List», *Computer*, vol. 34, n.º 1, 2001. doi:[10.1109/2.962984](https://doi.org/10.1109/2.962984)
2. M. Zuo, F. Piedrahita Velez *et al.*, «Planetarium: A Rigorous Benchmark for Translating Text to Structured Planning Languages», NAACL 2025. [arXiv:2407.03321](https://arxiv.org/abs/2407.03321)
3. B. Liu, Y. Jiang *et al.*, «LLM+P: Empowering Large Language Models with Optimal Planning Proficiency», 2023. [arXiv:2304.11477](https://arxiv.org/abs/2304.11477)
4. L. Guan, K. Valmeekam *et al.*, «Leveraging Pre-trained Large Language Models to Construct and Utilize World Models for Model-based Task Planning», NeurIPS 2023. [arXiv:2305.14909](https://arxiv.org/abs/2305.14909)
5. M. Hu, T. Chen *et al.*, «Text2World: Benchmarking Large Language Models for Symbolic World Model Generation», 2025. [arXiv:2502.13092](https://arxiv.org/abs/2502.13092)
6. M. Cosler, C. Hahn, D. Mendoza, F. Schmitt *et al.*, «nl2spec: Interactively Translating Unstructured Natural Language to Temporal Logics with Large Language Models», CAV 2023, LNCS. doi:[10.1007/978-3-031-37703-7_18](https://doi.org/10.1007/978-3-031-37703-7_18)
7. L. Pan, A. Albalak *et al.*, «Logic-LM: Empowering Large Language Models with Symbolic Solvers for Faithful Logical Reasoning», Findings of EMNLP 2023. [arXiv:2305.12295](https://arxiv.org/abs/2305.12295)
8. D. Jin, Z. Jin *et al.*, «A System Model Generation Benchmark from Natural Language Requirements» (SysMBench), 2025. [arXiv:2508.03215](https://arxiv.org/abs/2508.03215)
9. Dehn, Schnürer, Jacobs y Höpfner, «Generating SysML V2 Models from Natural Language Requirements Using Large Language Models», IEEE ISSE 2025. doi:[10.1109/ISSE65546.2025.11369988](https://doi.org/10.1109/ISSE65546.2025.11369988)
10. Nabizada, Jeleniewski, Beers y Weigand, «Integrating AI Planning Semantics into SysML System Models for Automated PDDL File Generation», IEEE ETFA 2025. doi:[10.1109/ETFA65518.2025.11205663](https://doi.org/10.1109/ETFA65518.2025.11205663)
11. NASA, *FRET: Formal Requirements Elicitation Tool*. <https://github.com/NASA-SW-VnV/fret>
12. *StrictDoc*. <https://strictdoc.readthedocs.io/>
13. ISO/IEC/IEEE 29148:2018, *Systems and software engineering — Life cycle processes — Requirements engineering*. doi:[10.1109/IEEESTD.2018.8559686](https://doi.org/10.1109/IEEESTD.2018.8559686)
14. A. Mavin, P. Wilkinson, A. Harwood y M. Novak, «Easy Approach to Requirements Syntax (EARS)», IEEE RE 2009. doi:[10.1109/RE.2009.9](https://doi.org/10.1109/RE.2009.9)
15. IEEE 1872-2015, *Standard Ontologies for Robotics and Automation*. doi:[10.1109/IEEESTD.2015.7084073](https://doi.org/10.1109/IEEESTD.2015.7084073)
