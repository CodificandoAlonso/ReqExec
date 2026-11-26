"""Repositorio SysML v2: cliente de la *Systems Modeling API & Services* 1.0 (OMG).

La API & Services es el estándar de la OMG para acceder a repositorios de modelos SysML v2
(proyectos, ramas, *commits* y elementos) por REST/JSON. La implementan la *Pilot
Implementation* de referencia y herramientas comerciales, así que es el «repositorio estándar»
de requisitos en una organización MBSE.

Flujo (PSM REST/HTTP de la especificación):

1. ``GET {base}/projects/{project}`` -> ``defaultBranch``   (o ``/branches`` si se da ``branch``)
2. ``GET {base}/projects/{project}/branches/{branch}`` -> ``head`` (último *commit*)
3. ``GET {base}/projects/{project}/commits/{commit}/elements?page[size]=N``, siguiendo la
   cabecera ``Link: <...>; rel="next"`` (paginación de la especificación).

De los elementos se toman los ``RequirementUsage`` y ``RequirementDefinition``:

- identificador: ``reqId`` (= *short name*), si no ``declaredShortName``/``declaredName``;
- enunciado: atributo derivado ``text`` o, si no viene, el ``body`` de su ``Documentation``;
- atributos 29148 y parte formal: ``MetadataUsage`` tipados por ``ISO29148`` y ``ReqExecIR``
  (mismos nombres que en :mod:`reqexec.sources.sysml`);
- padre: el requisito propietario (requisitos anidados).

También se puede leer un **volcado JSON** de elementos (lo que devuelve el paso 3, o la
exportación de la herramienta) con ``export_file``: útil sin red y en la CI.

Escritura: :func:`publish` crea un proyecto y sube los requisitos en un *commit*
(``reqexec publish``). Así se carga el repositorio de referencia de la demo (``make demo-sysml``:
la *Pilot Implementation* en Docker, ``compose.sysml-api.yml``).

Autenticación: ``Authorization: Bearer`` con ``REQEXEC_SYSML_API_TOKEN`` (si existe). Tiempo de
espera: ``REQEXEC_SYSML_API_TIMEOUT`` (60 s). La capa HTTP es inyectable (``http=``) para pruebas
y para usar un cliente corporativo con proxy/mTLS.

Requisitos: RF-15
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
import uuid
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

from reqexec.canonical import (
    FORMAL_FIELDS,
    META_FIELDS,
    Provenance,
    RequirementRecord,
    record_from_flat,
    record_to_flat,
)
from reqexec.sources.base import SourceError, check_unique
from reqexec.sources.sysml import FROM_SYSML, META_IR, META_ISO, SYSML_NAMES

#: Función HTTP: url -> (json, cabeceras). Se inyecta en pruebas.
HttpGet = Callable[[str], tuple[Any, dict[str, str]]]
#: Función HTTP: (url, cuerpo JSON) -> respuesta JSON. Se inyecta en pruebas.
HttpPost = Callable[[str, Any], Any]
REQUIREMENT_TYPES = {"RequirementUsage", "RequirementDefinition"}
_LINK_NEXT = re.compile(r'<([^>]+)>\s*;\s*rel="?next"?')
#: Espacio de nombres de los UUID que :func:`publish` da a los elementos.
_UUID_NS = uuid.UUID("6f1c5c0e-6c4b-4e43-9a59-2a7f3c1f0b5e")


def _timeout() -> float:
    """Los servidores reales pueden tardar: ``REQEXEC_SYSML_API_TIMEOUT`` (s, 60 por defecto)."""
    return float(os.environ.get("REQEXEC_SYSML_API_TIMEOUT") or 60)


def _request(url: str, token: str | None, body: Any = None) -> tuple[Any, dict[str, str]]:
    headers = {"Accept": "application/json"}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=_timeout()) as resp:  # noqa: S310
            return json.loads(resp.read().decode("utf-8")), dict(resp.headers.items())
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:300]
        raise SourceError(f"SysML v2 API: {url}: {exc} {detail}") from exc
    except (OSError, json.JSONDecodeError) as exc:  # red, conexión cortada, tiempo agotado
        raise SourceError(f"SysML v2 API: {url}: {exc}") from exc


def urllib_get(token: str | None = None) -> HttpGet:
    """Cliente HTTP mínimo con ``urllib`` (sin dependencias)."""
    return lambda url: _request(url, token)


def urllib_post(token: str | None = None) -> HttpPost:
    return lambda url, body: _request(url, token, body)[0]


def _ref(value: Any) -> str | None:
    if isinstance(value, dict):
        return value.get("@id")
    return value if isinstance(value, str) else None


def _refs(value: Any) -> list[str]:
    if isinstance(value, list):
        return [r for r in (_ref(v) for v in value) if r]
    ref = _ref(value)
    return [ref] if ref else []


class ElementIndex:
    """Índice ``@id -> elemento`` con las consultas que necesita el lector."""

    def __init__(self, elements: list[dict[str, Any]]):
        self.by_id = {e["@id"]: e for e in elements if isinstance(e, dict) and "@id" in e}

    def get(self, ref: Any) -> dict[str, Any] | None:
        key = _ref(ref)
        return self.by_id.get(key) if key else None

    def children(self, el: dict[str, Any]) -> list[dict[str, Any]]:
        ids = _refs(el.get("ownedElement"))
        for rel in _refs(el.get("ownedRelationship")):
            rel_el = self.by_id.get(rel)
            if rel_el:
                ids += _refs(rel_el.get("ownedRelatedElement"))
        return [self.by_id[i] for i in dict.fromkeys(ids) if i in self.by_id]

    def descendants(self, el: dict[str, Any], depth: int = 6) -> Iterator[dict[str, Any]]:
        if depth == 0:
            return
        for child in self.children(el):
            yield child
            yield from self.descendants(child, depth - 1)

    @staticmethod
    def name(el: dict[str, Any] | None) -> str | None:
        if not el:
            return None
        return el.get("declaredName") or el.get("name")

    def literal(self, el: dict[str, Any]) -> str | None:
        for d in self.descendants(el):
            if str(d.get("@type", "")).startswith("Literal") and "value" in d:
                value = d["value"]
                return str(value).lower() if isinstance(value, bool) else str(value)
        return None

    def text(self, el: dict[str, Any]) -> str:
        derived = el.get("text")
        if isinstance(derived, list) and derived:
            return "\n".join(str(t) for t in derived).strip()
        docs = [self.get(r) for r in _refs(el.get("documentation"))]
        docs += [c for c in self.children(el) if c.get("@type") == "Documentation"]
        for doc in docs:
            if doc and doc.get("body"):
                return str(doc["body"]).strip()
        return ""

    def metadata(self, el: dict[str, Any]) -> dict[str, str]:
        """``{"ISO29148.status": "APPROVED", ...}`` a partir de los ``MetadataUsage``."""
        values: dict[str, str] = {}
        for meta in self.children(el):
            if meta.get("@type") != "MetadataUsage":
                continue
            definition = self.get(meta.get("metadataDefinition") or meta.get("metaclass"))
            meta_name = self.name(definition) or self.name(meta) or ""
            for feature in self.children(meta):
                key = self.name(feature)
                value = self.literal(feature)
                if key and value is not None:
                    values[f"{meta_name}.{key}"] = value
        return values


class SysmlApiSource:
    """Requisitos desde un servidor SysML v2 API & Services o desde un volcado JSON."""

    format = "sysml-api"

    def __init__(
        self,
        base_url: str | None = None,
        project: str | None = None,
        commit: str | None = None,
        branch: str | None = None,
        export_file: str | Path | None = None,
        page_size: int = 500,
        http: HttpGet | None = None,
    ):
        if not export_file and not (base_url and project):
            raise ValueError("SysmlApiSource necesita base_url+project o export_file")
        self.base_url = (base_url or "").rstrip("/")
        self.project = project
        self.commit = commit
        self.branch = branch
        self.export_file = Path(export_file) if export_file else None
        self.page_size = page_size
        self.http = http or urllib_get(os.environ.get("REQEXEC_SYSML_API_TOKEN"))

    # --- acceso al servidor ---------------------------------------------------------------

    def _url(self, *parts: str, **query: Any) -> str:
        path = "/".join(urllib.parse.quote(p, safe="") for p in parts)
        url = f"{self.base_url}/{path}"
        return f"{url}?{urllib.parse.urlencode(query)}" if query else url

    def resolve_commit(self) -> str:
        """Commit a leer: el dado, la cabeza de ``branch`` o la de la rama por defecto."""
        if self.commit:
            return self.commit
        assert self.project
        if self.branch:
            branches, _ = self.http(self._url("projects", self.project, "branches"))
            match = next((b for b in branches if b.get("name") == self.branch), None)
            if match is None:
                raise SourceError(f"SysML v2 API: la rama {self.branch!r} no existe")
            branch_id = match["@id"]
        else:
            project, _ = self.http(self._url("projects", self.project))
            branch_id = _ref(project.get("defaultBranch"))
            if not branch_id:
                raise SourceError("SysML v2 API: el proyecto no tiene rama por defecto")
        branch, _ = self.http(self._url("projects", self.project, "branches", branch_id))
        head = _ref(branch.get("head"))
        if not head:
            raise SourceError("SysML v2 API: la rama no tiene commits")
        return head

    def elements(self) -> list[dict[str, Any]]:
        if self.export_file:
            try:
                data = json.loads(self.export_file.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise SourceError(f"{self.export_file}: {exc}") from exc
            return list(data.get("elements", data) if isinstance(data, dict) else data)
        assert self.project
        commit = self.resolve_commit()
        self.commit = commit
        url: str | None = self._url(
            "projects",
            self.project,
            "commits",
            commit,
            "elements",
            **{"page[size]": self.page_size},
        )
        elements: list[dict[str, Any]] = []
        seen: set[str] = set()
        while url and url not in seen:  # protección ante paginación circular
            seen.add(url)
            page, headers = self.http(url)
            elements += page
            link = {k.lower(): v for k, v in headers.items()}.get("link", "")
            match = _LINK_NEXT.search(link)
            url = match.group(1) if match else None
        return elements

    # --- traducción a registros -----------------------------------------------------------

    def records(self) -> Iterator[RequirementRecord]:
        index = ElementIndex(self.elements())
        uri = (
            str(self.export_file)
            if self.export_file
            else f"{self.base_url}/projects/{self.project}"
        )
        records = []
        for el in index.by_id.values():
            if el.get("@type") not in REQUIREMENT_TYPES:
                continue
            text = index.text(el)
            if not text:
                continue
            ident = (
                el.get("reqId")
                or el.get("declaredShortName")
                or el.get("shortName")
                or index.name(el)
                or el["@id"]
            )
            flat: dict[str, str] = {"id": str(ident), "text": text}
            for key, value in index.metadata(el).items():
                meta, _, attr = key.partition(".")
                if meta in (META_ISO, META_IR) and attr in FROM_SYSML:
                    flat[FROM_SYSML[attr]] = value
                else:
                    flat[key] = value
            owner = index.get(el.get("owner"))
            if owner and owner.get("@type") in REQUIREMENT_TYPES and not flat.get("parent"):
                flat["parent"] = str(
                    owner.get("reqId") or owner.get("declaredShortName") or index.name(owner)
                )
            prov = Provenance(
                format=self.format, uri=uri, native_id=el["@id"], revision=self.commit
            )
            try:
                records.append(record_from_flat(flat, prov))
            except ValueError as exc:
                raise SourceError(f"SysML v2 API, elemento {el['@id']}: {exc}") from exc
        if not self.export_file:  # la API no garantiza el orden: por id, siempre el mismo
            records.sort(key=lambda r: r.id)
        return iter(check_unique(records, uri))


# --- escritura: requisitos -> elementos -> servidor ------------------------------------


def to_elements(
    records: list[RequirementRecord], package: str = "Requirements"
) -> list[dict[str, Any]]:
    """Requisitos -> elementos SysML v2 con la forma de la API (``GET .../elements``).

    Solo lleva las propiedades que usa el lector (``@id``, ``@type``, ``declaredName``,
    ``declaredShortName``, ``ownedElement``, ``owner``, ``documentation``, ``body``,
    ``metadataDefinition``, ``value``), con identificadores locales legibles (``req-0``…).
    Sirve de volcado sin red y es lo que :func:`publish` sube a un servidor.
    """

    elements: list[dict[str, Any]] = []
    pkg: dict[str, Any] = {
        "@id": "pkg-0",
        "@type": "Package",
        "declaredName": package,
        "ownedElement": [],
    }
    defs = {}
    for meta in (META_ISO, META_IR):
        defs[meta] = {"@id": f"mdef-{meta}", "@type": "MetadataDefinition", "declaredName": meta}
    elements += [pkg, *defs.values()]
    by_id = {r.id: r for r in records}
    for n, rec in enumerate(records):
        flat = record_to_flat(rec)
        rid = f"req-{n}"
        doc: dict[str, Any] = {
            "@id": f"doc-{n}",
            "@type": "Documentation",
            "body": rec.text,
            "owner": {"@id": rid},
        }
        owned: list[dict[str, str]] = [{"@id": doc["@id"]}]
        elements.append(doc)
        for meta, fields in ((META_ISO, META_FIELDS), (META_IR, FORMAL_FIELDS)):
            items = [(f, flat[f]) for f in fields if flat.get(f) and f != "parent"]
            if not items:
                continue
            mid = f"meta-{n}-{meta}"
            mu: dict[str, Any] = {
                "@id": mid,
                "@type": "MetadataUsage",
                "owner": {"@id": rid},
                "metadataDefinition": {"@id": defs[meta]["@id"]},
                "ownedElement": [],
            }
            for k, (field, value) in enumerate(items):
                fid, vid, lid = f"{mid}-f{k}", f"{mid}-fv{k}", f"{mid}-l{k}"
                literal: dict[str, Any] = {"@id": lid, "@type": "LiteralString", "value": value}
                if field == "max_steps":
                    literal = {"@id": lid, "@type": "LiteralInteger", "value": int(value)}
                elements += [
                    {
                        "@id": fid,
                        "@type": "ReferenceUsage",
                        "declaredName": SYSML_NAMES[field],
                        "ownedElement": [{"@id": vid}],
                    },
                    {"@id": vid, "@type": "FeatureValue", "ownedElement": [{"@id": lid}]},
                    literal,
                ]
                mu["ownedElement"].append({"@id": fid})
            elements.append(mu)
            owned.append({"@id": mid})
        parent = rec.parent
        owner = f"req-{list(by_id).index(parent)}" if parent in by_id else pkg["@id"]
        req_el = {
            "@id": rid,
            "@type": "RequirementUsage",
            "declaredName": rec.id.replace("-", "_"),
            "declaredShortName": rec.id,
            "documentation": [{"@id": doc["@id"]}],
            "owner": {"@id": owner},
            "ownedElement": owned,
        }
        elements.append(req_el)
    for el in elements:  # el paquete posee los requisitos de primer nivel
        if el.get("@type") == "RequirementUsage" and el["owner"]["@id"] == pkg["@id"]:
            pkg["ownedElement"].append({"@id": el["@id"]})
    # los anidados cuelgan del ownedElement de su padre
    index = {e["@id"]: e for e in elements}
    for el in elements:
        if el.get("@type") == "RequirementUsage" and el["owner"]["@id"].startswith("req-"):
            index[el["owner"]["@id"]]["ownedElement"].append({"@id": el["@id"]})
    return elements


def _remap(value: Any, ids: dict[str, str]) -> Any:
    """Cambia cada ``{"@id": local}`` por su UUID."""
    if isinstance(value, dict):
        return {k: ids.get(v, v) if k == "@id" else _remap(v, ids) for k, v in value.items()}
    if isinstance(value, list):
        return [_remap(v, ids) for v in value]
    return value


def publish(
    base_url: str,
    records: list[RequirementRecord],
    name: str = "Requirements",
    http: HttpPost | None = None,
) -> tuple[str, str]:
    """Publica requisitos en un servidor SysML v2 API: un proyecto nuevo con un *commit*.

    ``POST {base}/projects`` y ``POST {base}/projects/{id}/commits`` con un ``DataVersion`` por
    elemento. La API identifica los elementos por UUID: los locales de :func:`to_elements` se
    traducen a UUID deterministas dentro del proyecto. Devuelve ``(proyecto, commit)``.
    """
    post = http or urllib_post(os.environ.get("REQEXEC_SYSML_API_TOKEN"))
    base = base_url.rstrip("/")
    project = post(f"{base}/projects", {"@type": "Project", "name": name})
    pid = str(project["@id"])
    elements = to_elements(records, package=name)
    ids = {e["@id"]: str(uuid.uuid5(_UUID_NS, f"{pid}/{e['@id']}")) for e in elements}
    change = []
    for el in elements:
        payload = _remap(el, ids)
        payload["elementId"] = payload["@id"]
        identity = {"@id": payload["@id"]}
        change.append({"@type": "DataVersion", "identity": identity, "payload": payload})
    commit = post(f"{base}/projects/{pid}/commits", {"@type": "Commit", "change": change})
    return pid, str(commit["@id"])
