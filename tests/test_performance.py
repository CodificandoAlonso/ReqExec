"""Prueba de rendimiento: cada requisito de la demo se verifica en menos de 10 s (RNF-06)."""

import time

import pytest

from reqexec.bridge import import_records
from reqexec.examples import hospital_records
from reqexec.workspace import Workspace


def demo_workspaces():
    amr = Workspace()
    amr.load_file()
    hospital = Workspace("hospital-logistics")
    import_records(hospital, hospital_records(), policy="all")
    return [amr, hospital]


@pytest.mark.req("RNF-06")
def test_each_demo_requirement_verifies_in_under_10_seconds():
    for ws in demo_workspaces():
        for rid in ws.requirements:
            start = time.perf_counter()
            ws.verify(rid)
            assert time.perf_counter() - start < 10, rid
