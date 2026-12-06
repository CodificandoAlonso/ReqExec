"""Pruebas de la evaluación de la hipótesis con el conjunto dorado (OE5)."""

import json

import pytest
import yaml

from reqexec import evaluation
from reqexec.evaluation import Case, cases, evaluate, load_golden, metrics, parse_judge, render


@pytest.fixture(scope="module")
def golden_cases():
    return cases(load_golden())


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    # Dos ejecuciones bastan aquí; `make eval` hace las diez del planteamiento.
    return evaluate(judge_path=tmp_path_factory.mktemp("j") / "none.yaml", runs=2)


@pytest.mark.req("RNF-02")
def test_golden_set_meets_planteamiento(golden_cases):
    assert len(golden_cases) >= 30
    assert sum(c.is_fault for c in golden_cases) >= 10
    assert sum(c.expected == "NOT_FORMALIZABLE" for c in golden_cases) >= 5


@pytest.mark.req("RNF-02")
def test_reqexec_gives_every_expected_verdict(result):
    got = result.reqexec_runs[0]
    assert {c.id: got[c.id] for c in result.cases} == {c.id: c.expected for c in result.cases}
    assert result.reqexec["p2"] == 1
    assert max(result.seconds.values()) < 10


def test_parse_judge_normalizes_answers():
    mine = [Case("A", "p", "t", "SATISFIED"), Case("A+B", "p", "", "CONSISTENT", ("A", "B"))]
    reply = "Aquí va: " + json.dumps(
        {
            "verdicts": {"A": "violated"},
            "groups": [{"members": ["A", "B"], "consistent": False, "conflict": ["B", "A"]}],
        }
    )
    assert parse_judge(reply, mine) == {"A": "VIOLATED", "A+B": "CONFLICT: A, B"}
    assert parse_judge("sin json", mine) == {"A": "NO_ANSWER", "A+B": "NO_ANSWER"}
    assert parse_judge('{"verdicts": {"A": "x"}} y {otro}', mine)["A"] == "X"
    assert parse_judge("{roto", mine)["A"] == "NO_ANSWER"


def test_metrics_count_faults_and_false_positives():
    all_cases = [Case("ok", "p", "", "SATISFIED"), Case("bad", "p", "", "VIOLATED")]
    m = metrics(
        all_cases, [{"ok": "VIOLATED", "bad": "SATISFIED"}, {"ok": "SATISFIED", "bad": "VIOLATED"}]
    )
    assert m == {
        "p1": 0.5,
        "p2": 0.0,
        "p3_sensitivity": 0.5,
        "p3_false_positives": 0.5,
        "p3_missed_as_ok": 0.5,
    }


def test_record_and_report_with_a_fake_judge(monkeypatch, tmp_path, golden_cases):
    monkeypatch.setenv("REQEXEC_LLM_PROVIDER", "openai")
    monkeypatch.setattr(evaluation, "RUNS", 1)
    monkeypatch.setattr(
        evaluation, "ask_llm", lambda *a, **k: json.dumps({"verdicts": {"GLD-08": "VIOLATED"}})
    )
    path = tmp_path / "judge.yaml"
    evaluation.record_judge(load_golden(), golden_cases, path)
    runs = yaml.safe_load(path.read_text(encoding="utf-8"))["runs"]
    assert runs[0]["GLD-08"] == "VIOLATED" and runs[0]["GLD-01"] == "NO_ANSWER"
    report = render(evaluate(judge_path=path, runs=1))
    assert "| P1 · exactitud del veredicto | 100 % |" in report
    assert "| GLD-08 | amr-cell | VIOLATED | VIOLATED | 1/1 |" in report


def test_record_judge_needs_a_real_llm(golden_cases):
    with pytest.raises(SystemExit):
        evaluation.record_judge(load_golden(), golden_cases)
