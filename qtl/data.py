"""Load and validate QTL entries from a folder of YAML files, a JSON file, or a URL to the live JSON feed."""

import json
import os
import urllib.request
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = Path(__file__).resolve().parent / "entry.schema.json"


def default_source():
    env = os.environ.get("QTL_DATA")
    if env:
        return env
    for candidate in (Path.cwd() / "entries", REPO_ROOT / "entries"):
        if candidate.is_dir():
            return str(candidate)
    raise SystemExit("No QTL data found. Run from a clone of the repository or pass --data PATH_OR_URL.")


def load_entries(source=None):
    source = source or default_source()
    if source.startswith(("http://", "https://")):
        req = urllib.request.Request(source, headers={"User-Agent": "qtl-scanner/0.1"})
        with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310 - user-chosen URL
            payload = json.load(resp)
        return payload["entries"] if isinstance(payload, dict) else payload
    path = Path(source)
    if path.is_file() and path.suffix == ".json":
        payload = json.loads(path.read_text(encoding="utf-8"))
        return payload["entries"] if isinstance(payload, dict) else payload
    if path.is_dir():
        entries = []
        for f in sorted(path.glob("*.yaml")):
            entries.append(yaml.safe_load(f.read_text(encoding="utf-8")))
        return entries
    raise SystemExit(f"Cannot read QTL data from {source}")


def validate_entries(entries):
    """Return a list of problem strings; empty means all entries are valid."""
    import jsonschema

    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)
    problems, seen = [], set()
    for e in entries:
        eid = e.get("id", "<no id>") if isinstance(e, dict) else "<not an object>"
        if eid in seen:
            problems.append(f"{eid}: duplicate id")
        seen.add(eid)
        for err in sorted(validator.iter_errors(e), key=lambda x: list(x.path)):
            where = ".".join(str(p) for p in err.path) or "(entry)"
            problems.append(f"{eid}: {where}: {err.message}")
    return problems
