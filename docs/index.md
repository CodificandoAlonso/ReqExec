# ReqExec

**Requisitos en lenguaje natural → veredictos verificables.** Un LLM traduce cada requisito a
una representación tipada, una persona la aprueba y un planificador PDDL demuestra si se cumple,
con un plan validado como evidencia.

## Pruébalo en 2 minutos

Solo hace falta **Docker**. La imagen es pública y se publica sola en cada cambio de `main`.

=== "1 · Con tu clave de IA (recomendado)"

    Con un token de GitHub de una cuenta con **GitHub Copilot**:

    ```bash
    docker run --rm -p 8000:8000 \
      -e REQEXEC_LLM_PROVIDER=copilot \
      -e GH_TOKEN=<tu-token-de-github> \
      ghcr.io/codificandoalonso/reqexec:main
    ```

    ¿Otra IA? Cambia las variables (BYOK, clave propia):

    | Proveedor | Variables |
    |---|---|
    | GitHub Copilot | `REQEXEC_LLM_PROVIDER=copilot` · `GH_TOKEN=<token>` |
    | OpenAI | `REQEXEC_LLM_PROVIDER=openai` · `REQEXEC_LLM_API_KEY=<clave>` · `REQEXEC_LLM_MODEL=<modelo>` · `REQEXEC_LLM_BASE_URL=https://api.openai.com/v1` |
    | Anthropic | `REQEXEC_LLM_PROVIDER=anthropic` · `REQEXEC_LLM_API_KEY=<clave>` · `REQEXEC_LLM_MODEL=<modelo>` · `REQEXEC_LLM_BASE_URL=https://api.anthropic.com` |
    | Azure OpenAI | `REQEXEC_LLM_PROVIDER=azure` · `REQEXEC_LLM_API_KEY=<clave>` · `REQEXEC_LLM_MODEL=<despliegue>` · `REQEXEC_LLM_BASE_URL=<tu endpoint>` |

=== "2 · Sin clave"

    Funciona igual con las respuestas del LLM grabadas (modo *replay*): todo menos escribir
    requisitos nuevos y la demo 3.

    ```bash
    docker run --rm -p 8000:8000 ghcr.io/codificandoalonso/reqexec:main
    ```

=== "3 · Desde el código (comando único)"

    Con Docker, make, git y [uv](https://docs.astral.sh/uv/). Construye, prueba, documenta,
    despliega y arranca, sin pasos manuales:

    ```bash
    git clone https://github.com/CodificandoAlonso/ReqExec.git && cd ReqExec
    printf 'REQEXEC_LLM_PROVIDER=copilot\nGH_TOKEN=<tu-token-de-github>\n' > .env   # opcional
    make all
    ```

    El fichero `.env` (sin comillas en los valores) está ignorado por git: la clave nunca se sube.

Después abre **<http://localhost:8000>**. Arriba a la derecha verás qué IA está activa
(«IA: copilot» o «IA: respuestas grabadas»).

## Qué ver en 1 minuto

![Inicio de la web: proyectos de demostración](img/web-inicio.png)

1. **Demo 1 · Célula AMR → Abrir.** Ocho requisitos de un robot móvil, ya aprobados.
2. **Verificar todo.** Cada requisito recibe su veredicto: *se cumple*, *se incumple*,
   *inalcanzable* o *no formalizable*.
3. **REQ-OP-004 → ▶.** El contraejemplo se reproduce paso a paso en el mapa: el robot entrega la
   pieza sin inspeccionar.

    ![Un requisito incumplido con su contraejemplo en el mapa](img/web-contraejemplo.png)

4. **Comprobar consistencia.** Tres requisitos que por separado se cumplen no se pueden cumplir a
   la vez: ReqExec señala el subconjunto mínimo en conflicto.
5. **Con clave: Nuevo requisito.** Escribe uno en español; la IA lo formaliza, tú lo apruebas y el
   planificador lo verifica.

La API REST está en <http://localhost:8000/docs> (OpenAPI).

## Cómo funciona

```mermaid
flowchart LR
    T[Texto] -->|LLM, Copilot SDK| IR[IR tipada]
    IR -->|aprobación humana| A[IR aprobada]
    A --> P[Problema PDDL] -->|planificador| V[Veredicto + plan validado]
```

El LLM solo propone la representación; el veredicto lo decide el planificador, así que es
reproducible y trae evidencia. Lo explica la [arquitectura](arquitectura.md); el
[planteamiento](00-planteamiento.md) recoge el problema y la hipótesis, y la
[evaluación](generado/evaluacion.md) la mide frente a un LLM que juzga sin verificador.
