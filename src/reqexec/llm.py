"""Formalizador: convierte texto en lenguaje natural en una IR usando IA generativa.

Dos implementaciones, elegidas con la variable REQEXEC_LLM_PROVIDER:

- ``replay`` (por defecto): respuestas grabadas en un fichero YAML. Sin red y determinista;
  es lo que usan las pruebas, la CI y la demo sin conexión.
- ``copilot`` / ``openai`` / ``anthropic`` / ``azure``: GitHub Copilot SDK. Con ``copilot``
  se usa la cuenta de GitHub Copilot; con los otros, BYOK (clave propia del proveedor).

Variables: REQEXEC_LLM_PROVIDER, REQEXEC_LLM_MODEL, REQEXEC_LLM_BASE_URL,
REQEXEC_LLM_API_KEY, REQEXEC_LLM_CACHE (fichero de respuestas grabadas) y
REQEXEC_LLM_RECORD=1 (graba las respuestas del LLM real en REQEXEC_LLM_CACHE o, si no se da,
en build/llm-cache.yaml: nunca en el oráculo de las pruebas salvo que se pida a propósito).

Requisitos: RF-02, RF-03, RNF-01, RNF-03
"""

from __future__ import annotations

import asyncio
import json
import os
import re
from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol

import yaml
from pydantic import ValidationError

from reqexec.model import Requirement

if TYPE_CHECKING:
    from reqexec.ontology.universal import UniversalDomain as Domain

DEFAULT_CACHE = Path(__file__).resolve().parents[2] / "examples" / "amr-cell" / "llm-cache.yaml"
RECORD_FILE = Path(__file__).resolve().parents[2] / "build" / "llm-cache.yaml"
BYOK_PROVIDERS = {"openai", "anthropic", "azure"}


class FormalizationError(RuntimeError):
    """El LLM no ha producido una IR válida."""


class Formalizer(Protocol):
    def formalize(
        self, req_id: str, text: str, missions: list[Requirement], feedback: Sequence[str] = ()
    ) -> Requirement: ...


# --- prompt ---------------------------------------------------------------------------------

SYSTEM_PROMPT = """\
Eres un ingeniero de requisitos experto en sistemas ciberfísicos. Tu tarea es traducir un
requisito en lenguaje natural a una representación intermedia (IR) en JSON, usando SOLO el
vocabulario del dominio que se te da. No inventes variables, objetos ni acciones.

Patrones posibles (campo "pattern"):
- CAPABILITY: el sistema debe poder alcanzar un estado (misión). Rellena "goal".
- SAFETY: un estado que nunca debe alcanzarse. Rellena "forbidden" con ese estado.
  Para "no hacer X sin Y antes" describe el estado malo (X hecho e Y no hecho).
  Para "ningún <objeto>..." usa "of": "*" en sus condiciones: vale para cualquier objeto
  de ese tipo (todas las "*" del requisito son el mismo objeto).
- STATE_INVARIANT: durante una misión, una variable numérica cumple una cota. Rellena
  "invariant" {"variable","op","value"} y "mission".
- ACTION_PROHIBITION: durante una misión, una acción está prohibida. Rellena "action" y
  "mission".
- STEP_BOUND: la misión se completa en como máximo N acciones. Rellena "max_steps" y
  "mission".
- NOT_FORMALIZABLE: no se puede expresar con el vocabulario (explica por qué en "rationale").
  Si solo falla porque al perfil del dominio le falta algo que se puede declarar en él (un
  objeto, una zona, una conexión, una capacidad o un recurso), di qué falta en "domain_gap".
  Deja "domain_gap" en null si no se verifica por planificación (algo subjetivo, ruido,
  estética...) o si haría falta otra semántica: una regla reactiva ("siempre que X, ocurre
  Y"), una condición temporal o un patrón nuevo no se arreglan ampliando el perfil.

Cada condición es {"variable": ..., "of": <objeto o null>, "value": <objeto o true/false>}.
Incluye siempre "ears" (el requisito reescrito en inglés con la plantilla EARS) y
"rationale" (una frase con tu interpretación y cualquier ambigüedad).
Responde ÚNICAMENTE con un objeto JSON, sin texto adicional.
"""


