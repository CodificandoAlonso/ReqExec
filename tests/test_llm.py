import pytest

from reqexec import llm
from reqexec.llm import FormalizationError, ReplayFormalizer, parse_answer
from reqexec.model import Pattern

Z1 = '{"pattern": "SAFETY", "forbidden": [{"variable": "position", "value": "z1"}]}'


@pytest.mark.req("RF-02", "RNF-03")
def test_replay_finds_recorded_answer():
    req = ReplayFormalizer().formalize("X-1", "no se puede  CARGAR durante la misión.", [])
    assert req.id == "X-1" and req.pattern == Pattern.ACTION_PROHIBITION
    assert not req.approved


@pytest.mark.req("RNF-03")
def test_replay_without_answer_fails():
    with pytest.raises(FormalizationError, match="No hay respuesta grabada"):
        ReplayFormalizer().formalize("X", "texto nunca visto", [])


@pytest.mark.req("RF-02")
def test_parse_answer_extracts_json():
    answer = f"Aquí está:\n```json\n{Z1}\n```"
    req = parse_answer("R", "texto", answer)
    assert req.pattern == Pattern.SAFETY and req.forbidden[0].value == "z1"


@pytest.mark.req("RF-02")
def test_parse_answer_flattens_nested_conditions():
    nested = Z1.replace('[{"variable"', '[{"conditions": [{"variable"').replace("}]}", "}]}]}")
    assert parse_answer("R", "texto", nested).forbidden == parse_answer("R", "texto", Z1).forbidden


@pytest.mark.req("RF-02")
def test_parse_answer_rejects_invalid_ir():
    with pytest.raises(FormalizationError):
        parse_answer("R", "texto", '{"pattern": "CAPABILITY"}')


@pytest.mark.req("RF-02")
def test_record_round_trip(tmp_path):
    cache = tmp_path / "cache.yaml"
    req = parse_answer("R", "Nunca a Z1", Z1)
    llm.record(cache, req)
    llm.record(cache, req)  # no duplica
    llm.record(cache, req.model_copy(update={"pattern": "NOT_FORMALIZABLE"}))  # ni sobrescribe
    got = ReplayFormalizer(cache).formalize("R2", "nunca a z1", [])
    assert (got.pattern, got.forbidden) == (req.pattern, req.forbidden)
    assert len(cache.read_text().split("- text:")) == 2


@pytest.mark.req("RNF-01")
def test_provider_from_environment(monkeypatch, domain):
    monkeypatch.setenv("REQEXEC_LLM_PROVIDER", "anthropic")
    monkeypatch.setenv("REQEXEC_LLM_MODEL", "claude-x")
    f = llm.get_formalizer(domain)
    assert isinstance(f, llm.CopilotFormalizer) and f.model == "claude-x"
    monkeypatch.setenv("REQEXEC_LLM_PROVIDER", "nope")
    with pytest.raises(ValueError):
        llm.get_formalizer(domain)


@pytest.mark.req("RNF-03")
def test_recording_never_writes_to_the_oracle_by_default(monkeypatch, domain, tmp_path):
    monkeypatch.setenv("REQEXEC_LLM_PROVIDER", "copilot")
    monkeypatch.setenv("REQEXEC_LLM_RECORD", "1")
    assert llm.get_formalizer(domain).record_to == llm.RECORD_FILE != llm.DEFAULT_CACHE
    monkeypatch.setenv("REQEXEC_LLM_CACHE", str(tmp_path / "c.yaml"))
    assert llm.get_formalizer(domain).record_to == tmp_path / "c.yaml"


@pytest.mark.req("RF-02")
def test_prompt_contains_vocabulary(domain, mission):
    prompt = llm.build_prompt(domain, "texto", [mission])
    assert "part_location" in prompt and "- M:" in prompt
