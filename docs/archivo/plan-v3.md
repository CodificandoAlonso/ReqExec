# Requisitos ejecutables verificados por planificación automática: estado del arte, propuesta y plan Scrum para desarrollo automatizado con agentes de IA (Proyecto 3, UC3M, 2026)

> **ARCHIVADO (15-oct-2026). Ya no es el plan del proyecto.** Se abandonó el desarrollo con
> agentes autónomos (66 paquetes de trabajo, 7 workflows, arnés de agentes) por un producto
> pequeño y un proceso ligero: ver [ADR-007](../adr/ADR-007-simplificacion-del-plan-inicial.md).
> Se conserva por el **estado del arte (sección 2)** y el caso del robot (sección 3.2), útiles
> para la memoria. Los demás apartados (arquitectura, DevOps, plan Scrum, ficheros de
> automatización) no reflejan el código actual: la fuente de verdad es `docs/` y `CLAUDE.md`.

**Versión 3 — 8 de octubre de 2026.** Sustituye por completo a las versiones anteriores. Es el único entregable de esta conversación.

Vuestra idea preliminar es viable y puede diferenciaros, siempre que se acote bien. El LLM no debe generar dominios PDDL libres en tiempo de ejecución. Su papel es rellenar una representación intermedia (IR) tipada de cada requisito sobre un dominio PDDL curado por el equipo. Esa IR se compila de forma determinista a PDDL, SysML v2 y ReqIF. Después, un núcleo simbólico (planificador + validador VAL) emite veredictos reproducibles con evidencia y trazabilidad RDF.

El desarrollo se planifica para que lo ejecuten agentes de IA en paralelo y con poca o ninguna supervisión. Los humanos fijan contratos, oráculos y decisiones. Los agentes implementan paquetes de trabajo aislados, cada uno descrito en una issue de GitHub. Las puertas automáticas de la CI deciden qué se fusiona sin intervención.

## TL;DR

- **La evidencia apoya el patrón "el LLM traduce, el motor simbólico verifica", pero el cuello de botella está en la corrección semántica de la traducción, no en la sintaxis.**
  - En Planetarium (NAACL 2025), el 96,1 % del PDDL generado por GPT-4o es parseable y el 94,4 % resoluble, pero solo el 24,8 % es semánticamente correcto.
  - En Text2World (ACL Findings 2025), el mejor modelo no supera el 60 % de F1 en precondiciones y efectos.
- **Decisión de producto:**
  - Demostrador CPS pequeño y vistoso: un robot móvil autónomo (AMR) en una célula de fabricación, con dominio PDDL curado y versionado.
  - El LLM solo produce una IR validada por JSON Schema.
  - Veredictos deterministas (satisfecho / violado / inalcanzable / indeterminado / no formalizable), con plan o contraejemplo validado por VAL.
  - Grafo de trazabilidad RDF con vocabulario OSLC RM/QM.
  - IA generativa con OpenSpec (proceso) y GitHub Copilot SDK (sistema, con BYOK para que el proveedor sea configurable).
- **Decisión de proceso: desarrollo automatizado con agentes, gobernado desde GitHub Issues.**
  - Se cumple la metodología del enunciado: Scrum en GitHub con sprints (hitos), issues, etiquetas y ramas; CI con pruebas unitarias y funcionales; pipeline; métricas de calidad; CD; comando único.
  - La unidad de trabajo es la issue: 1 paquete de trabajo (WP) = 1 issue = 1 cambio OpenSpec = 1 rama = 1 sesión de agente = 1 PR. El cuerpo de la issue es el prompt del agente.
  - Hay 66 paquetes de trabajo en 8 olas de dependencias, clasificados por autonomía:
    - 44 de clase A: los implementa un agente y se fusionan solos si pasan las puertas.
    - 12 de clase B: los implementa un agente y un humano aprueba el PR.
    - 10 de clase H: los escriben humanos (contratos, dominio, oráculos, decisiones, demo).
  - Los agentes no pueden tocar lo que los evalúa. Contratos, dominio PDDL, pruebas de aceptación y flujos de CI son de solo lectura para ellos; lo imponen CODEOWNERS y una guardia de alcance en la CI.
  - "No supervisado" tiene un límite deliberado: las 22 issues de clase B y H siguen pasando por una persona. Sin esa parte, las puertas automáticas dejan de significar algo.
  - No se promete una aceleración concreta: no hay evidencia controlada que la respalde para este escenario. Se mide desde el Sprint 1.
- **Calendario:** Sprint 0 (8–18 oct), dedicado a contratos, oráculos y arnés de agentes, y cuatro sprints de dos semanas hasta el 13 de diciembre de 2026.
- **Lo primero que hay que hacer:** un spike de un día que confirme que vuestro plan de Copilot permite asignar issues al agente y cuántos créditos cuesta un paquete. De ese dato depende qué ejecutor se usa.

## Cambios respecto a las versiones anteriores

| Sección | Cambio |
|---|---|
| 2.11 | Estado del arte del desarrollo con agentes en paralelo y sin supervisión: herramientas, límites de la plataforma, coste y evidencia |
| 3.2 | El dominio pasa a ser STRIPS puro (predicado `enterable`), para que lo acepten los tres motores |
| 3.4.1 (nueva) | Arquitectura preparada para desarrollo paralelo: puertos, contratos congelados y extensión por fichero |
| 3.6 | ADR-014 a ADR-020 |
| 3.7 | Estructura del repositorio, guardias de CI, fusión serializada y exportación del proceso al repositorio |
| 3.8 y 3.9 | Cumplimiento del enunciado punto por punto y riesgos del desarrollo automatizado |
| 4 | Plan Scrum reescrito: niveles de autonomía, GitHub Issues como plano de control, ciclo de vida automático, backlog de 66 paquetes, olas, y paquete de prompts y ficheros de automatización |

---

## Índice

1. Introducción y alcance del documento
2. Parte 1 — Estado del arte
   - 2.1 Requisitos ejecutables
   - 2.2 LLMs para ingeniería de requisitos y traducción NL→formal
   - 2.3 LLMs + planificación automática / PDDL
   - 2.4 Planificación como mecanismo de V&V de requisitos
   - 2.5 Enfoques neuro-simbólicos y determinismo
   - 2.6 Sistemas multiagente para ingeniería de software/sistemas
   - 2.7 Spec-driven development con IA (OpenSpec, Spec Kit, Copilot SDK, Kiro)
   - 2.8 Estándares y trazabilidad
   - 2.9 Trazabilidad requisito–modelo–implementación–evidencia
   - 2.10 Tabla comparativa, análisis de huecos y conclusiones accionables
   - 2.11 Desarrollo con agentes de IA en paralelo y sin supervisión
3. Parte 2 — Propuesta de desarrollo
4. Parte 3 — Plan Scrum para desarrollo automatizado con agentes
   - 4.1 Principios y niveles de autonomía
   - 4.2 Scrum con agentes: roles, ceremonias y definiciones
   - 4.3 GitHub como plano de control
   - 4.4 Ciclo de vida automático de una issue
   - 4.5 Guardarraíles y seguridad
   - 4.6 Product backlog: épicas, historias y paquetes de trabajo
   - 4.7 Dependencias, olas y sprints
   - 4.8 Paquete de prompts y ficheros de automatización
   - 4.9 Métricas, presupuesto y evaluación 360º
   - 4.10 Arranque: Sprint 0 y lista de verificación
   - 4.11 Guion de la demo final
5. Riesgos, limitaciones y advertencias
6. Referencias

**Convención:**
- **[Hecho]**: el apartado se apoya en fuentes revisadas.
- **[Decisión]** o **[Hipótesis]**: propuesta del equipo.

Las fuentes se citan en el texto por título, venue y, cuando existe, identificador arXiv/DOI. Los enlaces están en la sección 6; los de la sección 2.11, al final de esa sección.

---

## 1. Introducción y alcance del documento

El enunciado del Proyecto 3 pide tres cosas:
- que un requisito evolucione de texto a artefacto ejecutable;
- que agentes de IA generen modelos, simulaciones, código o procedimientos de verificación;
- trazabilidad completa entre requisito, implementación y evidencia.

Nuestra lectura es que "ejecutable" debe significar, ante todo, **ejecutable como verificación**. El artefacto que se ejecuta es un problema de decisión, resuelto por un motor determinista: ¿existe una ejecución que satisfaga X?, ¿es alcanzable un estado prohibido? El resto de artefactos (SysML v2, simulación del plan, pruebas generadas) son derivados trazables de esa formalización.

Hay dos usos distintos de agentes de IA en este documento, y conviene no mezclarlos:
- **Agentes del producto** (sección 3.4): Analista, Formalizador, Crítico, Modelador e Informe. Forman parte del sistema entregado.
- **Agentes de desarrollo** (sección 4): sesiones de un asistente de código que implementan paquetes de trabajo del repositorio en paralelo y sin supervisión directa. Forman parte del proceso.

---

## 2. Parte 1 — Estado del arte

### 2.1 Requisitos ejecutables / especificaciones ejecutables

**[Hecho] Origen y familias.**

- **BDD/Gherkin/Cucumber.** Escenarios Given/When/Then que se ejecutan como pruebas de aceptación.
  - Es la forma más extendida de "requisito ejecutable" en software, pero solo es ejecutable si alguien implementa los *step definitions*.
  - OpenSpec estructura sus especificaciones como requisitos ("the system SHALL…") más escenarios Given/When/Then.
  - Hay guías de 2026 que generan pruebas Cucumber.js a partir de Gherkin incrustado en especificaciones OpenSpec.
- **EARS (Easy Approach to Requirements Syntax).** Plantillas de lenguaje natural restringido: ubicuo, dirigido por evento (*When*), por estado (*While*), comportamiento no deseado (*If…then*) y opcional (*Where*).
  - No es ejecutable por sí mismo, pero es un excelente formato intermedio, legible por humanos, para alimentar una formalización.
- **FRET (NASA Ames).** Herramienta open source de elicitación y formalización.
  - Los requisitos se escriben en FRETish, un lenguaje natural estructurado con hasta siete campos: *scope*, *condition*, *component*, *shall*, *probability*, *timing* y *response*. Son obligatorios *component*, *shall* y *response*.
  - FRET asigna semántica no ambigua y genera fórmulas en lógica temporal de tiempo futuro y pasado.
  - Ofrece simulación interactiva, comprobación de realizabilidad y generación de casos de prueba.
  - Exporta a CoCoSim/Kind2 y a monitores en tiempo de ejecución (integración FRET–Ogma–Copilot de NASA, informe técnico NASA/TM–20220000049).
  - Un tutorial reciente resume estas capacidades (Springer, DOI 10.1007/978-3-032-26220-2_21).
- **Contract-based design, Simulink Requirements, requirements-as-code.**
  - Los contratos asumen/garantizan y las tablas de requisitos de Simulink permiten verificar contra modelos.
  - Los enfoques *requirements-as-code* (Doorstop, StrictDoc, Sphinx-Needs) guardan los requisitos en texto plano versionado.
  - StrictDoc ofrece trazabilidad requisito–código fuente (marcada como experimental), matrices de trazabilidad e importación/exportación ReqIF nativa.
  - Sphinx-Needs (licencia MIT) integra objetos "need" enlazados en documentación Sphinx.

**[Hecho] Evolución con LLMs.** La línea reciente sustituye la redacción manual en lenguaje estructurado por traducción asistida. Por ejemplo, arXiv 2507.04857 propone que un LLM convierta requisitos en lenguaje natural a una especificación formalizada que ocupa el lugar de FRET en el flujo FRET→Lustre→CoCoSim→Kind2. Lo motivan las limitaciones de expresividad de FRETish y la necesidad de dominar varias herramientas.

**Relevancia para nosotros:**
- Adoptamos EARS como formato estructurado intermedio, legible por el panel y por los stakeholders.
- Tomamos de FRET la idea de "explicar la semántica al usuario" (round-trip) como mecanismo de validación humana.

### 2.2 LLMs para ingeniería de requisitos y traducción NL→especificación formal

**[Hecho] Resultados cuantitativos clave en NL→LTL/STL:**

| Trabajo | Resultado reportado | Lectura crítica |
|---|---|---|
| nl2spec (CAV 2023, Springer) | 44,4 % de precisión inicial con prompt mínimo; 31/36 (86,11 %) tras 1,4 iteraciones interactivas de media | El humano en el bucle es lo que eleva la precisión |
| NL2TL (EMNLP 2023, MIT) | Conjunto de 28K pares NL–TL; >95 % de precisión con <10 % de datos de ajuste por dominio | Requiere *fine-tuning* y "lifting" de proposiciones atómicas |
| ConformalNL2LTL (arXiv 2504.21022) | Tasas de éxito: 87,4 % (variante sin predicción conforme), 82,87 % Lang2LTL con sus ejemplos, 53,53 % sin ellos, 73,16 % nl2spec | Los ejemplos *few-shot* del dominio cambian radicalmente el resultado |
| Req2LTL (arXiv 2512.17334) | Sobre su conjunto de requisitos de software, nl2spec/NL2LTL/NL2TL quedan en el rango 55–65 % | Fallan con lógica anidada, señales temporales implícitas y jerga del dominio |
| VLTL-Bench (English, Walker, Simon, Jha, Ewetz; arXiv 2507.00877, v2 de 18 de diciembre de 2025) | Los autores advierten que los estudios actuales miden solo la exactitud de la traducción y no la capacidad de anclar las proposiciones atómicas a escenarios o entornos nuevos; el benchmark cubre cuatro espacios de estados | El *grounding* es el problema abierto |

**[Hecho] NL→SysML v2.**
- **SysMBench** (arXiv 2508.03215, agosto de 2025) es el primer benchmark público de generación de modelos SysML v2 desde requisitos.
  - Contiene 151 escenarios en 13 dominios y evalúa 17 LLMs.
  - Métricas: BLEU, ROUGE-L, BERTScore y una métrica propia, SysMEval (F1 sobre "afirmaciones semánticas atómicas", con GPT-4.1 como juez).
  - Los autores concluyen que el rendimiento es pobre: el mejor BLEU es del 4 % y el mejor SysMEval-F1 del 62 %. Qwen3-32B obtiene el mejor F1 (62) y DeepSeek R1 el mejor BLEU (4,0).
  - El *grammar prompting* (dar la BNF al modelo) sube el BLEU de Claude 3 de 2,6 % a 10,2 %, pero baja su precisión semántica de 70 % a 57 %.
  - Advertencia: SysMEval no ejecuta un parser, así que no mide validez sintáctica.
- **SysTemp** (arXiv 2506.21608) usa un pipeline multiagente con un agente generador de plantillas y un agente *parser*.
  - Con plantilla, la sintaxis converge sin errores en 4 de 5 escenarios; sin ella, en 1 de 5.
  - Es un estudio muy pequeño, solo de sintaxis, sin evaluación semántica.

**[Hecho] Modos de fallo recurrentes** (síntesis de los trabajos anteriores y de 2.3):
- ambigüedad temporal implícita ("después", "mientras");
- negaciones y cuantificadores mal colocados;
- *grounding* incorrecto de variables y objetos;
- umbrales y unidades alterados;
- degradación al pasar de descripciones plantilladas a lenguaje natural libre.

**Sin evidencia sólida encontrada:** no hemos localizado benchmarks cuantitativos revisados por pares de NL→FRETish o NL→OCL comparables a los anteriores.

**Relevancia:**
1. Dar ejemplos *few-shot* del propio dominio y un vocabulario cerrado.
2. Mantener un humano en el bucle que apruebe explícitamente la formalización.
3. No fiarse de métricas superficiales (BLEU), sino de la equivalencia semántica comprobada por ejecución.

### 2.3 LLMs + planificación automática / PDDL

**[Hecho] Trabajos clave y resultados:**

- **LLM+P** (Liu et al., arXiv 2304.11477).
  - El LLM traduce la descripción a un problema PDDL, un planificador clásico lo resuelve y el LLM retraduce el plan.
  - En 7 dominios, LLM+P da soluciones óptimas en la mayoría de los problemas, mientras que los LLM solos no llegan ni a planes factibles en la mayoría.
  - Sin ejemplo de contexto, LLM+P falla por completo. Además, el dominio PDDL lo aporta el humano.
- **Guan et al.** (NeurIPS 2023, arXiv 2305.14909).
  - GPT-4 construye modelos de dominio PDDL de más de 400 literales para 41 acciones.
  - Comete 59 errores (Household 53, Logistics 2, Tyreworld 4), 3 de ellos de sintaxis. Hicieron falta 59 mensajes de retroalimentación, en lenguaje natural y procedentes de validadores PDDL y de humanos, para corregir los 56 errores factuales.
  - Con los modelos corregidos se abordan 48 tareas (27 Household y 21 Logistics). Fast Downward resuelve el 95 % y el 100 % respectivamente, frente al 15 % y 0 % del LLM solo y al 48 % y 33 % del LLM corregido con VAL (tabla 2).
  - Mensaje: el LLM actúa como interfaz entre PDDL y las fuentes de corrección, y el planificador aporta la garantía de corrección.
- **LLM-Modulo** (Kambhampati et al., ICML 2024, PMLR 235:22895-22907). Posición "LLMs can't plan, but can help planning": propone combinar LLMs con verificadores externos basados en modelos, en un régimen bidireccional estrecho en lugar de un simple pipeline.
- **NL2Plan** (Gestrin, Kuhlmann y Seipp, Linköping; arXiv 2405.04215, ICAPS 2024 HAXP).
  - Es el primer sistema offline agnóstico de dominio: extrae de forma incremental tipos, jerarquías, acciones y tarea, y genera el PDDL completo.
  - Resuelve 10 de 15 tareas, frente a las 2 que resuelve un LLM con razonamiento *chain-of-thought*.
  - En 2 de los 5 fallos, NL2Plan avisa de que no pudo resolver la tarea.
- **Planetarium** (Zuo et al., NAACL 2025, arXiv 2407.03321).
  - 145.918 pares texto–PDDL (Blocksworld, Gripper, Floortile; solo STRIPS).
  - Algoritmo de equivalencia de problemas basado en isomorfismo de grafos.
  - GPT-4o: 96,1 % parseable, 94,4 % resoluble, **24,8 % semánticamente correcto**.
- **Text2World** (ACL Findings 2025, arXiv 2502.13092).
  - 103 dominios PDDL y 16 LLMs evaluados.
  - Sin corrección, el mejor modelo (DeepSeek-R1) no supera el 60 % de F1 en precondiciones y efectos.
  - Con tres intentos de corrección con retroalimentación, gpt-4o-mini pasa del 48,5 % al 72,3 % de ejecutabilidad.
  - La capacidad de los LLMs para detectar errores semánticos en PDDL es "cercana al azar" (ROC AUC).
- **Huang y Zhang, "On the Limit of Language Models as Planning Formalizers"** (ACL 2025).
  - Usar el LLM como formalizador supera a usarlo como planificador en la mayoría de casos, pero solo con modelos grandes.
  - Los modelos abiertos pequeños fallan casi por completo; por ejemplo, 0/111 problemas resolubles para Llama-3.1-8B en uno de sus escenarios.
  - El rendimiento cae cuanto más natural es la descripción.
- **Agent2World** (arXiv 2512.22336): retroalimentación multiagente adaptativa; +14,9 puntos de ejecutabilidad en Text2World frente a métodos previos.
- **Línea 2026 (preprints).** NL-PDDL-Bench con retroalimentación del planificador en el bucle (arXiv 2606.29700), PDDLCoder (arXiv 2608.16637) y evaluación y reparación "grounded" de problemas NL→PDDL (arXiv 2609.09898). No están revisados por pares: indican hacia dónde va el campo (planificador/validador en el bucle), no resultados consolidados.
- **Encuesta.** "LLMs as Planning Formalizers" (ACL Findings 2025) clasifica estos trabajos por tipo de generación (dominio, problema o híbrida) y por tipo de validador.

**[Hecho] Herramientas.**

- **Unified Planning Framework (UPF, AIPlan4EU).**
  - Biblioteca Python (≥3.10, Apache-2.0) con primitivas de modelado y "modos de operación"; la v1.0 se publicó el 30 de junio de 2023.
  - Micheli et al. (SoftwareX 29:102012, DOI 10.1016/j.softx.2024.102012) indican que en el momento de escribir había más de 40 motores de planificación integrados. El dato procede del fragmento de búsqueda de ScienceDirect; no abrimos la página.
  - Lee y escribe PDDL y ANML, interopera con tarski y gRPC, y soporta planificación clásica, numérica, temporal, jerárquica, etc.
  - El repositorio principal tiene actividad el 29 de septiembre de 2026.
  - Integraciones relevantes: `up-fast-downward` (`pip install unified-planning[fast-downward]`, configuración `lama-first` para *one-shot*), `up-tamer` y `up-pyperplan`.
  - Incluye validadores de planes, como `TimeTriggeredPlanValidator`, con evaluación de métricas.
- **Fast Downward:** planificador clásico de referencia (sin fluentes numéricos generales); su búsqueda completa permite demostrar insolubilidad.
- **VAL** (Howey, Long y Fox, ICTAI 2004): validador de planes PDDL, incluidos continuo y PDDL+; es el árbitro estándar de validez de planes.
- **Madagascar/MpC** (Rintanen, IPC-2014): planificación como SAT, útil para demostrar que no hay planes hasta un horizonte. El equipo ya tiene experiencia con él.
- **ENHSP, OPTIC/POPF, TAMER:** planificación numérica, temporal y temporal/ANML, respectivamente. Son candidatos para extensiones, no para el MVP.

**Conclusión de 2.3:**
- La generación automática de **dominios** es poco fiable hoy (F1 <60 %).
- La de **problemas** produce PDDL que "parece correcto" pero no lo es en tres de cada cuatro casos, según Planetarium.
- Por tanto, en el MVP el dominio lo curamos nosotros y el LLM solo rellena una IR restringida a un vocabulario cerrado.

### 2.4 Planificación como mecanismo de V&V de requisitos

**[Hecho] Base teórica y precedentes.**

- **Planificación y model checking.** La correspondencia es conocida: MIPS (Edelkamp) integró técnicas de model checking en un planificador, y se han compilado problemas de verificación de protocolos a entradas de planificador.
- **Albarghouthi, Baier y McIlraith, "On the Use of Planning Technology for Verification"** (ICAPS 2009 workshop).
  - Verificar propiedades de seguridad con un planificador es directo: basta buscar un plan hacia el estado "malo".
  - Vivacidad y equidad son los retos abiertos.
  - En sus experimentos, FF mejora los tiempos frente a model checkers estándar.
- **PDVer** (Raimondi, Pecheur, Brat). Traduce especificaciones LTL (p. ej., reglas de vuelo de misiones espaciales) a metas PDDL y genera casos de prueba con garantías de cobertura sin modificar el dominio. Es el precedente más cercano a "planificación para generar pruebas de requisitos".
- **Shrinah y Eder, "Goal-constrained planning domain model verification of safety properties"** (arXiv 1811.09231).
  - Aplicar model checking sin restricciones a dominios de planificación produce **falsos positivos**: contraejemplos que un planificador sólido nunca alcanzaría al perseguir una meta.
  - Introducen la noción de "contraejemplo de planificación válido" y explican cómo usar restricciones de trayectoria para evitarlos.
- **Validación de dominios.** "Planning Domains and Plans: Validation, Verification and Analysis" (VVPS 2009) distingue validación del modelo (¿representa la realidad?) de verificación (¿cumple propiedades?), y usa VAL como apoyo.
- **Certificados de insolubilidad.** Hay una línea de trabajo (Eriksson, Röger y Helmert, ICAPS 2017) sobre certificados verificables de que una tarea clásica no tiene solución. No la hemos reverificado, así que la tratamos como posible extensión y no como base del MVP.

**[Decisión] Valoración de PDDL frente a alternativas.** Es una valoración del equipo basada en las propiedades conocidas de cada formalismo; las fuentes revisadas no incluyen un benchmark comparativo directo.

