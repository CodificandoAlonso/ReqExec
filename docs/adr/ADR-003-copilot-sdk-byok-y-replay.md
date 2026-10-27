# ADR-003: GitHub Copilot SDK con BYOK, y modo replay sin red

- **Estado:** aceptada (octubre de 2026)
- Requisitos: RF-02, RNF-01, RNF-03

## Contexto

El enunciado obliga a usar IA generativa, preferentemente con OpenSpec o GitHub Copilot SDK.
Las pruebas y la CI deben ser deterministas y no pueden depender de una clave de API.

## Decisión

- El formalizador usa GitHub Copilot SDK (`src/reqexec/llm.py`). Con
  `REQEXEC_LLM_PROVIDER=copilot` usa la cuenta de Copilot; con `openai`, `anthropic` o
  `azure` usa BYOK (clave propia, `REQEXEC_LLM_API_KEY`). La sesión se crea sin herramientas
  y con un *system prompt* propio.
- `REQEXEC_LLM_PROVIDER=replay` (por defecto) devuelve respuestas grabadas
  (`examples/amr-cell/llm-cache.yaml`). `REQEXEC_LLM_RECORD=1` graba las respuestas del LLM
  real en `build/llm-cache.yaml`, o en `REQEXEC_LLM_CACHE` si se indica: el oráculo solo se
  amplía a propósito.

## Consecuencias

- La CI, las pruebas y la demo funcionan sin red y siempre igual.
- Probado contra un servidor OpenAI simulado: el SDK descarga su *runtime* (unos 150 MB) la
  primera vez; la imagen Docker lo trae ya descargado.
- `list_models()` no funciona en BYOK sin cuenta de GitHub (ver
  `docs/archivo/spike-copilot-sdk-byok.md`); el modelo se fija con `REQEXEC_LLM_MODEL`.
