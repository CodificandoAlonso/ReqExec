"""Espacio de trabajo: el conjunto de requisitos de un proyecto y su ciclo de vida.

Ciclo de vida de un requisito: texto -> IR propuesta por el LLM -> aprobada por una persona
-> verificada. Ningún requisito se verifica sin aprobar (RF-03).

Requisitos: RF-01, RF-03, RF-08
"""

from __future__ import annotations

from pathlib import Path

import yaml

from reqexec.llm import Formalizer, get_formalizer
from reqexec.model import ConsistencyResult, Pattern, Requirement, VerificationResult
from reqexec.ontology.universal import UniversalDomain, load_profile
from reqexec.verifier import Verifier

EXAMPLES = Path(__file__).resolve().parents[2] / "examples" / "amr-cell" / "requirements.yaml"


class Workspace:
    """Requisitos de un proyecto sobre un perfil (``amr-cell`` por defecto). Para cambiar de
    perfil se crea otro espacio de trabajo: así el formalizador usa el vocabulario nuevo."""

    def __init__(
        self,
        profile: str = "amr-cell",
        formalizer: Formalizer | None = None,
    ):
        self.profile_name = profile
        self.domain: UniversalDomain = load_profile(profile)
        self.formalizer = formalizer or get_formalizer(self.domain)
        self.requirements: dict[str, Requirement] = {}
        self.results: dict[str, VerificationResult] = {}
        # Conversación con la IA por requisito: (petición de la persona, respuesta de la IA).
        self.chats: dict[str, list[tuple[str, str]]] = {}

    # --- requisitos ---------------------------------------------------------------------

    def next_id(self) -> str:
        n = len(self.requirements) + 1
        while f"REQ-{n:03d}" in self.requirements:
            n += 1
        return f"REQ-{n:03d}"

    def missions(self) -> list[Requirement]:
        return [r for r in self.requirements.values() if r.pattern == Pattern.CAPABILITY]

    def add(self, text: str, req_id: str | None = None) -> Requirement:
        """Formaliza un texto con el LLM y lo añade (pendiente de aprobación)."""
        req_id = req_id or self.next_id()
        req = self.formalizer.formalize(req_id, text, self.missions())
        self.requirements[req.id] = req
        self.results.pop(req.id, None)
        self.chats.pop(req.id, None)
        return req

    def refine(self, req_id: str, message: str) -> Requirement:
        """Sigue la conversación con la IA: reformaliza con la IR actual y las peticiones de la
        persona. La IR nueva queda pendiente de aprobación."""
        current = self.requirements[req_id]
        chat = self.chats.get(req_id, [])
        asked = [q for q, _ in chat] + [message]
        ir = current.model_dump_json(exclude={"id", "text", "approved"}, exclude_none=True)
        req = self.formalizer.formalize(
            req_id, current.text, self.missions(), [f"Tu IR actual: {ir}", *asked]
        )
        self.chats[req_id] = [*chat, (message, req.rationale or "")]  # solo si ha respondido
        self.requirements[req_id] = req
        self.results.pop(req_id, None)
        return req

    def update(self, req: Requirement) -> Requirement:
        """Sustituye la IR (edición manual); vuelve a quedar pendiente de aprobación."""
        req = req.model_copy(update={"approved": False})
        self.requirements[req.id] = req
        self.results.pop(req.id, None)
        return req

    def approve(self, req_id: str, approved: bool = True) -> Requirement:
        req = self.requirements[req_id].model_copy(update={"approved": approved})
        self.requirements[req_id] = req
        self.results.pop(req_id, None)
        return req

    def remove(self, req_id: str) -> None:
        self.requirements.pop(req_id)
        self.results.pop(req_id, None)
        self.chats.pop(req_id, None)

    def load_file(self, path: Path = EXAMPLES, approve: bool = True) -> list[Requirement]:
        """Carga requisitos de un YAML [{id, text}, ...] y los formaliza."""
        entries = yaml.safe_load(path.read_text(encoding="utf-8"))
        loaded = []
        for entry in entries:
            req = self.add(entry["text"], entry["id"])
            loaded.append(self.approve(req.id) if approve else req)
        return loaded

    # --- verificación -------------------------------------------------------------------

    def verify(self, req_id: str) -> VerificationResult:
        verifier = Verifier(self.domain)
        result = verifier.verify(self.requirements[req_id], self.requirements.values())
        self.results[req_id] = result
        return result

    def verify_all(self) -> list[VerificationResult]:
        return [self.verify(rid) for rid in self.requirements]

    def consistency(self) -> ConsistencyResult:
        return Verifier(self.domain).check_consistency(self.requirements.values())
