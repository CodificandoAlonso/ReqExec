# Sprint 2 · Núcleo verificable

- **Fechas:** jueves 5 – miércoles 18 de noviembre de 2026
- **Planificador:** [Sprint 2 en el GitHub Project](https://github.com/users/CodificandoAlonso/projects/3)
- **Objetivo específico:** OE3 (primera mitad: el núcleo)

## Objetivo del sprint

Tener el núcleo determinista funcionando de punta a punta: un requisito aprobado se compila a
un problema PDDL, un planificador decide el veredicto y la evidencia se valida, con el
formalizador LLM en modo replay para que todo funcione sin red.

## Historias

| Historia | Título | Responsable | Estado |
|---|---|---|---|
| HU-06 | Compilar requisitos aprobados a problemas PDDL sobre el dominio universal | Raúl | Hecha |
| HU-07 | Verificar requisitos con un planificador y validar la evidencia | Raúl | Hecha |
| HU-08 | Formalizar requisitos con el LLM (Copilot SDK) y modo replay | Raúl | Hecha |
| HU-09 | Aprobar la IR y generar el informe de verificación | Andrea | Hecha |
| HU-10 | Exportar el núcleo y los perfiles a OWL | Arturo | Hecha |

## Incremento

- `ontology/universal.py`: el perfil y la IR aprobada se compilan a un problema PDDL sobre el
  núcleo `core-v1.pddl`, de forma determinista (ADR-010).
- `planner.py`: Fast Downward (óptimo) con pyperplan de respaldo vía unified-planning; todo
  plan se valida antes de mostrarse.
- `verifier.py`: veredicto por patrón (SATISFIED, VIOLATED, UNREACHABLE, UNKNOWN,
  NOT_FORMALIZABLE), consistencia del conjunto y subconjunto mínimo en conflicto.
- `llm.py`: *prompt* con el vocabulario del perfil, GitHub Copilot SDK con BYOK y modo replay
  con respuestas grabadas (`llm-cache.yaml`).
- `workspace.py`: ningún requisito se verifica sin aprobar su IR; editarla la desaprueba.
- `report.py`: informe HTML con texto, IR, veredicto, plan y problema PDDL.
- `test_examples.py`: el oráculo funcional; los 8 requisitos de la demo dan su veredicto
  esperado y se detecta el conflicto REQ-OP-001/005/006.

## Sprint review (18 de noviembre)

Demostración en consola con las pruebas funcionales: los 8 veredictos coinciden con el oráculo,
REQ-OP-004 se viola con un contraejemplo validado y el conjunto REQ-OP-001/005/006 se marca como
inconsistente. Se repitió la verificación varias veces con el mismo resultado (RNF-02). Pasan a
*Hecho* RF-02 a RF-07, RF-09, RNF-01, RNF-02, RNF-03 y RNF-05.

## Retrospectiva

**Bien**

- El modo replay permite que la CI y las pruebas no dependan de la red ni de una clave de API.
- Separar el LLM del núcleo (ADR-001) hace que los fallos sean fáciles de localizar: o la IR es
  incorrecta, o el dominio no la admite.

**A mejorar**

- Los requisitos solo se pueden cargar desde nuestro YAML; el enunciado pide estándares
  (ReqIF, SysML v2, OSLC).
- Todavía no hay interfaz: la demo se enseña con pruebas y el informe HTML.

**Acciones para el Sprint 3**

- Un modelo canónico de requisito (ISO/IEC/IEEE 29148) por el que pasen todos los formatos, con
  una prueba de equivalencia entre ellos.
- API REST y web para la demo.
- Probar el núcleo universal con un segundo dominio sin escribir código nuevo.
