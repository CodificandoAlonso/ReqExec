import pytest
from fastapi.testclient import TestClient

from reqexec.api import app
from reqexec.evidence import domain_map, plan_trace
from reqexec.ontology import load_profile


@pytest.mark.req("RF-10")
def test_map_of_the_cell():
    m = domain_map(load_profile("amr-cell"))
    assert m["locations"] == ["dock", "s1", "qc", "s2", "z1"]
    assert m["agent"]["at"] == "dock" and m["battery"] == 70
    assert m["restricted"] == ["z1"] and m["open"] == ["z1"] and m["rechargers"] == ["dock"]
    assert m["items"] == [{"name": "p1", "at": "s1", "pending": True}]
    # Capas por distancia desde el muelle: dock -> s1 -> (qc, z1) -> s2.
    assert [m["positions"][loc][0] for loc in ("dock", "s1", "qc", "s2")] == [0, 0.3333, 0.6667, 1]
    assert m["positions"]["z1"][0] == m["positions"]["qc"][0]


@pytest.mark.req("RF-10", "RF-16")
def test_profile_map_works_for_any_domain():
    m = domain_map(load_profile("hospital-logistics"))
    assert m["agent"] == {"name": "tug", "at": "depot"} and m["battery"] == 100
    assert set(m["locations"]) == {
        "depot",
        "corridor",
        "pharmacy",
        "ward_a",
        "ward_b",
        "lab",
        "icu",
    }
    assert m["stations"] == {"pharmacy": ["barcode_check"], "ward_b": ["sealing"]}
    assert m["restricted"] == ["icu"] and m["open"] == ["icu"]
    assert all(0 <= c <= 1 for xy in m["positions"].values() for c in xy)


@pytest.mark.req("RF-10")
def test_trace_is_uniform_for_core_actions():
    core = plan_trace(
        load_profile("hospital-logistics"),
        [
            "(navigate tug depot corridor e10 e9)",
            "(perform tug medkit pharmacy barcode_check)",
            "(foo)",
        ],
    )
    assert core[0] == {"kind": "move", "from": "depot", "to": "corridor", "level": 90}
    assert core[1]["kind"] == "perform" and core[1]["capability"] == "barcode_check"
    assert core[2] == {"kind": "other"}


@pytest.mark.req("RF-10")
def test_map_and_trace_through_the_api():
    client = TestClient(app)
    client.post("/api/demo")
    assert client.get("/api/domain/map").json()["domain"] == "amr-cell"
    client.post("/api/requirements/REQ-OP-001/verify")
    trace = client.get("/api/results/REQ-OP-001/plan").json()["trace"]
    assert trace[0]["kind"] == "move" and trace[-1]["kind"] == "place"
