# ADR-001: El LLM solo traduce a una IR; el veredicto lo decide un planificador

- **Estado:** aceptada (octubre de 2026)
- Requisitos: RF-02, RF-04, RF-05, RNF-02

## Contexto

Los LLM generan PDDL sintácticamente válido con facilidad, pero semánticamente correcto con
mucha menos frecuencia (Planetarium, NAACL 2025: 94 % resoluble, 25 % correcto). Si el LLM
genera el modelo o decide el veredicto, el resultado no es reproducible ni defendible.

## Decisión

El LLM solo rellena una representación intermedia (IR) tipada y cerrada (`src/reqexec/model.py`)
con el vocabulario del dominio. A partir de la IR todo es determinista: compilación a PDDL,
planificación y validación del plan.

## Consecuencias

- Ningún veredicto depende del LLM: con la misma IR, el mismo resultado.
- Solo se pueden verificar los patrones que la IR sabe expresar (6); lo demás es
  `NOT_FORMALIZABLE`, y el sistema lo dice en lugar de inventar.
