# Imagen de ReqExec: API + web en el puerto 8000.
#   docker build -t reqexec .
#   docker run -p 8000:8000 reqexec                      # LLM en modo replay (sin red)
#   docker run -p 8000:8000 -e REQEXEC_LLM_PROVIDER=anthropic -e REQEXEC_LLM_MODEL=... \
#              -e REQEXEC_LLM_API_KEY=... reqexec          # LLM real vía Copilot SDK (BYOK)
FROM python:3.12-slim

RUN pip install --no-cache-dir "uv>=0.5,<1"
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH=/opt/venv/bin:$PATH COPILOT_CLI_EXTRACT_DIR=/opt/copilot-runtime

WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src ./src
COPY domains ./domains
COPY examples ./examples
RUN uv sync --frozen --no-dev

# Runtime del Copilot SDK descargado en la construcción: el contenedor no necesita
# descargar nada al arrancar. Con WITH_COPILOT_RUNTIME=0 la imagen solo sirve el modo replay.
ARG WITH_COPILOT_RUNTIME=1
RUN if [ "$WITH_COPILOT_RUNTIME" = "1" ]; then python -m copilot download-runtime \
    && chmod -R a+rX /opt/copilot-runtime; fi
ENV COPILOT_SKIP_CLI_DOWNLOAD=1

RUN useradd -m -u 10001 reqexec && chown -R reqexec /app/domains  # la web guarda perfiles nuevos
USER reqexec
# Fast Downward escribe ficheros temporales en el directorio actual: debe ser escribible.
WORKDIR /home/reqexec
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --retries=5 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health')"
CMD ["reqexec", "serve", "--host", "0.0.0.0", "--port", "8000"]
