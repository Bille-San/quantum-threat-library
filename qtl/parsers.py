"""Read dependency lists: requirements.txt, Cargo.lock, package-lock.json, go.mod, CycloneDX JSON."""

import json
import re
import tomllib
from pathlib import Path
from urllib.parse import unquote

PURL_ECOSYSTEM = {
    "cargo": "crates.io",
    "pypi": "PyPI",
    "npm": "npm",
    "golang": "Go",
    "maven": "Maven",
    "nuget": "NuGet",
    "gem": "RubyGems",
}
SKIP_DIRS = {".git", "node_modules", "target", "venv", ".venv", "__pycache__", "dist", "build"}


def _comp(name, version, ecosystem, source):
    return {"name": name, "version": version, "ecosystem": ecosystem, "source": str(source)}


def parse_requirements(path):
    out = []
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"^\s*([A-Za-z0-9_.\-]+)\s*==\s*([^\s;#]+)", line)
        if m:
            out.append(_comp(m.group(1), m.group(2), "PyPI", path))
    return out


def parse_cargo_lock(path):
    data = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    return [_comp(p["name"], p.get("version"), "crates.io", path) for p in data.get("package", [])]


def parse_package_lock(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    out = []
    for key, val in (data.get("packages") or {}).items():
        if "node_modules/" in key:
            out.append(_comp(key.rsplit("node_modules/", 1)[1], val.get("version"), "npm", path))

    def walk(deps):
        for name, val in (deps or {}).items():
            out.append(_comp(name, val.get("version"), "npm", path))
            walk(val.get("dependencies"))

    if not data.get("packages"):
        walk(data.get("dependencies"))
    return out


def parse_go_mod(path):
    out = []
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"^\s*(?:require\s+)?([A-Za-z0-9_.\-/]+\.[A-Za-z0-9_.\-/]+)\s+(v[0-9][^\s]*)", line)
        if m:
            out.append(_comp(m.group(1), m.group(2), "Go", path))
    return out


def _purl_parts(purl):
    # pkg:type/namespace/name@version?qualifiers
    body = purl[4:] if purl.startswith("pkg:") else purl
    body = body.split("?", 1)[0].split("#", 1)[0]
    ptype, _, rest = body.partition("/")
    rest, _, version = rest.partition("@")
    return ptype.lower(), unquote(rest), unquote(version) or None


def parse_cyclonedx(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    out = []

    def add(c):
        purl = c.get("purl")
        if purl:
            ptype, name, version = _purl_parts(purl)
            eco = PURL_ECOSYSTEM.get(ptype, "generic")
            out.append(_comp(name, version or c.get("version"), eco, path))
        elif c.get("name"):
            out.append(_comp(c["name"], c.get("version"), "generic", path))
        for sub in c.get("components") or []:
            add(sub)

    for c in data.get("components") or []:
        add(c)
    return out


def parse_pkg_arg(arg):
    """Parse 'name==version' or 'name@version' from the command line."""
    for sep in ("==", "@"):
        if sep in arg:
            name, version = arg.split(sep, 1)
            return _comp(name.strip(), version.strip(), "generic", "command line")
    return _comp(arg.strip(), None, "generic", "command line")


def parse_file(path):
    p = Path(path)
    name = p.name.lower()
    if name == "cargo.lock":
        return parse_cargo_lock(p)
    if name == "package-lock.json":
        return parse_package_lock(p)
    if name == "go.mod":
        return parse_go_mod(p)
    if name.startswith("requirements") and name.endswith(".txt"):
        return parse_requirements(p)
    if name.endswith(".json"):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        if isinstance(data, dict) and data.get("bomFormat") == "CycloneDX":
            return parse_cyclonedx(p)
    return []


def collect(paths):
    """Collect components from files and folders (folders are walked, skipping vendor directories)."""
    comps = []
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            for f in sorted(p.rglob("*")):
                if f.is_file() and not (set(f.parts) & SKIP_DIRS):
                    comps.extend(parse_file(f))
        elif p.is_file():
            comps.extend(parse_file(p))
        else:
            raise SystemExit(f"Path not found: {raw}")
    seen, unique = set(), []
    for c in comps:
        key = (c["name"].lower(), c["version"], c["ecosystem"])
        if key not in seen:
            seen.add(key)
            unique.append(c)
    return unique
