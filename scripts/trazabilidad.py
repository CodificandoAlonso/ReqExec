"""Genera la matriz de trazabilidad Requisitos <-> ADR <-> Componentes <-> Pruebas.

Fuentes (todas en el repositorio):
- docs/requisitos.md: filas de tabla "| RF-01 | texto | verificación | estado |"
- docs/adr/*.md: línea "Requisitos: RF-01, RNF-02"
- src/reqexec/**/*.py: línea "Requisitos: RF-01, ..." en el docstring del módulo
- tests/*.py: marcas @pytest.mark.req("RF-01", ...) sobre cada prueba

Uso: python scripts/trazabilidad.py [salida.md]   (por defecto build/docs/trazabilidad.md)
Sale con código 1 si un requisito "Hecho" no tiene prueba (salvo los verificados por la CI,
cuya columna de verificación empieza por "CI").
"""

from __future__ import annotations

import ast
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQ_ID = re.compile(r"\bR(?:N)?F-\d{2}\b")


def requirements() -> dict[str, list[str]]:
    """Id -> [texto, verificación, estado]."""
    reqs = {}
    for line in (ROOT / "docs" / "requisitos.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 4 and REQ_ID.fullmatch(cells[0]):
            reqs[cells[0]] = cells[1:4]
    return reqs


def tagged_files(folder: Path, pattern: str) -> dict[str, list[str]]:
    """Requisito -> ficheros que lo citan en una línea 'Requisitos: ...'."""
    found: dict[str, list[str]] = defaultdict(list)
    for path in sorted(folder.glob(pattern)):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip().lstrip("*-# ").startswith("Requisitos:"):
                for rid in REQ_ID.findall(line):
                    found[rid].append(path.relative_to(ROOT).as_posix())
    return found


def tests() -> dict[str, list[str]]:
    """Requisito -> pruebas marcadas con @pytest.mark.req."""
    found: dict[str, list[str]] = defaultdict(list)
    for path in sorted((ROOT / "tests").glob("test_*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.FunctionDef):
                continue
            for deco in node.decorator_list:
                if (
                    isinstance(deco, ast.Call)
                    and isinstance(deco.func, ast.Attribute)
                    and deco.func.attr == "req"
                ):
                    for arg in deco.args:
                        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                            found[arg.value].append(f"{path.name}::{node.name}")
    return found


def main() -> int:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build" / "docs" / "trazabilidad.md"
    reqs = requirements()
    adrs = tagged_files(ROOT / "docs" / "adr", "*.md")
    mods = tagged_files(ROOT / "src" / "reqexec", "**/*.py")
    tsts = tests()

    def links(paths: list[str]) -> str:
        return "<br>".join(f"`{p}`" for p in sorted(set(paths))) or "—"

    lines = [
        "# Matriz de trazabilidad",
        "",
        "Generada automáticamente por `scripts/trazabilidad.py` (`make docs`). No editar a mano.",
        "",
        "| Requisito | Descripción | Estado | ADR | Componentes | Pruebas |",
        "|---|---|---|---|---|---|",
    ]
    for rid, (text, verification, status) in reqs.items():
        evidence = links(tsts.get(rid, []))
        if verification.startswith("CI"):
            evidence = verification
        lines.append(
            f"| {rid} | {text} | {status} | {links(adrs.get(rid, []))} "
            f"| {links(mods.get(rid, []))} | {evidence} |"
        )
    untested = [
        r
        for r, (_, verification, status) in reqs.items()
        if status.lower() == "hecho" and not verification.startswith("CI") and not tsts.get(r)
    ]
    unknown = sorted((set(adrs) | set(mods) | set(tsts)) - set(reqs))
    lines += ["", f"Requisitos hechos sin prueba: {', '.join(untested) or 'ninguno'}"]
    lines += [f"Ids citados que no están en docs/requisitos.md: {', '.join(unknown) or 'ninguno'}"]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Trazabilidad: {len(reqs)} requisitos -> {out}")
    for r in untested:
        print(f"  requisito hecho sin prueba: {r}")
    for r in unknown:
        print(f"  id desconocido: {r}")
    return 1 if untested or unknown else 0


if __name__ == "__main__":
    sys.exit(main())
