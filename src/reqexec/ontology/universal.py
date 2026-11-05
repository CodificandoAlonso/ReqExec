"""Dominio verificable: núcleo ontológico + perfil de dominio.

:class:`UniversalDomain` es el dominio con el que trabajan el formalizador, el verificador, la
API y el informe (``atom``, ``check``, ``describe``, ``build_problem``…). Su conocimiento sale de:

- **Núcleo** (``ontology/core.yaml`` + ``core-v1.pddl``): clases, propiedades, recursos y
  acciones universales. Un único PDDL curado, compartido por todos los dominios.
- **Perfil** (``domains/<nombre>/profile.yaml``): subclases, individuos, alias de vocabulario,
  escenario. Datos declarativos, sin PDDL ni código.

La compilación de la IR a un problema PDDL (:meth:`UniversalDomain.build_problem`) es genérica y
determinista: no conoce «robots», «piezas» ni «baterías», solo los roles del núcleo.

Al cargar un perfil se valida contra el núcleo (clases, tipos de cada individuo en cada rol
del escenario, vocabulario): un perfil mal escrito falla al cargar, no al verificar.

Requisitos: RF-16, RF-04
"""

from __future__ import annotations

import operator
import os
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from reqexec.model import ANY, Condition, Pattern, Requirement

CORE_DIR = Path(__file__).resolve().parent
#: Carpeta de perfiles, ``domains/<nombre>/profile.yaml`` (se cambia con REQEXEC_DOMAINS_DIR).
DEFAULT_PROFILES_DIR = Path(
    os.environ.get("REQEXEC_DOMAINS_DIR", Path(__file__).resolve().parents[3] / "domains")
)
_OPS = {">=": operator.ge, ">": operator.gt, "<=": operator.le, "<": operator.lt}


class ProfileError(ValueError):
    """El perfil no es coherente con el núcleo."""


class VocabularyError(ValueError):
    """La IR usa términos que no están en el vocabulario del dominio."""


def load_core(core_dir: Path = CORE_DIR) -> dict[str, Any]:
    core = yaml.safe_load((core_dir / "core.yaml").read_text(encoding="utf-8"))
    core["_pddl"] = (core_dir / core["pddl"]).read_text(encoding="utf-8")
    return dict(core)


def list_profiles(profiles_dir: Path | None = None) -> list[str]:
    root = profiles_dir or DEFAULT_PROFILES_DIR
    return sorted(p.parent.name for p in root.glob("*/profile.yaml"))


