# ADR-005: Un único paquete Python con API FastAPI y web estática

- **Estado:** aceptada (octubre de 2026)
- Requisitos: RF-09, RF-10, RNF-04

## Contexto

El equipo es pequeño y el tiempo, limitado. El plan inicial tenía unas 60 carpetas de módulos.

## Decisión

Un único paquete `src/reqexec/` con un módulo por responsabilidad (modelo, dominio,
compilador, planificador, verificador, LLM, espacio de trabajo, informe, API y CLI). La web es
un único `index.html` con JavaScript sin dependencias que la API sirve en `/`. El estado se
guarda en memoria.

## Consecuencias

- Una sola imagen Docker y un solo proceso.
- Sin persistencia: al reiniciar se pierden los requisitos (para la demo basta con
  «Cargar demo»). Si hace falta, se añadirá un guardado en fichero.
