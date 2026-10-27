# ADR-007: Se abandona el plan de desarrollo con agentes autónomos

- **Estado:** aceptada (27 de octubre de 2026)

## Contexto

El plan v3 (`docs/archivo/plan-v3.md`), preparado antes de crear el repositorio, organizaba el
desarrollo para agentes de IA en paralelo y sin supervisión: 66 paquetes de trabajo, 99 issues,
contratos congelados, zonas de escritura, 7 workflows y guardias de CI. Al planificar el
Sprint 1 estimamos que solo montar esa infraestructura ocuparía el primer mes sin producir
ninguna funcionalidad del producto.

## Decisión

- No se monta el arnés de agentes ni se crean las issues del plan v3; el plan queda archivado.
- Se construye primero un producto funcional de punta a punta y se itera sobre él.
- Se conservan la idea (ADR-001), el caso del robot (dominio `amr-cell`) y el estado del arte
  del plan v3, que sigue sirviendo para la memoria.

## Consecuencias

- El repositorio tiene unos 15 directorios en lugar de los 140 que preveía el plan v3.
- La IA generativa sigue presente en el producto (ADR-003) y en el proceso (asistentes de
  código), sin un arnés propio.
