"""API REST (FastAPI) y web de la demo. La especificación OpenAPI se sirve en /openapi.json
y la documentación interactiva en /docs.

El espacio de trabajo empieza con el perfil ``amr-cell``; ``PUT /api/profile`` lo cambia a otro
perfil. Las rutas de importación y exportación aceptan
Excel/CSV, ReqIF, SysML v2 y OSLC RM.

Seguridad: la importación desde URI (servidores SysML v2/OSLC o rutas locales) permite
peticiones salientes y lectura de ficheros del servidor (riesgo SSRF / *path traversal*), así
que está **desactivada** salvo que se defina ``REQEXEC_ALLOW_URI_IMPORT=1``. La subida de
ficheros (cuerpo de la petición) siempre está permitida y se procesa en un temporal.

Requisitos: RF-10, RF-12, RF-14, RF-15, RF-16, RF-17
"""

from __future__ import annotations

import base64
import contextlib
import difflib
import os
import re
import tempfile
from pathlib import Path

import yaml
from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, Response
from pydantic import BaseModel, Field

from reqexec import __version__
from reqexec.bridge import ApprovalPolicy, export_workspace, import_records
from reqexec.canonical import RequirementRecord
from reqexec.evidence import domain_map, plan_trace
from reqexec.llm import FormalizationError, ReplayFormalizer, llm_settings
from reqexec.model import ConsistencyResult, Pattern, Requirement, VerificationResult
from reqexec.ontology import (
    ProfileError,
    domain_from_profile,
    list_profiles,
    load_profile,
)
from reqexec.ontology.owl import core_turtle, profile_turtle
from reqexec.ontology.universal import DEFAULT_PROFILES_DIR, VocabularyError
from reqexec.profiler import describe_additions, propose_profile, read_document
from reqexec.report import render_report
from reqexec.sources import SourceError, export_records, load_records
from reqexec.workspace import EXAMPLES, Workspace

WEB = Path(__file__).parent / "web"
EXAMPLES_DIR = EXAMPLES.parents[1]
PROFILE_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,40}$")
PROTECTED_PROFILES = {"amr-cell", "hospital-logistics"}  # demos y pruebas: no se sobrescriben

app = FastAPI(title="ReqExec", version=__version__, description=__doc__)
ws = Workspace()


class NewRequirement(BaseModel):
    text: str
    id: str | None = None


class Refinement(BaseModel):
    message: str = Field(min_length=1)


class ProfileChoice(BaseModel):
    profile: str


class UploadedFile(BaseModel):
    name: str
    b64: str


class ProfileDraftRequest(BaseModel):
    name: str
    base: str | None = None
    system: UploadedFile | None = None
    documents: list[UploadedFile] = []
    requirements: UploadedFile | None = None


class ProfileSave(BaseModel):
    name: str
    yaml: str
    keep: bool = False  # ampliación: conserva los requisitos y reformaliza los que faltaban


class UriImport(BaseModel):
    uri: str
    policy: ApprovalPolicy = ApprovalPolicy.NEVER
    replace: bool = True


UPLOAD_FORMATS = {
    "xlsx": ".xlsx",
    "csv": ".csv",
    "reqif": ".reqif",
    "reqifz": ".reqifz",
    "sysml": ".sysml",
    "sysml-api": ".json",
    "oslc-rm": ".rdf",
}
EXPORT_MEDIA = {
    "xlsx": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", ".xlsx"),
    "csv": ("text/csv", ".csv"),
    "reqif": ("application/xml", ".reqif"),
    "sysml": ("text/plain", ".sysml"),
    "oslc-rm": ("application/rdf+xml", ".rdf"),
}


def use_profile(profile: str) -> None:
    """Abre un espacio de trabajo vacío sobre otro perfil. Los requisitos no se conservan: su IR
    usa el vocabulario del perfil anterior y no se podría verificar."""
    global ws
    ws = Workspace(profile)


def _get(req_id: str) -> Requirement:
    if req_id not in ws.requirements:
        raise HTTPException(404, f"No existe el requisito {req_id}")
    return ws.requirements[req_id]


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(WEB / "index.html")


@app.get("/fonts/{name}", include_in_schema=False)
def font(name: str) -> FileResponse:
    """Fuentes de la web, servidas en local para que la demo funcione sin red."""
    path = WEB / "fonts" / name
    if not re.fullmatch(r"[a-z0-9-]+\.woff2", name) or not path.is_file():
        raise HTTPException(404, "Fuente no encontrada")
    return FileResponse(path, media_type="font/woff2")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "version": __version__}


