"""Command line: qtl list | show | validate | scan."""

import argparse
import json
import sys
from datetime import date

from . import DISCLAIMER, __version__
from .data import load_entries, validate_entries
from .match import match
from .parsers import collect, parse_pkg_arg


def _format_text(findings, n_components, n_entries):
    lines = []
    if not findings:
        lines.append(f"No matches in QTL ({n_entries} entries) for {n_components} components, checked {date.today()}.")
        lines.append("This means no known weakness in this scope as of this date. It is not a certification.")
    for f in findings:
        ver_txt = f["version"] or "unknown version"
        flag = "AFFECTED" if f["status"] == "affected" else "CHECK (version could not be compared)"
        lines.append(f"[{flag}] {f['component']} {ver_txt}  ->  {f['entry']}: {f['title']}")
        if f["aliases"]:
            lines.append(f"    aliases: {', '.join(f['aliases'])}")
        if f["maturity"]:
            lines.append(f"    maturity: {f['maturity']}")
        if f["fix"]:
            lines.append(f"    fix: {f['fix']}")
        lines.append(f"    review: {f['review_state']}")
    lines.append("")
    lines.append(DISCLAIMER)
    return "\n".join(lines)


def _format_markdown(findings, n_components, n_entries):
    out = ["# QTL scan report", "", f"Checked {n_components} components against {n_entries} entries on {date.today()}.", ""]
    if not findings:
        out.append("No matches. This means no known weakness in this scope as of this date. It is not a certification.")
    else:
        out += ["| Component | Version | Entry | Status | Fix |", "|---|---|---|---|---|"]
        for f in findings:
            out.append(
                f"| {f['component']} | {f['version'] or '?'} | {f['entry']}: {f['title']} | {f['status']} | {f['fix'] or ''} |"
            )
    out += ["", f"_{DISCLAIMER}_"]
    return "\n".join(out)


def cmd_scan(args):
    entries = load_entries(args.data)
    comps = collect(args.paths) + [parse_pkg_arg(p) for p in (args.pkg or [])]
    findings = match(entries, comps)
    if args.format == "json":
        print(json.dumps({"checked": str(date.today()), "components": len(comps), "entries": len(entries),
                          "findings": findings, "disclaimer": DISCLAIMER}, indent=2))
    elif args.format == "markdown":
        print(_format_markdown(findings, len(comps), len(entries)))
    else:
        print(_format_text(findings, len(comps), len(entries)))
    if comps == [] and not args.pkg:
        print("Note: no dependency files were recognised in the given paths.", file=sys.stderr)
    return 1 if (findings and args.fail_on_match) else 0


def cmd_list(args):
    for e in load_entries(args.data):
        print(f"{e['id']}  {e['kind']:<9} {e.get('maturity', '-'):<12} {e['title']}")
    return 0


def cmd_show(args):
    for e in load_entries(args.data):
        if e["id"] == args.id or args.id in e.get("aliases", []):
            print(json.dumps(e, indent=2, ensure_ascii=False))
            return 0
    print(f"No entry {args.id}", file=sys.stderr)
    return 1


def cmd_validate(args):
    entries = load_entries(args.data)
    problems = validate_entries(entries)
    for p in problems:
        print(p, file=sys.stderr)
    print(f"{len(entries)} entries, {len(problems)} problems")
    return 1 if problems else 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="qtl", description="Quantum Threat Library: check dependencies against known post-quantum weaknesses.")
    ap.add_argument("--version", action="version", version=f"qtl {__version__}")
    ap.add_argument("--data", help="folder of YAML entries, a JSON file, or a URL to the JSON feed (default: ./entries)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("scan", help="check dependency files or an SBOM")
    s.add_argument("paths", nargs="*", help="files or folders: requirements.txt, Cargo.lock, package-lock.json, go.mod, CycloneDX JSON")
    s.add_argument("--pkg", action="append", help="check one package, e.g. liboqs==0.9.0 (repeatable)")
    s.add_argument("--format", choices=["text", "json", "markdown"], default="text")
    s.add_argument("--fail-on-match", action="store_true", help="exit with code 1 if anything matches")
    s.set_defaults(func=cmd_scan)

    l = sub.add_parser("list", help="list all entries")
    l.set_defaults(func=cmd_list)

    sh = sub.add_parser("show", help="show one entry by ID or alias (CVE, GHSA, RUSTSEC)")
    sh.add_argument("id")
    sh.set_defaults(func=cmd_show)

    v = sub.add_parser("validate", help="validate all entries against the schema")
    v.set_defaults(func=cmd_validate)

    args = ap.parse_args(argv)
    if args.cmd == "scan" and not args.paths and not args.pkg:
        ap.error("scan needs at least one path or --pkg")
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