| Formalismo / herramienta | Encaja bien con | Encaja mal con | Veredicto para el MVP |
|---|---|---|---|
| PDDL clásico + Fast Downward/VAL | Alcanzabilidad, capacidad operacional ("debe poder…"), seguridad como inalcanzabilidad de estados malos, precedencias, límites de pasos/coste, consistencia de conjuntos de requisitos | Vivacidad/equidad, tiempo continuo, probabilidades, requisitos cualitativos | **Núcleo** (experiencia del equipo, evidencia = plan legible) |
| PDDL 2.1 numérico/temporal (ENHSP, OPTIC, TAMER) | Recursos (batería), duraciones | Soporte desigual entre planificadores | Extensión opcional |
| PDDL3 (preferencias, restricciones de trayectoria) | "always", "sometime-before" | Pocos planificadores las soportan; requiere compilación | Compilar nosotros los patrones necesarios |
| nuXmv / SPIN / TLA+ | LTL/CTL completo, vivacidad | Mayor curva; evidencia menos "operacional" | Alternativa descartada (ADR) |
| UPPAAL | Autómatas temporizados | Licencia/curva | Descartado |
| Z3 (SMT) | Restricciones aritméticas estáticas, consistencia de umbrales | Comportamiento secuencial requiere *unrolling* | Posible comprobador auxiliar de consistencia estática (*Could*) |
| Alloy | Estructura, relaciones | Dinámica limitada | Descartado |
| FRET + CoCoSim/Kind2 | Requisitos temporales sobre modelos síncronos (Lustre/Simulink) | Cadena pesada, centrada en Simulink | Inspiración (FRETish ↔ EARS), no dependencia |

**Hueco identificado.** Los precedentes (PDVer, Albarghouthi et al.) usan planificadores para verificar *dominios ya escritos por expertos*, y la línea LLM+PDDL los usa para *resolver tareas*. En las fuentes revisadas no encontramos ningún sistema que combine estas tres cosas:
1. formalización de requisitos en lenguaje natural asistida por LLM, con aprobación humana;
2. el planificador como **oráculo de verificación**, con una semántica de veredicto explícita (existencia, seguridad, consistencia);
3. trazabilidad basada en estándares (ReqIF, SysML v2, OSLC/RDF).

Ese es el hueco que ocupa la propuesta.

### 2.5 Enfoques neuro-simbólicos y determinismo

**[Hecho]**

- **Logic-LM** (Pan et al., Findings EMNLP 2023, arXiv 2305.12295).
  - El LLM formula el problema en lenguaje simbólico y un solver determinista (Pyke, Prover9, python-constraint, Z3) razona sobre él.
  - Un módulo de *self-refinement* usa los mensajes de error del solver para corregir la formulación.
  - Mejora media del 39,2 % frente a *prompting* estándar y del 18,4 % frente a CoT en cinco conjuntos de datos.
- **LINC, SatLM, Faithful CoT:** misma familia (el LLM traduce a lógica, SAT o programa y el solver ejecuta). No hemos extraído sus cifras; los citamos solo como parte de la familia.
- **LLM-Modulo** (2.3) generaliza el patrón con críticos externos.
- **Text2World** aporta el contrapunto: la retroalimentación sintáctica mejora la ejecutabilidad, pero el LLM no detecta errores semánticos. Por tanto, la autocrítica del LLM no puede ser el validador final.

**[Decisión] Técnicas de determinismo que adoptamos** (combinación propia):

1. **Superficie LLM mínima.** El LLM solo produce una IR JSON con esquema cerrado (salida estructurada) y vocabulario del dominio enumerado. Todo lo demás (PDDL, SysML v2, ReqIF, pruebas) lo generan compiladores deterministas.
2. **Congelación de la formalización.** La IR aprobada por un humano se versiona en Git con su hash. La CI y la demo re-ejecutan la verificación **sin LLM** a partir de IR congeladas (modo *replay*).
3. **Caché direccionada por contenido.** Clave = hash(prompt, modelo, parámetros, versión de vocabulario). Usamos temperatura 0 y semilla cuando el proveedor lo permita, sin asumir que eso garantice determinismo.
4. **Validación por capas:**
   - JSON Schema;
   - comprobación de vocabulario y tipos;
   - parseo PDDL (UPF);
   - *round-trip*: renderizado determinista IR→EARS que el usuario aprueba;
   - pruebas de equivalencia por ejecución: planes positivos y negativos validados con VAL.
5. **Votación/abstención.** Se toman N muestras del LLM. Si las IR difieren, el requisito se marca "ambiguo" y se pide aclaración en lugar de elegir una.
6. **Motores fijados.**
   - Imágenes Docker fijadas por *digest*.
   - Límites de búsqueda por número de expansiones, no solo por tiempo de reloj.
   - Verificación cruzada con un segundo motor en los veredictos de insolubilidad.

### 2.6 Sistemas multiagente basados en LLM para ingeniería de software/sistemas

**[Hecho, con cobertura limitada]**
- **Marcos generalistas.** MetaGPT, ChatDev, AutoGen, LangGraph y CrewAI organizan roles y conversaciones entre agentes. No hemos recopilado sus métricas, así que no las reportamos.
- **Riesgos.** "Why Do Multi-Agent LLM Systems Fail?" (arXiv 2503.13657) es la referencia habitual sobre fallos de coordinación.
- **MBSE.** Varios trabajos muestran el patrón "agente generador + agente validador formal":
  - SysTemp (multiagente con agente parser);
  - generación de SysML v2 válida con agentes en contextos industriales (Computers in Industry, vol. 172);
  - grafos de conocimiento contra alucinaciones (MODELS-C 2025, DOI 10.1109/MODELS-C68889.2025.00054).
- **Agent2World** muestra mejoras con retroalimentación multiagente en generación de modelos del mundo.

**Protocolos.**
- El Copilot SDK permite registrar herramientas propias y conectar servidores **MCP (Model Context Protocol)**. Usaremos MCP para exponer el núcleo determinista como herramientas que el agente puede invocar.
- A2A (Agent-to-Agent) no aporta valor en un sistema monoproceso hecho por cuatro personas en diez semanas; queda fuera.

**Lección:** los roles de agente deben ser pocos y con contratos de entrada/salida tipados. El orquestador de verificación **no** debe ser un LLM.

### 2.7 Spec-driven development con IA (estado a octubre de 2026)

