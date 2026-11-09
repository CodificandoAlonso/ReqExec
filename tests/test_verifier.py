import pytest

from reqexec.model import Condition, Requirement, Verdict
from reqexec.verifier import Verifier


@pytest.mark.req("RF-05", "RF-06")
def test_capability_satisfied_with_validated_plan(domain, mission):
    res = Verifier(domain).verify(mission)
    assert res.verdict == Verdict.SATISFIED
    assert res.plan_validated and len(res.plan) == 6


@pytest.mark.req("RF-03")
def test_unapproved_is_not_verified(domain, mission):
    res = Verifier(domain).verify(mission.model_copy(update={"approved": False}))
    assert res.verdict == Verdict.UNKNOWN and not res.plan


@pytest.mark.req("RF-05")
def test_step_bound_below_optimum_is_unreachable(domain, mission):
    bound = Requirement(
        id="B", text="t", pattern="STEP_BOUND", mission="M", max_steps=5, approved=True
    )
    res = Verifier(domain).verify(bound, [mission])
    assert res.verdict == Verdict.UNREACHABLE


@pytest.mark.req("RF-05")
def test_constraint_without_mission_is_unknown(domain):
    bound = Requirement(
        id="B", text="t", pattern="STEP_BOUND", mission="NOPE", max_steps=5, approved=True
    )
    assert Verifier(domain).verify(bound).verdict == Verdict.UNKNOWN


@pytest.mark.req("RF-05")
def test_unreachable_capability(domain):
    req = Requirement(
        id="R",
        text="t",
        pattern="CAPABILITY",
        approved=True,
        goal=[Condition(variable="position", value="z1")],
    )
    assert Verifier(domain).verify(req).verdict == Verdict.UNREACHABLE


@pytest.mark.req("RF-07")
def test_consistency_without_missions(domain):
    assert Verifier(domain).check_consistency([]).consistent is None


@pytest.mark.req("RF-05")
def test_safety_for_any_part(domain):
    """«Ninguna pieza llega a S2 sin inspeccionar» con of="*" (equivale a REQ-OP-004)."""
    req = Requirement(
        id="ANY",
        text="t",
        pattern="SAFETY",
        forbidden=[
            Condition(variable="part_location", of="*", value="s2"),
            Condition(variable="inspected", of="*", value=False),
        ],
        approved=True,
    )
    assert Verifier(domain).verify(req).verdict == Verdict.VIOLATED


@pytest.mark.req("RF-06")
def test_plan_rejected_by_the_validator_is_not_evidence(domain, mission, monkeypatch):
    from unified_planning.engines import ValidationResultStatus

    from reqexec import planner

    class RejectingValidator:
        def __init__(self, **_):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def validate(self, problem, plan):
            return type("Result", (), {"status": ValidationResultStatus.INVALID})()

    monkeypatch.setattr(planner, "PlanValidator", RejectingValidator)
    assert Verifier(domain).verify(mission).verdict == Verdict.UNKNOWN
