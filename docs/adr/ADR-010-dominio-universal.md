# ADR-010: Dominio universal: núcleo ontológico + perfiles declarativos

- **Estado:** propuesta (noviembre de 2026); las versiones de diseño, sustituidas por ADR-013
- Requisitos: RF-16, RF-04, RNF-02

## Contexto

La opción inmediata era un compilador escrito a medida para amr-cell, que conociera
`location`, `level` y `part`, la batería y la puerta de Z1. Cada dominio nuevo exigiría otro
PDDL y otro compilador, y el LLM vería un vocabulario distinto en cada caso. El planteamiento
pide además demostrar el sistema con más de un dominio.

Estado del arte que orienta la decisión:

- **IEEE 1872-2015** (CORA, ontologías de robótica y automatización) e **IEEE 1872.2-2021**
  (AuR, robótica autónoma) separan un **núcleo** común, construido sobre una ontología
  superior (SUMO), de las extensiones de dominio. **IEEE 1872.1-2024** normaliza la
  representación de tareas de robots.
- Menghi et al., *Specification Patterns for Robotic Missions*, IEEE TSE 47(10), 2021:
  los patrones de misión son independientes del dominio; el vocabulario no lo era.
- Nabizada et al., IEEE ETFA 2025 (semántica de planificación en modelos SysML → PDDL) e
  IEEE CASE 2026 (de modelos de capacidades AAS a PDDL): el PDDL puede derivarse de un modelo
  semántico de capacidades en vez de escribirse a mano por dominio.
- Trabajos de ontologías de capacidades y habilidades en fabricación (p. ej. Köcher et al.,
  IEEE ETFA 2022; da Silva et al., IEEE ETFA 2024): «capacidad que una ubicación ofrece y que
  transforma un objeto» es el concepto común a inspeccionar, etiquetar, esterilizar…

## Decisión

1. **Núcleo** (`ontology/core.yaml`, `core-v1.pddl`): 5 clases (Agent, Location, Item,
   Capability, ResourceLevel), 5 propiedades de estado, 1 recurso y 5 acciones (navigate,
   recharge, pick, perform, place), con alineamientos **propuestos** a CORA, SUMO, SOSA y BFO
   y exportación OWL (`core.ttl`). Un único PDDL **curado** (se mantiene ADR-002: el sistema
   no genera dominios en ejecución), multiagente (todos los predicados llevan el agente).
2. **Perfiles** (`domains/<nombre>/profile.yaml`): subclases, individuos, alias de
   vocabulario (`position` → `agent_location` con sujeto `amr`), escenario y **versiones de
   diseño** (p. ej. `access_control: not_enforced`). Sin PDDL ni código. Se validan contra el
   núcleo al cargar (tipos de cada individuo en cada rol).
3. **Compilador genérico** (`UniversalDomain.build_problem`) y **verificador**
   (`UniversalVerifier`, subclase del del núcleo que solo cambia la construcción del problema:
   misma semántica de veredictos, misma validación de planes, mismo conflicto mínimo).
4. **Comprobación de tipos** en `check`: además de «el objeto existe», se comprueba que el
   sujeto y el valor de cada condición son de la clase que exige la propiedad del núcleo.
5. **Equivalencia como criterio de aceptación**: el perfil amr-cell debe reproducir los
   veredictos del oráculo de la demo en v1 y v2, con planes de la misma longitud y el mismo
   conflicto mínimo. El fallo de diseño de v1 se modela como una versión del perfil que no
   aplica el control de acceso, no como otro PDDL.

## Alternativas descartadas

- *Generar el PDDL desde la ontología en cada ejecución*: más flexible, pero reabre ADR-002
  (modelos no revisados por personas). Se deja como evolución: el núcleo ya tiene la
  información para hacerlo.
- *Importar CORA/SUMO completos (OWL) y razonar con un razonador DL*: añade dependencias
  pesadas y no aporta a la planificación clásica; basta con alinear.
- *Un PDDL por dominio con «interfaz» común*: no evita escribir un compilador por dominio.

## Consecuencias

- Un dominio nuevo es un YAML de ~80 líneas (`hospital-logistics` lo demuestra: otro
  vocabulario, dos capacidades, jerarquía de clases de dos niveles y otro mapa).
- Generalizaciones respecto a amr-cell: `inspect` pasa a ser prohibible (perform tiene
  habilitador), los planes muestran las acciones del núcleo (`navigate`) y se traducen al
  vocabulario del perfil para presentarlos (`move`).
- Límites del núcleo v1: un único recurso por perfil, invariantes globales a todos los agentes,
  sin acciones temporales ni numéricas (PDDL 2.1). La siguiente versión del núcleo
  (`core-v2.pddl`) puede añadirlos sin romper los perfiles existentes.
