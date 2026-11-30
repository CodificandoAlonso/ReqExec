"""Propuesta de perfil por LLM (paso 0), con un LLM falso: sin red."""

import base64
import shutil
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from reqexec import api, cli, profiler, workspace
from reqexec.bridge import import_records
from reqexec.llm import FormalizationError
from reqexec.model import Requirement
from reqexec.ontology import universal
from reqexec.profiler import describe_additions, merge_profile, propose_profile, read_document
from reqexec.sources import load_records
from reqexec.workspace import Workspace

ROOT = Path(__file__).resolve().parents[1]
WAREHOUSE = ROOT / "examples" / "warehouse"
HOSPITAL = (ROOT / "domains" / "hospital-logistics" / "profile.yaml").read_text(encoding="utf-8")
VALID = f"Aquí tienes el perfil:\n```yaml\n{HOSPITAL}```"
INVALID = "```yaml\nclasses: { Tug: { subclass_of: NoExiste } }\n```"


def fake_llm(*answers):
    """LLM falso que devuelve las respuestas en orden y guarda los prompts."""
    calls = []

    def ask(system, prompt):
        calls.append(prompt)
        return answers[min(len(calls), len(answers)) - 1]

    ask.calls = calls
    return ask


@pytest.mark.req("RF-17")
@pytest.mark.parametrize(
    "name, expected",
    [
        ("descripcion.md", "carretilla"),
        ("normas-almacen.pdf", "cámara frigorífica"),
        ("procedimiento-precintado.docx", "báscula"),
    ],
)
def test_read_document(name, expected):
    assert expected in read_document(WAREHOUSE / name)


@pytest.mark.req("RF-17")
def test_read_document_rejects_unknown_format(tmp_path):
    with pytest.raises(ValueError):
        read_document(tmp_path / "x.odt")


@pytest.mark.req("RF-17")
def test_merge_keeps_base_and_adds_new():
    base = {"individuals": {"a": 1}, "scenario": {"rechargers": ["dock"]}, "name": "b"}
    add = {"individuals": {"a": 9, "c": 2}, "scenario": {"rechargers": ["dock", "s2"]}}
    out = merge_profile(base, add)
    assert out["individuals"] == {"a": 1, "c": 2}
    assert out["scenario"]["rechargers"] == ["dock", "s2"]


@pytest.mark.req("RF-17")
def test_describe_additions_explains_only_what_is_new():
    base = yaml.safe_load((ROOT / "domains" / "amr-cell" / "profile.yaml").read_text("utf-8"))
    extra = {
        "individuals": {"p2": {"class": "Part", "description": "Pieza P2."}},
        "scenario": {
            "items": {"p2": {"at": "s1"}, "p1": {"pending": ["weighing"]}},
            "connections": [["s2", "dock"]],
        },
        "vocabulary": {"actions": {"wrap": {"core": "perform"}}},
    }
    assert describe_additions(base, merge_profile(base, extra)) == [
        "Nuevo Part «p2»: Pieza P2.",
        "Nuevo término «wrap».",
        "«p1» queda pendiente de weighing.",
        "«p2» empieza en s1.",
        "Nueva conexión s2 – dock.",
    ]


@pytest.mark.req("RF-17")
def test_proposes_valid_profile_with_inputs_in_prompt():
    ask = fake_llm(VALID)
    recs = load_records(str(WAREHOUSE / "requirements.reqif"))
    text, problems = propose_profile("nuevo", recs, "Mi sistema", {"normas.pdf": "Zona X"}, ask=ask)
    assert problems == [] and len(ask.calls) == 1
    assert text.startswith("# BORRADOR")
    assert yaml.safe_load(text)["name"] == "nuevo"
    prompt = ask.calls[0]
    assert "WH-003" in prompt and "Mi sistema" in prompt and "Zona X" in prompt
    assert "capability_done" in prompt  # vocabulario del núcleo


@pytest.mark.req("RF-17")
def test_retries_once_with_the_errors():
    ask = fake_llm(INVALID, VALID)
    _, problems = propose_profile("nuevo", ask=ask)
    assert problems == [] and len(ask.calls) == 2 and "falló" in ask.calls[1]


@pytest.mark.req("RF-17")
def test_returns_problems_if_still_invalid():
    _, problems = propose_profile("nuevo", ask=fake_llm(INVALID, "esto no es un mapa"))
    assert problems


