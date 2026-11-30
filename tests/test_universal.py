"""Pruebas del dominio universal: equivalencia con amr-cell, segundo dominio y validación."""

import shutil

import pytest
import yaml

from reqexec.bridge import import_records
from reqexec.examples import hospital_expected, hospital_records
from reqexec.model import Condition, Requirement
from reqexec.ontology import (
    ProfileError,
    list_profiles,
    load_core,
    load_profile,
)
from reqexec.ontology.owl import core_turtle, profile_turtle
from reqexec.ontology.universal import DEFAULT_PROFILES_DIR
from reqexec.workspace import Workspace


@pytest.fixture(scope="module")
def hospital():
    ws = Workspace("hospital-logistics")
    import_records(ws, hospital_records(), policy="all")
    ws.verify_all()
    return ws


@pytest.mark.req("RF-16")
def test_second_domain_without_code(hospital):
    expected = hospital_expected()
    for rid, res in hospital.results.items():
        assert res.verdict.value == expected[rid], rid
        if res.plan:
            assert res.plan_validated


@pytest.mark.req("RF-16", "RF-07")
def test_second_domain_conflicts():
    ws = Workspace("hospital-logistics")
    import_records(ws, hospital_records(), policy="source")  # HOS-009 (borrador) no se aprueba
    assert ws.consistency().conflict == ["HOS-001", "HOS-002", "HOS-007"]
    ws.remove("HOS-007")
    assert ws.consistency().conflict == ["HOS-001", "HOS-002", "HOS-005", "HOS-006"]


@pytest.mark.req("RF-16")
def test_lifted_plan_uses_profile_vocabulary(hospital):
    plan = hospital.results["HOS-001"].plan
    lifted = [hospital.domain.lift_step(s) for s in plan]
    assert any(s.startswith("(scan tug medkit pharmacy") for s in lifted)
    assert all(s.split()[0].strip("(") in {"drive", "load", "scan", "unload"} for s in lifted)
    assert hospital.domain.lift_step("()") == "()"


@pytest.mark.req("RF-16", "RF-03")
def test_typed_vocabulary_check():
    d = load_profile("amr-cell")
    bad_type = Requirement(
        id="R",
        text="t",
        pattern="SAFETY",
        forbidden=[Condition(variable="part_location", of="amr", value="s1")],
    )
    assert d.check(bad_type) == ["part_location: amr no es un Item"]
    bad_range = Requirement(
        id="R", text="t", pattern="SAFETY", forbidden=[Condition(variable="position", value="p1")]
    )
    assert d.check(bad_range) == ["position: p1 no es un Location"]
    unknown = Requirement(
        id="R",
        text="t",
        pattern="SAFETY",
        forbidden=[Condition(variable="position", value="marte")],
    )
    assert d.check(unknown) == ["objeto desconocido: marte"]
    not_bool = Requirement(
        id="R",
        text="t",
        pattern="SAFETY",
        forbidden=[Condition(variable="inspected", of="p1", value="s1")],
    )
    assert "booleana" in d.check(not_bool)[0]
    no_false = Requirement(
        id="R",
        text="t",
        pattern="SAFETY",
        forbidden=[Condition(variable="hand_empty", value=False)],
    )
    assert "no admite el valor false" in d.check(no_false)[0]
    move = Requirement(id="R", text="t", pattern="ACTION_PROHIBITION", action="move", mission="M")
    assert "no se puede prohibir" in d.check(move)[0]
    fly = Requirement(id="R", text="t", pattern="ACTION_PROHIBITION", action="fly", mission="M")
    assert d.check(fly) == ["acción desconocida: fly"]
    # En el núcleo universal 'inspect' sí es prohibible (perform tiene habilitador).
    inspect = Requirement(
        id="R", text="t", pattern="ACTION_PROHIBITION", action="inspect", mission="M"
    )
    assert d.check(inspect) == []
    assert d.enabler("inspect") == "(enabled inspection)"


