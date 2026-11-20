"""Contratos comunes de los orígenes (lectores) y destinos (escritores) de requisitos.

Un *origen* es cualquier cosa que produce :class:`RequirementRecord`: un fichero (Excel,
ReqIF, SysML v2) o un repositorio (SysML v2 API, OSLC RM, biblioteca SQLite). Todos cumplen el
protocolo :class:`RequirementSource`, de modo que el resto del sistema no sabe de formatos.

Requisitos: RF-12, RF-14, RF-15
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Protocol, runtime_checkable

from reqexec.canonical import RequirementRecord


class SourceError(RuntimeError):
    """No se ha podido leer el origen (formato inválido, servidor caído, credenciales…)."""


@runtime_checkable
class RequirementSource(Protocol):
    """Un origen de requisitos. ``records()`` puede leer de forma perezosa (paginación)."""

    #: Nombre corto del formato, se guarda en ``Provenance.format``.
    format: str

    def records(self) -> Iterator[RequirementRecord]: ...


class RequirementSink(Protocol):
    """Un destino al que se exportan requisitos (fichero o repositorio)."""

    def write(self, records: Iterable[RequirementRecord]) -> None: ...


def check_unique(records: list[RequirementRecord], origin: str | Path) -> list[RequirementRecord]:
    """Los identificadores deben ser únicos (ISO/IEC/IEEE 29148: identificación única)."""
    seen: set[str] = set()
    for rec in records:
        if rec.id in seen:
            raise SourceError(f"{origin}: identificador duplicado {rec.id!r}")
        seen.add(rec.id)
    return records