@app.get("/api/domain")
def domain() -> dict[str, object]:
    d = ws.domain
    return {
        "name": d.name,
        "description": d.spec.get("description", ""),
        "profile": ws.profile_name,
        "pddl": d.pddl,
        "llm": llm_settings()["provider"],
    }


@app.get("/api/requirements")
def list_requirements() -> list[Requirement]:
    return list(ws.requirements.values())


@app.post("/api/requirements", status_code=201)
def add_requirement(body: NewRequirement) -> Requirement:
    try:
        return ws.add(body.text, body.id)
    except FormalizationError as exc:
        raise HTTPException(422, str(exc)) from exc


@app.post("/api/requirements/{req_id}/refine")
def refine(req_id: str, body: Refinement) -> Requirement:
    """Sigue la conversación con la IA que formalizó el requisito para retocar su IR."""
    _get(req_id)
    try:
        return ws.refine(req_id, body.message)
    except FormalizationError as exc:
        raise HTTPException(422, str(exc)) from exc


@app.get("/api/chats")
def chats() -> dict[str, list[tuple[str, str]]]:
    return ws.chats


@app.put("/api/requirements/{req_id}")
def update_requirement(req_id: str, body: Requirement) -> Requirement:
    _get(req_id)
    if body.id != req_id:
        raise HTTPException(400, "El id del cuerpo no coincide con el de la URL")
    return ws.update(body)


@app.delete("/api/requirements/{req_id}", status_code=204)
def delete_requirement(req_id: str) -> None:
    _get(req_id)
    ws.remove(req_id)


@app.post("/api/requirements/{req_id}/approve")
def approve(req_id: str, approved: bool = True) -> Requirement:
    _get(req_id)
    return ws.approve(req_id, approved)


@app.post("/api/requirements/{req_id}/verify")
def verify(req_id: str) -> VerificationResult:
    _get(req_id)
    try:
        return ws.verify(req_id)
    except VocabularyError as exc:
        raise HTTPException(422, f"{req_id}: {exc}") from exc


@app.get("/api/results")
def results() -> dict[str, VerificationResult]:
    return ws.results


@app.post("/api/verify")
def verify_all() -> list[VerificationResult]:
    try:
        return ws.verify_all()
    except VocabularyError as exc:
        raise HTTPException(422, str(exc)) from exc


@app.post("/api/consistency")
def consistency() -> ConsistencyResult:
    try:
        return ws.consistency()
    except VocabularyError as exc:
        raise HTTPException(422, str(exc)) from exc


@app.post("/api/demo")
def load_demo() -> list[Requirement]:
    """Demo 1: requisitos de la célula AMR (formalizados y aprobados)."""
    global ws
    ws = Workspace()
    live, ws.formalizer = ws.formalizer, ReplayFormalizer()  # el oráculo: siempre grabada
    loaded = ws.load_file()
    ws.formalizer = live  # lo que se escriba después pasa por el LLM configurado
    return loaded


@app.post("/api/demo/hospital-logistics")
def demo_hospital() -> dict[str, object]:
    """Demo 2: perfil hospitalario, requisitos desde Excel con su IR ya revisada."""
    use_profile("hospital-logistics")
    records = load_records(str(EXAMPLES_DIR / "hospital-logistics" / "requirements.xlsx"))
    return import_records(ws, records, policy=ApprovalPolicy.SOURCE, replace=True).as_dict()


@app.post("/api/demo/warehouse")
def demo_warehouse() -> dict[str, object]:
    """Demo 3, paso 1: el LLM propone el perfil del almacén desde sus documentos."""
    d = EXAMPLES_DIR / "warehouse"
    docs = [d / "normas-almacen.pdf", d / "procedimiento-precintado.docx"]
    return _draft(
        "warehouse",
        load_records(str(d / "requirements.reqif")),
        read_document(d / "descripcion.md"),
        {p.name: read_document(p) for p in docs},
    )


@app.post("/api/demo/warehouse/requirements")
def demo_warehouse_requirements() -> dict[str, object]:
    """Demo 3, paso 2: importa los requisitos (solo texto); el LLM los formaliza, sin aprobar."""
    records = load_records(str(EXAMPLES_DIR / "warehouse" / "requirements.reqif"))
    try:
        return import_records(ws, records, policy=ApprovalPolicy.NEVER, replace=True).as_dict()
    except FormalizationError as exc:
        raise HTTPException(422, str(exc)) from exc