def build_prompt(
    domain: Domain, text: str, missions: list[Requirement], feedback: Sequence[str] = ()
) -> str:
    """``feedback``: la IR anterior y las peticiones de la persona, en orden (la conversación)."""
    mission_list = "\n".join(f"- {m.id}: {m.text}" for m in missions) or "(ninguna)"
    prompt = (
        f"Vocabulario del dominio:\n```yaml\n{domain.describe()}```\n\n"
        f"Misiones (requisitos CAPABILITY) ya definidas, para el campo 'mission':\n"
        f"{mission_list}\n\nRequisito a formalizar:\n{text}\n"
    )
    if feedback:
        prompt += (
            "\nCorrige tu IR según estas indicaciones de la persona que la revisa. Si te "
            'pregunta algo, contéstale en "rationale":\n'
        )
        prompt += "\n".join(f"- {line}" for line in feedback) + "\n"
    return prompt


def parse_answer(req_id: str, text: str, answer: str) -> Requirement:
    """Extrae el JSON de la respuesta del LLM y lo valida como IR."""
    match = re.search(r"\{.*\}", answer, re.DOTALL)
    if not match:
        raise FormalizationError(f"La respuesta no contiene JSON: {answer[:200]!r}")
    try:
        data: dict[str, Any] = json.loads(match.group(0))
        data.update(id=req_id, text=text, approved=False)
        for key in ("goal", "forbidden"):  # a veces el LLM anida la lista en {"conditions": [...]}
            data[key] = [
                c
                for item in data.get(key) or []
                for c in (item.get("conditions", [item]) if isinstance(item, dict) else [item])
            ]
        return Requirement.model_validate(data)
    except (json.JSONDecodeError, ValidationError) as exc:
        raise FormalizationError(f"IR inválida: {exc}") from exc


# --- replay ---------------------------------------------------------------------------------


def _norm(text: str) -> str:
    return " ".join(text.lower().split())


class ReplayFormalizer:
    """Devuelve respuestas grabadas, buscando por el texto del requisito."""

    def __init__(self, cache_file: Path = DEFAULT_CACHE):
        self.cache_file = cache_file
        entries = (
            yaml.safe_load(cache_file.read_text(encoding="utf-8")) if cache_file.exists() else []
        )
        self.answers = {_norm(e["text"]): e for e in entries}

    def formalize(
        self, req_id: str, text: str, missions: list[Requirement], feedback: Sequence[str] = ()
    ) -> Requirement:
        if feedback:
            raise FormalizationError(
                "Retocar un requisito con la IA necesita un LLM real (REQEXEC_LLM_PROVIDER)."
            )
        entry = self.answers.get(_norm(text))
        if entry is None:
            raise FormalizationError(
                "No hay respuesta grabada para este texto. Configura un LLM real "
                "(REQEXEC_LLM_PROVIDER=copilot|openai|anthropic|azure)."
            )
        data = {**entry, "id": req_id, "text": text, "approved": False}
        return Requirement.model_validate(data)


# --- Copilot SDK ----------------------------------------------------------------------------


class CopilotFormalizer:
    """Formalizador con GitHub Copilot SDK (cuenta de Copilot o BYOK)."""

    def __init__(
        self,
        domain: Domain,
        provider: str,
        model: str | None = None,
        base_url: str | None = None,
        api_key: str | None = None,
        record_to: Path | None = None,
    ):
        self.domain = domain
        self.provider = provider
        self.model = model
        self.base_url = base_url
        self.api_key = api_key
        self.record_to = record_to

    def formalize(
        self, req_id: str, text: str, missions: list[Requirement], feedback: Sequence[str] = ()
    ) -> Requirement:
        prompt = build_prompt(self.domain, text, missions, feedback)
        answer = self._ask(prompt)
        try:
            req = parse_answer(req_id, text, answer)
        except FormalizationError as exc:  # un reintento, explicando el error al modelo
            answer = self._ask(f"{prompt}\n\nTu respuesta anterior falló: {exc}")
            req = parse_answer(req_id, text, answer)
        if self.record_to and not feedback:  # un retoque no es la respuesta al texto solo
            record(self.record_to, req)
        return req

    def _ask(self, prompt: str) -> str:
        return ask_llm(
            SYSTEM_PROMPT, prompt, self.provider, self.model, self.base_url, self.api_key
        )


