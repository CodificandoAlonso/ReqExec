"""Biblioteca de requisitos: repositorio local versionado (SQLite, SQL estándar).

Es la «base de datos de requisitos» propia del sistema cuando no hay una herramienta
corporativa, y la caché local cuando sí la hay (se importa de DOORS/Polarion por ReqIF o de un
servidor SysML v2/OSLC y se trabaja contra la biblioteca). Implementa lo mínimo que exige la
gestión de configuración de requisitos (ISO/IEC/IEEE 29148, 6.6; ISO 10007):

- **Revisiones inmutables**: cada cambio de contenido crea una revisión nueva; si el contenido
  (``content_hash``) no cambia, no se crea nada (importaciones idempotentes).
- **Líneas base** (*baselines*): instantáneas con nombre de «qué revisión de cada requisito»;
  se verifica y se exporta contra una línea base concreta.
- **Trazabilidad**: tabla de enlaces (padre, misión).
- **Evidencias**: veredictos por revisión, dominio y versión del dominio (hilo digital).

El esquema (``data/sql/library.sql``) es SQL estándar portable a PostgreSQL; ``sqlite3`` viene con
Python, así que no añade dependencias. Para un despliegue multiusuario basta con implementar
la misma clase sobre PostgreSQL (misma interfaz :class:`RequirementSource`).

Requisitos: RF-15
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterable, Iterator
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from reqexec.canonical import Provenance, RequirementRecord
from reqexec.model import VerificationResult
from reqexec.sources.base import SourceError

SCHEMA_FILE = Path(__file__).resolve().parents[1] / "data" / "sql" / "library.sql"
SCHEMA_VERSION = 2


@dataclass(frozen=True)
class PutResult:
    uid: str
    revision: int
    created: bool  # False si el contenido no había cambiado


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


class RequirementLibrary:
    """Biblioteca SQLite. Úsese como gestor de contexto o llame a ``close()``."""

    format = "library"

    def __init__(self, path: str | Path, baseline: str | None = None):
        self.path = Path(path)
        self.baseline = baseline
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        self._migrate()

    def __enter__(self) -> RequirementLibrary:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def close(self) -> None:
        self.db.close()

    def _migrate(self) -> None:
        self.db.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))
        row = self.db.execute("SELECT MAX(version) FROM schema_version").fetchone()
        if row[0] is None:
            self.db.execute("INSERT INTO schema_version(version) VALUES (?)", (SCHEMA_VERSION,))
        elif row[0] > SCHEMA_VERSION:
            raise SourceError(f"{self.path}: esquema v{row[0]} más nuevo que este código")
        elif row[0] == 1:  # v2: los perfiles ya no tienen versiones de diseño
            self.db.execute("ALTER TABLE verification_result DROP COLUMN domain_version")
            self.db.execute("INSERT INTO schema_version(version) VALUES (?)", (SCHEMA_VERSION,))
            self.db.commit()
        self.db.commit()

    # --- escritura ------------------------------------------------------------------------

    def put(self, record: RequirementRecord, author: str | None = None) -> PutResult:
        """Guarda una revisión nueva si el contenido ha cambiado."""
        digest = record.content_hash()
        cur = self.db.execute(
            "SELECT revision, content_hash FROM requirement_version WHERE uid = ? "
            "ORDER BY revision DESC LIMIT 1",
            (record.id,),
        )
        last = cur.fetchone()
        if last and last["content_hash"] == digest:
            return PutResult(record.id, last["revision"], created=False)
        now = _now()
        revision = (last["revision"] + 1) if last else 1
        if not last:
            self.db.execute(
                "INSERT INTO requirement(uid, created_at) VALUES (?, ?)", (record.id, now)
            )
        prov = record.provenance or Provenance(format="library")
        self.db.execute(
            "INSERT INTO requirement_version(uid, revision, content_hash, record_json, status, "
            "text, pattern, source_format, source_uri, native_id, created_at, author) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                record.id,
                revision,
                digest,
                record.model_dump_json(exclude={"provenance"}, exclude_none=True),
                record.status.value,
                record.text,
                record.formal.pattern.value if record.formal else None,
                prov.format,
                prov.uri,
                prov.native_id,
                now,
                author,
            ),
        )
        self.db.execute("DELETE FROM trace_link WHERE src = ?", (record.id,))
        self.db.executemany(
            "INSERT OR IGNORE INTO trace_link(src, kind, dst) VALUES (?, ?, ?)",
            [(record.id, ln.kind.value, ln.target) for ln in record.links],
        )
        self.db.commit()
        return PutResult(record.id, revision, created=True)

    def put_all(
        self, records: Iterable[RequirementRecord], author: str | None = None
    ) -> list[PutResult]:
        return [self.put(r, author) for r in records]

    def create_baseline(self, name: str, description: str = "") -> int:
        """Congela la última revisión de cada requisito. Devuelve cuántos incluye."""
        if self.db.execute("SELECT 1 FROM baseline WHERE name = ?", (name,)).fetchone():
            raise SourceError(f"la línea base {name!r} ya existe (son inmutables)")
        self.db.execute(
            "INSERT INTO baseline(name, description, created_at) VALUES (?, ?, ?)",
            (name, description, _now()),
        )
        cur = self.db.execute(
            "INSERT INTO baseline_item(baseline, uid, revision) "
            "SELECT ?, uid, MAX(revision) FROM requirement_version GROUP BY uid",
            (name,),
        )
        self.db.commit()
        return cur.rowcount

    def save_results(self, results: Iterable[VerificationResult], domain: str) -> int:
        """Registra veredictos como evidencia, ligados a la revisión vigente de cada requisito."""
        n = 0
        for res in results:
            uid = res.requirement_ids[0]
            row = self.db.execute(
                "SELECT MAX(revision) FROM requirement_version WHERE uid = ?", (uid,)
            ).fetchone()
            if row[0] is None:
                continue
            self.db.execute(
                "INSERT INTO verification_result(uid, revision, domain, verdict, "
                "explanation, plan_json, plan_validated, planner, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    uid,
                    row[0],
                    domain,
                    res.verdict.value,
                    res.explanation,
                    json.dumps(res.plan),
                    int(res.plan_validated),
                    res.planner,
                    _now(),
                ),
            )
            n += 1
        self.db.commit()
        return n

    # --- lectura --------------------------------------------------------------------------

    def baselines(self) -> list[dict[str, str]]:
        rows = self.db.execute(
            "SELECT name, description, created_at FROM baseline ORDER BY created_at, name"
        ).fetchall()
        return [dict(r) for r in rows]

    def history(self, uid: str) -> list[dict[str, object]]:
        rows = self.db.execute(
            "SELECT revision, content_hash, status, created_at, author, source_format "
            "FROM requirement_version WHERE uid = ? ORDER BY revision",
            (uid,),
        ).fetchall()
        return [dict(r) for r in rows]

    def results(self, uid: str) -> list[dict[str, object]]:
        rows = self.db.execute(
            "SELECT revision, domain, verdict, explanation, created_at "
            "FROM verification_result WHERE uid = ? ORDER BY id",
            (uid,),
        ).fetchall()
        return [dict(r) for r in rows]

    def get(self, uid: str, revision: int | None = None) -> RequirementRecord:
        if revision is None:
            row = self.db.execute(
                "SELECT * FROM requirement_version WHERE uid = ? ORDER BY revision DESC LIMIT 1",
                (uid,),
            ).fetchone()
        else:
            row = self.db.execute(
                "SELECT * FROM requirement_version WHERE uid = ? AND revision = ?",
                (uid, revision),
            ).fetchone()
        if row is None:
            raise KeyError(uid)
        return self._record(row)

    def _record(self, row: sqlite3.Row) -> RequirementRecord:
        rec = RequirementRecord.model_validate_json(row["record_json"])
        rec.provenance = Provenance(
            format=self.format,
            uri=str(self.path),
            native_id=row["native_id"],
            revision=str(row["revision"]),
        )
        return rec

    def records(self) -> Iterator[RequirementRecord]:
        """Última revisión de cada requisito, o las de ``baseline`` si se indicó."""
        if self.baseline:
            if not self.db.execute(
                "SELECT 1 FROM baseline WHERE name = ?", (self.baseline,)
            ).fetchone():
                raise SourceError(f"no existe la línea base {self.baseline!r}")
            query = (
                "SELECT v.* FROM baseline_item b JOIN requirement_version v "
                "ON v.uid = b.uid AND v.revision = b.revision JOIN requirement r ON r.uid = v.uid "
                "WHERE b.baseline = ? ORDER BY r.seq"
            )
            params: tuple[str, ...] = (self.baseline,)
        else:
            query = (
                "SELECT v.* FROM requirement_version v JOIN (SELECT uid, MAX(revision) AS rev "
                "FROM requirement_version GROUP BY uid) last ON v.uid = last.uid "
                "AND v.revision = last.rev JOIN requirement r ON r.uid = v.uid ORDER BY r.seq"
            )
            params = ()
        with closing(self.db.execute(query, params)) as cur:
            rows = cur.fetchall()
        for row in rows:
            yield self._record(row)
