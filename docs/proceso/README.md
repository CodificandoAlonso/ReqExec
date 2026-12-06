# Proceso (Scrum)

Scrum ligero en GitHub, adaptado a un equipo de cinco personas y a un calendario de siete
semanas (entrega y defensa el 10 de diciembre de 2026).

- **Planificador de sprints:** un [GitHub Project](https://github.com/users/CodificandoAlonso/projects/3). Cada sprint es una iteración con
  sus fechas; cada historia de usuario (HU-xx) y cada objetivo específico del planteamiento
  (OE1–OE5, como épicas) es una fila con estado, responsable, fechas de inicio y fin, objetivo,
  tipo, prioridad, requisitos y rama. Las issues de GitHub quedan para informar de errores.
- **Sprints de dos semanas**, de jueves a miércoles. La planificación se hace el jueves, en la
  sesión de clase; la *review* y la retrospectiva, el miércoles en que se cierra el sprint.
- **Una rama por historia** (`feat/…`, `docs/…`, `ci/…`, `test/…`), desarrollada por su
  responsable, que la integra en `main` cuando `make check` está en verde. Los commits y la
  integración llevan el identificador de la historia (`HU-07`).
- **Definición de terminado:** el código tiene pruebas y pasa `make check` (lint, tipos,
  cobertura ≥ 80 % y trazabilidad); el requisito afectado está actualizado en
  `docs/requisitos.md`; si hubo una decisión de diseño, tiene su ADR.

## Sprints

| Sprint | Fechas (2026) | Objetivos | Estado |
|---|---|---|---|
| [Sprint 1 · Planificación y diseño](sprint-1.md) | 22 oct – 4 nov | OE1, OE2 | Cerrado |
| [Sprint 2 · Núcleo verificable](sprint-2.md) | 5 – 18 nov | OE3 | Cerrado |
| [Sprint 3 · Integración y estándares](sprint-3.md) | 19 nov – 2 dic | OE3, OE4 | Cerrado |
| [Sprint 4 · Pruebas, calidad y cierre](sprint-4.md) | 3 – 6 dic | OE4, OE5 | Cerrado |

## Roles

| Rol | Persona |
|---|---|
| Product Owner | @Ragarr |
| Scrum Master / líder | @seniorbeto |
| Desarrollo | @CodificandoAlonso, @lopsal-1331, @Arturo-Hernanz-CM |

La evaluación 360º del equipo y del líder se hace al cierre del Sprint 4.
