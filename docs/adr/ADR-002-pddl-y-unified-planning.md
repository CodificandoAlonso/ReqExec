# ADR-002: PDDL clásico sobre un dominio curado, con motores instalables por pip

- **Estado:** aceptada (octubre de 2026)
- Requisitos: RF-04, RF-05, RF-06, RNF-04

## Contexto

El plan inicial usaba una imagen Docker con cuatro motores (Fast Downward, pyperplan,
Madagascar y VAL). Mantenerla costaba más de lo que aportaba.

## Decisión

- Dominio PDDL STRIPS con tipos, escrito y versionado por el equipo (`domains/amr-cell/`).
  El sistema no genera dominios en ejecución.
- Acceso a los motores con unified-planning: Fast Downward (`up-fast-downward`, por pip) como
  motor principal y pyperplan como alternativa. Por defecto se busca el plan óptimo, para que
  la evidencia sea la más corta.
- Los planes se validan con el validador secuencial de unified-planning en lugar de VAL.

## Consecuencias

- `uv sync` basta para tener motores; no hace falta Docker para desarrollar.
- Fast Downward demuestra la insatisfacibilidad (`UNSOLVABLE_PROVEN`), necesaria para los
  veredictos de seguridad y de conflicto.
- Sin VAL perdemos un validador "externo"; si el profesor lo pide, se puede añadir como
  segundo validador.