@pytest.mark.req("RF-17")
def test_base_profile_only_gets_additions():
    base = universal.load_profile("hospital-logistics").profile
    add = "```yaml\nindividuals:\n  pharmacy2: { class: ClinicalArea, description: Otra. }\n```"
    ask = fake_llm(add)
    text, problems = propose_profile("hospital-plus", base=base, ask=ask)
    merged = yaml.safe_load(text)
    assert problems == []
    assert {"pharmacy", "pharmacy2"} <= set(merged["individuals"])
    assert "SOLO las adiciones" in ask.calls[0]


@pytest.mark.req("RF-17")
def test_replay_mode_needs_a_real_llm():
    with pytest.raises(FormalizationError, match="LLM real"):
        propose_profile("nuevo")


@pytest.mark.req("RF-17", "RF-14", "RF-16")
def test_draft_profile_by_path_then_verify(tmp_path):
    text, _ = propose_profile("hospital-draft", ask=fake_llm(VALID))
    path = tmp_path / "profile.yaml"
    path.write_text(text, encoding="utf-8")
    ws = Workspace(str(path))
    records = load_records(str(ROOT / "examples" / "hospital-logistics" / "requirements.xlsx"))
    import_records(ws, records, policy="source")
    assert ws.verify("HOS-001").verdict.value == "SATISFIED"


