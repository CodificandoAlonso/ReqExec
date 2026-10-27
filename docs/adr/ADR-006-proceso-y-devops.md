# ADR-006: GitHub Flow, Scrum ligero y dos workflows de CI/CD

- **Estado:** aceptada (octubre de 2026)
- Requisitos: RNF-04, RNF-05

## Contexto

El enunciado exige Scrum en GitHub (sprints, issues, etiquetas, ramas), CI con pruebas
unitarias y funcionales, métricas de calidad, CD y un comando único. El plan inicial lo cubría
con 7 workflows, un arnés de agentes y 99 issues.

## Decisión

- **Ramas:** GitHub Flow. `main` siempre en verde; una rama por tarea
  (`feat/...`, `fix/...`, `docs/...`); se integra por *pull request*.
- **Commits:** Conventional Commits.
- **Scrum:** un GitHub Project como planificador de sprints: cada sprint es una iteración y
  cada historia de usuario (HU-xx), una fila con estado, responsable, fechas, objetivo,
  requisitos y rama. Las issues quedan para errores. El registro del proceso va en
  `docs/proceso/`.
- **CI** (`.github/workflows/ci.yml`), en cada PR y en cada push a `main`:
  - job `check`: `make check` (lint, tipos, pruebas con cobertura, trazabilidad) y `make docs`,
    que sube la documentación generada como artefacto;
  - job `all`: `make all` en una máquina limpia (instala, comprueba, construye la imagen,
    la despliega y la prueba). En los push a `main`, publica esa misma imagen en GHCR
    (`:main` y `:sha-<commit>`).
- **CD** (`.github/workflows/release.yml`): al etiquetar `v*`, repite las comprobaciones,
  publica la imagen en GHCR y crea una release con el `.tgz` del repositorio y la documentación.
- **Comando único:** `make all`.

## Consecuencias

- Dos workflows en lugar de siete; cualquier miembro del equipo entiende el pipeline.
