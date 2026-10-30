# Spike H-02.2: Copilot SDK (Python) en Docker con BYOK

> **Documento histórico.** Spike hecho para el plan v3 (versiones de SDK y *runtime* de aquel
> día). La decisión vigente está en [ADR-003](../adr/ADR-003-copilot-sdk-byok-y-replay.md).
> Los nombres `REXEC_LLM_*` de aquí son ahora `REQEXEC_LLM_*`.

> Fecha: 15 de octubre de 2026. Entorno: sandbox en la nube (Linux x86_64, Docker 29.8.2, proxy de
> salida), **sin credenciales de GitHub Copilot ni claves de ningún proveedor LLM**.
> Leyenda: **[Ejecutado]** = salida observada aquí; **[Investigado]** = leído en el código del
> paquete o en la ayuda de la CLI, no ejecutado.

## Objetivo

Comprobar los supuestos de ADR-005 y de la sección 3.4 antes de WP-G02: que el paquete Python
existe y qué versión fijar, cómo se instala el *runtime* de Copilot CLI en una imagen Docker, cómo
se configura BYOK (OpenAI, Anthropic, Azure/Microsoft Foundry), si se pueden listar los modelos, y
cómo encajan las variables `REXEC_LLM_*`.

## Qué se probó

### Paquetes publicados [Ejecutado]

```console
$ pip index versions github-copilot-sdk
github-copilot-sdk (1.0.22)
Available versions: 1.0.22, 1.0.21, ..., 1.0.17, ..., 1.0.0, 0.3.0, ...
$ curl -s https://pypi.org/pypi/github-copilot-sdk/json   # extracto
1.0.22  requires_python >=3.11  requires_dist: python-dateutil>=2.9.0.post0, pydantic>=2.11,
        httpx>=0.24.0, opentelemetry-api (extra "telemetry")
        github_copilot_sdk-1.0.22-py3-none-any.whl  subido 2026-10-14T20:05:31
$ npm view @github/copilot version optionalDependencies
version = '1.0.98'     # dependencias opcionales por plataforma: @github/copilot-linux-x64, ...
$ npm view @github/copilot-sdk version
version = '1.0.22'
```

`uv.lock` fija **`github-copilot-sdk` 1.0.17** (`pyproject.toml`: `~=1.0`). Cada versión del SDK
lleva fijada la versión del *runtime* en `copilot/_cli_version.py`:

| SDK | `CLI_VERSION` fijada | Origen de la descarga |
|---|---|---|
| 1.0.17 (bloqueada en `uv.lock`) | 1.0.93 | `https://github.com/github/copilot-cli/releases/download/v1.0.93/` |
| 1.0.22 (última, 14 oct) | 1.0.98 | `.../v1.0.98/github-copilot-1.0.98-linux-x64.tgz` |

### API del SDK [Investigado en el *wheel*; las llamadas marcadas, ejecutadas]

- `CopilotClient(github_token=..., use_logged_in_user=..., on_list_models=...)`, `await start()`,
  `await stop()`, `get_status()`, `get_auth_status()`, `list_models()`.
- `create_session(model=..., provider=ProviderConfig, available_tools=..., excluded_tools=...,
  tools=..., system_message=..., on_permission_request=..., working_directory=..., ...)` y
  `session.send_and_wait({"prompt": ...})`.
- `ProviderConfig` (BYOK de toda la sesión): `type: "openai" | "azure" | "anthropic"`,
  `base_url`, `api_key` o `bearer_token`, `wire_api: "completions" | "responses"`, `model_id`,
  `wire_model`, `azure: {api_version}`, `headers`, `max_prompt_tokens`, `max_output_tokens`.
  Microsoft Foundry se configura como `type="azure"`. Hay además `NamedProviderConfig`
  (varios proveedores a la vez), marcado como experimental.
- El *runtime* se resuelve así: ruta explícita, `COPILOT_CLI_PATH` o descarga automática a la
  caché (`COPILOT_CLI_EXTRACT_DIR`; `COPILOT_SKIP_CLI_DOWNLOAD=1` la desactiva). El SDK trae
  `python -m copilot download-runtime --version X` para descargarlo en la construcción.

