"""Mapa del dominio y traza del plan de evidencia, para dibujarlos en la web.

Funciona con cualquier perfil: extrae del escenario las zonas, sus conexiones, las zonas
restringidas, los cargadores, las estaciones, el robot y los objetos, y coloca las zonas por
capas (distancia desde la posición inicial del robot) de forma determinista. El plan se traduce
a pasos uniformes (``move``, ``charge``, ``pick``, ``perform``, ``place``) sea cual sea el
vocabulario del perfil.

Solo es presentación: no interviene en la verificación.

Requisitos: RF-10
"""

from __future__ import annotations

from collections import deque
from typing import Any

from reqexec.ontology.universal import UniversalDomain

# Acciones del núcleo (core-v1.pddl) -> pasos uniformes (nombre, posición de cada argumento).
ACTIONS = {
    "navigate": ("move", {"from": 1, "to": 2, "level": 4}),
    "recharge": ("charge", {"location": 1, "level": 3}),
    "pick": ("pick", {"item": 1, "location": 2}),
    "perform": ("perform", {"item": 1, "location": 2, "capability": 3}),
    "place": ("place", {"item": 1, "location": 2}),
}


def _scene(domain: UniversalDomain) -> dict[str, Any]:
    sc = domain.scenario
    name, agent = next(iter(sc["agents"].items()))
    return {
        "connections": [list(c) for c in sc.get("connections", [])],
        "restricted": list(sc.get("restricted", [])),
        "open": list(sc.get("guard_open", [])),
        "rechargers": list(sc.get("rechargers", [])),
        "stations": {loc: list(caps) for loc, caps in sc.get("offers", {}).items()},
        "agent": {"name": name, "at": agent.get("at")},
        "battery": domain.levels.get(agent.get("level", ""), None),
        "items": [
            {"name": item, "at": spec.get("at"), "pending": bool(spec.get("pending"))}
            for item, spec in sc.get("items", {}).items()
        ],
    }


def _layout(locations: list[str], connections: list[list[str]], start: str | None) -> dict:
    """Capas por distancia (BFS) desde ``start``; posiciones normalizadas en [0, 1]."""
    graph: dict[str, list[str]] = {loc: [] for loc in locations}
    for a, b in connections:
        graph[a].append(b)
        graph[b].append(a)
    depth: dict[str, int] = {}
    for root in [start, *locations]:
        if root is None or root in depth:
            continue
        base = max(depth.values(), default=-1) + 1
        depth[root] = base
        queue = deque([root])
        while queue:
            cur = queue.popleft()
            for nxt in graph[cur]:
                if nxt not in depth:
                    depth[nxt] = depth[cur] + 1
                    queue.append(nxt)
    layers: dict[int, list[str]] = {}
    for loc in locations:
        layers.setdefault(depth[loc], []).append(loc)
    n_layers = max(layers) + 1 if layers else 1
    pos = {}
    for d, members in layers.items():
        for k, loc in enumerate(members):
            x = d / (n_layers - 1) if n_layers > 1 else 0.5
            pos[loc] = [round(x, 4), round((k + 0.5) / len(members), 4)]
    return {
        "positions": pos,
        "columns": n_layers,
        "rows": max(map(len, layers.values()), default=1),
    }


def domain_map(domain: UniversalDomain) -> dict[str, Any]:
    """Mapa del escenario del dominio activo, listo para dibujar."""
    scene = _scene(domain)
    named = [
        *(loc for edge in scene["connections"] for loc in edge),
        scene["agent"]["at"],
        *(item["at"] for item in scene["items"]),
        *scene["restricted"],
        *scene["rechargers"],
        *scene["stations"],
    ]
    locations = list(dict.fromkeys(loc for loc in named if loc))
    return {
        "domain": domain.name,
        "locations": locations,
        **scene,
        **_layout(locations, scene["connections"], scene["agent"]["at"]),
    }


def plan_trace(domain: UniversalDomain, plan: list[str]) -> list[dict[str, Any]]:
    """Cada paso del plan como un movimiento uniforme sobre el mapa."""
    levels = domain.levels
    trace = []
    for step in plan:
        head, *args = step.strip("()").split()
        kind, slots = ACTIONS.get(head, ("other", {}))
        out: dict[str, Any] = {"kind": kind}
        for key, idx in slots.items():
            if idx < len(args):
                out[key] = levels.get(args[idx]) if key == "level" else args[idx]
        trace.append(out)
    return trace
