"""Match dependency components against QTL entries."""

from . import version as ver


def _same_package(affected, comp):
    if affected["package"].lower() != comp["name"].lower():
        return False
    a_eco, c_eco = affected["ecosystem"], comp.get("ecosystem", "generic")
    return a_eco == "generic" or c_eco == "generic" or a_eco == c_eco


def _evaluate(affected, comp):
    """Return 'affected', 'unknown' or None (not affected)."""
    if affected.get("all_versions"):
        return "affected"
    ranges = affected.get("ranges") or []
    if not ranges:
        return None  # tracked by commit only; cannot be matched by version
    if not comp.get("version"):
        return "unknown"
    saw_unknown = False
    for r in ranges:
        res = ver.in_range(comp["version"], r.get("introduced"), r.get("fixed"), r.get("last_affected"))
        if res is True:
            return "affected"
        if res is None:
            saw_unknown = True
    return "unknown" if saw_unknown else None


def match(entries, components):
    findings = []
    for comp in components:
        for e in entries:
            for a in e.get("affected") or []:
                if not _same_package(a, comp):
                    continue
                status = _evaluate(a, comp)
                if status is None:
                    continue
                findings.append(
                    {
                        "component": comp["name"],
                        "version": comp.get("version"),
                        "ecosystem": comp.get("ecosystem"),
                        "source": comp.get("source"),
                        "status": status,
                        "entry": e["id"],
                        "title": e["title"],
                        "maturity": e.get("maturity"),
                        "aliases": e.get("aliases", []),
                        "fix": e.get("fix"),
                        "review_state": e["review"]["state"],
                    }
                )
    return findings