### Imagen Docker de prueba [Ejecutado]

`Dockerfile` de prueba (fuera del repositorio):

```dockerfile
FROM python:3.12-slim
ARG COPILOT_SDK_VERSION=1.0.22
ARG COPILOT_CLI_VERSION=1.0.98
ENV COPILOT_CLI_EXTRACT_DIR=/opt/copilot-runtime
# (certificado del proxy montado solo en la construcción, como en docker/engines)
RUN pip install "github-copilot-sdk==${COPILOT_SDK_VERSION}"
RUN python -m copilot download-runtime --version "${COPILOT_CLI_VERSION}" \
 && chmod -R a+rX /opt/copilot-runtime
ENV COPILOT_SKIP_CLI_DOWNLOAD=1
RUN useradd -m -u 10001 rexec
USER rexec
```

```console
$ docker build --network host -t h02/copilot-sdk:spike .         # real 0m40s
Downloading Copilot runtime v1.0.98...
Runtime cached at: /opt/copilot-runtime/prebuilds/linux-x64/copilot-runtime
$ docker image ls
h02/copilot-sdk:spike          449MB (disco)   119MB (contenido)
h02/copilot-sdk:spike-1.0.17   432MB (disco)   115MB (contenido)   # SDK 1.0.17 + runtime 1.0.93
$ du -sh /opt/copilot-runtime
151M
```

No hace falta Node.js en la imagen: el SDK descarga el *runtime* nativo desde las *releases* de
`github/copilot-cli`. La alternativa `npm install -g @github/copilot@1.0.98` también funciona
(8 s, 178 MB) pero añade Node.

### Sondeo sin credenciales [Ejecutado, con 1.0.22 y con 1.0.17]

Un *script* crea el cliente sin usuario de GitHub, consulta estado y modelos, y abre una sesión
BYOK con `provider` leído de `REXEC_LLM_*`.

**Contra un servidor OpenAI simulado, con `--network none`:**

```console
$ docker run --rm --network none -e REXEC_LLM_PROVIDER=openai \
    -e REXEC_LLM_BASE_URL=http://127.0.0.1:18080/v1 -e REXEC_LLM_MODEL=stub-model \
    -e REXEC_LLM_API_KEY=sk-dummy-h02 ... h02/copilot-sdk:spike-1.0.17 bash /probe/run_stub.sh
stub: POST /v1/chat/completions model=stub-model auth=Bearer sk-dumm... messages=2 tools=15
status: GetStatusResponse(version='1.0.93', protocol_version=3)
auth: GetAuthStatusResponse(isAuthenticated=False, ..., statusMessage='Not authenticated')
list_models error: JsonRpcError JSON-RPC Error -32603: Request models.list failed with message:
  Not authenticated. Please authenticate first.
byok session created: 5d02d249-bd33-4981-afcd-2565f1c9c13b
reply: SessionEvent(data=AssistantMessageData(content='OK from stub', ..., model='stub-model', ...
```

**Contra Anthropic real con una clave falsa** (`REXEC_LLM_PROVIDER=anthropic`,
`REXEC_LLM_BASE_URL=https://api.anthropic.com`):

```console
byok session created: de008e9f-1c44-4c7c-a412-0e081d407b7d
send error: Exception Session error: Authentication failed with provider at
  https://api.anthropic.com (HTTP 401).
```

**Contra OpenAI real:** el proxy del sandbox rechaza `api.openai.com` (`tunnel error:
unsuccessful`). No dice nada del SDK.

No se probó Azure/Foundry (sin cuenta ni punto de acceso).

## Resultado

1. **El SDK existe y funciona en Docker.** Versión bloqueada 1.0.17 (*runtime* 1.0.93); última
   1.0.22 (*runtime* 1.0.98). Las dos se comportan igual en el sondeo.
2. **BYOK funciona sin cuenta de GitHub ni de Copilot.** Con `provider` en `create_session`, la
   sesión se crea y la petición llega al proveedor configurado. Funciona también sin red si el
   proveedor es local.
