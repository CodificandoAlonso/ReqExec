# ReqExec: punto de entrada único. `make help` lista los objetivos.
#
#   make all     instala, comprueba, documenta, construye la imagen, la despliega y la prueba
#   make check   lo que hay que pasar antes de subir cambios (lo mismo que la CI)

SHELL := /bin/bash
# Donde deja uv su instalador: así `make install` funciona en una máquina limpia.
export PATH := $(HOME)/.local/bin:$(PATH)
.DEFAULT_GOAL := help

RUN    := uv run
IMAGE  ?= reqexec:local
NAME   ?= reqexec
PORT   ?= 8000
GRUPO  ?= reqexec

# Variables de .env (si existe) para todos los objetivos; los valores van sin comillas
-include .env
export

.PHONY: help
help: ## Lista los objetivos
	@grep -hE '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "  %-12s %s\n",$$1,$$2}'

# --- entorno -------------------------------------------------------------------------------

.PHONY: install
install: ## Instala uv (si falta) y las dependencias en .venv
	@command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh
	uv sync --frozen

# --- calidad -------------------------------------------------------------------------------

.PHONY: lint
lint: ## Estilo y formato (ruff)
	$(RUN) ruff check .
	$(RUN) ruff format --check .

.PHONY: format
format: ## Aplica el formato y los arreglos automáticos de ruff
	$(RUN) ruff check --fix .
	$(RUN) ruff format .

.PHONY: typecheck
typecheck: ## Tipos (mypy)
	$(RUN) mypy

.PHONY: test
test: ## Pruebas unitarias y funcionales con cobertura (mínimo 80 %)
	$(RUN) pytest --cov --cov-report=term --cov-report=xml --cov-fail-under=80

.PHONY: trace
trace: ## Matriz de trazabilidad (falla si un requisito hecho no tiene prueba)
	$(RUN) python scripts/trazabilidad.py

.PHONY: quality
quality: ## Métricas de calidad del código (complejidad e índice de mantenibilidad)
	@mkdir -p build/docs
	{ echo "# Métricas de calidad"; echo; echo '```text'; \
	  echo "## Complejidad ciclomática (radon cc)"; $(RUN) radon cc -s -a src; \
	  echo; echo "## Índice de mantenibilidad (radon mi)"; $(RUN) radon mi -s src; \
	  echo '```'; } > build/docs/calidad.md
	@echo "Métricas: build/docs/calidad.md"

.PHONY: check
check: lint typecheck test trace ## Todo lo que comprueba la CI

# --- documentación y demo ------------------------------------------------------------------

.PHONY: eval
eval: ## Evalúa la hipótesis (P1-P4) con el conjunto dorado: build/docs/evaluacion.md
	REQEXEC_LLM_PROVIDER=replay REQEXEC_LLM_RECORD= $(RUN) python -m reqexec.evaluation

.PHONY: eval-judge
eval-judge: ## Graba las respuestas del LLM juez (necesita un LLM real) y evalúa
	$(RUN) python -m reqexec.evaluation --record-judge

.PHONY: docs
docs: trace quality eval ## Genera la documentación en build/docs
	$(RUN) python -c "import json; from reqexec.api import app; print(json.dumps(app.openapi(), indent=2, ensure_ascii=False))" > build/docs/openapi.json
	REQEXEC_LLM_PROVIDER=replay REQEXEC_LLM_RECORD= $(RUN) reqexec verify --report build/docs/informe-demo.html \
	    --trace build/docs/trazabilidad-demo.ttl > build/docs/demo.txt
	@echo "Documentación generada en build/docs/"

.PHONY: site
site: docs ## Web de la documentación en build/site (la que se publica en GitHub Pages)
	rm -rf docs/generado && cp -r build/docs docs/generado
	NO_MKDOCS_2_WARNING=1 $(RUN) mkdocs build --site-dir build/site

.PHONY: slides
slides: ## Presentación de la defensa (LaTeX, plantilla UC3M) en presentacion/ReqExec.pdf
	git submodule update --init presentacion/plantillas
	cd presentacion && TEXINPUTS=.:plantillas/beamer-uc3m//: latexmk -lualatex -interaction=nonstopmode \
	    -halt-on-error -outdir=build ReqExec.tex && cp build/ReqExec.pdf ReqExec.pdf

.PHONY: demo
demo: ## Verifica los requisitos de ejemplo en consola y genera build/report.html
	$(RUN) reqexec demo

