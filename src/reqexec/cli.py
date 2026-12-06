"""Línea de comandos: ``reqexec <orden>`` (``--help`` en cada orden).

Órdenes:

- ``demo``               verifica los requisitos de ejemplo y genera ``build/report.html``
- ``verify [origen]``    importa de cualquier origen (YAML, xlsx, csv, reqif, sysml, URI…) y
                         verifica con el perfil amr-cell o con otro (``--profile``)
- ``formalize <texto>``  formaliza un requisito y muestra su IR
- ``convert <uri> <out>`` convierte entre formatos (xlsx, csv, reqif, sysml, rdf, db)
- ``publish <uri> <servidor>`` publica requisitos en un servidor SysML v2 API (proyecto nuevo)
- ``library ...``        biblioteca SQLite: add, list, baseline, history, export
- ``profiles``           perfiles del dominio universal
- ``ontology``           exporta el núcleo o un perfil a OWL (Turtle)
- ``template <out.xlsx>`` plantilla Excel con el vocabulario de un perfil
- ``schema``             JSON Schema del registro canónico
- ``examples``           regenera los ejemplos en otros formatos desde ``examples/``
- ``propose-profile``    el LLM propone un borrador de perfil desde requisitos y documentos
- ``serve``              API y web (FastAPI)

Requisitos: RF-01, RF-09, RF-14, RF-15, RF-16, RF-17
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.parse
from pathlib import Path

from reqexec.bridge import ApprovalPolicy, import_records
from reqexec.sources import SourceError, export_records, load_records
from reqexec.workspace import EXAMPLES, Workspace

_COLOR = {
    "SATISFIED": "\033[32m",
    "VIOLATED": "\033[31m",
    "UNREACHABLE": "\033[33m",
    "NOT_FORMALIZABLE": "\033[90m",
    "UNKNOWN": "\033[35m",
}


def _workspace(args: argparse.Namespace) -> Workspace:
    """Perfil ``amr-cell`` o el que se indique con ``--profile``."""
    return Workspace(args.profile or "amr-cell")


def _print_results(ws: Workspace) -> None:
    """Veredictos; con un perfil, el plan sale en el vocabulario del perfil."""
    lift = getattr(ws.domain, "lift_step", lambda s: s)
    color = sys.stdout.isatty()
    print(f"\nDominio {ws.domain.name}\n")
    for req in ws.requirements.values():
        res = ws.results.get(req.id)
        verdict = res.verdict.value if res else "-"
        tag = f"{_COLOR.get(verdict, '')}{verdict}\033[0m" if color else verdict
        approved = "" if req.approved else "  (sin aprobar)"
        print(f"{req.id:<12} {req.pattern.value:<19} {tag}{approved}")
        if res:
            print(f"{'':12} {res.explanation}")
            for step in res.plan:
                print(f"{'':14} {lift(step)}")
    cons = ws.consistency()
    print(f"\nConsistencia del conjunto: {cons.explanation}")
    if cons.conflict:
        print(f"Subconjunto mínimo en conflicto: {', '.join(cons.conflict)}")


def _import(ws: Workspace, args: argparse.Namespace) -> list:  # type: ignore[type-arg]
    """Importa un origen estándar y resume la importación; devuelve los registros."""
    records = load_records(args.file)
    report = import_records(ws, records, policy=args.policy, formalize_missing=not args.no_llm)
    print(
        f"Importados {len(report.imported)} de {len(records)} "
        f"(aprobados: {len(report.approved)}, formalizados por LLM: "
        f"{len(report.formalized_by_llm)}, omitidos: {len(report.skipped)})"
    )
    for rid, why in report.skipped.items():
        print(f"  omitido {rid}: {why}")
    for rid, problems in report.warnings.items():
        print(f"  aviso {rid}: {'; '.join(problems)}")
    return records


def cmd_verify(args: argparse.Namespace) -> int:
    ws = _workspace(args)
    if args.cmd == "demo":  # la demo es el oráculo: siempre con las IR grabadas
        from reqexec.llm import ReplayFormalizer

        ws.formalizer = ReplayFormalizer()
    if args.file.endswith((".yaml", ".yml")):
        ws.load_file(Path(args.file))  # formato propio: texto + IR + veredicto esperado
        records = None
    else:
        records = _import(ws, args)
    ws.verify_all()
    _print_results(ws)
    if args.report:
        from reqexec.report import render_report

        Path(args.report).parent.mkdir(parents=True, exist_ok=True)
        Path(args.report).write_text(render_report(ws), encoding="utf-8")
        print(f"\nInforme: {args.report}")
    if args.trace:
        from reqexec.trace import trace_graph

        Path(args.trace).parent.mkdir(parents=True, exist_ok=True)
        trace_graph(ws).serialize(args.trace, format="turtle")
        print(f"Grafo de trazabilidad (Turtle): {args.trace}")
    if args.library:
        from reqexec.bridge import export_workspace
        from reqexec.sources.library import RequirementLibrary

        with RequirementLibrary(args.library) as lib:
            lib.put_all(records or export_workspace(ws))
            n = lib.save_results(ws.results.values(), ws.domain.name)
        print(f"Evidencias registradas en {args.library}: {n}")
    return 0


def cmd_formalize(args: argparse.Namespace) -> int:
    ws = Workspace()
    req = ws.add(args.text)
    print(req.model_dump_json(indent=2, exclude_none=True))
    return 0


def cmd_convert(args: argparse.Namespace) -> int:
    records = load_records(args.uri)
    fmt = export_records(records, args.out)
    print(f"{len(records)} requisitos -> {args.out} ({fmt})")
    return 0


def cmd_publish(args: argparse.Namespace) -> int:
    from reqexec.sources.sysml_api import publish

    records = load_records(args.uri)
    project, commit = publish(args.server, records, name=args.name)
    print(f"{len(records)} requisitos -> proyecto {project} (commit {commit})", file=sys.stderr)
    host = urllib.parse.urlsplit(args.server)
    print(f"sysmlv2+{host.scheme}://{host.netloc}{host.path.rstrip('/')}?project={project}")
    return 0


def cmd_library(args: argparse.Namespace) -> int:
    from reqexec.sources.library import RequirementLibrary

    with RequirementLibrary(args.db) as lib:
        if args.action == "add":
            results = lib.put_all(load_records(args.target), author=args.author)
            new = sum(r.created for r in results)
            print(f"{len(results)} requisitos; {new} revisiones nuevas")
        elif args.action == "list":
            lib.baseline = args.baseline
            for rec in lib.records():
                rev = rec.provenance.revision if rec.provenance else "?"
                print(f"{rec.id:<14} r{rev:<3} {rec.status.value:<10} {rec.text[:70]}")
        elif args.action == "baseline":
            n = lib.create_baseline(args.target, args.description or "")
            print(f"Línea base {args.target!r}: {n} requisitos")
        elif args.action == "baselines":
            for b in lib.baselines():
                print(f"{b['name']:<16} {b['created_at']}  {b['description']}")
        elif args.action == "history":
            print(
                json.dumps(
                    {"history": lib.history(args.target), "results": lib.results(args.target)},
                    indent=2,
                    ensure_ascii=False,
                )
            )
        elif args.action == "export":
            lib.baseline = args.baseline
            fmt = export_records(list(lib.records()), args.target)
            print(f"Exportado a {args.target} ({fmt})")
    return 0


def cmd_profiles(args: argparse.Namespace) -> int:
    from reqexec.ontology import list_profiles, load_profile

    for name in list_profiles():
        d = load_profile(name)
        print(f"{name:<22} {d.profile.get('description', '').strip()[:90]}…")
    return 0


def cmd_ontology(args: argparse.Namespace) -> int:
    from reqexec.ontology import load_profile
    from reqexec.ontology.owl import core_turtle, profile_turtle

    text = profile_turtle(load_profile(args.profile)) if args.profile else core_turtle()
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"OWL: {args.out}")
    else:
        sys.stdout.write(text)
    return 0


def cmd_template(args: argparse.Namespace) -> int:
    from reqexec.examples import vocabulary_rows
    from reqexec.sources.tabular import write_requirements_xlsx

    write_requirements_xlsx(Path(args.out), [], vocabulary_rows(args.profile))
    print(f"Plantilla: {args.out}")
    return 0


def cmd_schema(args: argparse.Namespace) -> int:
    from reqexec.canonical import RequirementRecord

    print(json.dumps(RequirementRecord.model_json_schema(), indent=2, ensure_ascii=False))
    return 0


def cmd_examples(args: argparse.Namespace) -> int:
    from reqexec.examples import build_examples

    for path in build_examples():
        print(path)
    return 0


def cmd_propose_profile(args: argparse.Namespace) -> int:
    from reqexec.profiler import propose_profile, read_document

    base = None
    if args.base:
        from reqexec.ontology import load_profile

        base = load_profile(args.base).profile
    records = load_records(args.requirements) if args.requirements else []
    system = read_document(Path(args.system)) if args.system else ""
    docs = {Path(d).name: read_document(Path(d)) for d in args.docs}
    text, problems = propose_profile(args.name, records, system, docs, base)
    out = Path(args.out or f"build/{args.name}/profile.yaml")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"Borrador de perfil: {out}")
    for problem in problems:
        print(f"  problema: {problem}")
    print("Revísalo y úsalo con --profile " + str(out))
    return 1 if problems else 0


def cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn

    from reqexec import api

    if args.profile:
        api.use_profile(args.profile)
    uvicorn.run(api.app, host=args.host, port=args.port)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="reqexec", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    def domain_opts(p: argparse.ArgumentParser) -> None:
        p.add_argument("--profile", default=None, help="Perfil del dominio universal")

    p = sub.add_parser("verify", help="Importa requisitos de un origen y los verifica")
    p.add_argument("file", nargs="?", default=str(EXAMPLES), help="Fichero o URI")
    domain_opts(p)
    p.add_argument(
        "--policy",
        choices=[e.value for e in ApprovalPolicy],
        default="source",
        help="Aprobación al importar: never | source (estado del origen) | all",
    )
    p.add_argument("--no-llm", action="store_true", help="No formalizar los que no traen IR")
    p.add_argument("--report", help="Escribe un informe HTML en esta ruta")
    p.add_argument("--library", help="Registrar requisitos y evidencias en esta biblioteca .db")
    p.add_argument("--trace", help="Escribe el grafo RDF de trazabilidad (Turtle) en esta ruta")
    p.set_defaults(func=cmd_verify)

    p = sub.add_parser("demo", help="Verifica los requisitos de ejemplo y genera el informe")
    p.set_defaults(
        func=cmd_verify,
        file=str(EXAMPLES),
        report="build/report.html",
        profile=None,
        library=None,
        trace=None,
    )

    p = sub.add_parser("formalize", help="Formaliza un requisito y muestra su IR")
    p.add_argument("text")
    p.set_defaults(func=cmd_formalize)

    p = sub.add_parser("convert", help="Convierte requisitos entre formatos")
    p.add_argument("uri")
    p.add_argument("out", help="Destino: .xlsx .csv .reqif .sysml .rdf .db")
    p.set_defaults(func=cmd_convert)

    p = sub.add_parser("publish", help="Publica requisitos en un servidor SysML v2 API")
    p.add_argument("uri", help="Origen: fichero o URI")
    p.add_argument("server", help="URL base de la API, p. ej. http://127.0.0.1:9000")
    p.add_argument("--name", default="Requirements", help="Nombre del proyecto")
    p.set_defaults(func=cmd_publish)

    p = sub.add_parser("library", help="Biblioteca de requisitos (SQLite)")
    p.add_argument("action", choices=["add", "list", "baseline", "baselines", "history", "export"])
    p.add_argument(
        "target", nargs="?", help="URI (add), nombre (baseline), id (history), fichero (export)"
    )
    p.add_argument("--db", default="build/requirements.db")
    p.add_argument("--baseline", help="Leer de esta línea base (list/export)")
    p.add_argument("--description", help="Descripción de la línea base")
    p.add_argument("--author", help="Autor de las revisiones (add)")
    p.set_defaults(func=cmd_library)

    p = sub.add_parser("profiles", help="Perfiles disponibles del dominio universal")
    p.set_defaults(func=cmd_profiles)

    p = sub.add_parser("ontology", help="Exporta el núcleo (o un perfil) a OWL/Turtle")
    p.add_argument("--profile", default=None)
    p.add_argument("--out", default=None)
    p.set_defaults(func=cmd_ontology)

    p = sub.add_parser("template", help="Plantilla Excel con el vocabulario de un perfil")
    p.add_argument("out")
    p.add_argument("--profile", default="amr-cell")
    p.set_defaults(func=cmd_template)

    p = sub.add_parser("schema", help="JSON Schema del registro canónico")
    p.set_defaults(func=cmd_schema)

    p = sub.add_parser("examples", help="Regenera los ejemplos en otros formatos")
    p.set_defaults(func=cmd_examples)

    p = sub.add_parser("propose-profile", help="El LLM propone un borrador de perfil")
    p.add_argument("--name", required=True, help="Nombre del perfil (minúsculas y guiones)")
    p.add_argument("--requirements", help="Requisitos: fichero o URI de cualquier origen")
    p.add_argument("--system", help="Descripción breve del sistema (.md o .txt)")
    p.add_argument("--docs", nargs="*", default=[], help="Documentos (.pdf .docx .txt .md)")
    p.add_argument("--base", help="Perfil existente a ampliar (solo se proponen adiciones)")
    p.add_argument("-o", "--out", help="Destino (por defecto build/<name>/profile.yaml)")
    p.set_defaults(func=cmd_propose_profile)

    p = sub.add_parser("serve", help="Arranca la API y la web")
    domain_opts(p)
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8000)
    p.set_defaults(func=cmd_serve)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    needs_target = {"add", "baseline", "history", "export"}
    if args.cmd == "library" and args.action in needs_target and not args.target:
        print(f"library {args.action}: falta el argumento", file=sys.stderr)
        return 2
    try:
        return int(args.func(args))
    except (SourceError, ValueError, KeyError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