3. **`list_models()` falla sin autenticación de GitHub.** En BYOK puro el SDK no expone ningún
   modelo. El escenario de `openspec/specs/llm-config` ("al arrancar se listan los modelos
   disponibles que expone el SDK") solo se cumple tal cual con autenticación de GitHub. El SDK
   admite `on_list_models=` para dar una lista propia.
4. **Herramientas por defecto.** Sin restricciones, la sesión envía 15 herramientas integradas del
   agente (17 en la CLI) al modelo. Los agentes del producto no las necesitan.

### Variables `REXEC_LLM_*` (spec `llm-config`, sin cambios)

| Variable | Uso en `CopilotSdkAdapter` |
|---|---|
| `REXEC_LLM_PROVIDER` | `copilot` = sin `provider`, autenticación de GitHub (`COPILOT_GITHUB_TOKEN`, `GH_TOKEN` o `GITHUB_TOKEN`); `openai`, `anthropic` o `azure` = `ProviderConfig.type`; `replay` = `ReplayAdapter` (WP-G01) |
| `REXEC_LLM_MODEL` | `create_session(model=...)` |
| `REXEC_LLM_BASE_URL` | `ProviderConfig.base_url` |
| `REXEC_LLM_API_KEY` | `ProviderConfig.api_key` (se envía como `Authorization` en openai, `api-key` en azure y `x-api-key` en anthropic) |

Para la CLI, las equivalentes son `COPILOT_PROVIDER_TYPE`, `COPILOT_PROVIDER_BASE_URL`,
`COPILOT_PROVIDER_API_KEY` y `COPILOT_MODEL` (`copilot help providers`), útiles en el ejecutor E2.

## Decisión/recomendación

Lo que WP-G02 debe dar por hecho:

- Usar el SDK **bloqueado (1.0.17)** y su *runtime* **1.0.93**. Subir a 1.0.22 exige cambiar
  `uv.lock`, que es tarea humana (`make lock`).
- La imagen de la aplicación no necesita Node. Se descarga el *runtime* en la construcción con
  `python -m copilot download-runtime --version 1.0.93`, se fija `COPILOT_CLI_EXTRACT_DIR` y se pone
  `COPILOT_SKIP_CLI_DOWNLOAD=1` para que el contenedor no descargue nada al arrancar.
- `REXEC_LLM_PROVIDER` decide si se pasa `provider` (BYOK) o se usa la autenticación de GitHub.
- Para el listado de modelos en BYOK, el adaptador registra el modelo configurado (y, si el
  proveedor lo permite, el resultado de su `/models`) mediante `on_list_models`. Si el PO quiere el
  escenario literal ("los modelos que expone el SDK"), hay que matizar la spec: es una pregunta
  abierta para WP-G02.
- Restringir las herramientas de la sesión (`available_tools` con solo las del producto o el MCP
  propio) y denegar permisos por defecto (`on_permission_request`).
- **Plan B (ADR-012):** la CI de los PR usa siempre `REXEC_LLM_PROVIDER=replay` (WP-G01). Ninguna
  prueba de WP-G02 llama a un proveedor real. Para las pruebas de integración del adaptador sirve un
  servidor OpenAI simulado y local, como el de este spike.

## Riesgos

- **Cadencia de versiones alta** (de 1.0.17 a 1.0.22 en semanas; `NamedProviderConfig` y el
  proveedor de *tokens* son experimentales). Mitigación: versión bloqueada y *runtime* fijado por
  versión.
- **El *runtime* se descarga de GitHub Releases** en la construcción. Sin acceso a GitHub la imagen
  no se construye; conviene verificar el SHA256 (el SDK lo comprueba con `SHA256SUMS.txt`).
- **Sin listado de modelos en BYOK** (véase arriba).
- **Ningún proveedor real probado de extremo a extremo** con una clave válida.

## Pendiente

- Prueba con una clave real (OpenAI, Anthropic y Azure/Foundry) en el flujo nocturno o en la
  máquina de un miembro, con la imagen de WP-O03. Se anota el modelo devuelto.
- Prueba con autenticación de GitHub (`COPILOT_GITHUB_TOKEN`) para ver `list_models()` y la
  facturación en créditos.
- Decidir con el PO cómo se cumple "listar los modelos" en BYOK (spec `llm-config`).
- Fijar por digest la imagen base de Python en `docker/app/` (WP-O03).