def ask_llm(
    system: str,
    prompt: str,
    provider: str,
    model: str | None = None,
    base_url: str | None = None,
    api_key: str | None = None,
) -> str:
    """Una pregunta al LLM por el Copilot SDK (cuenta de Copilot o BYOK)."""
    return asyncio.run(_ask_async(system, prompt, provider, model, base_url, api_key))


async def _ask_async(
    system: str,
    prompt: str,
    provider: str,
    model: str | None,
    base_url: str | None,
    api_key: str | None,
) -> str:
    from copilot import CopilotClient, PermissionHandler  # import perezoso: arranca un runtime

    session_args: dict[str, Any] = {
        "on_permission_request": PermissionHandler.approve_all,
        "system_message": {"mode": "replace", "content": system},
        "available_tools": [],
    }
    if model:
        session_args["model"] = model
    if provider in BYOK_PROVIDERS:
        session_args["provider"] = {
            k: v
            for k, v in {
                "type": provider,
                "base_url": base_url,
                "api_key": api_key,
                "model_id": model,
            }.items()
            if v
        }
    client = CopilotClient()
    await client.start()
    try:
        session = await client.create_session(**session_args)
        reply = await session.send_and_wait(prompt, timeout=300)
    finally:
        await client.stop()
    content = getattr(getattr(reply, "data", None), "content", None)
    if not content:
        raise FormalizationError("El LLM no ha respondido.")
    return str(content)


def record(cache_file: Path, req: Requirement) -> None:
    """Añade una respuesta al fichero de respuestas grabadas.

    Nunca sustituye una ya grabada: esas respuestas son el oráculo de las pruebas. Para volver a
    grabar un texto, borra su entrada a mano.
    """
    entries: list[dict[str, Any]] = []
    if cache_file.exists():
        entries = yaml.safe_load(cache_file.read_text(encoding="utf-8")) or []
    if any(_norm(e["text"]) == _norm(req.text) for e in entries):
        return
    entries.append(req.model_dump(mode="json", exclude={"id", "approved"}, exclude_none=True))
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(yaml.safe_dump(entries, allow_unicode=True, sort_keys=False), "utf-8")


def llm_settings() -> dict[str, Any]:
    """Proveedor y modelo del LLM según las variables de entorno."""
    return {
        "provider": os.environ.get("REQEXEC_LLM_PROVIDER", "replay").lower(),
        "model": os.environ.get("REQEXEC_LLM_MODEL"),
        "base_url": os.environ.get("REQEXEC_LLM_BASE_URL"),
        "api_key": os.environ.get("REQEXEC_LLM_API_KEY"),
    }


def get_formalizer(domain: Domain) -> Formalizer:
    """Crea el formalizador según las variables de entorno."""
    settings = llm_settings()
    provider = settings["provider"]
    cache = Path(os.environ.get("REQEXEC_LLM_CACHE", DEFAULT_CACHE))
    if provider == "replay":
        return ReplayFormalizer(cache)
    if provider == "copilot" or provider in BYOK_PROVIDERS:
        recording = os.environ.get("REQEXEC_LLM_RECORD") == "1"
        record_to = Path(os.environ.get("REQEXEC_LLM_CACHE", RECORD_FILE)) if recording else None
        return CopilotFormalizer(domain, **settings, record_to=record_to)
    raise ValueError(f"REQEXEC_LLM_PROVIDER desconocido: {provider!r}")
