# Sprint 1 · Planificación y diseño

- **Fechas:** jueves 22 de octubre – miércoles 4 de noviembre de 2026
- **Planificador:** [Sprint 1 en el GitHub Project](https://github.com/users/CodificandoAlonso/projects/3)
- **Objetivos específicos:** OE1 (estado de la cuestión) y OE2 (arquitectura)

## Objetivo del sprint

Partir del planteamiento validado en clase (Actividad 0, etiqueta `v0.1-planteamiento`) y dejar
definido **qué** se construye y **cómo**: requisitos del sistema, decisiones de arquitectura,
repositorio y CI configurados, la IR tipada y el dominio de la célula AMR con su oráculo, antes
de escribir el núcleo.

## Historias

| Historia | Título | Responsable | Estado |
|---|---|---|---|
| HU-01 | Preparar el repositorio y el entorno de desarrollo | Héctor | Hecha |
| HU-02 | Especificar los requisitos del sistema y las decisiones de arquitectura | Alberto | Hecha |
| HU-03 | Configurar GitHub y el pipeline de CI con trazabilidad | Héctor | Hecha |
| HU-04 | Diseñar la arquitectura y validar el Copilot SDK | Arturo | Hecha |
| HU-05 | Definir la IR tipada, el dominio de la célula AMR y el oráculo de la demo | Raúl | Hecha |

## Incremento

- Proyecto Python con `uv`, `ruff`, `mypy` y `pytest`; `make check` como puerta de calidad.
- `docs/requisitos.md` con 17 requisitos funcionales y 6 no funcionales, todos *Pendiente*.
- ADR-001 a ADR-007 y arquitectura con la frontera entre el LLM y el núcleo determinista.
- Pipeline de CI (`ci.yml`) y matriz de trazabilidad Requisitos ↔ ADR ↔ Componentes ↔ Pruebas
  (`scripts/trazabilidad.py`), que se comprueba desde el primer día.
- Modelo de la IR (`model.py`): cinco patrones de requisito más *no formalizable* y los
  veredictos; núcleo ontológico (`core.yaml`, `core-v1.pddl`, `core.ttl`) y perfil `amr-cell`.
- Requisitos de la demo con su veredicto esperado (`examples/amr-cell/requirements.yaml`),
  fijados **antes** de implementar el verificador.
- Spike del GitHub Copilot SDK con BYOK: funciona con OpenAI, Anthropic y Azure y permite el
  modo replay sin red (ADR-003).

## Sprint review (4 de noviembre)

Se revisaron los requisitos y los ADR con todo el equipo, se recorrió el perfil de la célula AMR
(zonas, acciones, guardas de acceso y batería) y se comprobó a mano el veredicto esperado de
cada requisito de la demo, incluido el conflicto REQ-OP-001/005/006. Quedan terminados OE1, con
el estado de la cuestión del planteamiento y del plan v3, y OE2.

## Retrospectiva

**Bien**

- Escribir los requisitos y el oráculo antes del código dio un criterio de terminado claro para
  el resto del proyecto.
- La trazabilidad automática desde el primer commit evita reconstruirla al final.

**A mejorar**

- Dedicamos los primeros días al plan v3 (66 paquetes de trabajo y un arnés de agentes). Era
  demasiado proceso para un equipo de cinco y siete semanas, y lo descartamos (ADR-007).
- El sprint no produjo nada ejecutable de punta a punta.

**Acciones para el Sprint 2**

- Construir primero el flujo completo texto → IR → PDDL → veredicto con el LLM en modo replay,
  y ampliar después.
- Una rama por historia y `make check` en verde antes de integrar.
