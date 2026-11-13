"""Utilidades comunes de las pruebas de formatos e importación."""

from reqexec.examples import AMR_DIR as AMR
from reqexec.examples import HOSPITAL_DIR as HOSPITAL

__all__ = ["AMR", "HOSPITAL", "content"]


def content(records):
    """Registros sin procedencia, para comparar contenido entre formatos."""
    return [r.model_dump(mode="json", exclude={"provenance"}) for r in records]
