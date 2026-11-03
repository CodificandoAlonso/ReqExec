import pytest
from pydantic import ValidationError

from reqexec.model import Requirement


@pytest.mark.req("RF-02")
def test_constraint_needs_mission():
    with pytest.raises(ValidationError, match="mission"):
        Requirement(id="R", text="t", pattern="ACTION_PROHIBITION", action="charge")


@pytest.mark.req("RF-02")
def test_pattern_needs_its_field():
    with pytest.raises(ValidationError, match="campo obligatorio"):
        Requirement(id="R", text="t", pattern="CAPABILITY")


@pytest.mark.req("RF-02")
def test_not_formalizable_needs_nothing():
    req = Requirement(id="R", text="t", pattern="NOT_FORMALIZABLE")
    assert not req.approved
