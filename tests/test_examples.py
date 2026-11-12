"""Pruebas funcionales: los requisitos de ejemplo dan el veredicto esperado."""

from pathlib import Path

import pytest
import yaml

from reqexec.workspace import EXAMPLES, Workspace

CASES = yaml.safe_load(Path(EXAMPLES).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def verified():
    ws = Workspace()
    ws.load_file()
    ws.verify_all()
    return ws


@pytest.mark.req("RF-01", "RF-02", "RF-05", "RF-06")
@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_expected_verdict(verified, case):
    result = verified.results[case["id"]]
    assert result.verdict.value == case["expected"]
    if result.plan:
        assert result.plan_validated


@pytest.mark.req("RF-07")
def test_demo_conflict(verified):
    cons = verified.consistency()
    assert cons.consistent is False
    assert cons.conflict == ["REQ-OP-001", "REQ-OP-005", "REQ-OP-006"]


@pytest.mark.req("RNF-02")
def test_verdicts_are_reproducible():
    runs = []
    for _ in range(3):
        ws = Workspace()
        ws.load_file()
        runs.append([(r.verdict, r.plan) for r in ws.verify_all()])
    assert runs[0] == runs[1] == runs[2]
