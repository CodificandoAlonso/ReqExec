import re

import pytest
from fastapi.testclient import TestClient

from reqexec import api
from reqexec.api import app

client = TestClient(app)


@pytest.mark.req("RF-10")
def test_health_and_openapi():
    assert client.get("/api/health").json()["status"] == "ok"
    assert "/api/requirements" in client.get("/openapi.json").json()["paths"]
    assert client.get("/").status_code == 200


@pytest.mark.req("RF-10")
def test_fonts_are_served_locally():
    r = client.get("/fonts/inter.woff2")
    assert r.status_code == 200 and r.headers["content-type"] == "font/woff2"
    assert client.get("/fonts/missing.woff2").status_code == 404
    assert client.get("/fonts/..%2Fapi.py").status_code == 404


@pytest.mark.req("RF-10", "RF-03", "RF-08", "RF-09")
def test_full_flow():
    assert len(client.post("/api/demo").json()) == 8
    r = client.post(
        "/api/requirements",
        json={
            "text": "Nunca debe entrar en una zona restringida con la puerta abierta.",
            "id": "NEW",
        },
    )
    assert r.status_code == 201 and r.json()["approved"] is False
    assert client.post("/api/requirements/NEW/verify").json()["verdict"] == "UNKNOWN"
    client.post("/api/requirements/NEW/approve")
    assert client.post("/api/requirements/NEW/verify").json()["verdict"] == "SATISFIED"
    assert client.post("/api/consistency").json()["conflict"] == [
        "REQ-OP-001",
        "REQ-OP-005",
        "REQ-OP-006",
    ]
    assert "REQ-OP-001" in client.get("/api/report").text
    assert client.delete("/api/requirements/NEW").status_code == 204


def test_errors():
    assert client.post("/api/requirements/NOPE/verify").status_code == 404
    assert client.post("/api/requirements", json={"text": "texto nunca visto"}).status_code == 422


@pytest.mark.req("RF-03")
def test_withdrawing_approval_drops_the_verdict():
    client.post("/api/demo")
    assert client.post("/api/requirements/REQ-OP-001/verify").json()["verdict"] == "SATISFIED"
    client.post("/api/requirements/REQ-OP-001/approve?approved=false")
    assert "REQ-OP-001" not in client.get("/api/results").json()


@pytest.mark.req("RF-02", "RF-16")
def test_changing_profile_gives_the_llm_the_new_vocabulary(monkeypatch):
    monkeypatch.setenv("REQEXEC_LLM_PROVIDER", "copilot")  # sin llamar al LLM: solo se construye
    monkeypatch.setattr(api, "ws", api.ws)  # se restaura al terminar
    for name in ("hospital-logistics", "amr-cell"):
        client.put("/api/profile", json={"profile": name})
        assert api.ws.formalizer.domain.name == name


@pytest.mark.req("RF-16")
def test_changing_profile_starts_empty(monkeypatch):
    monkeypatch.setattr(api, "ws", api.ws)  # se restaura al terminar
    client.post("/api/demo")
    client.put("/api/profile", json={"profile": "hospital-logistics"})
    assert client.get("/api/requirements").json() == []
    assert client.get("/api/domain").json()["llm"] == "replay"


@pytest.mark.req("RF-03")
def test_ir_outside_the_vocabulary_gives_a_clear_error(monkeypatch):
    monkeypatch.setattr(api, "ws", api.ws)
    client.post("/api/demo")
    mission = client.get("/api/requirements").json()[0]  # REQ-OP-001, misión de REQ-OP-007
    mission["goal"] = [{"variable": "nope", "of": "p1", "value": "s2"}]
    client.put("/api/requirements/REQ-OP-001", json=mission)
    client.post("/api/requirements/REQ-OP-001/approve")
    r = client.post("/api/requirements/REQ-OP-007/verify")
    assert r.status_code == 422 and "nope" in r.json()["detail"]
    assert client.post("/api/verify").status_code == 422


@pytest.mark.req("RF-02")
def test_refining_without_a_real_llm_says_so(monkeypatch):
    monkeypatch.setattr(api, "ws", api.ws)
    client.post("/api/demo")
    r = client.post("/api/requirements/REQ-OP-003/refine", json={"message": "al 30 %"})
    assert r.status_code == 422 and "LLM real" in r.json()["detail"]
    assert client.get("/api/chats").json() == {}


@pytest.mark.req("RF-09")
def test_report_from_the_web_links_back():
    assert 'href="/">Volver a ReqExec' in client.get("/api/report").text


@pytest.mark.req("RF-10")
def test_every_element_the_web_uses_exists():
    html = (api.WEB / "index.html").read_text(encoding="utf-8")
    ids = set(re.findall(r'id="([\w-]+)"', html))
    used = set(re.findall(r'\$\("#([\w-]+)"\)', html))
    assert used - ids <= {"robot", "robot-load", "skel"}  # estos los crea el propio JS
