"""Paso 0 del pipeline: el LLM propone un borrador de perfil de dominio.

Entradas: los requisitos (cualquier origen de :func:`reqexec.sources.load_records`), una
descripción breve del sistema y documentos de empresa (.pdf, .docx, .txt, .md). Con un perfil
base, el LLM propone solo las adiciones y se fusionan con él.

El resultado es un **borrador**: se valida contra el núcleo (como cualquier perfil) y una
persona lo revisa antes de guardarlo y usarlo, igual que la IR de cada requisito (ADR-011).

Requisitos: RF-17
"""

from __future__ import annotations

import datetime
import re
import zipfile
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

import yaml

from reqexec.canonical import RequirementRecord
from reqexec.llm import BYOK_PROVIDERS, FormalizationError, ask_llm, llm_settings
from reqexec.ontology.universal import (
    DEFAULT_PROFILES_DIR,
    ProfileError,
    domain_from_profile,
    load_core,
)

Ask = Callable[[str, str], str]  # (system, prompt) -> respuesta

# shortcut: cada documento se trunca a este tamaño; si no basta, resumir por trozos antes.
MAX_DOC_CHARS = 20_000
EXAMPLE_PROFILE = DEFAULT_PROFILES_DIR / "hospital-logistics" / "profile.yaml"
_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

PROFILE_SYSTEM_PROMPT = """\
Eres un ingeniero de sistemas que modela dominios para verificar requisitos por planificación.
Tu tarea es escribir un PERFIL de dominio en YAML sobre un núcleo ontológico fijo: solo
especializas sus clases, declaras individuos, alias de vocabulario y el escenario inicial. No
escribes PDDL.

Reglas:
- Cada clase nueva deriva (subclass_of) de una clase del núcleo o de otra clase del perfil.
- Cada individuo tiene una clase. Los escalones del recurso van en resource.levels.
- Los alias de vocabulary.variables apuntan a una propiedad del núcleo (core); los de
  invariant_variables a un recurso y los de actions a una acción. Usa "bind" para fijar la
  capacidad en capability_done y perform. Pon una descripción a cada alias.
- scenario solo usa las claves del ejemplo (agents, items, connections, rechargers, offers,
  restricted, guard_open, enabled).
- Cubre lo que necesitan los requisitos: objetos, zonas, capacidades y recursos que nombran.
- Usa identificadores en minúsculas con guiones bajos.
- Responde ÚNICAMENTE con un bloque ```yaml ... ```, sin texto fuera de él.
"""


# --- lectura de documentos --------------------------------------------------------------------


def read_document(path: Path) -> str:
    """Texto plano de un .txt, .md, .docx o .pdf."""
    suffix = path.suffix.lower()
    if suffix in (".txt", ".md"):
        text = path.read_text(encoding="utf-8")
    elif suffix == ".docx":
        with zipfile.ZipFile(path) as z:
            root = ET.fromstring(z.read("word/document.xml"))
        paragraphs = ("".join(t.text or "" for t in p.iter(f"{_W}t")) for p in root.iter(f"{_W}p"))
        text = "\n".join(paragraphs)
    elif suffix == ".pdf":
        from pypdf import PdfReader

        text = "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
    else:
        raise ValueError(f"documento no soportado: {path.name} (usa .pdf, .docx, .txt o .md)")
    return text.strip()[:MAX_DOC_CHARS]


# --- prompt -----------------------------------------------------------------------------------


def _core_summary() -> str:
    core = load_core()
    keep = ("classes", "properties", "resources", "actions")
    data = {k: core[k] for k in keep}
    for spec in data["classes"].values():
        spec.pop("aligns", None)
    return yaml.safe_dump(data, allow_unicode=True, sort_keys=False)


def build_profile_prompt(
    name: str,
    requirements: Iterable[RequirementRecord],
    system: str,
    documents: dict[str, str],
    base: dict[str, Any] | None = None,
) -> str:
    reqs = "\n".join(f"- {r.id}: {r.text}" for r in requirements) or "(ninguno)"
    docs = "\n\n".join(f"### {n}\n{t}" for n, t in documents.items()) or "(ninguno)"
    if base:
        task = (
            f"Amplía el perfil base que sigue. Devuelve SOLO las adiciones (claves nuevas), con la "
            f"misma estructura; no repitas lo que ya existe.\n```yaml\n"
            f"{yaml.safe_dump(base, allow_unicode=True, sort_keys=False)}```"
        )
    else:
        task = f"Escribe un perfil completo con name: {name} y extends: reqexec-core."
    return (
        f"Núcleo ontológico (no se modifica):\n```yaml\n{_core_summary()}```\n\n"
        f"Ejemplo de perfil completo de otro dominio:\n```yaml\n"
        f"{EXAMPLE_PROFILE.read_text(encoding='utf-8')}```\n\n"
        f"## Tarea\n{task}\n\n"
        f"## Descripción del sistema\n{system or '(sin descripción)'}\n\n"
        f"## Documentos de la empresa\n{docs}\n\n"
        f"## Requisitos que el perfil debe permitir formalizar\n{reqs}\n"
    )


# --- respuesta --------------------------------------------------------------------------------


def parse_profile(answer: str) -> dict[str, Any]:
    """Extrae el YAML de la respuesta del LLM."""
    match = re.search(r"```(?:ya?ml)?\s*\n(.*?)```", answer, re.DOTALL)
    try:
        data = yaml.safe_load(match.group(1) if match else answer)
    except yaml.YAMLError as exc:
        raise ProfileError(f"la respuesta no es YAML válido: {exc}") from exc
    if not isinstance(data, dict):
        raise ProfileError("la respuesta no es un mapa YAML")
    return data