@dataclass(eq=False)
class UniversalDomain:
    """Dominio compuesto (núcleo + perfil)."""

    name: str
    pddl: str
    spec: dict[str, Any]
    path: Path
    core: dict[str, Any] = field(default_factory=dict)
    profile: dict[str, Any] = field(default_factory=dict)

    # --- ontología: clases e individuos ---------------------------------------------------

    def core_class(self, class_name: str) -> str:
        """Clase del núcleo de la que deriva ``class_name`` (sigue ``subclass_of``)."""
        seen = set()
        current = class_name
        while current not in self.core["classes"]:
            if current in seen:
                raise ProfileError(f"jerarquía de clases cíclica en {class_name}")
            seen.add(current)
            spec = self.profile.get("classes", {}).get(current)
            if not spec or "subclass_of" not in spec:
                raise ProfileError(f"la clase {current!r} no deriva de ninguna clase del núcleo")
            current = spec["subclass_of"]
        return current

    def class_of(self, individual: str) -> str | None:
        """Clase del núcleo de un individuo (o de un escalón de recurso)."""
        if individual in self.levels:
            return "ResourceLevel"
        ind = self.profile.get("individuals", {}).get(individual)
        return self.core_class(ind["class"]) if ind else None

    def instances(self, core_class: str) -> list[str]:
        if core_class == "ResourceLevel":
            return list(self.levels)
        return [i for i in self.profile.get("individuals", {}) if self.class_of(i) == core_class]

    def objects_of(self, type_name: str) -> list[str]:
        """Objetos de un tipo PDDL del núcleo (``agent``, ``location``…)."""
        for cls, spec in self.core["classes"].items():
            if spec["pddl_type"] == type_name:
                return self.instances(cls)
        return []

    def all_objects(self) -> set[str]:
        return set(self.profile.get("individuals", {})) | set(self.levels)

    @property
    def levels(self) -> dict[str, int]:
        return dict(self.profile.get("resource", {}).get("levels", {}))

    @property
    def scenario(self) -> dict[str, Any]:
        return dict(self.profile.get("scenario", {}))

    @property
    def locations(self) -> list[str]:
        return self.instances("Location")

    @property
    def parts(self) -> list[str]:
        return self.instances("Item")

    # --- vocabulario ----------------------------------------------------------------------

    @property
    def vocabulary(self) -> dict[str, Any]:
        return dict(self.profile.get("vocabulary", {}))

    def atom(self, cond: Condition) -> str:
        """Condición de la IR (alias de dominio) -> átomo PDDL del núcleo."""
        alias = self.vocabulary.get("variables", {}).get(cond.variable)
        if alias is None:
            raise VocabularyError(f"variable desconocida: {cond.variable!r}")
        prop = self.core["properties"][alias["core"]]
        subject = cond.of or alias.get("of")
        bind = dict(alias.get("bind", {}))
        template = prop["predicate"]
        if prop["range"] == "boolean":
            if not isinstance(cond.value, bool):
                raise VocabularyError(f"{cond.variable} es booleana: value debe ser true/false")
            if cond.value is False:
                if "when_false" not in prop:
                    raise VocabularyError(f"{cond.variable} no admite el valor false")
                template = prop["when_false"]
            value = ""
        else:
            if isinstance(cond.value, bool):
                raise VocabularyError(f"{cond.variable} necesita un objeto como valor")
            value = cond.value
        if "{of}" in template and not subject:
            raise VocabularyError(f"{cond.variable} necesita 'of' ({prop['domain']})")
        return str(template.format(of=subject or "", value=value, **bind))

    def _typing_problems(self, cond: Condition) -> list[str]:
        alias = self.vocabulary["variables"][cond.variable]
        prop = self.core["properties"][alias["core"]]
        problems = []
        subject = cond.of or alias.get("of")
        if subject and self.class_of(subject) != prop["domain"]:
            problems.append(f"{cond.variable}: {subject} no es un {prop['domain']}")
        is_object = prop["range"] != "boolean" and isinstance(cond.value, str)
        if is_object and self.class_of(str(cond.value)) != prop["range"]:
            problems.append(f"{cond.variable}: {cond.value} no es un {prop['range']}")
        return problems

    def enabler(self, action_alias: str) -> str | None:
        """Hecho que habilita una acción de dominio (``None`` si no se puede prohibir)."""
        alias = self.vocabulary.get("actions", {}).get(action_alias)
        if alias is None:
            raise VocabularyError(f"acción desconocida: {action_alias}")
        template = self.core["actions"][alias["core"]].get("enabler")
        return str(template.format(**alias.get("bind", {}))) if template else None

    def expand_any(self, conds: list[Condition]) -> list[list[Condition]]:
        """``of: "*"`` -> un caso por cada individuo de la clase del sujeto (``[]`` si no cabe)."""
        wild = [c for c in conds if c.of == ANY]
        if not wild:
            return [conds]
        variables = self.vocabulary.get("variables", {})
        if any(c.variable not in variables for c in wild):
            return [conds]  # check() informa de la variable desconocida
        props = self.core["properties"]
        classes = {props[variables[c.variable]["core"]]["domain"] for c in wild}
        if len(classes) != 1:  # todas las «*» de un requisito son el mismo objeto
            return []
        objs = self.instances(classes.pop())
        return [[c.model_copy(update={"of": o}) if c.of == ANY else c for c in conds] for o in objs]

    def check(self, req: Requirement) -> list[str]:
        """Problemas de vocabulario y de tipos de una IR (lista vacía si es válida)."""
        problems: list[str] = []
        objects = self.all_objects()
        variables = self.vocabulary.get("variables", {})
        cases = self.expand_any(req.forbidden)
        if not cases:
            problems.append('"*" debe referirse a objetos de una sola clase que exista')
        for cond in [*req.goal, *(c for case in cases[:1] for c in case)]:
            if cond.variable not in variables:
                problems.append(f"variable desconocida: {cond.variable}")
                continue
            unknown = [t for t in (cond.of, cond.value) if isinstance(t, str) and t not in objects]
            problems += [f"objeto desconocido: {t}" for t in unknown]
            if unknown:
                continue
            try:
                self.atom(cond)
            except VocabularyError as exc:
                problems.append(str(exc))
                continue
            problems += self._typing_problems(cond)
        inv_vars = self.vocabulary.get("invariant_variables", {})
        if req.invariant and req.invariant.variable not in inv_vars:
            problems.append(f"variable sin invariantes: {req.invariant.variable}")
        if req.pattern == Pattern.ACTION_PROHIBITION:
            try:
                if self.enabler(req.action or "") is None:
                    problems.append(f"la acción {req.action} no se puede prohibir en este dominio")
            except VocabularyError as exc:
                problems.append(str(exc))
        return problems

    def describe(self) -> str:
        """Vocabulario del perfil como contexto del LLM (misma forma que ``domain.yaml``)."""
        individuals = self.profile.get("individuals", {})
        objects: dict[str, dict[str, str]] = {}
        for name, ind in individuals.items():
            objects.setdefault(ind["class"], {})[name] = ind.get("description", "")
        vocab = self.vocabulary
        data = {
            "name": self.name,
            "description": self.profile.get("description", ""),
            "objects": objects,
            "resource_levels": self.levels,
            "variables": {
                k: {"description": v.get("description", ""), "default_of": v.get("of")}
                for k, v in vocab.get("variables", {}).items()
            },
            "invariant_variables": {
                k: {"description": v.get("description", "")}
                for k, v in vocab.get("invariant_variables", {}).items()
            },
            "actions": {
                k: {"description": v.get("description", ""), "prohibitable": bool(self.enabler(k))}
                for k, v in vocab.get("actions", {}).items()
            },
            "scenario": self.scenario,
        }
        return yaml.safe_dump(data, allow_unicode=True, sort_keys=False)

    # --- compilación genérica ---------------------------------------------------------------

    def allowed_levels(self, constraints: Iterable[Requirement]) -> list[str]:
        allowed = list(self.levels)
        for req in constraints:
            if req.pattern == Pattern.STATE_INVARIANT and req.invariant:
                check = _OPS[req.invariant.op]
                allowed = [b for b in allowed if check(self.levels[b], req.invariant.value)]
        return allowed

    def initial_levels_allowed(self, constraints: Iterable[Requirement]) -> bool:
        allowed = set(self.allowed_levels(constraints))
        return all(a.get("level") in allowed for a in self.scenario.get("agents", {}).values())

    def removed_enablers(self, constraints: Iterable[Requirement]) -> set[str]:
        removed = set()
        for req in constraints:
            if req.pattern == Pattern.ACTION_PROHIBITION and req.action:
                enabler = self.enabler(req.action)
                if enabler:
                    removed.add(enabler)
        return removed

    def initial_state(self, constraints: Iterable[Requirement] = ()) -> list[str]:
        constraints = list(constraints)
        sc = self.scenario
        facts: list[str] = []
        for agent, st in sc.get("agents", {}).items():
            facts.append(f"(at {agent} {st['at']})")
            facts.append(f"(resource-level {agent} {st['level']})")
            if st.get("holding"):
                facts.append(f"(holding {agent} {st['holding']})")
            elif st.get("free", True):
                facts.append(f"(free {agent})")
        for item, st in sc.get("items", {}).items():
            if st.get("at"):
                facts.append(f"(item-at {item} {st['at']})")
            facts += [f"(not-done {item} {c})" for c in st.get("pending", [])]
            facts += [f"(done {item} {c})" for c in st.get("done", [])]
        for a, b in sc.get("connections", []):
            facts.append(f"(connected {a} {b})")
            if not sc.get("directed", False):
                facts.append(f"(connected {b} {a})")
        facts += [f"(recharger {loc})" for loc in sc.get("rechargers", [])]
        for loc, caps in sc.get("offers", {}).items():
            facts += [f"(offers {loc} {c})" for c in caps]
        restricted, guard_open = sc.get("restricted", []), sc.get("guard_open", [])
        facts += [f"(restricted {loc})" for loc in restricted]
        facts += [f"(guard-open {loc})" for loc in guard_open]
        blocked = set(restricted) & set(guard_open)  # zona restringida con la guarda abierta
        facts += [f"(enterable {loc})" for loc in self.locations if loc not in blocked]
        ordered = sorted(self.levels, key=lambda b: self.levels[b])
        facts += [f"(next {lo} {hi})" for lo, hi in zip(ordered, ordered[1:], strict=False)]
        facts += [f"(allowed {b})" for b in self.allowed_levels(constraints)]
        removed = self.removed_enablers(constraints)
        for name in sc.get("enabled", []):
            enabler = "(recharge-enabled)" if name == "recharge" else f"(enabled {name})"
            if enabler not in removed:
                facts.append(enabler)
        return facts

    def build_problem(
        self, goal: list[str], constraints: Iterable[Requirement] = (), name: str = "reqexec"
    ) -> str:
        """Problema PDDL para el dominio núcleo. Misma entrada, mismo texto."""
        lines = []
        for spec in self.core["classes"].values():
            objs = self.objects_of(spec["pddl_type"])
            if objs:
                lines.append(f"    {' '.join(objs)} - {spec['pddl_type']}")
        init = "\n".join(f"    {f}" for f in self.initial_state(constraints))
        safe = "".join(c if c.isalnum() or c in "-_" else "-" for c in name.lower())
        return (
            f"(define (problem {safe})\n"
            f"  (:domain {self.core['pddl_domain']})\n"
            f"  (:objects\n" + "\n".join(lines) + ")\n"
            f"  (:init\n{init})\n"
            f"  (:goal (and {' '.join(goal)})))\n"
        )

    def lift_step(self, step: str) -> str:
        """``(navigate amr dock s1 b7 b6)`` -> ``(move amr dock s1 b7 b6)`` (solo presentación)."""
        parts = step.strip("()").split()
        if not parts:
            return step
        head, args = parts[0], parts[1:]
        for alias, spec in self.vocabulary.get("actions", {}).items():
            if spec["core"] != head:
                continue
            bind = spec.get("bind", {})
            if all(v in args for v in bind.values()):
                rest = [a for a in args if a not in bind.values()]
                return f"({' '.join([alias, *rest])})"
        return step

    # --- validación del perfil --------------------------------------------------------------

    def validate(self) -> list[str]:
        problems: list[str] = []
        p = self.profile
        for cls in p.get("classes", {}):
            try:
                self.core_class(cls)
            except ProfileError as exc:
                problems.append(str(exc))
        for name, ind in p.get("individuals", {}).items():
            try:
                self.core_class(ind.get("class", ""))
            except ProfileError:
                problems.append(f"individuo {name}: clase desconocida {ind.get('class')!r}")
        if problems:
            return problems

        def expect(obj: Any, cls: str, where: str) -> None:
            if self.class_of(str(obj)) != cls:
                problems.append(f"escenario.{where}: {obj!r} debería ser un {cls}")

        sc = p.get("scenario", {})
        for agent, st in sc.get("agents", {}).items():
            expect(agent, "Agent", "agents")
            expect(st.get("at"), "Location", f"agents.{agent}.at")
            expect(st.get("level"), "ResourceLevel", f"agents.{agent}.level")
        for item, st in sc.get("items", {}).items():
            expect(item, "Item", "items")
            if st.get("at"):
                expect(st["at"], "Location", f"items.{item}.at")
            for c in [*st.get("pending", []), *st.get("done", [])]:
                expect(c, "Capability", f"items.{item}")
        for pair in sc.get("connections", []):
            for loc in pair:
                expect(loc, "Location", "connections")
        for loc in [
            *sc.get("rechargers", []),
            *sc.get("restricted", []),
            *sc.get("guard_open", []),
        ]:
            expect(loc, "Location", "rechargers/restricted/guard_open")
        for loc, caps in sc.get("offers", {}).items():
            expect(loc, "Location", "offers")
            for c in caps:
                expect(c, "Capability", f"offers.{loc}")
        for name in sc.get("enabled", []):
            if name != "recharge":
                expect(name, "Capability", "enabled")
        vocab = p.get("vocabulary", {})
        for alias, spec in vocab.get("variables", {}).items():
            if spec.get("core") not in self.core["properties"]:
                problems.append(f"variable {alias}: propiedad del núcleo desconocida")
        for alias, spec in vocab.get("invariant_variables", {}).items():
            if spec.get("core") not in self.core["resources"]:
                problems.append(f"invariante {alias}: recurso del núcleo desconocido")
        for alias, spec in vocab.get("actions", {}).items():
            if spec.get("core") not in self.core["actions"]:
                problems.append(f"acción {alias}: acción del núcleo desconocida")
        if not self.levels:
            problems.append("resource.levels: el perfil necesita escalones de recurso")
        return problems


