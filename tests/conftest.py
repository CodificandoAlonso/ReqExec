import os
import warnings

import pytest

from reqexec.model import Condition, Requirement
from reqexec.ontology import UniversalDomain, load_profile

# Pruebas rápidas y sin red aunque el .env configure un LLM real. Va a nivel de módulo, no en un
# fixture, porque api.py crea su Workspace (y su formalizador) al importarse.
os.environ["REQEXEC_LLM_PROVIDER"] = "replay"
for var in ("REQEXEC_LLM_RECORD", "REQEXEC_LLM_CACHE", "REQEXEC_ALLOW_URI_IMPORT"):
    os.environ.pop(var, None)
warnings.filterwarnings("ignore", message="Pyperplan does not support timeout")


@pytest.fixture
def domain() -> UniversalDomain:
    return load_profile("amr-cell")


@pytest.fixture
def mission() -> Requirement:
    return Requirement(
        id="M",
        text="entregar P1 inspeccionada en S2",
        pattern="CAPABILITY",
        goal=[
            Condition(variable="part_location", of="p1", value="s2"),
            Condition(variable="inspected", of="p1", value=True),
        ],
        approved=True,
    )


@pytest.fixture(scope="session")
def amr_records():
    """Los requisitos de la demo como registros canónicos (fuente de los ejemplos)."""
    from reqexec.examples import demo_records

    return demo_records()