.PHONY: demo-hospital
demo-hospital: ## Segundo dominio (perfil hospital) desde Excel, con informe y biblioteca
	@mkdir -p build
	$(RUN) reqexec verify examples/hospital-logistics/requirements.xlsx --profile hospital-logistics \
	    --report build/hospital.html --library build/requirements.db

.PHONY: demo-live
demo-live: ## Tercer dominio desde documentos: el LLM propone el perfil y formaliza (LLM real)
	@mkdir -p build/warehouse
	$(RUN) reqexec propose-profile --name warehouse --requirements examples/warehouse/requirements.reqif \
	    --system examples/warehouse/descripcion.md \
	    --docs examples/warehouse/normas-almacen.pdf examples/warehouse/procedimiento-precintado.docx \
	    -o build/warehouse/profile.yaml
	REQEXEC_LLM_RECORD=1 REQEXEC_LLM_CACHE=build/warehouse/llm-cache.yaml \
	    $(RUN) reqexec verify examples/warehouse/requirements.reqif --profile build/warehouse/profile.yaml \
	    --policy all --report build/warehouse.html

SYSML_API ?= http://127.0.0.1:9000

.PHONY: sysml-api
sysml-api: ## Arranca el repositorio SysML v2 de referencia (Pilot Implementation, Docker)
	docker compose -f compose.sysml-api.yml up -d
	@echo "Esperando a la SysML v2 API en $(SYSML_API)…"
	@for i in $$(seq 1 90); do curl -fs $(SYSML_API)/projects >/dev/null && exit 0; sleep 2; done; \
	    echo "La SysML v2 API no responde"; exit 1

.PHONY: demo-sysml
demo-sysml: sysml-api ## Publica la demo en el repositorio SysML v2 y la verifica leyendo de él
	@mkdir -p build
	uri=$$($(RUN) reqexec publish examples/amr-cell/requirements.sysml $(SYSML_API) \
	    --name AmrCellRequirements) && echo "Origen: $$uri" && \
	    $(RUN) reqexec verify "$$uri" --no-llm --report build/sysml-api.html

.PHONY: sysml-api-stop
sysml-api-stop: ## Para el repositorio SysML v2 (y borra sus datos)
	docker compose -f compose.sysml-api.yml down

.PHONY: examples
examples: ## Regenera los ejemplos en todos los formatos, la plantilla, el OWL y el JSON Schema
	$(RUN) reqexec examples

.PHONY: run
run: ## Arranca la API y la web en local (http://127.0.0.1:8000)
	$(RUN) reqexec serve --port $(PORT)

# --- despliegue ----------------------------------------------------------------------------

.PHONY: docker-build
docker-build: ## Construye la imagen Docker
	docker build -t $(IMAGE) .

.PHONY: deploy
deploy: ## Despliega la imagen en un contenedor (http://localhost:8000)
	-docker rm -f $(NAME) >/dev/null 2>&1
	docker run -d --name $(NAME) -p $(PORT):8000 --env-file <(env | grep -E '^(REQEXEC_|GH_TOKEN=|GITHUB_TOKEN=|COPILOT_GITHUB_TOKEN=)' | grep -v '^REQEXEC_LLM_RECORD=' || true) $(IMAGE)

.PHONY: smoke
smoke: ## Comprueba que el contenedor responde y verifica la demo a través de la API
	@for i in $$(seq 1 30); do curl -fs http://localhost:$(PORT)/api/health >/dev/null && break; sleep 1; done
	curl -fs http://localhost:$(PORT)/api/health
	@echo
	curl -fs -X POST http://localhost:$(PORT)/api/demo >/dev/null
	curl -fs -X POST http://localhost:$(PORT)/api/consistency | tee /dev/stderr | grep -q '"consistent":false'
	@echo
	@echo "Desplegado: http://localhost:$(PORT)"

.PHONY: stop
stop: ## Para el contenedor
	docker rm -f $(NAME)

.PHONY: all
all: install check docs docker-build deploy smoke ## Construye, prueba, documenta, despliega y ejecuta

# --- entrega -------------------------------------------------------------------------------

.PHONY: package
package: ## Empaqueta el repositorio en dist/$(GRUPO).tgz para Aula Global
	@mkdir -p dist
	tar --exclude=.venv --exclude=build --exclude=dist --exclude='__pycache__' \
	    --exclude='.*_cache' -czf dist/$(GRUPO).tgz .
	@echo "Entrega: dist/$(GRUPO).tgz"

.PHONY: clean
clean: ## Borra las salidas generadas
	rm -rf build dist .coverage coverage.xml .pytest_cache .mypy_cache .ruff_cache