@pytest.mark.req("RF-17")
def test_cli_propose_profile(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(profiler, "_default_ask", lambda: fake_llm(VALID))
    out = tmp_path / "p.yaml"
    argv = ["propose-profile", "--name", "nuevo", "--system", str(WAREHOUSE / "descripcion.md")]
    argv += ["--docs", str(WAREHOUSE / "normas-almacen.pdf"), "-o", str(out)]
    argv += ["--requirements", str(WAREHOUSE / "requirements.reqif")]
    assert cli.main(argv) == 0
    assert out.exists() and "Borrador de perfil" in capsys.readouterr().out


@pytest.fixture
def client(monkeypatch, tmp_path):
    """API con un LLM falso y un directorio de perfiles temporal; restaura el espacio de trabajo."""
    monkeypatch.setattr(profiler, "_default_ask", lambda: fake_llm(VALID))
    (tmp_path / "hospital-logistics").mkdir()
    (tmp_path / "hospital-logistics" / "profile.yaml").write_text(HOSPITAL, encoding="utf-8")
    shutil.copytree(universal.DEFAULT_PROFILES_DIR / "amr-cell", tmp_path / "amr-cell")
    monkeypatch.setattr(universal, "DEFAULT_PROFILES_DIR", tmp_path)
    monkeypatch.setattr(api, "DEFAULT_PROFILES_DIR", tmp_path)
    original = api.ws
    yield TestClient(api.app)
    api.ws = original


def _file(path):
    return {"name": path.name, "b64": base64.b64encode(path.read_bytes()).decode()}


@pytest.mark.req("RF-10", "RF-17")
def test_api_draft_save_and_use(client, tmp_path):
    body = {
        "name": "almacen",
        "system": _file(WAREHOUSE / "descripcion.md"),
        "documents": [_file(WAREHOUSE / "procedimiento-precintado.docx")],
        "requirements": _file(WAREHOUSE / "requirements.reqif"),
    }
    draft = client.post("/api/profile-draft", json=body).json()
    assert draft["problems"] == []
    saved = client.post("/api/profiles", json={"name": "almacen", "yaml": draft["yaml"]})
    assert saved.status_code == 201 and saved.json()["profile"] == "almacen"
    assert (tmp_path / "almacen" / "profile.yaml").exists()
    assert "name: almacen" in client.get("/api/profiles/almacen/yaml").text
    assert client.post("/api/demo/warehouse").json()["problems"] == []


@pytest.mark.req("RF-10", "RF-17")
def test_api_rejects_bad_profiles(client):
    bad_name = client.post("/api/profiles", json={"name": "../x", "yaml": HOSPITAL})
    assert bad_name.status_code == 400
    demo = client.post("/api/profiles", json={"name": "hospital-logistics", "yaml": HOSPITAL})
    assert demo.status_code == 409
    assert client.post("/api/profiles", json={"name": "x", "yaml": "a: ["}).status_code == 422
    assert client.get("/api/profiles/no-existe/yaml").status_code == 404
    bad_doc = {"name": "x", "documents": [{"name": "a.odt", "b64": ""}]}
    assert client.post("/api/profile-draft", json=bad_doc).status_code == 422


@pytest.mark.req("RF-10", "RF-16")
def test_api_demos_and_back_to_amr(client):
    rep = client.post("/api/demo/hospital-logistics").json()
    assert 0 < len(rep["approved"]) <= len(rep["imported"])
    assert client.get("/api/domain").json()["profile"] == "hospital-logistics"
    assert client.put("/api/profile", json={"profile": "amr-cell"}).json()["profile"] == "amr-cell"
    assert len(client.post("/api/demo").json()) == 8


class AsyncioFormalizer:
    """Como el formalizador real: usa asyncio.run (falla dentro del bucle del servidor)."""

    def formalize(self, req_id, text, missions):
        import asyncio

        from reqexec.model import Requirement

        async def answer():
            return Requirement(id=req_id, text=text, pattern="NOT_FORMALIZABLE")

        return asyncio.run(answer())


@pytest.mark.req("RF-10", "RF-14")
def test_api_import_formalizes_outside_the_event_loop(client):
    api.ws.formalizer = AsyncioFormalizer()
    body = (WAREHOUSE / "requirements.reqif").read_bytes()
    r = client.post("/api/import?format=reqif&policy=never", content=body)
    assert r.status_code == 200 and len(r.json()["formalized_by_llm"]) == 7


class GapFormalizer:
    """Formalizador falso: sin la pieza p2 en el dominio dice que le falta; con ella, formaliza."""

    def __init__(self, domain=None):
        self.domain = domain
        self.feedback = []

    def formalize(self, req_id, text, missions, feedback=()):
        self.feedback = list(feedback)
        if self.domain is not None and "p2" in self.domain.profile["individuals"]:
            goal = [{"variable": "located", "of": "p2", "value": "s2"}]
            return Requirement(id=req_id, text=text, pattern="CAPABILITY", goal=goal)
        return Requirement(id=req_id, text=text, pattern="NOT_FORMALIZABLE", domain_gap="pieza P2")


P2 = "```yaml\nindividuals:\n  p2: { class: Part, description: Pieza P2. }\n```"


@pytest.mark.req("RF-17", "RF-03")
def test_api_extends_the_domain_and_keeps_the_project(client, monkeypatch):
    monkeypatch.setattr(workspace, "get_formalizer", GapFormalizer)
    monkeypatch.setattr(profiler, "_default_ask", lambda: fake_llm(P2))
    client.post("/api/demo")
    assert client.post("/api/domain/extension").status_code == 409  # REQ-UX-001 no es del dominio
    out = client.post("/api/requirements", json={"text": "Llevar la pieza P2 a S1."}).json()
    client.post(f"/api/requirements/{out['id']}/approve")  # la persona lo deja fuera a propósito
    assert client.post("/api/domain/extension").status_code == 409
    gap = client.post("/api/requirements", json={"text": "Llevar la pieza P2 a S2."}).json()
    assert gap["domain_gap"] == "pieza P2"

    draft = client.post("/api/domain/extension").json()
    assert draft["name"] == "amr-cell-ampliado" and draft["requirements"] == [gap["id"]]
    assert draft["changes"] == ["Nuevo Part «p2»: Pieza P2."] and draft["problems"] == []
    assert "+  p2:" in draft["diff"] and "-name" not in draft["diff"]

    body = {"name": draft["name"], "yaml": draft["yaml"], "keep": True}
    saved = client.post("/api/profiles", json=body).json()
    assert saved["profile"] == "amr-cell-ampliado" and saved["reformalized"] == [gap["id"]]
    reqs = {r["id"]: r for r in client.get("/api/requirements").json()}
    assert len(reqs) == 10 and reqs["REQ-OP-001"]["approved"]
    assert reqs[out["id"]]["approved"] and reqs[out["id"]]["pattern"] == "NOT_FORMALIZABLE"
    assert reqs[gap["id"]]["pattern"] == "CAPABILITY" and not reqs[gap["id"]]["approved"]


@pytest.mark.req("RF-02", "RF-03")
def test_refine_continues_the_conversation_with_the_ai():
    ws = Workspace(formalizer=GapFormalizer())
    req = ws.approve(ws.add("Llevar la pieza P2 a S2.").id)
    assert req.approved
    ws.refine(req.id, "Es la pieza P1")
    ws.refine(req.id, "Y entrégala en S2")
    feedback = ws.formalizer.feedback
    assert feedback[0].startswith("Tu IR actual") and "pieza P2" in feedback[0]
    assert feedback[1:] == ["Es la pieza P1", "Y entrégala en S2"]
    assert [q for q, _ in ws.chats[req.id]] == feedback[1:]
    assert not ws.requirements[req.id].approved