@pytest.mark.req("RF-16")
def test_describe_is_llm_context():
    text = load_profile("hospital-logistics").describe()
    data = yaml.safe_load(text)
    assert set(data["variables"]) == {
        "robot_at",
        "located",
        "carrying",
        "unloaded",
        "scanned",
        "sealed",
    }
    assert data["actions"]["drive"]["prohibitable"] is False
    assert data["actions"]["scan"]["prohibitable"] is True


@pytest.mark.req("RF-16")
def test_profiles():
    assert {"amr-cell", "hospital-logistics"} <= set(list_profiles())
    with pytest.raises(ProfileError, match="no existe"):
        load_profile("nope")


def _broken_profile(tmp_path, mutate):
    root = tmp_path / "profiles"
    shutil.copytree(DEFAULT_PROFILES_DIR / "amr-cell", root / "broken")
    path = root / "broken" / "profile.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    mutate(data)
    path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    return root


@pytest.mark.req("RF-16")
@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda d: d["scenario"]["agents"]["amr"].update(at="p1"), "debería ser un Location"),
        (lambda d: d["individuals"]["p1"].update({"class": "Ghost"}), "clase desconocida"),
        (lambda d: d["classes"].update(Loop={"subclass_of": "Loop"}), "cíclica"),
        (lambda d: d["vocabulary"]["variables"]["position"].update(core="x"), "propiedad"),
        (lambda d: d["vocabulary"]["actions"]["move"].update(core="fly"), "acción del núcleo"),
        (lambda d: d.update(extends="other-core"), "extends"),
        (lambda d: d["scenario"]["offers"].update(qc=["s1"]), "Capability"),
    ],
)
def test_profile_validation(tmp_path, mutate, message):
    root = _broken_profile(tmp_path, mutate)
    with pytest.raises(ProfileError, match=message):
        load_profile("broken", profiles_dir=root)


@pytest.mark.req("RF-16")
def test_owl_export():
    core = core_turtle()
    assert "rxc:Agent a owl:Class" in core
    assert '"ieee1872_cora:Robot"' in core
    assert load_core()["iri"] in core
    prof = profile_turtle(load_profile("amr-cell"))
    assert "d:MobileRobot a owl:Class ; rdfs:subClassOf rxc:Agent" in prof
    assert "d:s1 rxc:connectedTo d:qc ." in prof
    hosp = profile_turtle(load_profile("hospital-logistics"))
    assert "d:IsolationArea a owl:Class ; rdfs:subClassOf d:ClinicalArea" in hosp


@pytest.mark.req("RF-04", "RF-16", "RNF-02")
def test_problem_text_is_deterministic():
    d = load_profile("hospital-logistics")
    goal = [d.atom(Condition(variable="located", of="medkit", value="ward_a"))]
    assert d.build_problem(goal, name="x") == d.build_problem(goal, name="x")
    assert "(:domain reqexec-core)" in d.build_problem(goal)


def _safety(*conds):
    forbidden = [Condition(variable=v, of=o, value=x) for v, o, x in conds]
    return Requirement(id="ANY", text="t", pattern="SAFETY", forbidden=forbidden, approved=True)


@pytest.mark.req("RF-05", "RF-16")
@pytest.mark.parametrize(
    "conds, verdict, detail",
    [
        # «Ningún objeto llega al laboratorio sin sellar»: el kit no se sella nunca, la muestra sí
        ([("located", "*", "lab"), ("sealed", "*", False)], "VIOLATED", "sample1"),
        # «Ningún objeto entra en la UCI»: con el aislamiento activo no es accesible para nadie
        ([("located", "*", "icu")], "SATISFIED", "2 objetos"),
    ],
)
def test_safety_for_any_object(conds, verdict, detail):
    ws = Workspace("hospital-logistics")
    ws.requirements["ANY"] = _safety(*conds)
    res = ws.verify("ANY")
    assert res.verdict.value == verdict and detail in res.explanation


@pytest.mark.req("RF-03", "RF-16")
def test_any_must_refer_to_one_class():
    d = load_profile("hospital-logistics")
    mixed = _safety(("robot_at", "*", "lab"), ("located", "*", "lab"))
    assert any('"*"' in p for p in d.check(mixed))
