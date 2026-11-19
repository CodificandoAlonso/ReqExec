"""Pruebas unitarias del modelo canónico y de la notación de condiciones."""

import pytest

from reqexec.canonical import (
    LinkKind,
    Priority,
    Provenance,
    RequirementRecord,
    Status,
    VerificationMethod,
    record_from_flat,
    record_to_flat,
)
from reqexec.conditions import (
    NotationError,
    format_conditions,
    format_invariant,
    parse_conditions,
    parse_invariant,
)
from reqexec.model import Condition, Invariant, Pattern


@pytest.mark.req("RF-14")
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("part_location(p1) = s2", [Condition(variable="part_location", of="p1", value="s2")]),
        ("inspected(p1)", [Condition(variable="inspected", of="p1", value=True)]),
        ("not inspected(p1)", [Condition(variable="inspected", of="p1", value=False)]),
        ("inspected(p1) == false", [Condition(variable="inspected", of="p1", value=False)]),
        ("position = z1", [Condition(variable="position", value="z1")]),
        ("not inspected(*)", [Condition(variable="inspected", of="*", value=False)]),
        ("hand_empty", [Condition(variable="hand_empty", value=True)]),
        (
            "position = z1 AND inspected(p1)\nholding = p1",
            [
                Condition(variable="position", value="z1"),
                Condition(variable="inspected", of="p1", value=True),
                Condition(variable="holding", value="p1"),
            ],
        ),
        ("", []),
    ],
)
def test_parse_conditions(text, expected):
    assert parse_conditions(text) == expected


@pytest.mark.req("RF-14")
def test_conditions_round_trip_is_canonical():
    text = "part_location(p1) = s2; not inspected(p1); hand_empty"
    assert format_conditions(parse_conditions(text)) == text
    assert (
        format_conditions(parse_conditions("part_location( p1 )==s2 and not inspected(p1)"))
        == "part_location(p1) = s2; not inspected(p1)"
    )


@pytest.mark.req("RF-14")
@pytest.mark.parametrize("bad", ["position = ", "1abc(x)", "not position = z1", "a(b) = c d"])
def test_bad_conditions(bad):
    with pytest.raises(NotationError):
        parse_conditions(bad)


@pytest.mark.req("RF-14")
def test_invariant():
    assert parse_invariant("battery >= 60 %") == Invariant(variable="battery", op=">=", value=60)
    assert format_invariant(parse_invariant("battery<20")) == "battery < 20"
    assert parse_invariant("") is None
    with pytest.raises(NotationError):
        parse_invariant("battery ~ 3")


@pytest.mark.req("RF-14")
def test_enum_synonyms_in_spanish_and_english():
    rec = RequirementRecord(
        id="R1",
        text="t",
        status="Aprobado",
        priority="alta",
        verification_method="Ensayo",
        type="Seguridad",
    )
    assert rec.status == Status.APPROVED
    assert rec.priority == Priority.HIGH
    assert rec.verification_method == VerificationMethod.TEST
    assert rec.type.value == "SAFETY"
    assert RequirementRecord(id="R2", text="t", status="in review").status == Status.PROPOSED
    assert RequirementRecord(id="R3", text="t", status=None).status == Status.DRAFT


@pytest.mark.req("RF-14")
def test_ids_are_mandatory_and_without_spaces():
    with pytest.raises(ValueError):
        RequirementRecord(id="REQ 1", text="t")
    with pytest.raises(ValueError):
        RequirementRecord(id="R", text="")


@pytest.mark.req("RF-14")
def test_hash_ignores_provenance(amr_records):
    rec = amr_records[0]
    moved = rec.model_copy(update={"provenance": Provenance(format="reqif", uri="x")})
    assert rec.content_hash() == moved.content_hash()
    changed = rec.model_copy(update={"text": rec.text + "!"})
    assert rec.content_hash() != changed.content_hash()


@pytest.mark.req("RF-14")
def test_flat_round_trip(amr_records):
    for rec in amr_records:
        assert record_from_flat(record_to_flat(rec)) == rec


@pytest.mark.req("RF-14")
def test_unknown_columns_are_kept_as_attributes():
    rec = record_from_flat({"id": "R1", "text": "t", "safety_integrity": "SIL2", "tags": "a; b"})
    assert rec.attributes == {"safety_integrity": "SIL2"}
    assert rec.tags == ["a", "b"]
    assert record_to_flat(rec)["safety_integrity"] == "SIL2"


@pytest.mark.req("RF-14")
def test_to_requirement_and_links(amr_records):
    by_id = {r.id: r for r in amr_records}
    req = by_id["REQ-OP-005"].to_requirement()
    assert req.pattern == Pattern.STATE_INVARIANT and req.mission == "REQ-OP-001"
    assert req.approved is False
    assert by_id["REQ-OP-005"].parent == "REQ-OP-001"
    kinds = {ln.kind for ln in by_id["REQ-OP-005"].links}
    assert kinds == {LinkKind.DERIVES_FROM, LinkKind.CONSTRAINS}
    with pytest.raises(ValueError):
        RequirementRecord(id="X", text="t").to_requirement()


@pytest.mark.req("RF-14")
def test_incoherent_formal_part_is_rejected():
    with pytest.raises(ValueError):
        record_from_flat({"id": "R", "text": "t", "pattern": "STATE_INVARIANT"}).to_requirement()