def _draft(
    name: str,
    records: list[RequirementRecord],
    system: str,
    docs: dict[str, str],
    base: str | None = None,
) -> dict[str, object]:
    try:
        base_profile = load_profile(base).profile if base else None
        text, problems = propose_profile(name, records, system, docs, base_profile)
    except (FormalizationError, ProfileError) as exc:
        raise HTTPException(422, str(exc)) from exc
    return {"yaml": text, "problems": problems}


def _gaps() -> list[Requirement]:
    """No formalizables por culpa del dominio. Los aprobados no: la persona ya decidió que
    quedan fuera, y ampliar el dominio no debe deshacerlo."""
    return [
        r
        for r in ws.requirements.values()
        if r.pattern == Pattern.NOT_FORMALIZABLE and r.domain_gap and not r.approved
    ]


@app.post("/api/domain/extension")
def domain_extension() -> dict[str, object]:
    """El LLM propone ampliar el perfil actual con lo que les falta a los requisitos que no se
    pudieron formalizar. Es un borrador: una persona lo revisa y lo guarda con ``keep``."""
    gaps = _gaps()
    if not gaps:
        raise HTTPException(409, "Ningún requisito necesita ampliar el dominio.")
    base = ws.profile_name
    name = f"{base}-ampliado" if base in PROTECTED_PROFILES else base
    records = [RequirementRecord(id=r.id, text=r.text) for r in gaps]
    system = "Al dominio le falta, según el formalizador:\n" + "\n".join(
        f"- {r.id}: {r.domain_gap}" for r in gaps
    )
    draft = _draft(name, records, system, {}, base)
    new = yaml.safe_load(str(draft["yaml"]))
    new = new if isinstance(new, dict) else {}
    old = {**ws.domain.profile, "name": new.get("name")}  # el cambio de nombre no es un cambio

    def dump(profile: dict[str, object]) -> list[str]:
        return yaml.safe_dump(profile, allow_unicode=True, sort_keys=False).splitlines()

    diff = difflib.unified_diff(dump(old), dump(new), "actual", "propuesto", n=1, lineterm="")
    draft.update(
        name=name,
        requirements=[r.id for r in gaps],
        changes=describe_additions(ws.domain.profile, new),
        diff="\n".join(diff),
    )
    return draft


@app.post("/api/profile-draft")
def profile_draft(body: ProfileDraftRequest) -> dict[str, object]:
    """El LLM propone un borrador de perfil. Los ficheros llegan en base64."""
    with tempfile.TemporaryDirectory() as tmp:

        def save(i: int, f: UploadedFile) -> Path:
            path = Path(tmp) / f"file{i}{Path(f.name).suffix.lower()}"  # nunca el nombre recibido
            path.write_bytes(base64.b64decode(f.b64))
            return path

        try:
            system = read_document(save(0, body.system)) if body.system else ""
            docs = {f.name: read_document(save(i + 1, f)) for i, f in enumerate(body.documents)}
            reqs = load_records(str(save(99, body.requirements))) if body.requirements else []
        except (SourceError, ValueError, OSError) as exc:
            raise HTTPException(422, str(exc)) from exc
    return _draft(body.name, reqs, system, docs, body.base)


@app.post("/api/profiles", status_code=201)
def save_profile(body: ProfileSave) -> dict[str, object]:
    """Guarda un perfil revisado en ``domains/<name>/profile.yaml`` y lo activa."""
    if not PROFILE_NAME.match(body.name):
        raise HTTPException(400, "nombre de perfil inválido (minúsculas, cifras y guiones)")
    if body.name in PROTECTED_PROFILES:
        raise HTTPException(409, f"el perfil {body.name} es de las demos; guárdalo con otro nombre")
    try:
        profile = yaml.safe_load(body.yaml)
        profile["name"] = body.name
        domain_from_profile(profile)
    except (yaml.YAMLError, TypeError, ProfileError, ValueError) as exc:
        raise HTTPException(422, str(exc)) from exc
    folder = DEFAULT_PROFILES_DIR / body.name
    folder.mkdir(parents=True, exist_ok=True)
    text = yaml.safe_dump(profile, allow_unicode=True, sort_keys=False)  # con el name corregido
    (folder / "profile.yaml").write_text(text, encoding="utf-8")
    old = ws
    use_profile(body.name)
    if not body.keep:
        return domain()
    # La ampliación solo añade vocabulario: las IR aprobadas siguen valiendo tal cual.
    ws.requirements, ws.chats = old.requirements, old.chats
    redone = []
    for r in _gaps():
        with contextlib.suppress(FormalizationError):  # si falla, se queda como estaba
            redone.append(ws.add(r.text, r.id).id)
    return {**domain(), "reformalized": redone}