def merge_profile(base: dict[str, Any], additions: dict[str, Any]) -> dict[str, Any]:
    """Fusiona las adiciones sobre la base: lo existente se conserva, lo nuevo se añade."""
    out = dict(base)
    for key, value in additions.items():
        if key not in out:
            out[key] = value
        elif isinstance(out[key], dict) and isinstance(value, dict):
            out[key] = merge_profile(out[key], value)
        elif isinstance(out[key], list) and isinstance(value, list):
            out[key] = out[key] + [v for v in value if v not in out[key]]
    return out


# Profundidad a la que una clave del perfil es una entrada (un individuo, un término...) y no
# una sección que la contiene: individuals.p2, vocabulary.actions.pick, scenario.items.p2.
_ENTRY_DEPTH = {"classes": 2, "individuals": 2, "vocabulary": 3, "scenario": 3, "resource": 3}
_SCENARIO_LISTS = {
    "rechargers": "Cargador en",
    "restricted": "Zona restringida",
    "guard_open": "Guarda abierta en",
    "enabled": "Capacidad habilitada:",
}


def _additions(base: Any, new: dict[str, Any], path: tuple[str, ...] = ()) -> Iterable[Any]:
    """(ruta, valor) de cada entrada que ``new`` añade a ``base``."""
    for key, value in new.items():
        p = (*path, key)
        old = base.get(key) if isinstance(base, dict) else None
        if isinstance(value, dict) and len(p) < _ENTRY_DEPTH.get(p[0], 0):
            yield from _additions(old or {}, value, p)
        elif isinstance(value, list):
            yield from ((p, v) for v in value if v not in (old or []))
        elif isinstance(value, dict) and isinstance(old, dict):  # entrada existente que crece
            yield from _additions(old, value, p)
        elif key not in (base or {}):
            yield p, value


def _sentence(path: tuple[str, ...], value: Any) -> str:
    spec = value if isinstance(value, dict) else {}
    desc = str(spec.get("description", "")).rstrip(".")
    tail = f": {desc}." if desc else "."
    match path:
        case ("individuals", name):
            return f"Nuevo {spec.get('class', 'individuo')} «{name}»{tail}"
        case ("classes", name):
            return f"Nueva clase «{name}», un tipo de {spec.get('subclass_of')}{tail}"
        case ("vocabulary", _, name):
            return f"Nuevo término «{name}»{tail}"
        case ("scenario", "items" | "agents", name):
            return f"«{name}» empieza en {spec.get('at')}."
        case ("scenario", "items", name, "pending"):
            return f"«{name}» queda pendiente de {value}."
        case ("scenario", "offers", name):
            return f"«{name}» ofrece {value}."
        case ("scenario", "connections") if isinstance(value, list) and len(value) == 2:
            return f"Nueva conexión {value[0]} – {value[1]}."
        case ("scenario", kind) if kind in _SCENARIO_LISTS:
            return f"{_SCENARIO_LISTS[kind]} {value}."
        case ("resource", "levels", name):
            return f"Nivel «{name}» = {value}."
    return f"{'.'.join(path)}: {value}"


def describe_additions(base: dict[str, Any], new: dict[str, Any]) -> list[str]:
    """Lo que ``new`` añade a ``base``, en frases para la persona que revisa la ampliación."""
    return [_sentence(path, value) for path, value in _additions(base, new)]


def _default_ask() -> Ask:
    settings = llm_settings()
    provider = settings.pop("provider")
    if provider != "copilot" and provider not in BYOK_PROVIDERS:
        raise FormalizationError(
            "Proponer un perfil necesita un LLM real: configura REQEXEC_LLM_PROVIDER "
            "(copilot|openai|anthropic|azure)."
        )
    return lambda system, prompt: ask_llm(system, prompt, provider, **settings)


def propose_profile(
    name: str,
    requirements: Iterable[RequirementRecord] = (),
    system: str = "",
    documents: dict[str, str] | None = None,
    base: dict[str, Any] | None = None,
    ask: Ask | None = None,
) -> tuple[str, list[str]]:
    """Pide al LLM un borrador de perfil. Devuelve el YAML y los problemas que queden."""
    ask = ask or _default_ask()
    prompt = build_profile_prompt(name, list(requirements), system, documents or {}, base)
    answer = ask(PROFILE_SYSTEM_PROMPT, prompt)
    profile, problems = _check(answer, name, base)
    if problems:  # un reintento, explicando los errores al modelo
        retry = f"{prompt}\n\nTu respuesta anterior falló:\n" + "\n".join(problems)
        profile, problems = _check(ask(PROFILE_SYSTEM_PROMPT, retry), name, base)
    header = (
        f"# BORRADOR propuesto por LLM ({datetime.date.today().isoformat()}); "
        f"revísalo antes de usarlo.\n"
    )
    return header + yaml.safe_dump(profile, allow_unicode=True, sort_keys=False), problems


def _check(answer: str, name: str, base: dict[str, Any] | None) -> tuple[dict[str, Any], list[str]]:
    try:
        profile = parse_profile(answer)
    except ProfileError as exc:
        return {}, [str(exc)]
    if base:
        profile = merge_profile(base, profile)
    profile.update(name=name, extends="reqexec-core")
    try:
        domain_from_profile(profile)
    except (ProfileError, ValueError) as exc:
        return profile, [line.strip(" -") for line in str(exc).splitlines() if line.strip()]
    return profile, []
