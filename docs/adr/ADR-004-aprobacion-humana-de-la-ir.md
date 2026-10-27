# ADR-004: Ninguna IR se verifica sin aprobación humana

- **Estado:** aceptada (octubre de 2026)
- Requisitos: RF-03, RF-08

## Contexto

La traducción del LLM puede ser plausible y equivocada. Un veredicto sobre una IR mal
interpretada es peor que no tener veredicto.

## Decisión

Cada IR nace con `approved: false`. La web muestra la reformulación EARS y la interpretación
del LLM; una persona la aprueba (o la edita) antes de verificar. Editar una IR retira la
aprobación. El verificador devuelve `UNKNOWN` para una IR sin aprobar.

## Consecuencias

- El flujo de la demo tiene un paso humano explícito, que es además un argumento para el panel.
- La CLI (`reqexec verify`) aprueba automáticamente los ficheros que carga: son requisitos ya
  revisados (los ejemplos).