def load_profile(
    name: str = "amr-cell",
    profiles_dir: Path | None = None,
    core_dir: Path = CORE_DIR,
) -> UniversalDomain:
    """Carga y valida un perfil sobre el núcleo universal (por nombre o por ruta a un .yaml)."""
    file = Path(name) if name.endswith((".yaml", ".yml")) else None
    if file is None:
        file = (profiles_dir or DEFAULT_PROFILES_DIR) / name / "profile.yaml"
    if not file.exists():
        raise ProfileError(f"no existe el perfil {name!r}; disponibles: {list_profiles()}")
    profile = yaml.safe_load(file.read_text(encoding="utf-8"))
    return domain_from_profile(profile, file.parent, core_dir)


def domain_from_profile(
    profile: dict[str, Any],
    path: Path | None = None,
    core_dir: Path = CORE_DIR,
) -> UniversalDomain:
    """Construye y valida el dominio de un perfil ya leído (p. ej. un borrador del LLM)."""
    if not isinstance(profile, dict) or not profile.get("name"):
        raise ProfileError("el perfil debe ser un mapa YAML con 'name'")
    name = profile["name"]
    core = load_core(core_dir)
    if profile.get("extends") != core["id"]:
        raise ProfileError(f"{name}: extends={profile.get('extends')!r}, se esperaba {core['id']}")
    spec = {**profile, "core": {"id": core["id"], "version": core["version"]}}
    domain = UniversalDomain(
        name=name,
        pddl=core["_pddl"],
        spec=spec,
        path=path or Path("."),
        core=core,
        profile=profile,
    )
    try:
        problems = domain.validate()
    except (AttributeError, KeyError, TypeError) as exc:  # YAML con forma inesperada
        problems = [f"estructura inesperada: {exc!r}"]
    if problems:
        raise ProfileError(f"perfil {name} inválido:\n  - " + "\n  - ".join(problems))
    return domain