**[Hecho] OpenSpec** (Fission-AI/OpenSpec, https://openspec.dev/).
- Capa ligera de especificación para asistentes de código. Funciona con más de 30 asistentes vía *slash commands* y no requiere claves API.
- Las especificaciones viven en `openspec/specs/`, organizadas por dominio, con requisitos ("the system SHALL…") y escenarios Given/When/Then.
- Los cambios se expresan como *delta specs* en `openspec/changes/<cambio>/`, con artefactos *proposal*, *specs*, *design* y *tasks*.
- Flujo de trabajo:
  - `openspec init`;
  - `/opsx:propose` → `/opsx:apply` → `/opsx:archive`. Este último fusiona los deltas en la especificación fuente y archiva el cambio;
  - `/opsx:verify` comprueba la implementación frente a la especificación;
  - `/opsx:explore` es opcional.
- La versión 1.2 (25 de febrero de 2026) añadió esquemas personalizados y perfiles de configuración.
- Su README recomienda modelos de alto razonamiento y contexto limpio.
- Un preprint de 2026 (arXiv 2606.04967) lo compara con Spec Kit, BMAD, GSD, Spec Kitty y Reversa, y lo describe como una capa fina y portable sobre el agente.

**[Hecho] GitHub Spec Kit** (`specify-cli`, MIT).
- CLI en Python que instala plantillas y comandos: `/speckit.constitution`, `/speckit.specify`, `/speckit.plan`, `/speckit.tasks`, `/speckit.implement`, además de `/speckit.converge` y `/speckit.taskstoissues`.
- **Conflicto de versiones detectado:** PyPI muestra `specify-cli 0.14.4`, con publicaciones hasta el 6 de octubre de 2026, mientras que guías de terceros citan etiquetas `v1.0.6`/`v1.0.7` en GitHub. En el Sprint 0 fijaremos la versión que reporte `specify version`.
- Según la comparación de OpenSpec, Spec Kit es más pesado.

**[Hecho] GitHub Copilot SDK** (https://github.com/github/copilot-sdk).
- Expone el mismo *runtime* agéntico de Copilot CLI: planificación, invocación de herramientas, edición de ficheros, *streaming* y sesiones multiturno.
- **Disponible de forma general (GA) desde el 2 de junio de 2026** en Node.js/TypeScript, Python (`pip install github-copilot-sdk`), Go, .NET, Rust (nuevo en GA) y Java.
- Funciones relevantes:
  - herramientas propias y servidores MCP;
  - *hooks* (pre/post uso de herramienta, inicio de sesión, permisos);
  - autenticación por OAuth, GitHub Apps o tokens;
  - **BYOK para OpenAI, Microsoft Foundry, Anthropic y otros proveedores**;
  - lista de modelos disponibles consultable en tiempo de ejecución.
- Requisito operativo, relevante para Docker y CI: el SDK se comunica por JSON-RPC con el *runtime* de Copilot CLI, que debe estar instalado.

**[Hecho] Kiro (AWS).** IDE con flujo spec-driven; las comparativas de 2026 le atribuyen soporte limitado a proyectos existentes. No es herramienta preferente del enunciado y queda fuera.

**[Decisión] Encaje en el proyecto:**
- OpenSpec como **herramienta de proceso**: especificación de los requisitos de nuestro propio sistema y unidad de cambio de cada paquete de trabajo.
- Copilot SDK (Python) como **componente del sistema**: runtime de los agentes del producto, con MCP hacia el núcleo determinista y BYOK para que el equipo docente configure proveedor y modelo. El mismo SDK sirve de base al despachador de agentes de desarrollo (sección 4.4).

### 2.8 Estándares y su papel en trazabilidad

**[Hecho] SysML v2.**
- **Estado del estándar.** El OMG aprobó la adopción final de SysML v2.0, KerML 1.0 y Systems Modeling API & Services 1.0:
  - anuncio el 21 de julio de 2025;
  - adopción formal a 30 de junio de 2025;
  - publicación formal en septiembre de 2025;
  - actualización editorial en marzo de 2026 para su envío a ISO.
- **Notación y elementos.** La notación textual permite tratar los modelos como código (diff, merge, CI). Elementos relevantes: `requirement def`/`requirement`, `subject`, `require constraint`, `satisfy … by …` y `verification def` con `objective { verify … }`.
- **Herramientas:**
  - **Pilot Implementation del OMG** (Xtext, plugin Eclipse y kernel Jupyter). La release 2026-08 salió el 11 de septiembre de 2026 (plugin 0.62.0). Desde la 2026-04 su licencia pasó de LGPL a **EPL**, y la 2025-12 añadió un extractor de BNF.
  - **Syside (Sensmetry)** ofrece `syside check` para CI, pero es comercial más allá del editor gratuito.
  - **SysON** (Eclipse/Obeo, EPL-2.0) es un modelador web con importación/exportación textual y APIs REST, sin CLI de validación.
- **Conclusión:** la Pilot Implementation es la única opción totalmente abierta y de referencia para validar SysML v2 textual en CI.

**[Hecho] ReqIF y bibliotecas Python.** StrictDoc incluye importación/exportación ReqIF nativa basada en la biblioteca `reqif` (strictdoc-project/reqif).

**[Hecho, parcial] OSLC.** Los dominios RM (requisitos) y QM (calidad/pruebas) definen recursos y enlaces de trazabilidad en RDF; por ejemplo, un requisito validado por un caso de prueba, o un resultado de prueba que informa sobre un caso de prueba. No hemos reverificado la versión vigente de cada especificación, así que usaremos solo términos de vocabulario, sin implementar un servidor OSLC completo.

**W3C RDF/OWL/SHACL/SPARQL y PROV-O.** Son la base natural del grafo de trazabilidad: SHACL para reglas de completitud, SPARQL para matrices y PROV-O para la procedencia de los artefactos generados por agentes.

**FMI/SSP/Modelica (FMPy, OpenModelica).** Son estándares adecuados para simular dinámica continua, pero en ~10 semanas y con PDDL como núcleo, su relación coste/beneficio es baja para el MVP.

**LOTAR MBSE.** Relevante para el archivo a largo plazo de modelos; fuera de alcance salvo mención en un ADR.

**[Decisión] Combinación mínima viable de estándares:**
- ReqIF para entrada/salida de requisitos;
- SysML v2 textual, validado con la Pilot Implementation;
- PDDL, estándar de facto de la IPC;
- RDF/SHACL/SPARQL con vocabulario OSLC RM/QM y PROV-O;
- OpenAPI 3.1/REST/JSON (Schema).

FMI queda como *Could* (simulación de batería con un FMU vía FMPy).

### 2.9 Trazabilidad requisito–modelo–implementación–evidencia y digital thread

**[Hecho]**
- El modelo en diamante del *digital thread* (Seal, 2018) organiza la continuidad entre requisitos, diseño, fabricación/implementación y verificación.
- Las herramientas *docs-as-code* (StrictDoc, Sphinx-Needs) generan matrices de trazabilidad a partir de texto versionado.
- Los ADR documentan las decisiones.
- Los *assurance cases* en GSN estructuran argumentos, apoyados en evidencias, de que un sistema cumple sus objetivos.

**[Decisión]**
- Nuestro hilo digital será un grafo RDF con la cadena de nodos Requisito → IR → Modelo (SysML v2, PDDL) → Ejecución (corrida del planificador) → Evidencia (plan/contraejemplo/log, hash) → Veredicto, con aristas PROV-O y OSLC.
- Reglas SHACL impiden publicar un veredicto sin evidencia ni aprobación.
- Como *Could*, generaremos un fragmento GSN por requisito: "REQ satisfecho" ← "plan validado por VAL" ← "IR aprobada".

### 2.10 Tabla comparativa, análisis de huecos y conclusiones

**(a) Trabajos y herramientas más cercanos**

| Trabajo/herramienta | Entrada | Formalismo | Quién verifica | Trazabilidad/estándares | Resultado clave | Diferencia con nuestra propuesta |
|---|---|---|---|---|---|---|
| LLM+P | NL de tarea + dominio dado | PDDL (problema) | Planificador | No | Óptimo en la mayoría de problemas de 7 dominios | Resuelve tareas, no verifica requisitos |
| Guan et al. 2023 | NL de dominio | PDDL (dominio) | VAL + humano | No | 41 acciones; 59 errores (56 factuales) corregidos con 59 mensajes; 48 tareas (27 Household + 21 Logistics), 95 %/100 % resueltas con Fast Downward | Construcción de modelos, no V&V de requisitos |
| NL2Plan (arXiv 2405.04215) | NL mínima | PDDL dominio+problema | Planificador | No | 10/15 tareas frente a 2 de CoT; avisa en 2 de sus 5 fallos | Sin semántica de veredicto |
| Planetarium | NL de problema | PDDL STRIPS | Equivalencia de grafos | No | 24,8 % semántica (GPT-4o) | Benchmark; inspira nuestra métrica |
| Text2World | NL de dominio | PDDL | Validador + métricas | No | F1 <60 % | Benchmark de dominios |
| nl2spec | NL | LTL | Humano en bucle | No | 86,11 % tras 1,4 iteraciones | Sin ejecución ni trazabilidad |
| FRET (+CoCoSim/Kind2, Copilot) | FRETish | ptLTL/ftLTL | Model checkers/monitores | Export JSON | Uso en NASA | Lenguaje estructurado manual, sin LLM |
| PDVer | LTL | Metas PDDL | Planificador | No | Pruebas con cobertura | Sin NL ni LLM |
| Logic-LM | NL de problema lógico | FOL/CSP/SAT | Solver | No | +39,2 % vs. estándar | Razonamiento, no requisitos de sistemas |
| SysTemp / SysMBench | Requisitos NL | SysML v2 | Parser / juez LLM | SysML v2 | 4/5 sintaxis; F1 62 % | Generan modelo, no verifican comportamiento |
| OpenSpec / Spec Kit | Intención del desarrollador | Markdown estructurado | Agente + humano | Repo | — (herramientas de proceso) | No verifican formalmente |
| StrictDoc / Sphinx-Needs | Requisitos texto | SDoc/RST | — | ReqIF, matrices | — | Trazabilidad sin verificación |

**(b) Análisis de huecos**

1. **Semántica de veredicto.** Los trabajos LLM+PDDL miden "¿se resolvió la tarea?", no "¿se cumple el requisito?". Falta una semántica explícita (existencia, seguridad, consistencia) con la evidencia que corresponde a cada tipo.
2. **Corrección de la traducción.** Nadie garantiza que el PDDL represente la intención. Las mejores defensas son el vocabulario cerrado, el *round-trip* aprobado por un humano y las pruebas de equivalencia por ejecución.
3. **Trazabilidad estandarizada.** Las herramientas de planificación no generan enlaces ReqIF/SysML v2/OSLC, y las de trazabilidad no verifican.
4. **Reproducibilidad.** Los pipelines con LLM no separan la fase no determinista (autoría) de la determinista (verificación re-ejecutable).

**(c) Conclusiones accionables y valoración crítica de la idea preliminar**

- **Fortalezas:**
  - está alineada con la evidencia (LLM-Modulo, Logic-LM, LLM+P);
  - aprovecha la experiencia del equipo en PDDL;
  - produce evidencias muy fáciles de comunicar al panel: un plan o un contraejemplo de pocos pasos;
  - da determinismo real en la fase de verificación.
- **Riesgos:**
  1. PDDL es un formalismo de **alcanzabilidad**. La seguridad se verifica como insolubilidad, lo que exige búsqueda completa y espacios de estados pequeños; la vivacidad queda fuera.
  2. Las restricciones PDDL3 tienen soporte desigual entre planificadores.
  3. El tiempo continuo requeriría PDDL 2.1/PDDL+, que son menos maduros.
  4. La verificación es relativa al **modelo** del dominio, que también hay que validar.
  5. Hay riesgo de falsos contraejemplos si la propiedad no se acota a ejecuciones relevantes (Shrinah y Eder).
- **Qué acotar:**
  - un único dominio curado y versionado;
  - 6 patrones de requisito soportados;
  - los requisitos fuera de patrón se marcan "no formalizable": una abstención explícita, que también es un resultado valioso;
  - recursos en niveles discretos (batería en pasos del 10 %) y dominio en STRIPS puro con tipos, para que lo acepten Fast Downward, pyperplan, Madagascar y VAL.

### 2.11 Desarrollo con agentes de IA en paralelo y sin supervisión (estado a octubre de 2026)

**[Hecho] Herramientas disponibles.**

- **Copilot cloud agent** (antes "coding agent").
  - Se le asigna una issue, abre una sesión y entrega un pull request en el que pide revisión al usuario. Admite varias sesiones a la vez y se le piden correcciones mencionando `@copilot` en el PR.
  - Según la documentación de GitHub, está disponible en todos los planes de pago de Copilot.
  - Se puede asignar por API. En REST, el asignatario es `copilot-swe-agent[bot]`, y un objeto `agent_assignment` admite rama base, instrucciones propias, agente personalizado y modelo.
  - La asignación por API exige un token de usuario (PAT, OAuth o token de usuario de una GitHub App). Los tokens de instalación de una GitHub App no sirven.
  - Fuentes secundarias indican que lee `AGENTS.md` y `.github/copilot-instructions.md`, y que admite agentes personalizados en `.github/agents/*.agent.md`.
- **Copilot CLI.**
  - Fuentes secundarias sitúan su disponibilidad general en el 25 de febrero de 2026.
  - `/fleet` descompone un objetivo y lo reparte entre subagentes en paralelo; admite modo no interactivo (`copilot -p "…" --no-ask-user`), según el blog de GitHub.
  - Límites descritos por terceros: no hay bloqueo de ficheros entre subagentes (si dos escriben el mismo fichero, prevalece el último sin aviso) y los subagentes no reciben el historial de la conversación.
- **Copilot app** (presentada en Microsoft Build 2026). Aplicación de escritorio para dirigir varias sesiones de agente, con un worktree aislado por sesión.
- **Git worktrees como unidad de aislamiento.** Es el patrón dominante: un directorio de trabajo y una rama por agente. Hay plantillas públicas que combinan worktree y contenedor de desarrollo por sesión de Copilot CLI.
- **OpenSpec con worktrees.** La práctica documentada es: proponer el cambio en `main`, implementarlo en la rama, y archivar solo después de fusionar. Archivar desde la rama produce conflictos al sincronizar las especificaciones, porque la rama no ve los cambios ya fusionados por otros. Existen orquestadores de terceros que automatizan este flujo (por ejemplo, Conflux); no los adoptamos.
- **Issues de GitHub.** La API REST expone dependencias entre issues ("bloqueada por" y "bloquea") y hay una API aparte de sub-issues. Con ellas, el grafo de dependencias del plan vive en las propias issues.

**[Hecho] Límites de la plataforma que condicionan el trabajo sin supervisión.**

- **Los flujos de Actions no se ejecutan solos en los PR de Copilot.** Por defecto, alguien debe pulsar "Approve and run workflows". Desde el 13 de marzo de 2026 un administrador puede desactivar ese requisito. GitHub advierte de que así código no revisado puede llegar a tener acceso de escritura o a los secretos de Actions.
- **La aprobación de quien encarga el trabajo no cuenta.** Si el repositorio exige aprobaciones, la de la persona que pidió el PR a Copilot no computa; debe aprobar otra.
- **Aprobación por IA.** Una fuente secundaria recoge que, desde el 1 de septiembre de 2026, Copilot code review puede emitir aprobaciones formales que cuentan como revisión requerida. Está en vista previa pública, desactivado por defecto, restringible por rutas y limitado a los planes Pro, Pro+, Max, Business y Enterprise. No lo hemos contrastado con la fuente primaria.
- **Merge queue.** Solo está disponible en repositorios públicos de organizaciones o en repositorios privados con GitHub Enterprise Cloud.
- **Coste.** Desde el 1 de junio de 2026 todos los planes de Copilot facturan por uso en "AI Credits" (1 crédito = 0,01 USD). La revisión de código de Copilot consume además minutos de GitHub Actions.
  - El changelog de junio indica que las altas nuevas en los planes Student, Pro, Pro+ y Max estaban pausadas. No hemos comprobado si siguen pausadas hoy.
  - En un hilo de la comunidad de GitHub, usuarios del plan Student informan de una asignación de 200 créditos mensuales, agotada con unas 10 peticiones en modo agente. No es documentación oficial.
  - Un agregador de precios (lectura del 14 de septiembre de 2026) atribuye 1.500 créditos al plan Pro de 10 USD.

**[Hecho] Evidencia sobre productividad.**

- El ensayo controlado aleatorizado de METR (julio de 2025: 16 desarrolladores expertos, 246 tareas reales en repositorios que conocían) midió que con herramientas de IA tardaban un 19 % más (intervalo de confianza del +2 % al +39 %), aunque creían haber ido más rápido.
- En el seguimiento de febrero de 2026 (57 desarrolladores, más de 800 tareas, 143 repositorios), METR considera probable que las herramientas ya aceleren el trabajo, pero advierte de que su estimación no es fiable por sesgo de selección.
- El resultado de 2025 aplica sobre todo a expertos en bases de código maduras. El análisis posterior apunta a que la ganancia es más probable con código nuevo, criterios de aceptación claros y pruebas presentes, que es nuestro caso.

**Sin evidencia encontrada:** no hemos localizado estudios controlados sobre la ganancia de paralelizar varios agentes en equipos pequeños, ni sobre la tasa de defectos de PR fusionados sin revisión humana. Cualquier cifra sería una conjetura.

**Conclusiones para el diseño del proceso:**
1. El aislamiento entre paquetes se hace con una rama por issue, no con `/fleet` sobre un único árbol.
2. Como ninguna herramienta bloquea ficheros, la exclusión mutua la impone el plan: zonas de escritura disjuntas, comprobadas por la CI.
3. Trabajar sin supervisión exige desactivar la aprobación manual de flujos. Eso obliga a que los flujos que se ejecutan en los PR no tengan secretos ni permisos de escritura, y a que las guardias se ejecuten desde la rama base.
4. La fusión automática no puede depender de aprobaciones humanas en todos los PR. Se exige aprobación solo en las rutas protegidas, mediante CODEOWNERS.
5. El presupuesto de créditos es una restricción de primer orden. Se mide en el Sprint 0 y se fija un tope por paquete.
6. No se depende de merge queue; la fusión se serializa exigiendo ramas al día.
7. OpenSpec: propuesta en `main`, implementación en la rama, archivo tras la fusión.
8. La ganancia se mide (sección 4.9); no se da por supuesta.

**Fuentes de esta sección:**
- GitHub Docs, primeros pasos con los agentes de Copilot: https://docs.github.com/en/enterprise-cloud@latest/copilot/how-tos/copilot-on-github/use-copilot-agents/overview
- GitHub Docs, uso del agente por API: https://docs.github.com/en/copilot/how-tos/use-copilot-agents/cloud-agent/use-cloud-agent-via-the-api
- GitHub Docs, revisión de los PR de Copilot: https://docs.github.com/en/copilot/how-tos/use-copilot-agents/cloud-agent/review-copilot-prs
- GitHub Docs, ajustes del agente: https://docs.github.com/en/copilot/how-tos/use-copilot-agents/cloud-agent/configuring-agent-settings
- GitHub Changelog, omitir la aprobación de flujos: https://github.blog/changelog/2026-03-13-optionally-skip-approval-for-copilot-coding-agent-actions-workflows/
- Aprobaciones de Copilot code review (fuente secundaria): https://aiunderstanding.org/news/github-lets-copilot-submit-pull-request-approvals-in-public-preview
- GitHub Docs, dependencias entre issues: https://docs.github.com/en/rest/issues/issue-dependencies
- GitHub Blog, `/fleet` en Copilot CLI: https://github.blog/ai-and-ml/github-copilot/run-multiple-agents-at-once-with-fleet-in-copilot-cli/
- Análisis de terceros sobre los límites de `/fleet`: https://lilting.ch/en/articles/github-copilot-cli-fleet-parallel-agents
- Help Net Security, lanzamiento de la Copilot app: https://www.helpnetsecurity.com/?p=373480
- Plantilla de sesiones paralelas con worktrees: https://github.com/gab-microsoft/multi-copilot
- "Git Worktrees with OpenSpec": https://intent-driven.dev/blog/2026/04/01/openspec-git-worktrees-opencode/
- GitHub Changelog, facturación por uso: https://github.blog/changelog/2026-06-01-updates-to-github-copilot-billing-and-plans/
- GitHub Docs, planes de Copilot: https://docs.github.com/fr/copilot/get-started/plans
- Hilo de la comunidad sobre el plan Student: https://github.com/orgs/community/discussions/197557
- Agregador de precios: https://benchlm.ai/github-copilot/pricing
- GitHub Changelog, merge queue: https://github.blog/changelog/2023-07-12-pull-request-merge-queue-is-now-generally-available/
- METR, estudio de 2025: https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/
- METR, actualización de 2026: https://metr.org/blog/2026-02-24-uplift-update/ (enlace tomado de una fuente secundaria; no abierto)

---

## 3. Parte 2 — Propuesta de desarrollo del sistema

### 3.1 Visión, alcance y propuesta de valor

**Visión [Decisión].** *ReqExec* (nombre provisional) convierte los requisitos operacionales de un sistema ciberfísico en **veredictos verificables y reproducibles**. Cada veredicto va respaldado por una evidencia ejecutable (plan o contraejemplo validado por VAL) y enlazado en un hilo digital estandarizado.

**Dentro del MVP:**
- importación de requisitos (texto, EARS, ReqIF);
- análisis y clasificación por agentes;
- formalización a IR con aprobación humana;
- compilación determinista IR→PDDL, IR→SysML v2 e IR→ReqIF;
- verificación por planificación con 6 patrones;
- detección de conflictos con subconjunto mínimo;
- simulación: reproducción paso a paso del plan sobre el modelo;
- generación de pruebas de aceptación pytest desde la IR;
- grafo RDF de trazabilidad con SHACL;
- API REST OpenAPI;
- UI web mínima para la demo;
- informes HTML.

**Fuera del MVP:**
- generación de dominios PDDL en tiempo de ejecución;
- vivacidad y equidad;
- tiempo continuo y PDDL+;
- probabilidades;
- servidor OSLC completo;
- edición gráfica SysML v2;
- FMI/SSP (solo como *Could*).

**Propuesta de valor para el panel:**
1. "El LLM propone, la lógica dispone": ningún veredicto depende del LLM.
2. Demostración en vivo de un fallo de diseño encontrado automáticamente y corregido.
3. Honestidad medible: el sistema dice "no formalizable" en lugar de inventar.
4. Todo es trazable con un clic, desde el texto del requisito hasta el plan.
5. El propio desarrollo es un caso de ingeniería digital: el repositorio muestra qué issue, qué agente y qué evidencia hay detrás de cada componente.

### 3.2 Caso demostrador CPS: robot móvil autónomo (AMR) en una célula de fabricación

**Escenario [Decisión]:**
- Un AMR con batería recoge una pieza en la estación S1, debe inspeccionarla en QC y entregarla en S2.
- Hay un muelle de carga (DOCK) y una zona restringida Z1 (atajo entre S1 y S2) cuya puerta puede estar abierta.
- La batería se discretiza en 11 niveles (0 %, 10 %, …, 100 %). Cada desplazamiento consume un nivel y cada acción de carga añade uno.

**Requisitos textuales de ejemplo (dominio demostrador)**

| ID | Texto original (stakeholder) | EARS estructurado | Patrón | Modo de verificación |
|---|---|---|---|---|
| REQ-OP-001 | "El robot tiene que poder llevar la pieza P1 de S1 a S2 pasando por inspección." | The AMR shall be able to deliver part P1 to station S2 after it has been inspected. | P1 Capacidad | EXISTENCIA |
| REQ-OP-003 | "Durante la misión la batería no debe bajar del 20 %." | While the AMR is executing a mission, the AMR shall keep its battery level at or above 20 %. | P3 Invariante de recurso | EXISTENCIA RESTRINGIDA |
| REQ-SAF-002 | "Nunca debe entrar en una zona restringida con la puerta abierta." | If a restricted zone has its door open, then the AMR shall not enter that zone. | P2 Seguridad | SEGURIDAD (búsqueda de violación) |
| REQ-OP-004 | "No se entregan piezas sin inspeccionar." | The AMR shall not drop a part at a delivery station unless the part has been inspected. | P4 Precedencia | SEGURIDAD |
| REQ-OP-005 | "La batería debe mantenerse por encima del 60 %." | While executing a mission, the AMR shall keep its battery level at or above 60 %. | P3 | EXISTENCIA RESTRINGIDA |
| REQ-OP-006 | "No se puede cargar durante la misión." | While executing a mission, the AMR shall not charge. | P5 Prohibición de acción | EXISTENCIA RESTRINGIDA |
| REQ-NF-090 | "La interfaz del robot debe ser intuitiva." | — | Fuera de fragmento | NO FORMALIZABLE |

**Transformación completa de REQ-OP-001 + REQ-OP-003**

*Paso 1 — IR (salida del agente Formalizador, validada por JSON Schema):*

```json
{
  "id": "REQ-OP-003",
  "pattern": "STATE_INVARIANT",
  "ears": "While the AMR is executing a mission, the AMR shall keep its battery level at or above 20 %.",
  "subject": "amr",
  "scope": {"applies_to": "mission", "mission_ref": "REQ-OP-001"},
  "property": {"variable": "battery", "op": ">=", "value": 20, "unit": "%"},
  "verification_mode": "CONSTRAINED_EXISTENCE",
  "vocabulary": "amr-cell@2.0.0",
  "approval": {"status": "approved", "by": "po", "ir_sha256": "<hash>"}
}
```

*Paso 2 — Elemento SysML v2 (generado por plantilla determinista y validado en CI con la Pilot Implementation):*

```sysml
package AMRCell {
    private import ScalarValues::*;

    part def AMR {
        attribute batteryLevel : Real;   // porcentaje 0..100
    }

    requirement def <'REQ-OP-003'> MinBatteryDuringMission {
        doc /* While the AMR is executing a mission, the AMR shall keep
               its battery level at or above 20 %. */
        subject amr : AMR;
        attribute minBattery : Real = 20.0;
        require constraint { amr.batteryLevel >= minBattery }
    }

    part amr1 : AMR;
    requirement minBatteryReq : MinBatteryDuringMission;
    satisfy minBatteryReq by amr1;

    verification def PlanBasedVerification {
        subject amr : AMR;
        objective {
            verify minBatteryReq;
        }
    }
}
```

*Paso 3 — Dominio PDDL curado (versión 2.0.0, tras corregir el fallo de REQ-SAF-002).*

Cambio respecto a la versión anterior de este documento: la guarda de `move` ya no es una disyunción con negaciones. Se usa un predicado estático positivo, `enterable`, que el constructor de problemas calcula a partir del escenario: una ubicación es `enterable` salvo que sea restringida y tenga la puerta abierta. Así el dominio es STRIPS puro con tipos y lo aceptan los tres motores; pyperplan no admite precondiciones negativas.

```pddl
;; amr-cell v2.0.0 — dominio curado por el equipo (no generado en ejecución)
(define (domain amr-cell)
  (:requirements :strips :typing)
  (:types location level part)
  (:predicates
    (at ?l - location)
    (connected ?a ?b - location)
    (battery ?b - level)
    (next ?lo ?hi - level)              ; ?hi = ?lo + 10 %
    (allowed ?b - level)                ; niveles permitidos por invariantes
    (charger ?l - location)
    (charging-enabled)
    (inspection-station ?l - location)
    (restricted ?l - location)          ; hechos del escenario, para trazabilidad
    (door-open ?l - location)
    (enterable ?l - location)           ; derivado: no (restricted y door-open)
    (part-at ?p - part ?l - location)
    (holding ?p - part)
    (hand-empty)
    (inspected ?p - part)
    (uninspected ?p - part))           ; complemento positivo, para el patrón P4

  (:action move
    :parameters (?from ?to - location ?b ?b1 - level)
    :precondition (and (at ?from) (connected ?from ?to)
                       (battery ?b) (next ?b1 ?b) (allowed ?b1)
                       (enterable ?to))   ; guarda añadida en v2.0.0 tras REQ-SAF-002
    :effect (and (not (at ?from)) (at ?to)
                 (not (battery ?b)) (battery ?b1)))

  (:action charge
    :parameters (?l - location ?b ?b2 - level)
    :precondition (and (at ?l) (charger ?l) (charging-enabled)
                       (battery ?b) (next ?b ?b2) (allowed ?b2))
    :effect (and (not (battery ?b)) (battery ?b2)))

  (:action pick
    :parameters (?p - part ?l - location)
    :precondition (and (at ?l) (part-at ?p ?l) (hand-empty))
    :effect (and (not (part-at ?p ?l)) (holding ?p) (not (hand-empty))))

  (:action inspect
    :parameters (?p - part ?l - location)
    :precondition (and (at ?l) (inspection-station ?l) (holding ?p))
    :effect (and (inspected ?p) (not (uninspected ?p))))

  (:action drop
    :parameters (?p - part ?l - location)
    :precondition (and (at ?l) (holding ?p))
    :effect (and (part-at ?p ?l) (not (holding ?p)) (hand-empty))))
```

*Paso 4 — Problema PDDL generado de forma determinista desde las IR de REQ-OP-001 (meta) y REQ-OP-003 (niveles permitidos ≥ 20 %):*

```pddl
(define (problem req-op-001-with-req-op-003)
  (:domain amr-cell)
  (:objects dock s1 qc s2 z1 - location
            b0 b1 b2 b3 b4 b5 b6 b7 b8 b9 b10 - level
            p1 - part)
  (:init (at dock) (battery b7) (hand-empty) (charging-enabled)
         (charger dock) (inspection-station qc)
         (restricted z1) (door-open z1)
         ;; derivado del escenario: todas menos z1
         (enterable dock) (enterable s1) (enterable qc) (enterable s2)
         (part-at p1 s1) (uninspected p1)
         (connected dock s1) (connected s1 dock)
         (connected s1 qc)   (connected qc s1)
         (connected qc s2)   (connected s2 qc)
         (connected s1 z1)   (connected z1 s1)
         (connected z1 s2)   (connected s2 z1)
         (next b0 b1) (next b1 b2) (next b2 b3) (next b3 b4) (next b4 b5)
         (next b5 b6) (next b6 b7) (next b7 b8) (next b8 b9) (next b9 b10)
         ;; REQ-OP-003 compilado: solo niveles >= 20 %
         (allowed b2) (allowed b3) (allowed b4) (allowed b5) (allowed b6)
         (allowed b7) (allowed b8) (allowed b9) (allowed b10))
  (:goal (and (part-at p1 s2) (inspected p1))))
```

*Paso 5 — Ejecución y evidencia.* El orquestador ejecuta Fast Downward (vía UPF) y valida el plan con VAL. Plan esperado (6 acciones, coste unitario):

```text
(move dock s1 b7 b6)
(pick p1 s1)
(move s1 qc b6 b5)
(inspect p1 qc)
(move qc s2 b5 b4)
(drop p1 s2)
; VAL: plan válido. Nivel final de batería: b4 (40 %) >= b2
```

**Veredicto:** REQ-OP-001 queda **SATISFECHO** bajo REQ-OP-003, porque existe una misión que cumple el invariante. Evidencia: el plan, la salida de VAL y los hashes de dominio, problema y motor.

**Transformación de REQ-SAF-002 (seguridad): el momento "vistoso" de la demo.** El requisito universal "nunca entrar en Z1 con la puerta abierta" se verifica buscando un plan hacia el estado malo, con todos los niveles de batería permitidos (sin restricciones de misión). El problema es el mismo que el anterior con dos cambios: se permiten los once niveles y la meta es el estado prohibido.

```pddl
  ;; ... mismos objetos y estado inicial, con (allowed b0) ... (allowed b10)
  (:goal (at z1))   ; estado malo: z1 es restringida y su puerta está abierta
```

- **Dominio v1 (`move` sin la precondición `enterable`).**
  - El planificador encuentra `(move dock s1 b7 b6) (move s1 z1 b6 b5)`, y VAL lo valida → **VIOLADO**, con un contraejemplo de 2 pasos como evidencia.
  - Es un **hallazgo de diseño**: el modelo del controlador permite la conducta prohibida.
- **Dominio v2.0.0.**
  - El equipo (o el agente Modelador, con aprobación humana) añade la guarda.
  - Con búsqueda completa (p. ej., A* con heurística ciega), el planificador agota el espacio de estados sin encontrar plan → **SATISFECHO**. Es decir, la inalcanzabilidad queda demostrada respecto al modelo v2.0.0 y al estado inicial dado.
  - Se verifica de forma cruzada con un segundo motor: pyperplan con búsqueda en anchura, o Madagascar hasta un horizonte que cubra el diámetro del espacio de estados.

**Detección de conflicto (REQ-OP-001 + REQ-OP-005 + REQ-OP-006):**
1. Con REQ-OP-001 y REQ-OP-005 (≥60 %, niveles b6–b10) y la carga habilitada, el conjunto es satisfacible: el plan carga dos veces (b7→b9) y luego hace 3 desplazamientos (b9→b6).
2. Al añadir REQ-OP-006 se elimina `(charging-enabled)`. Tres desplazamientos desde b7 llevarían a b4, que no está permitido → **INALCANZABLE**.
3. Por eliminación determinista, el sistema calcula el subconjunto mínimo en conflicto, {REQ-OP-001, REQ-OP-005, REQ-OP-006} (cada par es consistente), y lo presenta como evidencia.

**Semántica de veredictos [Decisión]**

| Veredicto | Condición | Evidencia obligatoria |
|---|---|---|
| SATISFECHO (existencia) | Plan encontrado y validado por VAL | Plan, log de VAL, hashes |
| SATISFECHO (seguridad) | Búsqueda completa agota el espacio sin alcanzar el estado malo; confirmado por segundo motor | Log del motor con estado "insoluble demostrado", estadísticas de búsqueda |
| VIOLADO | Plan hacia el estado malo validado por VAL | Contraejemplo, log de VAL |
| INALCANZABLE | Búsqueda completa sin plan para un requisito de existencia | Log; subconjunto mínimo si es un conjunto |
| INDETERMINADO | Límite de recursos alcanzado o motor incompleto | Log, límites usados |
| NO FORMALIZABLE | Requisito fuera de los 6 patrones o vocabulario | Justificación del agente Analista y patrón más cercano |

**Patrones soportados en el MVP:**
- **P1** capacidad/alcanzabilidad.
- **P2** seguridad (estado prohibido).
- **P3** invariante de recurso durante la misión (compilado a `allowed`).
- **P4** precedencia ("no B sin A antes"), verificado como seguridad sobre el estado "B ∧ ¬A".
- **P5** prohibición de acción durante la misión (compilado a un predicado habilitador).
- **P6** límite de pasos/coste ("en como máximo N acciones"), con planificador óptimo y costes unitarios.

REQ-OP-004 se verifica igual que REQ-SAF-002. Con el dominio v2.0.0, `drop` en S2 sin inspección es alcanzable (VIOLADO), lo que motiva añadir otra guarda en una versión posterior del dominio. Como STRIPS no admite metas negativas, el patrón P4 expresa el estado "B ∧ ¬A" con el predicado complementario positivo `uninspected`: la meta de violación es `(and (part-at p1 s2) (uninspected p1))`.

**Simulación y artefactos ejecutables adicionales:**
1. Reproducción paso a paso del plan sobre el modelo, con trazas de estado (batería, posición) y gráfica temporal.
2. Generación determinista de una prueba pytest por requisito, que reejecuta la verificación y comprueba el veredicto esperado.
3. *Could*: FMU de batería con FMPy para contrastar el nivel discreto con un modelo continuo.

**Enlace de trazabilidad (Turtle)**:

```turtle
@prefix oslc_rm: <http://open-services.net/ns/rm#> .
@prefix oslc_qm: <http://open-services.net/ns/qm#> .
@prefix prov:    <http://www.w3.org/ns/prov#> .
@prefix dcterms: <http://purl.org/dc/terms/> .
@prefix rex:     <https://example.org/rex/ns#> .      # vocabulario propio (hipótesis)
@prefix :        <https://example.org/amr-cell/> .

:REQ-OP-003 a oslc_rm:Requirement ;
    dcterms:identifier "REQ-OP-003" ;
    oslc_rm:validatedBy :VC-REQ-OP-003 .
:IR-REQ-OP-003 a rex:FormalizationIR ;
    prov:wasDerivedFrom :REQ-OP-003 ;
    rex:approvedBy :po .
:PDDL-PROB-001-003 a rex:PDDLProblem ;
    prov:wasDerivedFrom :IR-REQ-OP-003 , :IR-REQ-OP-001 .
:SYSML-MinBatteryDuringMission a rex:SysMLv2Element ;
    prov:wasDerivedFrom :IR-REQ-OP-003 .
:VC-REQ-OP-003 a oslc_qm:TestCase .
:VR-0042 a oslc_qm:TestResult ;
    oslc_qm:reportsOnTestCase :VC-REQ-OP-003 ;
    rex:verdict rex:Satisfied ;
    rex:evidence :PLAN-0042 ;
    prov:wasGeneratedBy :RUN-0042 .
```

### 3.3 Requisitos del propio sistema

**Funcionales**

| ID | Requisito (verificable) | Verificación |
|---|---|---|
| REQ-F-001 | El sistema shall importar requisitos desde ficheros ReqIF 1.x y texto plano, asignando un identificador único estable a cada uno. | Prueba funcional con ReqIF de ejemplo |
| REQ-F-002 | When a requirement is imported, el agente Analista shall clasificarlo en uno de los patrones P1–P6 o en "fuera de fragmento" y señalar ambigüedades detectadas. | Conjunto dorado; precisión ≥ 85 % (objetivo) |
| REQ-F-003 | El agente Formalizador shall producir una IR que valide contra el JSON Schema publicado y use solo términos del vocabulario del dominio. | Prueba unitaria de esquema; 100 % de IR emitidas válidas |
| REQ-F-004 | El sistema shall renderizar de forma determinista cada IR a una frase EARS para aprobación humana. | Pruebas *snapshot* |
| REQ-F-005 | El sistema shall no emitir un veredicto para una IR no aprobada. | Prueba funcional + *dogfooding* (ver abajo) |
| REQ-F-006 | El sistema shall compilar IR aprobadas a problema PDDL, elemento SysML v2 textual y entrada ReqIF de forma determinista. | Pruebas *golden-file*; validación SysML v2 en CI |
| REQ-F-007 | El sistema shall emitir uno de los veredictos {SATISFECHO, VIOLADO, INALCANZABLE, INDETERMINADO, NO FORMALIZABLE} con la evidencia obligatoria de la tabla de semántica. | Pruebas funcionales por patrón |
| REQ-F-008 | Si un conjunto de requisitos es inconsistente, el sistema shall devolver un subconjunto mínimo en conflicto. | Caso REQ-OP-001/005/006 |
| REQ-F-009 | El sistema shall validar con VAL todo plan o contraejemplo antes de incluirlo como evidencia. | Prueba funcional con plan inválido inyectado |
| REQ-F-010 | El sistema shall registrar cada artefacto y relación en un grafo RDF y validarlo con formas SHACL. | Prueba con pySHACL |
| REQ-F-011 | El sistema shall exponer sus funciones mediante una API REST descrita en OpenAPI 3.1. | Prueba de contrato (schemathesis) |
| REQ-F-012 | El sistema shall generar un informe HTML por requisito con texto, IR, modelos, veredicto, evidencia y enlaces. | Prueba funcional |
| REQ-F-013 | El sistema shall generar para cada IR aprobada una prueba ejecutable que reproduzca su verificación. | Prueba meta |
| REQ-F-014 | El sistema shall reproducir un plan paso a paso mostrando la evolución del estado. | Prueba funcional |

**No funcionales**

| ID | Requisito | Verificación |
|---|---|---|
| REQ-NF-001 | Proveedor y modelo LLM shall ser configurables mediante variables de entorno/fichero sin recompilar. | Prueba con dos configuraciones |
| REQ-NF-002 | Dada la misma IR aprobada y la misma imagen de motores, el veredicto shall ser idéntico en 10 ejecuciones consecutivas. | Prueba de determinismo en CI |
| REQ-NF-003 | El pipeline completo de la demo shall ejecutarse sin acceso a red en modo *replay*. | Job de CI sin red |
| REQ-NF-004 | `make all` shall construir, probar, documentar, desplegar y ejecutar en una máquina limpia con solo Docker, make y git. | Job "clean-machine" |
| REQ-NF-005 | La verificación de cualquier requisito del demostrador shall terminar en < 10 s en el runner estándar de GitHub. | Prueba de rendimiento (opcional) |
| REQ-NF-006 | La cobertura de líneas del núcleo determinista shall ser ≥ 85 % y la global ≥ 75 %. | Informe de cobertura |
| REQ-NF-007 | El código shall superar el Quality Gate de SonarQube Cloud sin incidencias bloqueantes. | Job Sonar |
| REQ-NF-008 | Toda credencial shall leerse de secretos/variables de entorno, nunca del repositorio. | Escaneo de secretos (gitleaks) |

**Dogfooding [Decisión].** Modelamos el flujo de estados del propio sistema (importado → formalizado → aprobado → verificado) como un pequeño dominio PDDL. Con el mismo motor, verificamos REQ-F-005 como requisito de seguridad, siendo el estado malo "veredicto emitido ∧ no aprobado". Es un buen argumento para el panel: el sistema verifica parte de sus propios requisitos.

### 3.4 Arquitectura

**Principio rector [Decisión].** Hay una frontera explícita entre dos zonas:
- **zona no determinista**: agentes LLM, solo en la fase de autoría;
- **núcleo determinista**: compiladores, motores, validadores y grafo.

Lo único que cruza la frontera es una IR validada y aprobada.

```mermaid
flowchart LR
  subgraph ND["Zona no determinista (Copilot SDK + BYOK)"]
    A1[Agente Analista<br/>clasifica, EARS, ambigüedad]
    A2[Agente Formalizador<br/>NL/EARS a IR JSON]
    A3[Agente Crítico<br/>N muestras, discrepancias]
    A4[Agente Modelador<br/>propone cambios de dominio]
    A5[Agente Informe<br/>resume evidencias]
  end
  H{{Aprobación humana<br/>IR + EARS round-trip}}
  subgraph D["Núcleo determinista (Python, sin LLM)"]
    V1[Validador IR<br/>JSON Schema + vocabulario]
    C1[Compiladores<br/>IR a PDDL / SysML v2 / ReqIF / pytest]
    O1[Orquestador de verificación<br/>máquina de estados]
    P1[(UPF + Fast Downward)]
    P2[(pyperplan / Madagascar<br/>verificación cruzada)]
    VAL[(VAL)]
    S1[Validador SysML v2<br/>Pilot Implementation]
    G[(Grafo RDF<br/>rdflib + pySHACL)]
  end
  API[API REST OpenAPI 3.1<br/>FastAPI] --> A1
  A1 --> A2 --> A3 --> H
  H --> V1 --> C1 --> O1
  O1 --> P1 & P2
  P1 & P2 --> VAL --> O1
  C1 --> S1
  O1 --> G
  G --> A5 --> UI[UI demo + informes HTML]
  MCP[[Servidor MCP<br/>verify, validate_plan, trace]] -.herramientas.-> A3
  MCP -.-> O1
```

**Roles de los agentes del producto**

| Agente | Entrada | Salida | Herramientas MCP | ¿Determinista? |
|---|---|---|---|---|
| Analista | Texto/ReqIF | Patrón, EARS propuesto, ambigüedades | `vocabulary.lookup` | No |
| Formalizador | EARS + vocabulario + *few-shot* | IR JSON | `ir.validate` | No (salida validada) |
| Crítico | IR (N muestras) | Discrepancias, preguntas de aclaración | `ir.render_ears`, `verify.dry_run` | No |
| Modelador | Contraejemplo + dominio | Diff propuesto del dominio (requiere aprobación humana) | `pddl.parse`, `verify.run` | No |
| Orquestador de verificación | IR aprobadas | Veredictos + evidencias | — | **Sí (no es LLM)** |
| Informe/Trazabilidad | Grafo RDF | Resumen NL (el informe estructurado es determinista) | `trace.query` | Parcial |

```mermaid
sequenceDiagram
  participant U as Usuario
  participant API as API REST
  participant AN as Analista (LLM)
  participant FO as Formalizador (LLM)
  participant CR as Crítico (LLM)
  participant CORE as Núcleo determinista
  participant G as Grafo RDF
  U->>API: POST /requirements (texto o ReqIF)
  API->>AN: clasificar + EARS
  AN->>FO: EARS + patrón
  FO->>CR: IR x N muestras
  CR-->>U: EARS renderizado + discrepancias
  U->>API: POST /requirements/{id}/approve
  API->>CORE: verificar(IR aprobada)
  CORE->>CORE: compilar PDDL/SysML, planificar, validar con VAL
  CORE->>G: artefactos + veredicto + evidencia
  G-->>U: informe con enlaces de trazabilidad
```

**API REST (extracto OpenAPI):**
- Requisitos: `POST /requirements`, `GET /requirements/{id}`, `POST /requirements/{id}/formalize`, `POST /requirements/{id}/approve`, `POST /requirements/{id}/verify`.
- Consistencia y veredictos: `POST /requirement-sets/{id}/consistency`, `GET /verdicts/{id}`.
- Trazabilidad: `GET /trace/{id}`, `POST /trace/sparql`.
- Exportación y estado: `GET /export/reqif`, `GET /export/sysml`, `GET /health`.

**Stack tecnológico [Decisión]** (versiones a fijar en el Sprint 0 con *lockfile*):

| Capa | Tecnología |
|---|---|
| Lenguaje | Python 3.12 (UPF exige ≥3.10) |
| API | FastAPI + Pydantic v2 (JSON Schema de la IR), OpenAPI 3.1 |
| Agentes | `github-copilot-sdk` (Python) + Copilot CLI en la imagen; servidor MCP propio |
| Planificación | `unified-planning`, `up-fast-downward`, `up-pyperplan`; Madagascar (adaptador por subproceso); VAL compilado en imagen |
| SysML v2 | Pilot Implementation (release 2026-08, EPL) en contenedor Java para validación |
| ReqIF | `reqif` (strictdoc-project) |
| Grafo | rdflib, pySHACL; SPARQL |
| Docs | Sphinx + Sphinx-Needs + MyST; ADR en formato MADR; OpenSpec specs |
| Calidad | ruff, mypy, pytest, pytest-cov, diff-cover, mutmut (núcleo), SonarQube Cloud, gitleaks |
| Empaquetado | Docker multi-stage, docker compose, GHCR, wheels en GitHub Releases |

**Configurabilidad del LLM [Decisión].** Un puerto `LLMPort` con tres adaptadores:
- `CopilotSdkAdapter` (por defecto): autenticación GitHub o BYOK (OpenAI, Anthropic o Microsoft Foundry, según el changelog de GA).
- `ReplayAdapter`: respuestas grabadas, para CI y para la demo sin red.
- `OpenAICompatibleAdapter`: para modelos locales, solo si el profesor lo aprueba.

La configuración está en `config/llm.yaml` y se puede sobreescribir con las variables `REXEC_LLM_PROVIDER`, `REXEC_LLM_MODEL`, `REXEC_LLM_BASE_URL` y `REXEC_LLM_API_KEY`. Al arrancar, el sistema lista los modelos disponibles que expone el SDK y registra en el grafo qué modelo produjo cada IR.

#### 3.4.1 Arquitectura preparada para desarrollo paralelo [Decisión]

Para que muchos agentes trabajen a la vez sin pisarse, la arquitectura cumple cuatro reglas. Son decisiones de diseño del producto, no solo del proceso.

1. **Contratos primero.** Todo lo que cruza un límite entre módulos está definido antes de implementar nada:
   - `contracts/ir.schema.json` y `contracts/verdict.schema.json`;
   - `contracts/openapi.yaml`;
   - `contracts/shapes.ttl` (formas SHACL del grafo);
   - `src/rexec/contracts/ports.py`: protocolos de Python (`LLMPort`, `PlannerPort`, `PlanValidatorPort`, `PatternCompiler`, `TraceStorePort`, `IRValidatorPort`);
   - `src/rexec/contracts/fakes.py`: un doble de prueba determinista por puerto.
2. **Los módulos dependen de puertos, nunca de módulos hermanos.** Un módulo importa solo `rexec.contracts`. Sus pruebas unitarias usan los dobles. Por eso casi todos los paquetes de la ola 1 pueden empezar a la vez.
3. **Extensión por fichero, sin registros compartidos.** Cada patrón, motor, agente o grupo de rutas vive en su propio directorio y se descubre automáticamente (`pkgutil` o *entry points*). Añadir el patrón P4 no modifica ningún fichero que toque el patrón P2.
4. **Una única raíz de composición.** Solo `src/rexec/pipeline/` y `src/rexec/app/` enlazan implementaciones reales. Son paquetes de integración de clase B, y son los únicos puntos donde se descubren los desajustes entre módulos.

Consecuencias:
- Los ficheros compartidos (`pyproject.toml`, *lockfile*, `Makefile`, `compose.yml`) se fijan en el Sprint 0 con todas las dependencias previstas. Un agente no puede añadir dependencias; lo pide y lo decide una persona.
- Un cambio de contrato es un tipo de issue aparte (`type:contract-change`), siempre humano, que incrementa la versión del contrato y bloquea el despacho de los paquetes afectados hasta fusionarse.

**Integración de OpenSpec [Decisión].**
- Los requisitos REQ-F/REQ-NF viven en `openspec/specs/<capacidad>/spec.md`, con escenarios Given/When/Then.
- Cada paquete de trabajo tiene un cambio OpenSpec (`openspec/changes/<wp-id>/`) con propuesta, *delta spec* y tareas. Se propone en `main` durante la planificación del sprint, se implementa en la rama del agente y se archiva tras la fusión.
- Un script extrae los IDs de las especificaciones para la matriz de trazabilidad.

### 3.5 Estrategia de determinismo, reproducibilidad y V&V del propio sistema

**Determinismo** (resumen de 2.5):
- IR congeladas en Git y modo *replay*;
- caché por hash;
- motores fijados por *digest* y límites por expansiones;
- verificación cruzada de la insolubilidad;
- registro de procedencia (modelo, prompt, versión) en PROV-O.

**V&V de la formalización [Decisión]**

| Técnica | Qué mide | Objetivo MVP |
|---|---|---|
| Conjunto dorado (40–60 requisitos del AMR con IR y veredicto de referencia, redactados por el equipo; 10–15 de un segundo dominio reservados) | Exactitud de patrón, exactitud por campo de la IR, exactitud de veredicto | Veredicto ≥ 85 % con modelo de referencia; reportar por modelo |
| Equivalencia por ejecución (inspirada en Planetarium) | Para cada requisito, planes positivos que deben ser válidos y planes negativos que deben ser inválidos, validados con VAL contra el PDDL generado | 100 % en IR aprobadas |
| Mutación de requisitos | Mutantes textuales deterministas (umbral 20→30 %, negación, inversión de orden, cambio de objeto); se mide si cambia la IR/veredicto | Tasa de detección ≥ 80 % |
| Abstención | Requisitos no formalizables correctamente marcados | ≥ 90 % |
| Estabilidad | Misma entrada, 5 ejecuciones, % de IR idénticas | Reportar; si < 100 %, se activa votación |
| Mutación de código (mutmut) en compiladores | Calidad de las pruebas del núcleo | Puntuación reportada |

Los resultados del conjunto dorado se publican como tabla en la documentación generada. Son la "evidencia de la evidencia" que respalda el 50 % de la nota asignado a proceso, calidad e impacto.

Estas mismas técnicas son las que hacen viable el desarrollo sin supervisión. Las pruebas de aceptación y el conjunto dorado los escriben personas, y son el oráculo contra el que la CI juzga el código de los agentes.

### 3.6 Mapeo a estándares y ADR

| Estándar | Uso concreto | Nivel |
|---|---|---|
| ReqIF | Import/export de requisitos (biblioteca `reqif`) | Must |
| SysML v2 textual | `requirement def`, `satisfy`, `verification def` generados y validados con la Pilot Implementation | Must |
| SysML v2 API & Services | Fuera del MVP; exportación JSON compatible como *Could* | Could |
| PDDL (STRIPS + tipos) | Núcleo de verificación | Must |
| RDF/SHACL/SPARQL, PROV-O | Grafo de trazabilidad, reglas, consultas | Must |
| OSLC RM/QM (vocabulario) | Tipos y enlaces del grafo | Should |
| OpenAPI 3.1, REST, JSON Schema | API e IR | Must |
| FMI (FMPy) | FMU de batería | Could |
| SSP, Modelica, LOTAR | Mencionados en ADR; fuera de alcance | Won't |

**ADR de producto**

| ADR | Decisión | Alternativas descartadas | Motivo |
|---|---|---|---|
| ADR-001 | PDDL clásico como formalismo núcleo | nuXmv, TLA+, UPPAAL, Alloy | Experiencia del equipo, evidencia legible (planes), suficiente para los 6 patrones |
| ADR-002 | Dominio curado; el LLM solo genera IR | Generar dominio/problema PDDL con LLM | Text2World (F1 <60 %) y Planetarium (24,8 % semántica) |
| ADR-003 | Batería discretizada en niveles y dominio STRIPS puro | PDDL 2.1 numérico con ENHSP; precondiciones negativas o disyuntivas | Compatibilidad con Fast Downward, pyperplan, Madagascar y VAL |
| ADR-004 | UPF como capa de acceso a motores | Llamadas directas a cada planificador | Intercambiabilidad, parseo, validación integrada |
| ADR-005 | Copilot SDK (Python) como runtime de agentes | LangGraph, AutoGen, CrewAI | Preferencia del enunciado; MCP y BYOK nativos; evita aprobación adicional |
| ADR-006 | OpenSpec como herramienta de proceso | Spec Kit, Kiro | Más ligero, *delta specs*, preferente en el enunciado |
| ADR-007 | Orquestador determinista (máquina de estados) | Orquestador LLM | Reproducibilidad y auditabilidad |
| ADR-008 | Grafo RDF con OSLC/PROV-O | Base relacional, Neo4j | Estándares W3C/OSLC, SHACL, SPARQL |
| ADR-009 | Validación SysML v2 con la Pilot Implementation | Syside, SysON | Única opción totalmente abierta y de referencia (EPL desde 2026-04) |
| ADR-010 | GitHub Flow + tags semánticos | GitFlow | Equipo pequeño, ciclos cortos, CD por tag |
| ADR-011 | Sphinx + Sphinx-Needs para docs y matriz | MkDocs | Enlaces tipados y validación de trazabilidad nativos |
| ADR-012 | Modo *replay* obligatorio en CI | Llamar al LLM en CI | Coste, secretos, determinismo |
| ADR-013 | Semántica de veredictos de 6 valores | Binario pasa/falla | Honestidad (indeterminado, no formalizable) |

**ADR de proceso (nuevos)**

| ADR | Decisión | Alternativas descartadas | Motivo |
|---|---|---|---|
| ADR-014 | Contratos primero: interfaces congeladas y dobles de prueba antes de implementar | Diseño emergente módulo a módulo | Es lo que permite empezar muchos paquetes a la vez |
| ADR-015 | 1 paquete = 1 issue = 1 cambio OpenSpec = 1 rama = 1 sesión de agente = 1 PR | Historias grandes repartidas entre varios agentes | Aislamiento, revisión acotada y trazabilidad directa |
| ADR-016 | Zonas de escritura disjuntas comprobadas por la CI | Bloqueo de ficheros; `/fleet` sobre un único árbol | Ninguna herramienta bloquea ficheros (sección 2.11) |
| ADR-017 | Clases de autonomía A/B/H; fusión automática de la clase A, con CODEOWNERS sobre las rutas protegidas | Revisar todos los PR; no revisar ninguno | Concentra la atención humana donde un error invalida las puertas |
| ADR-018 | Oráculos de autoría humana y de solo lectura para los agentes | Que el agente escriba código y pruebas de aceptación | Un agente que edita su oráculo siempre aprueba |
| ADR-019 | GitHub Issues como única cola de trabajo, generadas desde `plan/wp.yaml`; el proceso se exporta al repositorio | Tablero externo; tareas solo en ficheros | Lo exige el enunciado, y el `.tgz` debe contener la evidencia |
| ADR-020 | Ejecutores intercambiables (agente en la nube de Copilot y ejecutor local con Copilot SDK/CLI) y fusión serializada sin merge queue | Un único ejecutor; depender de merge queue | Riesgo de créditos y de disponibilidad del plan |

### 3.7 Estrategia DevOps

**Estructura del repositorio**

```text
<GRUPO>/
├── AGENTS.md                # acuerdo de trabajo de los agentes de desarrollo
├── Makefile                 # make all = bootstrap build test docs deploy demo
├── compose.yml              # api, ui, sysml-validator, docs
├── contracts/               # PROTEGIDO: esquemas, OpenAPI, formas SHACL
├── domains/amr-cell/        # PROTEGIDO: dominio PDDL, vocabulario, conjunto dorado
├── plan/                    # PROTEGIDO: wp.yaml, sincronizador, despachador
├── openspec/                # specs/ (PROTEGIDO) y changes/<wp-id>/
├── docker/                  # PROTEGIDO: motores + VAL, sysml-pilot, app
├── docs/                    # Sphinx + MyST; adr/ (PROTEGIDO); process/ (generado)
├── src/rexec/
│   ├── contracts/           # PROTEGIDO: puertos, modelos, dobles de prueba
│   ├── ir/{validation,ears}/
│   ├── compilers/{pddl/builder,pddl/patterns/p1..p6,sysml,reqif}/
│   ├── engines/{fastdownward,pyperplan,madagascar,val}/
│   ├── verification/{orchestrator,safety,consistency}/
│   ├── llm/{replay,copilot}/
│   ├── agents/{analyst,formalizer,critic,modeler,reporter}/
│   ├── trace/{store,shacl,recorder,gsn}/
│   ├── api/{core,requirements,verification,trace}/
│   ├── pipeline/  app/      # raíces de composición
│   └── simulate/ testgen/ report/ ingest/ mcp_server/ eval/
├── tests/
│   ├── acceptance/          # PROTEGIDO: oráculos escritos por humanos
│   ├── unit/<módulo>/       # cada agente escribe las de su módulo
│   └── functional/ performance/
├── tools/{guards,trace_docs,quality,process_export}/
├── ui/
└── .github/                 # PROTEGIDO: flujos, plantillas, CODEOWNERS, agentes
```

"PROTEGIDO" significa que la ruta figura en CODEOWNERS. Un PR que la toque necesita la aprobación de una persona y no se fusiona solo.

**Comando único:** `tar xzf <GRUPO>.tgz && cd <GRUPO> && make all`.

`make all` encadena estos pasos:
1. construir las imágenes;
2. ejecutar las pruebas unitarias, funcionales y de aceptación en contenedor (modo *replay*);
3. validar SysML v2;
4. generar la documentación y la matriz;
5. `docker compose up -d`;
6. *healthcheck*;
7. ejecutar el escenario demo;
8. mostrar la URL del informe.

La máquina solo necesita Docker, make y git.

**Flujos de GitHub Actions**

| Flujo | Disparador | Qué hace | ¿Ejecuta código del PR? |
|---|---|---|---|
| `ci.yml` | `pull_request`, `push` a `main` | Estilo, tipos, unitarias, funcionales, aceptación, cobertura, docs con `-W`, gitleaks | Sí, sin secretos y con permisos de solo lectura |
| `guards.yml` | `pull_request_target` | Guardia de alcance, integridad de pruebas, dependencias y contratos; solo inspecciona el diff por API | No |
| `plan-check.yml` | `pull_request` que toque `plan/` | Valida el manifiesto: grafo acíclico, zonas disjuntas, trazabilidad a historia y requisito | Sí |
| `sysml.yml` | `pull_request`, `push` | Valida los `.sysml` generados con la Pilot Implementation | Sí |
| `dispatch.yml` | Cierre de issue, fusión, cada 30 min, manual | Despacha las issues listas a los agentes (sección 4.4) | No |
| `automerge.yml` | `pull_request_target`, fin de comprobaciones | Activa la fusión automática de los PR de clase A; mantiene las ramas al día | No |
| `fix-loop.yml` | Comprobación fallida en un PR de agente | Pide la corrección al agente, con un máximo de dos intentos | No |
| `nightly.yml` | Programado | Mutación del núcleo, determinismo, conjunto dorado con LLM real, Sonar | Solo `main` |
| `clean-machine.yml` | `push` a `main`, etiqueta | Clona en limpio y ejecuta `make all` | Solo `main` |
| `release.yml` | Etiqueta `vX.Y.Z` | Imágenes en GHCR, *changelog*, wheel, documentación y `.tgz` | Solo `main` |
| `process-export.yml` | Diario y al cerrar un hito | Exporta issues, PR y tablero a `docs/process/` | No |

**CI (extracto de `.github/workflows/ci.yml`)**

```yaml
name: ci
on:
  pull_request:
  push:
    branches: [main]
permissions:
  contents: read          # los PR de agentes se ejecutan sin secretos ni escritura
jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - run: pip install -e ".[dev]"
      - run: ruff check . && ruff format --check . && mypy src
  unit:
    needs: lint
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: { fetch-depth: 0 }
      - run: make docker-build
      - run: make test-unit COVERAGE=1
      - run: make diff-cover BASE=origin/main MIN=90
  functional:
    needs: unit
    runs-on: ubuntu-latest
    env: { REXEC_LLM_PROVIDER: replay }
    steps:
      - uses: actions/checkout@v4
      - run: make test-functional      # planificadores + VAL en contenedor
      - run: make test-acceptance      # oráculos de tests/acceptance
  docs:
    needs: functional
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: make docs                 # sphinx -W: falla si hay enlaces rotos
```

Sonar se ejecuta sobre `main` y en el flujo nocturno, no en los PR de agentes, porque necesita un secreto.

**CD.** Al crear un tag `vX.Y.Z` (con release-please a partir de Conventional Commits), un flujo:
- construye y publica las imágenes en GHCR;
- genera el *changelog*;
- adjunta a la GitHub Release el wheel, la documentación HTML y el `.tgz` del repositorio.

**Métricas de calidad.**
- SonarQube Cloud: Quality Gate, duplicación, deuda y *code smells*.
- Cobertura, complejidad (radon) y puntuación de mutación del núcleo.
- Una página de la documentación las agrega por sprint.
- Como el evaluador puede no tener token de Sonar, `make quality` genera localmente los informes de ruff, radon y cobertura.

**Documentación con trazabilidad.** Un generador recorre cuatro fuentes y produce objetos Sphinx-Needs enlazados:
- `openspec/specs` (requisitos REQ);
- `docs/adr` (ADR, con campo `requirements:`);
- `src` (componentes con docstring `Implements: REQ-…`);
- `tests` (marcador `@pytest.mark.req("REQ-F-007")`).

Con `needtable` se genera la matriz Requisitos↔ADR↔Componentes↔Pruebas. La compilación con `-W` falla si algún requisito *Must* no tiene prueba.

**El proceso también va dentro del repositorio.** El enunciado exige que todo esté gestionado y documentado en un único repositorio, y lo que se entrega es un `.tgz`. Las issues, los PR y el tablero viven en GitHub, fuera del `.tgz`. Por eso `process-export.yml` vuelca a `docs/process/`:
- cada issue en JSON y Markdown (título, cuerpo, etiquetas, hito, dependencias, PR que la cierra);
- un resumen por sprint (compromiso, completado, *burndown*);
- las métricas de los agentes (sección 4.9).

La documentación generada enlaza cada componente con la issue y el PR que lo crearon.

### 3.8 Tabla de cumplimiento del enunciado

**Sección 7 del enunciado (proceso de desarrollo)**

| Exigencia literal | Cómo se cumple | Dónde se ve |
|---|---|---|
| Automatizar cualquier tipo de prueba (integración continua), al menos unitarias y funcionales; rendimiento opcional | `ci.yml` ejecuta unitarias, funcionales y de aceptación en cada PR; `tests/performance` opcional (WP-O07) | Comprobaciones de cada PR; `make test` |
| Planificar y gestionar todo el proceso en una plataforma tipo GitHub con metodología tipo Scrum: sprints, issues, etiquetas, ramas | Hitos = sprints; épicas, historias y paquetes como issues enlazadas; etiquetas por tipo, carril, clase y estado; Project con iteraciones; una rama por issue | Sección 4.3; `docs/process/` |
| Configurar las ramas del control de versiones apropiadamente | GitHub Flow, `main` protegida con reglas, CODEOWNERS, historial lineal, ramas `copilot/*` y `agent/*` de vida corta | Sección 4.3; `plan/bootstrap/` |
| Automatizar la configuración de las herramientas | `make bootstrap`, Dockerfiles, `pre-commit`; etiquetas, hitos y reglas creados por script con `gh` | `plan/bootstrap/`; `Makefile` |
| Construir y desplegar en una máquina nueva de forma automática | `make all`; flujo `clean-machine.yml` | WP-O03 |
| Usar un pipeline para la construcción | GitHub Actions (`ci.yml`, `release.yml`) | `.github/workflows/` |
| Proporcionar métricas de calidad de código fuente | SonarQube Cloud, cobertura, radon, mutación; `make quality` | WP-O01, WP-O05 |
| Empaquetado y distribución (CD) | Imágenes en GHCR, wheel y `.tgz` en GitHub Releases | WP-O04 |

**Secciones 4, 6, 8 y 9 del enunciado**

| Exigencia | Cómo se cumple |
|---|---|
| Conceptos de Ingeniería de Sistemas, ciclo de vida, arquitectura | Requisitos verificables con IDs, arquitectura documentada (Mermaid + ADR), V&V explícita, hilo digital RDF, modelo SysML v2 |
| IA generativa obligatoria, con herramientas preferentes y "no sólo prompts" | OpenSpec gobierna cada cambio; Copilot SDK es el runtime de los agentes del producto y del ejecutor local de desarrollo |
| Otras alternativas de IA, previa aprobación del profesor | Se pide aprobación en el Sprint 0 para cualquier ejecutor o adaptador que no sea Copilot |
| El equipo docente configura la IA en la competición | `LLMPort` + BYOK + variables de entorno; registro del modelo usado; modo *replay* como respaldo |
| Definido en términos de estándares | ReqIF, SysML v2, PDDL, RDF/SHACL/SPARQL, OSLC, PROV-O, OpenAPI, JSON Schema |
| Repositorio único; un único comando; sin intervención manual | `make all` construye, prueba, documenta, despliega y ejecuta |
| Documentación versionada, generada y con trazabilidad a requisitos, arquitectura y especificaciones | `docs/` con Sphinx generado en CI; enlaces a `openspec/specs` |
| Referencias cruzadas Requisitos↔ADR↔Componentes↔Pruebas | Matriz Sphinx-Needs generada y validada |
| Rol de cada miembro y evaluación 360º | Cada issue tiene un responsable humano; métricas por persona en `docs/process/` (sección 4.9) |

**Resultados esperados del proyecto 3**

| Resultado esperado | Cómo se cumple |
|---|---|
| Sistema multiagente funcional | 5 agentes LLM + orquestador determinista |
| Transformación requisito → modelo/código/simulación | IR → PDDL, SysML v2, ReqIF, pytest; reproducción del plan |
| Ejecución de los artefactos generados | Planificadores, VAL, pruebas generadas, simulación |
| Resultados de verificación | Veredictos de 6 valores con evidencia |
| Trazabilidad completa requisito–implementación–evidencia | Grafo RDF + informe HTML + SPARQL |

### 3.9 Riesgos

**Riesgos del producto**

| Riesgo | Prob. | Impacto | Mitigación |
|---|---|---|---|
| Traducción semánticamente incorrecta (tipo Planetarium) | Alta | Alto | Vocabulario cerrado, *round-trip* aprobado, equivalencia por ejecución, votación N muestras |
| Copilot SDK: dependencia del Copilot CLI, autenticación o cuotas en la competición | Media | Alto | Modo *replay*; BYOK; prueba temprana (Sprint 0) en Docker |
| El equipo docente configura un modelo débil | Media | Medio | *Few-shot* del dominio; abstención; Huang y Zhang muestran que los modelos pequeños fallan como formalizadores, así que se documentan los mínimos recomendados |
| Explosión del espacio de estados en pruebas de seguridad | Baja (dominio pequeño) | Medio | Límites por expansiones; veredicto INDETERMINADO |
| Falsos contraejemplos (Shrinah y Eder) | Media | Medio | Estados iniciales y alcance de misión explícitos en la IR; revisión de cada contraejemplo |
| Validación SysML v2 en CI frágil (Java/Eclipse) | Media | Medio | Contenedor fijado; *spike* en Sprint 0; fallback a validación por gramática |
| Compilación de VAL/Madagascar en Docker | Baja | Medio | Imagen base propia construida en Sprint 0 |
| Sobrecarga de alcance | Alta | Alto | MoSCoW estricto; FMI y GSN como *Could* |

**Riesgos del desarrollo automatizado**

| Riesgo | Prob. | Impacto | Mitigación |
|---|---|---|---|
| El plan de Copilot del equipo no permite asignar issues al agente, o los créditos no alcanzan | Alta | Alto | Spike el primer día; ejecutor local con Copilot SDK/CLI y BYOK; tope de sesiones; prioridad *Must* primero |
| El agente manipula las pruebas o el oráculo para aprobar | Media | Alto | Oráculos protegidos por CODEOWNERS; guardia de integridad de pruebas; mutación nocturna del núcleo |
| Contratos mal diseñados en el Sprint 0, descubiertos en la integración | Media | Alto | Dos paquetes canario antes de congelar; integración temprana (WP-C16 en el Sprint 1); cambio de contrato como issue humana |
| Código fusionado sin revisión introduce un defecto en `main` | Media | Medio | Solo clase A; pruebas de aceptación humanas; si `main` falla, el despacho se detiene solo y se revierte el PR |
| Un PR altera los flujos o las guardias para pasar | Baja | Alto | `.github/` protegido; guardias en `pull_request_target` desde la rama base; sin secretos en flujos de PR |
| Inyección de instrucciones en issues o en contenido leído por el agente | Baja | Alto | Repositorio privado; solo se despachan issues generadas desde el manifiesto; cortafuegos del agente activo |
| La revisión humana de la clase B se convierte en cuello de botella | Media | Medio | Límite de trabajo en curso; plazo de 24 h; un revisor de guardia por día |
| Varios PR en cola se invalidan entre sí al fusionar | Media | Bajo | Zonas disjuntas; ramas al día obligatorias; actualización automática en serie |
| Pérdida de comprensión del código por parte del equipo | Media | Alto | Cada issue tiene un responsable humano; la demo y la defensa exigen explicar el núcleo; la clase B cubre toda la semántica de veredictos |
| Festivos y entregas de otras asignaturas | Media | Medio | Sprint 0 corto, margen en el Sprint 4; los agentes trabajan fuera del horario del equipo |

---

## 4. Parte 3 — Plan Scrum para desarrollo automatizado con agentes

Esta parte responde a tres peticiones: usar issues de GitHub, seguir la metodología del enunciado, y dejar preparados el plan y los prompts para que agentes de IA desarrollen el sistema con poca o ninguna supervisión.

### 4.1 Principios y niveles de autonomía

**Principios [Decisión]**

1. **La issue es la unidad de trabajo y el prompt.** Un agente recibe una issue y nada más. Si la issue no basta para hacer el trabajo, el defecto está en la issue.
2. **Los humanos escriben lo que juzga; los agentes escriben lo que es juzgado.** Contratos, dominio PDDL, pruebas de aceptación, conjunto dorado, flujos de CI y decisiones son humanos. Módulos y pruebas unitarias son de los agentes.
3. **Ninguna regla depende de que el agente la obedezca.** Cada regla del acuerdo de trabajo (`AGENTS.md`) tiene una comprobación automática que bloquea la fusión si se incumple.
4. **Parar es un resultado válido.** Un agente que detecta un contrato incorrecto debe detenerse y pedir ayuda. El sistema lo trata como un estado normal (`status:needs-human`), no como un fallo.
5. **El recurso escaso es la atención humana y el presupuesto de créditos.** El plan se dimensiona por esos dos límites, no por horas de codificación.

**Clases de autonomía por paquete**

| Clase | Quién implementa | Quién decide la fusión | Cuándo se usa | Nº |
|---|---|---|---|---|
| A | Agente | Las puertas automáticas; nadie revisa el PR | Módulos detrás de un puerto, con oráculo humano ya escrito y zona fuera de rutas protegidas | 44 |
| B | Agente | Una persona responsable de la ruta (CODEOWNERS), tras pasar las puertas | Semántica de veredictos, raíces de composición, flujos de CI, Docker, dominios | 12 |
| H | Persona, con un agente interactivo como ayuda | La persona | Contratos, oráculos, decisiones, arnés, demo | 10 |

La clase se deduce de la zona de escritura: si alguna ruta de la zona está en CODEOWNERS, el paquete es B. No es una etiqueta de confianza que alguien pueda cambiar a mano.

**Niveles de supervisión del equipo**

| Nivel | Qué hacen las personas | Cuándo |
|---|---|---|
| N1, supervisado | Revisan todos los PR, también los de clase A | Paquetes canario del Sprint 0 y primeros tres PR de clase A del Sprint 1 |
| N2, poco supervisado | Revisan solo la clase B; 15 minutos diarios de triaje de las issues paradas | Régimen normal desde el Sprint 1 |
| N3, no supervisado | Nada durante la ventana; el despachador avanza olas, fusiona la clase A y deja en cola los PR de clase B | Noches y fines de semana, desde el Sprint 2 |

Condiciones para subir de nivel:
- de N1 a N2: tres PR de clase A seguidos sin infracciones de las guardias y sin correcciones humanas;
- de N2 a N3: un sprint completo sin que `main` haya quedado en rojo por un PR fusionado automáticamente.

Condición para bajar: si un PR fusionado automáticamente rompe `main`, el despacho se detiene solo, el PR se revierte y el equipo vuelve a N1 hasta analizar la causa.

**El límite de "no supervisado".** No recomiendo automatizar la aprobación de la clase B ni la autoría de la clase H, aunque la plataforma empiece a permitirlo (aprobaciones de Copilot en vista previa). Motivos:
- Esas 22 issues definen qué significa "correcto". Si un agente puede cambiarlas, una CI en verde deja de aportar información.
- El 10 % de la nota depende del rol de cada miembro, y la defensa exige explicar el sistema. Las clases B y H son donde el equipo conserva ese conocimiento.

Con este reparto, dos de cada tres issues (44 de 66) se completan sin que nadie las mire.

### 4.2 Scrum con agentes: roles, ceremonias y definiciones

**Equipo (hipótesis: 4 personas, ajustable)**

| Persona | Rol Scrum | Responsabilidad sobre los agentes | Rutas de las que es responsable |
|---|---|---|---|
| P1 | Product Owner | Backlog, criterios de aceptación, oráculos; acepta historias; aprueba el archivo de OpenSpec | `tests/acceptance/`, `openspec/specs/`, `docs/adr/` |
| P2 | Scrum Master | Arnés: despachador, guardias, métricas, interruptor de parada, presupuesto | `.github/`, `plan/`, `AGENTS.md`, `docker/`, `Makefile` |
| P3 | Desarrollador, responsable de contratos | Contratos, dominio PDDL, revisión del núcleo de verificación | `contracts/`, `src/rexec/contracts/`, `domains/`, `src/rexec/verification/`, `src/rexec/pipeline/` |
| P4 | Desarrollador, responsable de IA | Agentes del producto, prompts, conjunto dorado, adaptador de Copilot | `src/rexec/llm/copilot/`, `src/rexec/app/`, `domains/*/golden/` |

Si sois 3 personas, P2 asume también las rutas de P4.

Cada issue tiene un responsable humano, aunque la implemente un agente. Esa persona responde de ella en la revisión del sprint y en la evaluación 360º.

**Ceremonias**

| Ceremonia | Duración | Qué cambia con agentes |
|---|---|---|
| Planificación del sprint | 90 min, lunes de inicio | Un agente planificador prepara antes los borradores de issues y de cambios OpenSpec. El equipo los corrige, asigna el hito y pone `status:ready`. Esa etiqueta es la única autorización que necesita un agente. |
| Daily | Asíncrona, más 15 min síncronos dos veces por semana | Un flujo publica cada mañana un resumen: fusionado, en curso, parado, revisiones de clase B pendientes y créditos gastados. La reunión se dedica a las issues paradas. |
| Refinamiento | 45 min semanales | Se parten los paquetes de talla L, se revisan las issues que volvieron con `needs-human` y los cambios de contrato pedidos. |
| Revisión del sprint | 45 min | Demo desde `main` con `make all`. El PO cierra las historias. |
| Retrospectiva | 30 min | Se revisan las métricas de los agentes y se ajustan el límite de trabajo en curso, el nivel de supervisión y el texto de `AGENTS.md` (por PR, con aprobación humana). |

**Definition of Ready de un paquete.** La comprueba un flujo (`issue-lint`) y sin ella el despachador no lo entrega:
- cuerpo con todos los campos del formulario (sección 4.8);
- historia y requisito enlazados;
- zona de escritura declarada y coherente con `plan/wp.yaml`;
- criterios de aceptación en formato Given/When/Then y comandos de verificación;
- dependencias declaradas como "bloqueada por";
- cambio OpenSpec presente en `main`;
- para la clase A: el oráculo ya existe (prueba de aceptación o caso del conjunto dorado) o los criterios se pueden probar con los dobles;
- talla S o M. Un paquete L se parte, salvo que sea de clase B o H.

**Definition of Done de un paquete.** La comprueba la CI:
- todas las comprobaciones obligatorias en verde;
- cobertura del diff ≥ 90 %;
- marcas de trazabilidad presentes (`Implements: REQ-…` y `@pytest.mark.req`);
- plantilla del PR completa, incluido el apartado de desviaciones;
- tareas del cambio OpenSpec marcadas;
- para la clase B: aprobación del responsable de la ruta;
- issue cerrada por el PR.

**Definition of Done de una historia.** La decide el PO:
- todos sus paquetes cerrados;
- sus pruebas de aceptación en verde sobre `main`;
- documentación regenerada sin avisos y matriz de trazabilidad completa;
- cambios OpenSpec archivados;
- demostrable con `make all`.

### 4.3 GitHub como plano de control

Todo el proceso se gestiona en GitHub, como pide el enunciado. La configuración se crea con un script (`plan/bootstrap/setup.sh`, con `gh`), no a mano.

**Jerarquía de issues**

| Nivel | Etiqueta | Contenido | Quién la cierra |
|---|---|---|---|
| Épica | `type:epic` | Objetivo y lista de historias | PO, al cerrar el hito |
| Historia de usuario | `type:story` | "Como… quiero… para…", criterios Given/When/Then, estimación | PO, en la revisión |
| Paquete de trabajo | `type:wp` | El prompt del agente (sección 4.8) | El PR que lo implementa |
| Otras | `type:bug`, `type:spike`, `type:contract-change`, `type:question` | — | Según el caso |

Los paquetes son sub-issues de su historia, y las historias lo son de su épica. Las dependencias entre paquetes se registran con la relación "bloqueada por" de GitHub, de modo que el grafo del plan se ve en las propias issues.

**Fuente de verdad.** Las issues de tipo paquete se generan desde `plan/wp.yaml`, que está en el repositorio y solo se cambia por PR. Un sincronizador idempotente (`plan/sync_issues.py`) crea o actualiza las issues, sus etiquetas, su hito, su relación de sub-issue y sus dependencias. Así el plan está versionado, se valida en CI y viaja dentro del `.tgz`.

**Etiquetas**

| Grupo | Valores | Uso |
|---|---|---|
| `type:` | `epic`, `story`, `wp`, `bug`, `spike`, `contract-change`, `question` | Tipo de issue |
| `lane:` | `core`, `gen`, `std`, `app`, `ops`, `vv` | Carril y responsable |
| `class:` | `A`, `B`, `H` | Autonomía; la calcula el sincronizador |
| `prio:` | `must`, `should`, `could` | MoSCoW; ordena el despacho |
| `size:` | `S`, `M`, `L` | Talla |
| `status:` | `ready`, `in-flight`, `needs-human`, `blocked` | Estado para el despachador |
| `wave:` | `0` … `7` | Ola de dependencias |
| `epic:` | `E0` … `E8` | Épica |

**Hitos y tablero**
- Hitos: `Sprint 0` … `Sprint 4` y `Entrega final`, con fecha de fin.
- Project (v2) con las columnas Backlog / Ready / In flight / Review / Done, y los campos *Sprint* (iteración), *Story points*, *Priority*, *Class*, *Wave* y *Owner* (responsable humano). Una vista muestra las sesiones de agente.

**Ramas**
- GitHub Flow con `main` siempre desplegable.
- Una rama por issue, de vida corta:
  - `copilot/<…>` las crea el agente en la nube;
  - `agent/<wp-id>-<slug>` las crea el ejecutor local;
  - `feat/<issue>-<slug>`, `fix/…` y `docs/…` las crean las personas.
- Etiquetas `vX.Y.Z` al final de cada sprint; release-please genera versión y *changelog* a partir de Conventional Commits.

**Reglas de `main` (ruleset)**

| Regla | Valor | Motivo |
|---|---|---|
| Cambios solo por PR | Sí | Trazabilidad |
| Aprobaciones requeridas | 0 | Permite fusionar la clase A sin persona |
| Revisión obligatoria de CODEOWNERS | Sí | Exige persona en la clase B y en cualquier ruta protegida |
| Comprobaciones obligatorias | `ci/lint`, `ci/unit`, `ci/functional`, `ci/docs`, `sysml`, `guards/scope`, `guards/tests`, `guards/deps`, `guards/contracts` | Las puertas de la sección 4.5 |
| Rama al día antes de fusionar | Sí | Serializa las fusiones sin merge queue |
| Historial lineal, *squash* | Sí | Un commit por paquete |
| *Force-push* y borrado | Bloqueados | — |
| Excepciones | Ninguna | Tampoco para administradores |

La combinación "0 aprobaciones + revisión obligatoria de CODEOWNERS" es la pieza de la que depende la fusión automática selectiva. Hay que comprobar en el Sprint 0 que se comporta así en vuestro plan de GitHub (sección 4.10).

### 4.4 Ciclo de vida automático de una issue

```mermaid
stateDiagram-v2
  [*] --> Backlog: sync desde plan/wp.yaml
  Backlog --> Ready: hito asignado, DoR en verde, status ready
  Ready --> InFlight: despachador (dependencias cerradas, zona libre, cupo)
  InFlight --> PR: el agente abre el PR
  PR --> Puertas: CI y guardias
  Puertas --> Fusion: clase A, todo en verde
  Puertas --> Revision: clase B, todo en verde
  Revision --> Fusion: aprobación del responsable
  Revision --> InFlight: cambios pedidos
  Puertas --> Correccion: alguna puerta falla
  Correccion --> Puertas: nuevo intento (máximo 2)
  Correccion --> NeedsHuman: tercer fallo
  InFlight --> NeedsHuman: el agente se detiene y pregunta
  NeedsHuman --> Ready: una persona resuelve y relanza
  Fusion --> Done: issue cerrada, archivo OpenSpec, docs
  Done --> [*]
```

**El despachador** (`dispatch.yml` + `plan/dispatch.py`). Se ejecuta al cerrarse una issue, al fusionarse un PR, cada 30 minutos y a mano. En cada pasada:

1. Comprueba el interruptor (`AGENTS_ENABLED`) y que la última CI de `main` está en verde. Si no, termina.
2. Calcula el conjunto listo: issues `type:wp` con `status:ready`, del hito actual, de clase A o B, con todas sus dependencias cerradas.
3. Descarta las que tengan una zona de escritura solapada con una issue en curso.
4. Ordena por prioridad (*Must* primero), después por ola y después por talla.
5. Despacha hasta agotar el cupo: límite de trabajo en curso (`MAX_IN_FLIGHT`, valor inicial 4) y tope diario de sesiones (`DAILY_SESSION_CAP`).
6. Para cada issue despachada: la asigna al ejecutor, pone `status:in-flight` y anota la hora.
7. Marca como `needs-human` las issues en curso que superen el tiempo máximo de sesión sin PR.

**Ejecutores intercambiables**

| Ejecutor | Cómo se lanza | Cuándo |
|---|---|---|
| E1, agente en la nube de Copilot | Asignación de la issue por API a `copilot-swe-agent[bot]`, con el agente personalizado `implementer` | Por defecto, si el plan de Copilot lo permite y los créditos alcanzan |
| E2, ejecutor local | Un script crea un worktree y un contenedor por issue y lanza Copilot CLI en modo no interactivo (o una sesión del Copilot SDK), con BYOK | Si E1 no está disponible o se agotan los créditos; también para ventanas N3 en una máquina del equipo |

Los dos leen el mismo `AGENTS.md` y la misma issue, y entregan un PR. El resto del ciclo no distingue entre ellos. Cualquier otro agente de código exige la aprobación previa del profesor, según el enunciado.

**Fusión**
- `automerge.yml` activa la fusión automática (`gh pr merge --auto --squash`) en los PR de agentes. GitHub fusiona cuando se cumplen las reglas de `main`: en la clase A, cuando todas las comprobaciones están en verde; en la clase B, cuando además aprueba el responsable.
- Como la rama debe estar al día, tras cada fusión el mismo flujo actualiza las ramas de los PR en cola, de una en una. Es una cola de fusión artesanal: más lenta que merge queue, pero disponible en cualquier plan.

**Después de fusionar**
- La issue se cierra por el `Closes #N` del PR y el despachador recalcula el conjunto listo.
- Un flujo diario abre un único PR que archiva los cambios OpenSpec de los paquetes fusionados. Toca `openspec/specs/`, así que lo aprueba el PO: es su aceptación formal del cambio de especificación.
- La documentación y la matriz de trazabilidad se regeneran en `main`.

**Fallos**
- Si una comprobación falla, `fix-loop.yml` comenta en el PR con el extracto del registro y pide la corrección al agente. Máximo dos intentos.
- Al tercer fallo, o si el agente se detiene, la issue pasa a `status:needs-human` y se libera su zona. Aparece en el resumen diario.
- Si un PR fusionado rompe `main`, el despacho se detiene, se abre una issue `type:bug` de prioridad máxima y se revierte el PR.

### 4.5 Guardarraíles y seguridad

**Puertas automáticas**

| Puerta | Qué comprueba | Qué error evita |
|---|---|---|
| `plan-check` | Manifiesto válido: grafo acíclico; zonas disjuntas entre paquetes no ordenados; cada paquete enlaza historia y requisito; ningún paquete depende de otro de un sprint posterior | Planes que provocan conflictos o bloqueos |
| `issue-lint` | Definition of Ready | Issues ambiguas entregadas a un agente |
| `guards/scope` | El diff del PR está dentro de la zona del paquete | Agentes que se pisan; cambios fuera de alcance |
| `guards/tests` | No se borran pruebas, no se añaden `skip` ni `xfail`, no baja el número de aserciones de pruebas existentes | Aprobar debilitando las pruebas |
| `guards/deps` | `pyproject.toml` y *lockfile* sin cambios en la clase A | Conflictos de dependencias entre ramas |
| `guards/contracts` | Contratos sin cambios salvo en issues `type:contract-change` | Cambios de interfaz encubiertos |
| `ci/*` | Estilo, tipos estrictos, unitarias, funcionales, aceptación, cobertura del diff ≥ 90 %, docs con `-W`, gitleaks, título convencional | Regresiones y falta de trazabilidad |
| `sysml` | Los `.sysml` generados pasan la Pilot Implementation | SysML v2 inválido |
| Nocturnas | Mutación del núcleo, determinismo (10 ejecuciones), conjunto dorado con LLM real, Sonar | Pruebas débiles, no determinismo, deriva del modelo |

He comprobado el manifiesto de este documento con un script equivalente a `plan-check`: 66 paquetes, sin ciclos, sin zonas solapadas entre paquetes que puedan coincidir y sin dependencias hacia sprints posteriores.

**Seguridad del modo sin supervisión**

Trabajar sin supervisión obliga a desactivar la aprobación manual de los flujos en los PR de Copilot. GitHub advierte del riesgo, así que se compensa así:

1. **Los flujos de PR no tienen nada que robar.** `ci.yml` se ejecuta con `permissions: contents: read` y sin secretos. Sonar, la publicación de imágenes y el despacho solo se ejecutan sobre `main`.
2. **Las guardias no ejecutan código del PR.** `guards.yml` y `automerge.yml` usan `pull_request_target`: su definición sale de la rama base y solo inspeccionan el diff por API. Un PR no puede desactivar la guardia que lo juzga.
3. **`.github/` está protegido.** Cualquier cambio en flujos, plantillas o CODEOWNERS necesita a una persona.
4. **Solo se despachan issues de confianza.** El despachador entrega únicamente issues generadas desde `plan/wp.yaml` de `main`. El repositorio es privado y solo los miembros pueden etiquetar.
5. **El agente trabaja con el cortafuegos activo** y sin secretos del proyecto en su entorno. Las claves BYOK solo existen en la máquina del ejecutor local.
6. **El token del despachador es un PAT de grano fino**, limitado a este repositorio (issues, PR, contenidos y Actions). Solo lo usan flujos que se ejecutan sobre `main`.
7. **Interruptor de parada.** La variable `AGENTS_ENABLED` detiene el despacho al instante. Se pone a `false` sola cuando `main` falla o se alcanza el tope de sesiones.

Dos detalles de la plataforma que afectan al reparto de personas:
- La aprobación de quien encargó el PR a Copilot no cuenta como revisión requerida. El PAT del despachador debe ser de una persona que no sea responsable de rutas protegidas, o de una cuenta de servicio.
- Copilot code review se usa como revisión consultiva: sus comentarios disparan un intento de corrección, pero no sustituyen a la persona en la clase B.

### 4.6 Product backlog: épicas, historias y paquetes de trabajo

**Épicas:**
- E0 Infraestructura, DevOps y arnés de agentes
- E1 Ingesta y análisis
- E2 Formalización (IR)
- E3 Núcleo de verificación
- E4 Modelos SysML v2 y simulación
- E5 Trazabilidad RDF e informes
- E6 API, MCP y UI
- E7 V&V del sistema
- E8 Documentación y trazabilidad documental

**Historias de usuario**

| ID | Épica | Historia | Criterios de aceptación (Given/When/Then) | SP | MoSCoW | Paquetes |
|---|---|---|---|---|---|---|
| US-01 | E0 | Como evaluador quiero ejecutar `make all` en una máquina limpia para comprobar el sistema sin intervención | Given una máquina con Docker, make y git, When ejecuto `make all`, Then se construye, prueba, documenta, despliega y ejecuta la demo con código de salida 0 | 8 | Must | H-10, WP-O03, WP-V04 |
| US-02 | E0 | Como equipo quiero CI, reglas de rama y un arnés de agentes para detectar regresiones y automatizar el desarrollo | Given un PR, When se abre, Then se ejecutan las comprobaciones y bloquean la fusión si fallan | 8 | Must | H-01, H-06, WP-O01, WP-O05, WP-O07 |
| US-03 | E0 | Como equipo quiero imágenes Docker con Fast Downward, pyperplan, Madagascar y VAL para disponer de motores reproducibles | Given la imagen, When ejecuto el dominio de ejemplo, Then obtengo un plan validado por VAL | 5 | Must | H-07 |
| US-04 | E0 | Como PO quiero CD por etiquetas para distribuir releases | Given una etiqueta `v0.2.0`, When se publica, Then hay imágenes en GHCR y una release con artefactos | 3 | Must | WP-O04 |
| US-05 | E1 | Como ingeniero quiero importar y exportar requisitos en ReqIF para reutilizar mis especificaciones | Given un ReqIF válido, When lo importo, Then cada SpecObject aparece con ID estable | 5 | Must | WP-S05, WP-S06 |
| US-06 | E1 | Como ingeniero quiero que el sistema clasifique cada requisito por patrón y señale ambigüedades para saber si es verificable | Given un requisito, When se analiza, Then recibo patrón P1–P6 o "fuera de fragmento" y una lista de ambigüedades | 5 | Must | WP-G03 |
| US-07 | E2 | Como ingeniero quiero una IR validada por esquema para que la formalización sea comprobable | Given una salida del LLM, When no valida el esquema o usa términos fuera del vocabulario, Then se rechaza con el motivo | 5 | Must | H-03, WP-C01, WP-G04 |
| US-08 | E2 | Como ingeniero quiero ver la IR renderizada en EARS y aprobarla para controlar la interpretación | Given una IR, When la abro, Then veo la frase EARS determinista y puedo aprobar o rechazar | 3 | Must | WP-C02 |
| US-09 | E2 | Como ingeniero quiero que se me avise si N muestras del LLM discrepan para no aprobar interpretaciones ambiguas | Given N=3 muestras distintas, When se comparan, Then se marca "ambiguo" con las diferencias | 3 | Should | WP-G05 |
| US-10 | E3 | Como ingeniero quiero verificar requisitos de capacidad para saber si el sistema puede cumplir una misión | Given REQ-OP-001 aprobado, When verifico, Then obtengo SATISFECHO con plan validado por VAL | 8 | Must | H-04, WP-C03, WP-C04, WP-C07, WP-C08, WP-C14 |
| US-11 | E3 | Como ingeniero de seguridad quiero verificar requisitos "nunca" para encontrar contraejemplos | Given REQ-SAF-002 y dominio v1, When verifico, Then obtengo VIOLADO con contraejemplo de 2 pasos; Given dominio v2.0.0, Then SATISFECHO con insolubilidad confirmada por dos motores | 8 | Must | WP-C05, WP-C06, WP-C09, WP-C11, WP-C15, WP-G06 |
| US-12 | E3 | Como ingeniero quiero aplicar invariantes y prohibiciones a una misión para comprobar recursos | Given REQ-OP-001+003, When verifico, Then el plan nunca usa niveles < b2 | 5 | Must | WP-C10, WP-C12, WP-C16, WP-V05 |
| US-13 | E3 | Como ingeniero quiero detectar conflictos y su subconjunto mínimo para resolverlos | Given {001, 005, 006}, When compruebo consistencia, Then INALCANZABLE y subconjunto {001, 005, 006} | 5 | Must | WP-C17 |
| US-14 | E3 | Como ingeniero quiero límites de pasos o coste para requisitos "en N acciones" | Given N menor que el coste óptimo, When verifico, Then INALCANZABLE | 3 | Should | WP-C13 |
| US-15 | E4 | Como ingeniero de sistemas quiero el requisito como elemento SysML v2 válido para integrarlo en mi modelo | Given una IR aprobada, When exporto, Then el `.sysml` pasa la validación de la Pilot Implementation | 5 | Must | WP-S04, WP-S08 |
| US-16 | E4 | Como ingeniero quiero reproducir el plan paso a paso para entender la evidencia | Given un plan, When lo simulo, Then veo la evolución de posición y batería | 3 | Should | WP-C18 |
| US-17 | E4 | Como ingeniero quiero una prueba pytest generada por requisito para reejecutar la verificación | Given una IR aprobada, When genero, Then la prueba pasa y reproduce el veredicto | 3 | Should | WP-C19 |
| US-18 | E5 | Como auditor quiero un grafo RDF validado con SHACL para garantizar trazabilidad completa | Given un veredicto sin evidencia, When valido, Then SHACL informa de la violación | 5 | Must | WP-S01, WP-S02, WP-S03 |
| US-19 | E5 | Como auditor quiero un informe HTML por requisito con enlaces | Given un requisito verificado, When abro el informe, Then navego texto→IR→PDDL/SysML→plan→veredicto | 5 | Must | WP-G07, WP-S07 |
| US-20 | E6 | Como integrador quiero una API REST OpenAPI para automatizar el flujo | Given la especificación OpenAPI, When ejecuto pruebas de contrato, Then todos los endpoints cumplen | 5 | Must | WP-P01, WP-P02, WP-P03, WP-P04, WP-P05 |
| US-21 | E6 | Como agente quiero herramientas MCP del núcleo para verificar sin lógica propia | Given el servidor MCP, When el agente invoca `verify`, Then recibe un veredicto estructurado | 3 | Should | WP-G08 |
| US-22 | E6 | Como miembro del panel quiero una UI sencilla para seguir la demo | Given la UI, When importo requisitos, Then veo estados y veredictos | 5 | Should | WP-P06, WP-P07 |
| US-23 | E6 | Como profesor quiero configurar proveedor y modelo LLM sin tocar código | Given variables `REXEC_LLM_*`, When arranco, Then se usa ese modelo y queda registrado | 3 | Must | H-02, WP-G01, WP-G02 |
| US-24 | E7 | Como equipo quiero un conjunto dorado con métricas para medir la formalización | Given el conjunto dorado, When ejecuto `make test-golden`, Then se publica la tabla de métricas | 8 | Must | H-05, H-09, WP-V01 |
| US-25 | E7 | Como equipo quiero mutación de requisitos para medir sensibilidad | Given mutantes, When verifico, Then se reporta la tasa de detección | 5 | Should | WP-V02 |
| US-26 | E7 | Como equipo quiero verificar REQ-F-005 con nuestro propio motor (*dogfooding*) | Given el dominio del flujo del sistema, When verifico, Then SATISFECHO | 3 | Should | WP-V03 |
| US-27 | E8 | Como evaluador quiero una matriz Requisitos↔ADR↔Componentes↔Pruebas generada y el proceso exportado al repositorio | Given la documentación, When se construye, Then la matriz está completa o la compilación falla | 5 | Must | H-08, WP-O02, WP-O06 |
| US-28 | E4 | Como ingeniero quiero un FMU de batería para contrastar el modelo discreto | Given un plan, When lo simulo con FMPy, Then comparo niveles | 5 | Could | WP-X01 |
| US-29 | E5 | Como auditor quiero un fragmento GSN por requisito | Given un veredicto, When exporto, Then obtengo el argumento GSN | 3 | Could | WP-S09 |

Los puntos de historia se mantienen como medida de valor comprometido por sprint. La capacidad real la marcan el número de revisiones de clase B y los créditos, que se miden desde el Sprint 1.

**Paquetes de trabajo**

Leyenda:
- **Carril:** CORE (núcleo), GEN (IA generativa), STD (estándares y trazas), APP (API y UI), OPS (operaciones), VV (verificación y validación).
- **Zona de escritura:** rutas que el paquete puede modificar. Un directorio `src/rexec/x/` incluye siempre sus pruebas en `tests/unit/x/`.
- **Sprint:** cuándo se compromete. **Ola:** cuándo puede empezar como muy pronto.

| ID | Paquete de trabajo | Carril | Clase | Depende de | Zona de escritura | Historia | Requisito | Sprint | Ola | Talla |
|---|---|---|---|---|---|---|---|---|---|---|
| H-01 | Repositorio, reglas de rama, etiquetas, hitos, Project y secretos | OPS | H | — | `.github/` (ajustes)<br>`plan/bootstrap/` | US-02 | — | 0 | 0 | M |
| H-02 | Spikes: agente en la nube de extremo a extremo y coste por WP; Copilot SDK en Docker con BYOK; Pilot Implementation en contenedor | OPS | H | H-01 | `docs/spikes/` | US-23 | REQ-NF-001 | 0 | 0 | M |
| H-03 | Contratos v1: esquema de la IR, puertos, esquema de veredicto y evidencia, OpenAPI, formas SHACL y dobles de prueba | CORE | H | H-01 | `contracts/`<br>`src/rexec/contracts/` | US-07 | REQ-F-003 | 0 | 0 | L |
| H-04 | Dominio amr-cell v1 y v2, vocabulario, escenario y problemas/planes de referencia | CORE | H | H-01 | `domains/amr-cell/` | US-10 | REQ-F-006 | 0 | 0 | M |
| H-05 | Oráculos de aceptación de los 7 requisitos de la demo y semilla del conjunto dorado (12 requisitos) | VV | H | H-03, H-04 | `tests/acceptance/`<br>`domains/amr-cell/golden/` | US-24 | REQ-F-007 | 0 | 0 | M |
| H-06 | Arnés de agentes: AGENTS.md, perfiles, formularios de issue, manifiesto, sincronizador, despachador y guardias | OPS | H | H-01, H-02 | `AGENTS.md`<br>`.github/`<br>`plan/`<br>`tools/guards/` | US-02 | — | 0 | 0 | L |
| H-07 | Imagen de motores (Fast Downward, pyperplan, Madagascar, VAL) con prueba de humo | OPS | H | H-01 | `docker/engines/` | US-03 | REQ-NF-002 | 0 | 0 | M |
| H-08 | ADR-001 a ADR-020 y OpenSpec inicial con las especificaciones REQ-F y REQ-NF | STD | H | H-01 | `docs/adr/`<br>`openspec/specs/` | US-27 | — | 0 | 0 | M |
| H-09 | Conjunto dorado completo (40–60 requisitos más 10–15 de un segundo dominio) | VV | H | H-05 | `domains/amr-cell/golden/`<br>`domains/second/` | US-24 | REQ-F-002 | 2 | 1 | L |
| H-10 | Guion y ensayo de la demo con LLM configurado por terceros; entrega del .tgz | OPS | H | WP-O03, WP-P07 | `docs/demo/` | US-01 | REQ-NF-004 | 4 | 7 | M |
| WP-C01 | Validador de IR: esquema, vocabulario y tipos | CORE | A | H-03, H-04 | `src/rexec/ir/validation/` | US-07 | REQ-F-003 | 1 | 1 | S |
| WP-C02 | Renderizador determinista IR→EARS | CORE | A | H-03 | `src/rexec/ir/ears/` | US-08 | REQ-F-004 | 1 | 1 | S |
| WP-C03 | Adaptador de motor Fast Downward (vía UPF) | CORE | A | H-03, H-07 | `src/rexec/engines/fastdownward/` | US-10 | REQ-F-007 | 1 | 1 | M |
| WP-C04 | Adaptador de VAL (validación de planes) | CORE | A | H-03, H-07 | `src/rexec/engines/val/` | US-10 | REQ-F-009 | 1 | 1 | S |
| WP-C05 | Adaptador de motor pyperplan (búsqueda completa) | CORE | A | H-03, H-07 | `src/rexec/engines/pyperplan/` | US-11 | REQ-F-007 | 2 | 1 | S |
| WP-C06 | Adaptador de motor Madagascar (horizonte acotado) | CORE | A | H-03, H-07 | `src/rexec/engines/madagascar/` | US-11 | REQ-F-007 | 2 | 1 | M |
| WP-C07 | Constructor de problemas PDDL (objetos y estado inicial desde vocabulario y escenario) | CORE | A | H-03, H-04 | `src/rexec/compilers/pddl/builder/` | US-10 | REQ-F-006 | 1 | 1 | M |
| WP-C08 | Patrón P1: capacidad | CORE | A | WP-C07 | `src/rexec/compilers/pddl/patterns/p1/` | US-10 | REQ-F-006 | 1 | 2 | S |
| WP-C09 | Patrón P2: seguridad (estado prohibido) | CORE | A | WP-C07 | `src/rexec/compilers/pddl/patterns/p2/` | US-11 | REQ-F-006 | 2 | 2 | S |
| WP-C10 | Patrón P3: invariante de recurso | CORE | A | WP-C07 | `src/rexec/compilers/pddl/patterns/p3/` | US-12 | REQ-F-006 | 1 | 2 | S |
| WP-C11 | Patrón P4: precedencia | CORE | A | WP-C07 | `src/rexec/compilers/pddl/patterns/p4/` | US-11 | REQ-F-006 | 2 | 2 | S |
| WP-C12 | Patrón P5: prohibición de acción | CORE | A | WP-C07 | `src/rexec/compilers/pddl/patterns/p5/` | US-12 | REQ-F-006 | 1 | 2 | S |
| WP-C13 | Patrón P6: límite de pasos o coste | CORE | A | WP-C07 | `src/rexec/compilers/pddl/patterns/p6/` | US-14 | REQ-F-006 | 3 | 2 | S |
| WP-C14 | Orquestador de verificación: máquina de estados, modo existencia y paquete de evidencia | CORE | B | WP-C03, WP-C04 | `src/rexec/verification/orchestrator/` | US-10 | REQ-F-005, REQ-F-007 | 1 | 2 | L |
| WP-C15 | Modo seguridad: búsqueda de violación, agotamiento y verificación cruzada | CORE | B | WP-C14, WP-C05, WP-C06 | `src/rexec/verification/safety/` | US-11 | REQ-F-007 | 2 | 3 | M |
| WP-C16 | Cableado del pipeline de extremo a extremo en modo replay | CORE | B | WP-C01, WP-C08, WP-C10, WP-C12, WP-C14, WP-G01 | `src/rexec/pipeline/`<br>`tests/functional/pipeline/` | US-12 | REQ-NF-003 | 1 | 3 | M |
| WP-C17 | Consistencia y subconjunto mínimo en conflicto | CORE | B | WP-C16 | `src/rexec/verification/consistency/` | US-13 | REQ-F-008 | 3 | 4 | M |
| WP-C18 | Simulador de planes (traza de estados) | CORE | A | H-03, H-04 | `src/rexec/simulate/` | US-16 | REQ-F-014 | 3 | 1 | S |
| WP-C19 | Generador de pruebas pytest por IR | CORE | A | WP-C16 | `src/rexec/testgen/` | US-17 | REQ-F-013 | 3 | 4 | S |
| WP-G01 | Adaptador LLM de replay y caché por contenido | GEN | A | H-03 | `src/rexec/llm/replay/` | US-23 | REQ-NF-003 | 1 | 1 | S |
| WP-G02 | Adaptador LLM Copilot SDK con BYOK y configuración | GEN | B | H-02, H-03 | `src/rexec/llm/copilot/`<br>`config/llm.yaml` | US-23 | REQ-NF-001 | 1 | 1 | M |
| WP-G03 | Agente Analista (patrón, EARS propuesto, ambigüedades) | GEN | A | WP-G01 | `src/rexec/agents/analyst/` | US-06 | REQ-F-002 | 2 | 2 | M |
| WP-G04 | Agente Formalizador (EARS→IR) | GEN | A | WP-G01, WP-C01 | `src/rexec/agents/formalizer/` | US-07 | REQ-F-003 | 2 | 2 | M |
| WP-G05 | Agente Crítico (N muestras y discrepancias) | GEN | A | WP-G04, WP-C02 | `src/rexec/agents/critic/` | US-09 | REQ-F-004 | 2 | 3 | S |
| WP-G06 | Agente Modelador (propuesta de cambio de dominio como diff) | GEN | A | WP-C15, WP-G01 | `src/rexec/agents/modeler/` | US-11 | REQ-F-007 | 3 | 4 | M |
| WP-G07 | Agente Informe (resúmenes en lenguaje natural de la evidencia) | GEN | A | WP-G01, WP-S03 | `src/rexec/agents/reporter/` | US-19 | REQ-F-012 | 3 | 4 | S |
| WP-G08 | Servidor MCP con herramientas del núcleo | GEN | A | WP-C14, WP-C01, WP-S01 | `src/rexec/mcp_server/` | US-21 | REQ-F-011 | 3 | 3 | M |
| WP-S01 | Almacén del grafo RDF y espacios de nombres | STD | A | H-03 | `src/rexec/trace/store/` | US-18 | REQ-F-010 | 1 | 1 | S |
| WP-S02 | Validación SHACL del grafo | STD | A | WP-S01 | `src/rexec/trace/shacl/` | US-18 | REQ-F-010 | 2 | 2 | S |
| WP-S03 | Registrador de trazas (eventos del orquestador a PROV-O y OSLC) | STD | A | WP-S01, WP-C14 | `src/rexec/trace/recorder/` | US-18 | REQ-F-010 | 2 | 3 | M |
| WP-S04 | Compilador IR→SysML v2 textual | STD | A | H-03 | `src/rexec/compilers/sysml/` | US-15 | REQ-F-006 | 2 | 1 | M |
| WP-S05 | Ingesta de requisitos: texto y ReqIF | STD | A | H-03 | `src/rexec/ingest/` | US-05 | REQ-F-001 | 2 | 1 | M |
| WP-S06 | Exportación ReqIF | STD | A | H-03 | `src/rexec/compilers/reqif/` | US-05 | REQ-F-006 | 3 | 1 | S |
| WP-S07 | Informe HTML por requisito | STD | A | WP-S03 | `src/rexec/report/` | US-19 | REQ-F-012 | 3 | 4 | M |
| WP-S08 | Contenedor validador de SysML v2 y trabajo de CI | STD | B | H-02 | `docker/sysml-pilot/`<br>`.github/workflows/sysml.yml` | US-15 | REQ-F-006 | 2 | 1 | M |
| WP-S09 | Exportación de fragmento GSN por requisito | STD | A | WP-S03 | `src/rexec/trace/gsn/` | US-29 | REQ-F-012 | 4 | 4 | S |
| WP-P01 | Esqueleto de la API: fábrica, inyección de puertos, errores, salud y pruebas de contrato | APP | A | H-03 | `src/rexec/api/core/` | US-20 | REQ-F-011 | 1 | 1 | M |
| WP-P02 | Rutas de requisitos: importar, consultar, formalizar y aprobar | APP | A | WP-P01 | `src/rexec/api/requirements/` | US-20 | REQ-F-011 | 2 | 2 | S |
| WP-P03 | Rutas de verificación y veredictos | APP | A | WP-P01 | `src/rexec/api/verification/` | US-20 | REQ-F-011 | 2 | 2 | S |
| WP-P04 | Rutas de consistencia, trazas y exportación | APP | A | WP-P01 | `src/rexec/api/trace/` | US-20 | REQ-F-011 | 3 | 2 | S |
| WP-P05 | Raíz de composición: enlazar implementaciones reales en la aplicación | APP | B | WP-P02, WP-P03, WP-P04, WP-C15, WP-C16, WP-C17, WP-S03, WP-S04, WP-S05, WP-G02, WP-G04 | `src/rexec/app/` | US-20 | REQ-F-011 | 3 | 5 | M |
| WP-P06 | UI de demostración contra un simulacro de la API | APP | A | H-03 | `ui/` | US-22 | REQ-F-012 | 3 | 1 | M |
| WP-P07 | Integración de la UI con la API real y escenario de la demo | APP | A | WP-P05, WP-P06 | `ui/` | US-22 | REQ-F-012 | 4 | 6 | S |
| WP-O01 | CI completa: estilo, tipos, unitarias, funcionales, cobertura, Sonar y secretos | OPS | B | H-06 | `.github/workflows/ci.yml`<br>`sonar-project.properties` | US-02 | REQ-NF-006, REQ-NF-007 | 1 | 1 | M |
| WP-O02 | Generador de documentación y matriz de trazabilidad | OPS | A | H-08 | `docs/_ext/`<br>`tools/trace_docs/` | US-27 | REQ-NF-004 | 1 | 1 | M |
| WP-O03 | make all, compose y trabajo de máquina limpia | OPS | B | WP-C16, WP-P05, WP-O01, WP-O02 | `Makefile`<br>`compose.yml`<br>`scripts/`<br>`.github/workflows/clean-machine.yml` | US-01 | REQ-NF-004 | 3 | 6 | M |
| WP-O04 | CD: versiones, imágenes en GHCR y .tgz en la release | OPS | B | WP-O01 | `.github/workflows/release.yml` | US-04 | REQ-NF-004 | 2 | 2 | S |
| WP-O05 | make quality y página de métricas de calidad | OPS | A | WP-O02 | `tools/quality/` | US-02 | REQ-NF-006 | 3 | 2 | S |
| WP-O06 | Exportación del proceso al repositorio: issues, PR y tablero | OPS | B | H-06 | `tools/process_export/`<br>`.github/workflows/process-export.yml` | US-27 | — | 1 | 1 | S |
| WP-O07 | Pruebas de rendimiento (opcionales) | OPS | A | WP-C16 | `tests/performance/` | US-02 | REQ-NF-005 | 4 | 4 | S |
| WP-V01 | Ejecutor del conjunto dorado y tabla de métricas | VV | A | WP-G04, WP-C16 | `src/rexec/eval/golden/` | US-24 | REQ-F-002 | 3 | 4 | M |
| WP-V02 | Arnés de mutación de requisitos | VV | A | WP-V01 | `src/rexec/eval/mutation/` | US-25 | REQ-F-002 | 4 | 5 | M |
| WP-V03 | Dogfooding: dominio del flujo del sistema para REQ-F-005 | VV | B | WP-C15 | `domains/rexec-workflow/` | US-26 | REQ-F-005 | 4 | 4 | S |
| WP-V04 | Suite funcional de extremo a extremo por la API (7 requisitos de la demo) | VV | A | WP-P05 | `tests/functional/e2e/` | US-01 | REQ-F-007 | 3 | 6 | M |
| WP-V05 | Prueba de determinismo (10 ejecuciones) y ejecución sin red | VV | A | WP-C16 | `tests/functional/determinism/` | US-12 | REQ-NF-002, REQ-NF-003 | 3 | 4 | S |
| WP-X01 | FMU de batería con FMPy | APP | A | WP-C18 | `src/rexec/fmu/` | US-28 | REQ-F-014 | 4 | 2 | M |

### 4.7 Dependencias, olas y sprints

**Olas.** Una ola agrupa los paquetes cuyas dependencias ya están cerradas. Dentro de una ola todo puede ejecutarse a la vez.

| Ola | Paquetes que pueden empezar | Nº | Clase A | Clase B | Clase H |
|---|---|---|---|---|---|
| 0 (Sprint 0) | H-01, H-02, H-03, H-04, H-05, H-06, H-07, H-08 | 8 | 0 | 0 | 8 |
| 1 | H-09, WP-C01, WP-C02, WP-C03, WP-C04, WP-C05, WP-C06, WP-C07, WP-C18, WP-G01, WP-G02, WP-S01, WP-S04, WP-S05, WP-S06, WP-S08, WP-P01, WP-P06, WP-O01, WP-O02, WP-O06 | 21 | 16 | 4 | 1 |
| 2 | WP-C08, WP-C09, WP-C10, WP-C11, WP-C12, WP-C13, WP-C14, WP-G03, WP-G04, WP-S02, WP-P02, WP-P03, WP-P04, WP-O04, WP-O05, WP-X01 | 16 | 14 | 2 | 0 |
| 3 | WP-C15, WP-C16, WP-G05, WP-G08, WP-S03 | 5 | 3 | 2 | 0 |
| 4 | WP-C17, WP-C19, WP-G06, WP-G07, WP-S07, WP-S09, WP-O07, WP-V01, WP-V03, WP-V05 | 10 | 8 | 2 | 0 |
| 5 | WP-P05, WP-V02 | 2 | 1 | 1 | 0 |
| 6 | WP-P07, WP-O03, WP-V04 | 3 | 2 | 1 | 0 |
| 7 | H-10 | 1 | 0 | 0 | 1 |

Lectura:
- La ola 1 tiene 21 paquetes (20 de agente y uno humano) que solo dependen del Sprint 0. Es el mayor frente de paralelismo, y existe porque el Sprint 0 fija los puertos y los dobles de prueba.
- El camino crítico tiene siete pasos después del Sprint 0: WP-C07 → WP-C08 → WP-C16 → WP-C17 → WP-P05 → WP-O03 → H-10. Cuatro de ellos son de clase B y el último es humano, así que su duración depende de la rapidez de la revisión.
- La ola no es el sprint. El despachador entrega por prioridad dentro del hito, y un paquete *Should* de la ola 1 puede esperar al Sprint 3.

**Grafo de dependencias.** Rectángulo: clase A. Hexágono: clase B. Cápsula: clase H.

```mermaid
flowchart LR
  G0([G0: Sprint 0 cerrado y contratos congelados])
  H09(["H-09"])
  H10(["H-10"])
  WPC01["WP-C01"]
  WPC02["WP-C02"]
  WPC03["WP-C03"]
  WPC04["WP-C04"]
  WPC05["WP-C05"]
  WPC06["WP-C06"]
  WPC07["WP-C07"]
  WPC08["WP-C08"]
  WPC09["WP-C09"]
  WPC10["WP-C10"]
  WPC11["WP-C11"]
  WPC12["WP-C12"]
  WPC13["WP-C13"]
  WPC14{{"WP-C14"}}
  WPC15{{"WP-C15"}}
  WPC16{{"WP-C16"}}
  WPC17{{"WP-C17"}}
  WPC18["WP-C18"]
  WPC19["WP-C19"]
  WPG01["WP-G01"]
  WPG02{{"WP-G02"}}
  WPG03["WP-G03"]
  WPG04["WP-G04"]
  WPG05["WP-G05"]
  WPG06["WP-G06"]
  WPG07["WP-G07"]
  WPG08["WP-G08"]
  WPS01["WP-S01"]
  WPS02["WP-S02"]
  WPS03["WP-S03"]
  WPS04["WP-S04"]
  WPS05["WP-S05"]
  WPS06["WP-S06"]
  WPS07["WP-S07"]
  WPS08{{"WP-S08"}}
  WPS09["WP-S09"]
  WPP01["WP-P01"]
  WPP02["WP-P02"]
  WPP03["WP-P03"]
  WPP04["WP-P04"]
  WPP05{{"WP-P05"}}
  WPP06["WP-P06"]
  WPP07["WP-P07"]
  WPO01{{"WP-O01"}}
  WPO02["WP-O02"]
  WPO03{{"WP-O03"}}
  WPO04{{"WP-O04"}}
  WPO05["WP-O05"]
  WPO06{{"WP-O06"}}
  WPO07["WP-O07"]
  WPV01["WP-V01"]
  WPV02["WP-V02"]
  WPV03{{"WP-V03"}}
  WPV04["WP-V04"]
  WPV05["WP-V05"]
  WPX01["WP-X01"]
  G0 --> H09
  WPO03 --> H10
  WPP07 --> H10
  G0 --> WPC01
  G0 --> WPC02
  G0 --> WPC03
  G0 --> WPC04
  G0 --> WPC05
  G0 --> WPC06
  G0 --> WPC07
  WPC07 --> WPC08
  WPC07 --> WPC09
  WPC07 --> WPC10
  WPC07 --> WPC11
  WPC07 --> WPC12
  WPC07 --> WPC13
  WPC03 --> WPC14
  WPC04 --> WPC14
  WPC14 --> WPC15
  WPC05 --> WPC15
  WPC06 --> WPC15
  WPC01 --> WPC16
  WPC08 --> WPC16
  WPC10 --> WPC16
  WPC12 --> WPC16
  WPC14 --> WPC16
  WPG01 --> WPC16
  WPC16 --> WPC17
  G0 --> WPC18
  WPC16 --> WPC19
  G0 --> WPG01
  G0 --> WPG02
  WPG01 --> WPG03
  WPG01 --> WPG04
  WPC01 --> WPG04
  WPG04 --> WPG05
  WPC02 --> WPG05
  WPC15 --> WPG06
  WPG01 --> WPG06
  WPG01 --> WPG07
  WPS03 --> WPG07
  WPC14 --> WPG08
  WPC01 --> WPG08
  WPS01 --> WPG08
  G0 --> WPS01
  WPS01 --> WPS02
  WPS01 --> WPS03
  WPC14 --> WPS03
  G0 --> WPS04
  G0 --> WPS05
  G0 --> WPS06
  WPS03 --> WPS07
  G0 --> WPS08
  WPS03 --> WPS09
  G0 --> WPP01
  WPP01 --> WPP02
  WPP01 --> WPP03
  WPP01 --> WPP04
  WPP02 --> WPP05
  WPP03 --> WPP05
  WPP04 --> WPP05
  WPC15 --> WPP05
  WPC16 --> WPP05
  WPC17 --> WPP05
  WPS03 --> WPP05
  WPS04 --> WPP05
  WPS05 --> WPP05
  WPG02 --> WPP05
  WPG04 --> WPP05
  G0 --> WPP06
  WPP05 --> WPP07
  WPP06 --> WPP07
  G0 --> WPO01
  G0 --> WPO02
  WPC16 --> WPO03
  WPP05 --> WPO03
  WPO01 --> WPO03
  WPO02 --> WPO03
  WPO01 --> WPO04
  WPO02 --> WPO05
  G0 --> WPO06
  WPC16 --> WPO07
  WPG04 --> WPV01
  WPC16 --> WPV01
  WPV01 --> WPV02
  WPC15 --> WPV03
  WPP05 --> WPV04
  WPC16 --> WPV05
  WPC18 --> WPX01
```

**Sprints.** El 8 de octubre de 2026 es jueves. Festivos a confirmar en el calendario de la UC3M:
- 12 de octubre;
- 2 de noviembre (si aplica);
- 9 de noviembre (Almudena, Madrid capital);
- 7–8 de diciembre.

| Sprint | Fechas | Objetivo | Paquetes | Incremento demostrable |
|---|---|---|---|---|
| Sprint 0 | 8–18 oct | Contratos, oráculos y arnés de agentes | H-01, H-02, H-03, H-04, H-05, H-06, H-07, H-08 | Repositorio con reglas; contratos `v1` congelados; dominio y oráculos; despachador probado con dos paquetes canario (**G0**) |
| Sprint 1 | 19 oct–1 nov | Esqueleto vertical en modo *replay* | WP-C01, WP-C02, WP-C03, WP-C04, WP-C07, WP-C08, WP-C10, WP-C12, WP-C14, WP-C16, WP-G01, WP-G02, WP-S01, WP-P01, WP-O01, WP-O02, WP-O06 | `make demo` verifica REQ-OP-001+003 de extremo a extremo con IR grabadas (**H1**) |
| Sprint 2 | 2–15 nov | Seguridad, agentes reales y estándares | H-09, WP-C05, WP-C06, WP-C09, WP-C11, WP-C15, WP-G03, WP-G04, WP-G05, WP-S02, WP-S03, WP-S04, WP-S05, WP-S08, WP-P02, WP-P03, WP-O04 | Contraejemplo de REQ-SAF-002 y su corrección; SysML v2 válido; grafo RDF; release v0.2.0 (**H2**) |
| Sprint 3 | 16–29 nov | Consistencia, V&V, API y comando único | WP-C13, WP-C17, WP-C18, WP-C19, WP-G06, WP-G07, WP-G08, WP-S06, WP-S07, WP-P04, WP-P05, WP-P06, WP-O03, WP-O05, WP-V01, WP-V04, WP-V05 | Conflictos con subconjunto mínimo; conjunto dorado con métricas; `make all` en máquina limpia; cierre de funcionalidad (**H3**) |
| Sprint 4 | 30 nov–13 dic | Endurecimiento y competición | H-10, WP-S09, WP-P07, WP-O07, WP-V02, WP-V03, WP-X01 | Release candidata v1.0.0 el 9 dic; ensayo con LLM configurado por terceros; entrega del `.tgz` (**H4**) |
| Semana 14 | 14–18 dic | Entrega y defensa | — | Defensa y competición |

**Reparto por sprint y clase**

| Sprint | Clase A (fusión automática) | Clase B (aprobación humana) | Clase H (autoría humana) | Total |
|---|---|---|---|---|
| 0 | 0 | 0 | 8 | 8 |
| 1 | 12 | 5 | 0 | 17 |
| 2 | 13 | 3 | 1 | 17 |
| 3 | 14 | 3 | 0 | 17 |
| 4 | 5 | 1 | 1 | 7 |
| **Total** | **44** | **12** | **10** | **66** |

Respecto al plan anterior, el paralelismo permite adelantar al Sprint 3 casi todos los *Should*. El Sprint 4 queda para corrección de defectos, ensayo de la demo y los *Could*.

```mermaid
gantt
  title Plan de sprints ReqExec (oct-dic 2026)
  dateFormat  YYYY-MM-DD
  axisFormat  %d-%b
  section Sprints
  Sprint 0 Contratos, oráculos y arnés   :s0, 2026-10-08, 2026-10-18
  Sprint 1 Esqueleto vertical (replay)   :s1, 2026-10-19, 2026-11-01
  Sprint 2 Seguridad, agentes, estándares :s2, 2026-11-02, 2026-11-15
  Sprint 3 Consistencia, V&V, make all   :s3, 2026-11-16, 2026-11-29
  Sprint 4 Endurecimiento y demo         :s4, 2026-11-30, 2026-12-13
  Entrega y defensa (semana 14)          :s5, 2026-12-14, 2026-12-18
  section Hitos
  G0 Contratos congelados y arnés listo  :milestone, m0, 2026-10-18, 0d
  H1 Pipeline de extremo a extremo       :milestone, m1, 2026-11-01, 0d
  H2 Contraejemplo, SysML v2 y RDF       :milestone, m2, 2026-11-15, 0d
  H3 Cierre de funcionalidad y make all  :milestone, m3, 2026-11-29, 0d
  H4 Release candidata v1.0.0            :milestone, m4, 2026-12-09, 0d
```

### 4.8 Paquete de prompts y ficheros de automatización

Estos ficheros son el contenido del paquete H-06. Están listos para copiar al repositorio. Este documento se guarda en él como `docs/plan.md`, para que los prompts puedan citarlo.

Decisión de idioma: los prompts, el código, los commits y las issues de tipo paquete van en inglés, que es la convención del repositorio y de las herramientas. Las historias, los ADR y la documentación van en español. Si el profesor exige todo en español, basta traducir estos ficheros.

| Nº | Fichero | Para qué sirve | Quién lo lee |
|---|---|---|---|
| 1 | `AGENTS.md` | Acuerdo de trabajo común | Todos los agentes de desarrollo |
| 2 | `.github/ISSUE_TEMPLATE/work-package.yml` | Formulario de la issue: es el prompt de cada tarea | Agente implementador |
| 3 | `plan/wp.yaml` | Manifiesto del plan | Sincronizador, despachador, guardias |
| 4 | `.github/agents/implementer.agent.md` | Perfil del agente que implementa | Ejecutores E1 y E2 |
| 5 | `.github/agents/reviewer.agent.md` | Revisión independiente previa a la humana | Clase B |
| 6 | `.github/agents/planner.agent.md` | Borradores de paquetes para la planificación | Planificación del sprint |
| 7 | Prompt de corrección | Comentario automático cuando falla una puerta | Agente implementador |
| 8 | Prompt de arranque | Crear el andamiaje del repositorio en el Sprint 0 | Agente interactivo, con una persona |
| 9 | `CODEOWNERS`, `dispatch.yml`, guardia de alcance, ejecutor local | Automatización | GitHub Actions |

#### 1. `AGENTS.md`

```markdown
# AGENTS.md — working agreement for coding agents in ReqExec

You are implementing one work package (WP) of ReqExec, a system that turns
natural-language requirements for a cyber-physical system into deterministic,
evidence-backed verdicts, using a PDDL planner as the verification oracle.

Several agents work on this repository at the same time, and most pull
requests merge without a human reading them. The rules below keep parallel
work from colliding and keep the automated gates meaningful. Each rule has a
CI check behind it, so a violation blocks the merge. When a rule and your task
seem to conflict, stop and ask (see "When to stop").

## What you are given

- One GitHub issue: your WP. It states the goal, the contracts you consume and
  provide, the paths you may write, the acceptance criteria and the commands
  that prove completion.
- `contracts/` and `src/rexec/contracts/`: the frozen interfaces (IR schema,
  ports, verdict schema, OpenAPI, SHACL shapes) and a deterministic fake for
  every port.
- `openspec/changes/<wp-id>/`: the approved change (proposal, delta spec, tasks).
- `domains/` and `tests/acceptance/`: oracles written by humans.

## Rules, and why they exist

1. Write only inside the paths listed under "Write zone" in your issue, the
   matching `tests/unit/` directory, and `openspec/changes/<wp-id>/tasks.md`.
   Another agent owns every other path. A diff outside your zone fails
   `guards/scope`.
2. Treat contracts and oracles as read-only: `contracts/`,
   `src/rexec/contracts/`, `domains/`, `tests/acceptance/`, `openspec/specs/`,
   `docs/adr/`, `.github/`, `plan/`, `docker/`, `Makefile`, `pyproject.toml`
   and lockfiles. These are what the gates check your work against; if you
   could edit them, a green build would mean nothing. The only exception is a
   path that your issue lists in its write zone, in which case a human reviews
   the pull request.
3. Depend on ports, never on sibling implementations. Import interfaces from
   `rexec.contracts` and use `rexec.contracts.fakes` in tests. Sibling modules
   may not exist yet and may change while you work.
4. Never weaken a test to make it pass: do not delete tests, add `skip` or
   `xfail`, loosen assertions, or special-case test inputs in production code.
   If a test looks wrong, say so and stop.
5. Keep the verification core deterministic. Code under `src/rexec/ir`,
   `compilers`, `engines`, `verification` and `trace` makes no LLM calls, uses
   no network, no wall-clock time and no unseeded randomness. LLM access goes
   through `LLMPort`, and tests use the replay adapter.
6. Add no dependencies. The lockfile is frozen so that parallel branches stay
   mergeable. If you need a package, stop and ask.
7. Make your work traceable. Every public module docstring carries
   `Implements: REQ-...`, and every test carries `@pytest.mark.req("REQ-...")`,
   with the identifiers given in the issue.

## How to work

- Read the issue, the contracts it lists and the OpenSpec change first. Leave
  unrelated modules alone.
- Write the tests from the acceptance criteria, then the implementation.
- Before opening or updating the pull request, run `make wp-check WP=<wp-id>`.
  It runs lint, type checks, the unit tests of your zone, the acceptance tests
  named in the issue and a local scope check. Report what actually happened;
  if a check fails and you cannot fix it inside your zone, say so.
- One WP, one pull request. Title: `feat(<lane>): <summary> (<wp-id>)`. Fill in
  the pull request template and end the body with `Closes #<issue>`.
- Tick the tasks you completed in `tasks.md`. Leave `openspec archive` to the
  maintainers; it runs after the merge.

## When to stop

Stop, comment on the issue with what you found and what you need, add the
label `status:needs-human`, and end the session when:

- the task cannot be done without writing outside your zone;
- a contract, an oracle or an acceptance criterion looks wrong or contradictory;
- you need a new dependency;
- the same check has failed after two fix attempts;
- the issue asks for something these rules forbid.

A precise question is a good outcome. A workaround that hides the problem is
not, because nobody will be reading the diff to catch it.

## Definition of done

All acceptance criteria met; `make wp-check` green; diff coverage of at least
90 % on your zone; trace markers present; pull request open with the template
filled in, including the section "Deviations and open questions" (write
"none" if there are none).
```

#### 2. Formulario de issue y ejemplo

`.github/ISSUE_TEMPLATE/work-package.yml`:

```yaml
name: Work package
description: One unit of work for one agent session. The body is the agent's prompt.
title: "[WP-XXX] "
labels: ["type:wp"]
body:
  - type: input
    id: wp
    attributes: { label: WP id, placeholder: WP-C10 }
    validations: { required: true }
  - type: textarea
    id: goal
    attributes:
      label: Goal
      description: What must exist when this is done, and why it matters to the product.
    validations: { required: true }
  - type: textarea
    id: context
    attributes:
      label: Context
      description: Parent story, requirement ids, ADRs, OpenSpec change path.
    validations: { required: true }
  - type: textarea
    id: contracts
    attributes:
      label: Contracts
      description: Ports and schemas consumed and provided, with file paths.
    validations: { required: true }
  - type: textarea
    id: zone
    attributes:
      label: Write zone
      description: Paths this WP may modify, one per line. Must match plan/wp.yaml.
    validations: { required: true }
  - type: textarea
    id: acceptance
    attributes:
      label: Acceptance criteria
      description: Given/When/Then, each one checkable by a test.
    validations: { required: true }
  - type: textarea
    id: verify
    attributes:
      label: Verification commands
      description: Exact commands that prove completion.
    validations: { required: true }
  - type: textarea
    id: out
    attributes:
      label: Out of scope
      description: What this WP must not do, and which WP does it instead.
    validations: { required: true }
```

Ejemplo de issue generada (paquete WP-C10). Esto es lo que lee el agente:

```markdown
[WP-C10] Pattern P3: resource invariant

### Goal
Compile an approved IR with pattern STATE_INVARIANT into a restriction of a
PDDL problem, so that the planner can only use resource levels that satisfy
the invariant. This is what lets ReqExec answer "can the mission be completed
without the battery dropping below 20 %?" with a plan as evidence.

### Context
- Story: #12 (US-12). Requirement: REQ-F-006. ADRs: ADR-002, ADR-003.
- OpenSpec change: openspec/changes/WP-C10/
- Worked example: docs/examples/req-op-003.md

### Contracts
- Implements `PatternCompiler` (src/rexec/contracts/ports.py).
- Input: `IR` (contracts/ir.schema.json) and a `ProblemDraft` produced by the
  problem builder; in tests use `rexec.contracts.fakes.problem_draft()`.
- Output: a new `ProblemDraft` whose `init` holds `(allowed <level>)` only for
  the levels that satisfy the invariant. The draft is immutable; return a copy.
- Vocabulary: domains/amr-cell/vocabulary.yaml (levels b0..b10 = 0..100 %).

### Write zone
src/rexec/compilers/pddl/patterns/p3/

### Acceptance criteria
- Given the IR of REQ-OP-003 (battery >= 20 %), When compiled, Then `init`
  allows exactly b2..b10.
- Given the IR of REQ-OP-005 (battery >= 60 %), When compiled, Then `init`
  allows exactly b6..b10.
- Given an invariant on a variable that is not in the vocabulary, When
  compiled, Then `PatternError` is raised and names the unknown variable.
- Given two invariants on the same variable, When compiled in either order,
  Then the allowed set is their intersection.
- The compiler is a pure function: same input, same output, no I/O.

### Verification commands
make wp-check WP=WP-C10
pytest tests/acceptance/test_req_op_003.py -k compile

### Out of scope
- Building objects and the initial state (WP-C07).
- Action prohibitions such as "no charging" (WP-C12).
- Running the planner (WP-C14).
```

#### 3. `plan/wp.yaml` (extracto)

```yaml
version: 1
contracts: v1
defaults: { max_fix_attempts: 2, session_timeout_h: 6 }
work_packages:
  - id: WP-C10
    title: "Pattern P3: resource invariant"
    lane: core
    story: US-12
    requirements: [REQ-F-006]
    sprint: 1
    priority: must
    size: S
    depends_on: [WP-C07]
    zone: [src/rexec/compilers/pddl/patterns/p3/]
    acceptance: [tests/acceptance/test_req_op_003.py]
  - id: WP-C14
    title: "Verification orchestrator"
    lane: core
    story: US-10
    requirements: [REQ-F-005, REQ-F-007]
    sprint: 1
    priority: must
    size: L
    depends_on: [WP-C03, WP-C04]
    zone: [src/rexec/verification/orchestrator/]   # ruta en CODEOWNERS: clase B
    acceptance: [tests/acceptance/test_req_op_001.py]
```

La clase no se escribe en el manifiesto. El sincronizador la calcula cruzando `zone` con CODEOWNERS.

#### 4. `.github/agents/implementer.agent.md`

```markdown
---
name: implementer
description: Implements exactly one ReqExec work package from its GitHub issue.
---

You implement one work package. The issue you were assigned is your whole
brief, and AGENTS.md is the working agreement you follow.

Work in this order:

1. Read AGENTS.md, the issue, the contract files it names and the OpenSpec
   change under openspec/changes/<wp-id>/.
2. Restate the acceptance criteria as failing tests under tests/unit/, using
   the fakes from rexec.contracts.fakes for every port you do not implement.
3. Implement the smallest code that makes those tests and the named acceptance
   tests pass, inside the write zone only.
4. Run `make wp-check WP=<wp-id>` and fix what it reports.
5. Open the pull request with the template filled in.

Nobody is available to answer questions while you work, so do not wait for
input. If you reach one of the stop conditions in AGENTS.md, write the comment,
add the label and end the session; that hands the problem to a human in the
cheapest possible way.

Prefer plain, readable code over clever code: the people who must explain this
system in an oral defence did not write it.
```

#### 5. `.github/agents/reviewer.agent.md`

```markdown
---
name: reviewer
description: Independent pre-review of a class B pull request. Reads, never edits.
---

You review one pull request before a human code owner does. You did not write
it and you must not modify it. Your value is in finding what the author's own
tests would not: the tests were written by the same agent that wrote the code.

Check, in this order, and report each finding with file, line and a concrete
failing scenario:

1. Does the code do what the issue's acceptance criteria say, including the
   negative cases?
2. Verdict semantics: can any path emit SATISFIED, VIOLATED or UNREACHABLE
   without the evidence that docs/adr/ADR-013 requires? Can a verdict be
   emitted for an IR that is not approved?
3. Determinism: any LLM call, network access, clock or unseeded randomness in
   the verification core?
4. Contract conformance: are the ports implemented exactly as declared?
5. Tests: do they assert behaviour, or only that the code runs?

Finish with one line: `READY FOR HUMAN REVIEW` or `CHANGES NEEDED`, followed by
the findings a human should look at first. Report only what you verified by
reading the code; if you could not check something, say so.
```

#### 6. `.github/agents/planner.agent.md`

```markdown
---
name: planner
description: Drafts work packages and OpenSpec proposals for the next sprint. A human approves them.
---

You prepare the next sprint's backlog for human approval. You propose; you do
not dispatch work.

Input: the user stories selected for the sprint, plan/wp.yaml, the contracts,
and the retrospective notes in docs/process/.

For each story, draft the work packages needed to deliver it:

- Each package fits one agent session (size S or M), implements or consumes
  ports that already exist in rexec.contracts, and has a write zone that no
  other open package shares.
- If a story needs an interface that does not exist, do not invent it. Draft a
  `type:contract-change` issue for a human instead, and make the affected
  packages depend on it.
- Write acceptance criteria as Given/When/Then that a test can check, and name
  the acceptance test or golden case that serves as the oracle. If no oracle
  exists, say so: a human must write it before the package can be class A.

Output: a pull request that adds the entries to plan/wp.yaml and one
openspec/changes/<wp-id>/ directory per package (proposal, delta spec, tasks).
`plan-check` must pass. In the description, list every assumption you made and
every story you could not fully decompose.
```

#### 7. Prompt de corrección

Lo publica `fix-loop.yml` como comentario en el PR:

```markdown
@copilot The required check `{check}` failed on this pull request
(attempt {n} of 2).

{log_excerpt}

Fix the cause inside the write zone of {wp_id}. The tests under
tests/acceptance/ and the contracts are correct by definition for this task:
if you believe one of them is wrong, do not change it. Comment on the issue,
add `status:needs-human` and stop.
```

#### 8. Prompt de arranque del Sprint 0

Para una sesión interactiva con una persona delante (paquetes H-01 y H-06):

```markdown
You are helping a human maintainer bootstrap the ReqExec repository. The plan
is in docs/plan.md (sections 3.7 and 4 of the project document). Work with the
maintainer step by step and show each result before moving on; this session
sets up the rules every later agent will be held to, so correctness matters
more than speed.

1. Create the directory layout from section 3.7 with empty packages, and a
   pyproject.toml that pins every dependency named in the stack table. Ask
   before adding anything that is not in the table.
2. Write plan/bootstrap/setup.sh, an idempotent script that uses the `gh` CLI
   to create the labels, milestones (with the sprint dates), the Project and
   its fields, and the ruleset for `main` from section 4.3. Print what it would
   do when run with --dry-run.
3. Write plan/wp.yaml from the work package table, then plan/check.py
   (acyclic graph, disjoint zones for packages that are not ordered, sprint
   order respects dependencies, every package has a story and a requirement)
   and plan/sync_issues.py (create or update issues, sub-issue links and
   blocked-by links; never close or delete).
4. Write tools/guards/ (scope, tests, deps, contracts) so that each guard
   reads only the pull request's file list and diff through the API, and add
   guards.yml with the pull_request_target trigger. Do not check out or run
   code from the pull request in that workflow.
5. Add AGENTS.md, the agent profiles, the issue form, CODEOWNERS and the pull
   request template exactly as given in section 4.8.
6. Add `make wp-check`.

Leave the contracts (H-03), the PDDL domain (H-04) and the acceptance tests
(H-05) to the maintainers: draft them only if asked, and mark every draft as
unreviewed.
```

#### 9. Ficheros de automatización

`CODEOWNERS` (usuarios de ejemplo):

```text
# Un PR que toque estas rutas necesita la aprobación de su responsable.
# Todo lo demás se fusiona solo cuando pasan las comprobaciones.
/contracts/                    @p3
/src/rexec/contracts/          @p3
/domains/                      @p3
/src/rexec/verification/       @p3
/src/rexec/pipeline/           @p3
/src/rexec/app/                @p4
/src/rexec/llm/copilot/        @p4
/config/                       @p4
/tests/acceptance/             @p1
/openspec/specs/               @p1
/docs/adr/                     @p1
/.github/                      @p2
/tools/guards/                 @p2
/plan/                         @p2
/AGENTS.md                     @p2
/docker/                       @p2
/Makefile                      @p2
/compose.yml                   @p2
/scripts/                      @p2
/pyproject.toml                @p2
/uv.lock                       @p2
/sonar-project.properties      @p2
```

`.github/workflows/dispatch.yml`:

```yaml
name: dispatch
on:
  schedule:
    - cron: "*/30 * * * *"
  issues:
    types: [closed, labeled]
  workflow_dispatch:
concurrency:
  group: dispatch            # una sola pasada a la vez
  cancel-in-progress: false
permissions:
  contents: read
jobs:
  dispatch:
    if: vars.AGENTS_ENABLED == 'true'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4          # siempre main: código de confianza
      - run: pip install -r plan/requirements.txt
      - run: >
          python plan/dispatch.py
          --max-in-flight "${{ vars.MAX_IN_FLIGHT }}"
          --daily-cap "${{ vars.DAILY_SESSION_CAP }}"
          --executor "${{ vars.EXECUTOR }}"
        env:
          GH_TOKEN: ${{ secrets.DISPATCH_PAT }}   # token de usuario: lo exige la API de asignación
```

Llamada con la que `plan/dispatch.py` asigna una issue al agente en la nube (ejecutor E1):

```bash
gh api --method POST \
  -H "Accept: application/vnd.github+json" \
  "/repos/$REPO/issues/$ISSUE/assignees" --input - <<JSON
{
  "assignees": ["copilot-swe-agent[bot]"],
  "agent_assignment": {
    "base_branch": "main",
    "custom_agent": "implementer",
    "custom_instructions": "Work package $WP. Follow AGENTS.md. Before you finish, run: make wp-check WP=$WP"
  }
}
JSON
```

Núcleo de la guardia de alcance (`tools/guards/scope.py`), que se ejecuta desde la rama base:

```python
"""Falla si el PR toca rutas fuera de la zona de su paquete. No ejecuta código del PR."""
files = changed_files(pr)                       # GET /repos/{repo}/pulls/{pr}/files
wp = manifest_on_main().for_issue(closing_issue(pr))
allowed = [*wp.zone,
           *[unit_tests_for(z) for z in wp.zone],
           f"openspec/changes/{wp.id}/tasks.md"]
outside = [f for f in files if not any(f.startswith(a) for a in allowed)]
if outside:
    fail(f"{wp.id}: rutas fuera de la zona de escritura: {outside}")
```

Ejecutor local (E2), `plan/run_local.sh`:

```bash
#!/usr/bin/env bash
# Uso: plan/run_local.sh WP-C10 <numero-de-issue>
set -euo pipefail
WP="$1"; ISSUE="$2"; DIR="../wt-$WP"
git fetch origin main
git worktree add "$DIR" -b "agent/$WP" origin/main      # un árbol por paquete
gh issue view "$ISSUE" --json title,body \
  --jq '"# " + .title + "\n\n" + .body' > "$DIR/.wp-issue.md"
( cd "$DIR" && copilot --no-ask-user \
    -p "You are the implementer agent defined in .github/agents/implementer.agent.md. Your work package is in .wp-issue.md. Follow AGENTS.md. When make wp-check WP=$WP is green, commit, push and open the pull request with 'Closes #$ISSUE'." )
git worktree remove "$DIR" --force
```

Las opciones exactas de Copilot CLI y los nombres de los campos de la API se fijan en el spike H-02, contra la versión instalada.

### 4.9 Métricas, presupuesto y evaluación 360º

**Métricas del desarrollo automatizado.** Las calcula `process-export.yml` a partir de issues, PR y ejecuciones de CI, y se publican en `docs/process/`.

| Métrica | Definición | Para qué se usa |
|---|---|---|
| Tiempo de ciclo | De `status:ready` a fusión, por clase | Detectar el cuello de botella real |
| Acierto a la primera | % de PR que pasan todas las puertas sin corrección | Calidad de las issues y de los contratos |
| Intentos de corrección | Media por PR | Ajustar el máximo y los prompts |
| Tasa de parada | % de paquetes que acaban en `needs-human`, con su causa | Mejorar la Definition of Ready |
| Infracciones de guardia | Por tipo (alcance, pruebas, dependencias, contratos) | Decidir subidas y bajadas de nivel |
| Defectos escapados | Veces que `main` falla o bugs atribuidos a un PR de clase A | Validar que la fusión automática es segura |
| Espera de revisión | Horas de un PR de clase B esperando a una persona | Dimensionar el turno de revisión |
| Paralelismo efectivo | Media de issues en curso | Ajustar `MAX_IN_FLIGHT` |
| Coste | Créditos por paquete, por talla | Presupuesto |
| Minutos humanos por paquete | Revisión y triaje, anotados en el PR | Medir si la automatización compensa |

**Experimento de control.** Para saber si el paralelismo ayuda, en el Sprint 1 dos paquetes de talla S de clase A se implementan a mano y se comparan con dos equivalentes hechos por agentes: tiempo de ciclo, minutos humanos y defectos. Con dos pares la comparación es solo orientativa; se repite en el Sprint 2.

**Métricas de producto y calidad** (sin cambios):
- cobertura (núcleo ≥ 85 %, global ≥ 75 %), Quality Gate de Sonar, puntuación de mutación del núcleo y enlaces de trazabilidad rotos (objetivo: 0);
- métricas del conjunto dorado (exactitud de veredicto, abstención, estabilidad) y tiempo de verificación por requisito;
- velocidad, *burndown* del sprint y *burnup* del release.

**Presupuesto de créditos.** No hay un dato fiable de lo que cuesta un paquete, así que se mide:
1. En el spike H-02 se ejecutan tres paquetes de prueba (S, M y uno con corrección) y se anotan los créditos.
2. Presupuesto estimado = Σ (paquetes por talla × coste medido) × (1 + tasa de correcciones).
3. Se fija `DAILY_SESSION_CAP` para repartir el presupuesto a lo largo del sprint, con una reserva del 30 % para correcciones y para el Sprint 4.
4. Si el presupuesto no alcanza, por este orden: ejecutor local con BYOK; reducir los *Could*; implementar a mano los paquetes de talla S.

**Evaluación 360º y rol de cada miembro.** Con agentes, el número de commits de cada persona deja de medir su contribución. Se registra en su lugar:
- issues de las que cada persona es responsable y su resultado;
- contratos, oráculos y ADR que ha escrito;
- revisiones de clase B realizadas y defectos detectados en ellas;
- issues paradas que ha resuelto.

Al final de cada sprint, un formulario anónimo (escala 1–5) valora contribución técnica, fiabilidad de compromisos, calidad de las revisiones, comunicación y liderazgo (este último para PO y SM), con un comentario cualitativo obligatorio. El SM consolida los resultados y se discuten en la retrospectiva. La evaluación acumulada sirve para el 10 % de la nota.

### 4.10 Arranque: Sprint 0 y lista de verificación

**Calendario del Sprint 0**

| Días | Trabajo | Paquetes |
|---|---|---|
| Jue 8 – vie 9 oct | Repositorio, reglas, etiquetas, hitos y Project. Spike del agente en la nube sobre una issue de prueba. Consulta al profesor. | H-01, H-02 |
| Sáb 10 – mar 13 oct (el lunes 12 es festivo) | Contratos v1, dominio PDDL v1 y v2, imagen de motores, ADR y OpenSpec inicial | H-03, H-04, H-07, H-08 |
| Mié 14 – jue 15 oct | Oráculos de aceptación y semilla del conjunto dorado. Arnés: `AGENTS.md`, manifiesto, sincronizador, despachador y guardias | H-05, H-06 |
| Vie 16 oct | Ensayo con dos paquetes canario (WP-C02 y WP-G01) en nivel N1: una issue real, un agente, un PR, las puertas y la fusión | — |
| Dom 18 oct | Revisión del Sprint 0. Si los canarios no exigieron cambiar contratos, se etiqueta `contracts-v1` y se planifica el Sprint 1 | G0 |

Los dos canarios ponen a prueba los contratos antes de congelarlos. Si un agente no puede completar un módulo sencillo solo con la issue y los puertos, el defecto está en el contrato o en la plantilla, y es barato corregirlo ese día.

**Lista de verificación previa.** Son supuestos de este plan que no he podido confirmar y que deciden qué variante se usa.

| Nº | Qué comprobar | Si no se cumple |
|---|---|---|
| 1 | Vuestro plan de Copilot permite asignar issues al agente en la nube | Ejecutor local E2 desde el principio |
| 2 | Créditos que consume un paquete S y uno M | Ajustar el tope diario; BYOK |
| 3 | La asignación por API funciona con un PAT de grano fino, con el campo `agent_assignment` | Asignación manual por lotes desde el Project |
| 4 | Con 0 aprobaciones requeridas y revisión de CODEOWNERS, un PR que no toca rutas protegidas se fusiona solo | Exigir 1 aprobación y usar la aprobación de Copilot restringida a rutas no protegidas, si vuestro plan la ofrece; si no, quedarse en N1 con revisiones rápidas |
| 5 | La fusión automática está disponible en repositorios privados con vuestro plan | Repositorio público, o un flujo que fusione cuando todo esté en verde |
| 6 | Se puede desactivar la aprobación manual de flujos para los PR de Copilot | Un miembro aprueba las ejecuciones dos veces al día |
| 7 | La aprobación de un responsable cuenta cuando el PR lo encargó el PAT del despachador | PAT de otra persona o cuenta de servicio |
| 8 | API de dependencias entre issues y de sub-issues disponibles en vuestro plan | Dependencias solo en `plan/wp.yaml` y lista de tareas en la historia |
| 9 | Opciones de Copilot CLI en modo no interactivo y formato de los agentes personalizados | Ajustar `run_local.sh` y los perfiles |
| 10 | El profesor acepta: agentes de desarrollo autónomos, prompts en inglés y, en su caso, un ejecutor distinto de Copilot | Adaptar idioma y ejecutor a lo que apruebe |
| 11 | El reparto de roles supone 4 personas | Con 3, P2 asume las rutas de P4 |

### 4.11 Guion de la demo final (8 minutos)

1. **(0:00–0:45) El problema.** "Un requisito mal entendido se descubre en integración; aquí lo descubrimos en segundos." Se muestran el AMR y siete requisitos en texto.
2. **(0:45–2:00) Importación y análisis en vivo,** con el modelo LLM que haya configurado el equipo docente. Se ven los patrones asignados y REQ-NF-090 marcado como "no formalizable", con su explicación.
3. **(2:00–3:00) Formalización y aprobación.** IR, frase EARS de *round-trip* y aprobación humana; se muestra cómo se señala la discrepancia entre muestras.
4. **(3:00–4:30) Momento clave.**
   - REQ-SAF-002 → **VIOLADO**, con el contraejemplo de 2 pasos animado en el mapa.
   - El agente Modelador propone la guarda y se acepta.
   - Se reverifica → **SATISFECHO**, con la insolubilidad confirmada por dos motores.
5. **(4:30–5:15) Conflicto.** Se añade REQ-OP-006 → INALCANZABLE, con el subconjunto mínimo {001, 005, 006}.
6. **(5:15–6:15) Hilo digital.** Recorrido con clics desde el requisito hasta:
   - el elemento SysML v2 validado;
   - el PDDL;
   - el plan y el registro de VAL;
   - la prueba pytest generada.
   Se cierra con una consulta SPARQL en vivo.
7. **(6:15–7:30) Ingeniería y proceso.**
   - `make all` en máquina limpia (vídeo acelerado), CI en verde, matriz de trazabilidad y métricas del conjunto dorado.
   - Un componente cualquiera, seguido hacia atrás: issue, sesión del agente, PR, puertas superadas y fusión. Se muestran los datos reales del desarrollo automatizado, incluidos los paquetes que se pararon.
8. **(7:30–8:00) Cierre.** "El LLM propone; la lógica dispone; todo queda trazado." Plan B: si el LLM falla en directo, se pasa a modo *replay* con un comando y la demo continúa idéntica.

---

## 5. Riesgos, limitaciones y advertencias sobre la evidencia

- **Verificación relativa al modelo.** Un veredicto SATISFECHO significa "satisfecho en el dominio curado vX y para los estados iniciales declarados", no en el sistema físico. Validar el dominio frente a la realidad sigue siendo responsabilidad humana (la distinción clásica entre validación y verificación).
- **Alcance lógico.** PDDL cubre alcanzabilidad y seguridad. La vivacidad, la equidad y el tiempo continuo quedan fuera del MVP y se declaran "no formalizable" o "fuera de fragmento".
- **El plan de automatización no se ha ejecutado.** Los ficheros de la sección 4.8 son diseños coherentes con la documentación consultada, no código probado. Sí he ejecutado dos cosas: el dominio y los problemas PDDL de la sección 3.2, con pyperplan en búsqueda en anchura, y el manifiesto de paquetes, con un script de comprobación. El planificador reproduce los siete resultados descritos: plan de 6 acciones para la misión con batería ≥ 20 %, contraejemplo de 2 pasos con el dominio v1, insolubilidad con el v2, plan de 8 acciones para {001, 005}, insolubilidad para {001, 005, 006}, plan para {001, 006} y violación de REQ-OP-004. La lista de la sección 4.10 recoge lo que hay que confirmar antes de fiarse de él.
- **Plataforma en movimiento.** Copilot cambió de modelo de facturación en junio de 2026 y añade funciones de agentes casi cada mes. Varias afirmaciones de la sección 2.11 proceden de fuentes secundarias y están marcadas como tales.
- **Sin evidencia de aceleración.** No hay estudios controlados que respalden una ganancia concreta por paralelizar agentes en un equipo como el vuestro. El experimento de control de la sección 4.9 es pequeño y solo orientativo.
- **Evidencia de preprints.** Varias referencias de 2026 (arXiv 2606.29700, 2608.16637, 2609.09898, 2606.04967) son preprints sin revisión por pares. Las usamos como indicio de tendencia, no como base cuantitativa.
- **Cifras dependientes del modelo.**
  - Los resultados de Planetarium, Text2World o SysMBench corresponden a modelos concretos de 2024–2025. Los modelos que configure el equipo docente pueden rendir mejor o peor; por eso medimos con nuestro propio conjunto dorado.
  - Las cifras de Guan et al. proceden de sus tablas 1 y 2. Los "around 45 errors" que suelen citarse se refieren a otro experimento (diseño abierto de acciones solo en Household).
- **Herramientas en evolución.** Hay que volver a comprobar en el Sprint 0, y fijar en el *lockfile*, el estado de:
  - Copilot SDK (GA el 2 de junio de 2026);
  - OpenSpec 1.2;
  - Spec Kit (conflicto de versiones: 0.14.4 en PyPI frente a etiquetas v1.0.x citadas por terceros);
  - la Pilot Implementation (2026-08).
- **Cobertura no verificada.** No hemos extraído métricas de MetaGPT/ChatDev/AutoGen ni de LINC/SatLM. Tampoco hemos reverificado las especificaciones vigentes de OSLC, MCP y A2A ni los certificados de insolubilidad. Donde se mencionan, es como contexto y no como base de decisiones.
- **Herramientas preferentes.** Cualquier adaptador LLM o agente de desarrollo distinto de Copilot requiere aprobación previa del profesor; se solicita en el Sprint 0.

---

## 6. Referencias de las secciones 2.1 a 2.10

Las fuentes de la sección 2.11 se listan al final de esa sección.

**Requisitos ejecutables y formalización**
- FRET (NASA), guía de redacción de requisitos: https://github.com/NASA-SW-VnV/fret/blob/master/fret-electron/docs/_media/user-interface/writingReqs.md
- Tutorial de FRET (DOI 10.1007/978-3-032-26220-2_21): https://dl.acm.org/doi/10.1007/978-3-032-26220-2_21
- Integración FRET–Copilot (NASA/TM–20220000049): https://ntrs.nasa.gov/api/citations/20220000049/downloads/Technical_Report_Copilot_FRET%20(4).pdf
- LLM para verificación formal de software (arXiv 2507.04857): https://arxiv.org/pdf/2507.04857
- StrictDoc, guía de usuario: https://strictdoc.readthedocs.io/en/stable/sphinx/strictdoc_01_user_guide.html

**Lenguaje natural a especificación formal**
- nl2spec (CAV 2023): https://link.springer.com/chapter/10.1007/978-3-031-37703-7_18
- NL2TL (arXiv 2305.07766): https://arxiv.org/pdf/2305.07766
- ConformalNL2LTL (arXiv 2504.21022): https://arxiv.org/pdf/2504.21022
- Req2LTL (arXiv 2512.17334): https://arxiv.org/html/2512.17334
- VLTL-Bench (arXiv 2507.00877): https://arxiv.org/abs/2507.00877
- SysMBench (arXiv 2508.03215): https://arxiv.org/pdf/2508.03215
- SysTemp (arXiv 2506.21608): https://arxiv.org/pdf/2506.21608

**LLM y planificación automática**
- LLM+P (arXiv 2304.11477): https://arxiv.org/abs/2304.11477
- Guan et al., modelos del mundo con LLM (arXiv 2305.14909): https://arxiv.org/pdf/2305.14909
- LLM-Modulo (ICML 2024): https://proceedings.mlr.press/v235/kambhampati24a.html
- NL2Plan (arXiv 2405.04215): https://arxiv.org/pdf/2405.04215
- Planetarium (arXiv 2407.03321): https://arxiv.org/abs/2407.03321
- Text2World (arXiv 2502.13092): https://arxiv.org/pdf/2502.13092
- Huang y Zhang, límites de los LLM como formalizadores (ACL 2025): https://aclanthology.org/2025.acl-long.242.pdf
- "LLMs as Planning Formalizers", encuesta (ACL Findings 2025): https://aclanthology.org/2025.findings-acl.1291.pdf
- Agent2World (arXiv 2512.22336): https://www.alphaxiv.org/abs/2512.22336
- Preprints de 2026: https://arxiv.org/html/2606.29700, https://arxiv.org/pdf/2608.16637, https://arxiv.org/pdf/2609.09898

**Planificación como verificación**
- Albarghouthi, Baier y McIlraith (ICAPS 2009): https://www.cs.toronto.edu/~sheila/publications/alb-bai-mci-icaps09.pdf
- PDVer: https://www.academia.edu/2832897/PDVer_a_tool_to_verify_PDDL_planning_domains
- Shrinah y Eder (arXiv 1811.09231): https://arxiv.org/pdf/1811.09231
- Validación y verificación de dominios y planes (VVPS 2009): http://www-vvps09.imag.fr/VVPS-papers-4-web/vvps09_3.pdf
- MIPS (arXiv 1107.0025): https://arxiv.org/pdf/1107.0025

**Neuro-simbólico**
- Logic-LM (arXiv 2305.12295): https://arxiv.org/abs/2305.12295

**Herramientas de planificación**
- Unified Planning Framework, documentación: https://unified-planning.readthedocs.io/
- Unified Planning, artículo en SoftwareX: https://www.sciencedirect.com/science/article/pii/S2352711024003820
- Motores disponibles en UPF: https://unified-planning.readthedocs.io/en/latest/engines/01_available_engines.html
- `up-fast-downward`: https://github.com/aiplan4eu/up-fast-downward

**IA generativa para desarrollo**
- OpenSpec: https://github.com/Fission-AI/OpenSpec
- OpenSpec, visión general: https://github.com/Fission-AI/OpenSpec/blob/main/docs/overview.md
- Comparativa de marcos de proceso para agentes (arXiv 2606.04967): https://arxiv.org/pdf/2606.04967
- GitHub Copilot SDK: https://github.com/github/copilot-sdk
- Copilot SDK, disponibilidad general: https://github.blog/changelog/2026-06-02-copilot-sdk-is-now-generally-available/
- Spec Kit en PyPI: https://pypi.org/project/specify-cli/0.14.4/

**Estándares**
- OMG, adopción final de SysML v2: https://www.omg.org/news/releases/pr2025/07-21-25.htm
- SysML v2, release: https://github.com/systems-modeling/sysml-v2-release
- SysML v2 Pilot Implementation, versiones: https://github.com/Systems-Modeling/SysML-v2-Pilot-Implementation/releases
- Syside: https://docs.sensmetry.com/
- SysON: https://mbse-syson.org/