@app.get("/api/profiles/{name}/yaml", response_class=PlainTextResponse)
def profile_yaml(name: str) -> str:
    file = DEFAULT_PROFILES_DIR / name / "profile.yaml"
    if not PROFILE_NAME.match(name) or not file.exists():
        raise HTTPException(404, f"no existe el perfil {name!r}")
    return file.read_text(encoding="utf-8")


@app.get("/api/report", response_class=HTMLResponse)
def report() -> str:
    return render_report(ws, back="/")


@app.get("/api/profiles")
def profiles() -> list[dict[str, object]]:
    out = []
    for name in list_profiles():
        d = load_profile(name)
        out.append({"name": name, "description": d.profile.get("description", "")})
    return out


@app.put("/api/profile")
def set_profile(body: ProfileChoice) -> dict[str, object]:
    try:
        use_profile(body.profile)
    except (ProfileError, ValueError) as exc:
        raise HTTPException(400, str(exc)) from exc
    return domain()


@app.get("/api/ontology", response_class=PlainTextResponse)
def ontology(profile: str | None = None) -> str:
    """Núcleo (o núcleo + perfil) en OWL 2 / Turtle."""
    try:
        return profile_turtle(load_profile(profile)) if profile else core_turtle()
    except ProfileError as exc:
        raise HTTPException(404, str(exc)) from exc


@app.post("/api/import")
async def import_upload(
    request: Request,
    format: str,
    policy: ApprovalPolicy = ApprovalPolicy.NEVER,
    replace: bool = True,
) -> dict[str, object]:
    """Importa el fichero enviado como cuerpo (``Content-Type`` indiferente)."""
    suffix = UPLOAD_FORMATS.get(format)
    if suffix is None:
        raise HTTPException(400, f"formato no soportado; usa {sorted(UPLOAD_FORMATS)}")
    body = await request.body()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / f"upload{suffix}"
        path.write_bytes(body)
        try:
            records = load_records(str(path))
        except (SourceError, ValueError) as exc:
            raise HTTPException(422, str(exc)) from exc
    # El formalizador es síncrono y el Copilot SDK abre su propio bucle asyncio: fuera del
    # bucle del servidor, en un hilo, como las rutas que no son async.
    report = await run_in_threadpool(import_records, ws, records, policy=policy, replace=replace)
    return report.as_dict()


@app.post("/api/import-uri")
def import_uri(body: UriImport) -> dict[str, object]:
    """Importa desde un repositorio (``sysmlv2+https://…``, ``oslc+https://…``, ``sqlite:…``)."""
    if os.environ.get("REQEXEC_ALLOW_URI_IMPORT") != "1":
        raise HTTPException(403, "Importación por URI desactivada (REQEXEC_ALLOW_URI_IMPORT=1)")
    try:
        records = load_records(body.uri)
    except (SourceError, ValueError) as exc:
        raise HTTPException(422, str(exc)) from exc
    return import_records(ws, records, policy=body.policy, replace=body.replace).as_dict()


@app.get("/api/export/{fmt}")
def export(fmt: str) -> Response:
    """Exporta el espacio de trabajo (IR actual) a xlsx, csv, reqif, sysml u oslc-rm."""
    if fmt not in EXPORT_MEDIA:
        raise HTTPException(400, f"formato no soportado; usa {sorted(EXPORT_MEDIA)}")
    media, suffix = EXPORT_MEDIA[fmt]
    records = export_workspace(ws)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / f"requirements{suffix}"
        export_records(records, path)
        data = path.read_bytes()
    headers = {"Content-Disposition": f'attachment; filename="requirements{suffix}"'}
    return Response(data, media_type=media, headers=headers)


@app.get("/api/results/{req_id}/plan")
def lifted_plan(req_id: str) -> dict[str, object]:
    """Plan de evidencia en el vocabulario del núcleo y en el del perfil."""
    res = ws.results.get(req_id)
    if res is None:
        raise HTTPException(404, f"{req_id} no está verificado")
    lift = getattr(ws.domain, "lift_step", lambda s: s)
    return {
        "core": res.plan,
        "profile": [lift(s) for s in res.plan],
        "trace": plan_trace(ws.domain, res.plan),
    }


@app.get("/api/domain/map")
def map_of_domain() -> dict[str, object]:
    """Mapa del escenario del dominio activo (zonas, conexiones, robot y objetos)."""
    return domain_map(ws.domain)
