#!/usr/bin/env python3
"""Build the static site and the machine-readable feeds into dist/.

Usage:
    python tools/build_site.py
    QTL_REPO_URL=https://github.com/ORG/REPO QTL_BASE_URL=https://quantumthreats.org python tools/build_site.py

Outputs:
    dist/index.html, about.html, use.html, e/<ID>.html
    dist/api/v1/index.json, entries.json, entries/<ID>.json
    dist/osv/<ID>.json   (experimental OSV-format records)
    dist/.well-known/security.txt, robots.txt, sitemap.xml (when QTL_BASE_URL is set)
"""

import html
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from qtl import DISCLAIMER, SCHEMA_VERSION, __version__  # noqa: E402
from qtl.data import load_entries, validate_entries  # noqa: E402

DIST = ROOT / "dist"
REPO_URL = os.environ.get("QTL_REPO_URL", "").rstrip("/")
BASE_URL = os.environ.get("QTL_BASE_URL", "").rstrip("/")
MIRSAD_URL = "https://mirsadsystems.com"
NOW = datetime.now(timezone.utc)
SECURITY_CONTACT = os.environ.get("QTL_SECURITY_CONTACT", "bilal.khalid@mirsadsystems.com")

esc = html.escape

REVIEW_LABEL = {
    "ai-drafted-pending-human-review": "AI-drafted, human review pending",
    "human-reviewed": "Human reviewed",
    "second-reviewer-checked": "Second reviewer checked",
}

CSS = """
:root{--bg:#fbfaf7;--fg:#1c1b22;--muted:#5f5e69;--card:#fff;--line:#e3e0d8;--dusk:#221e52;--ember:#c8431a;--warn-bg:#fff4e0;--warn-line:#e8b25a;--chip:#efecf7}
@media (prefers-color-scheme:dark){:root{--bg:#14131c;--fg:#ecebf2;--muted:#a3a2b0;--card:#1c1b27;--line:#33314a;--dusk:#c9c5f5;--ember:#ff8a5c;--warn-bg:#2d2415;--warn-line:#7a5a1f;--chip:#2a2842}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
a{color:var(--ember)}
.wrap{max-width:60rem;margin:0 auto;padding:0 1rem}
header.site{border-bottom:1px solid var(--line);background:var(--card)}
header.site .wrap{display:flex;gap:1rem;align-items:center;justify-content:space-between;flex-wrap:wrap;padding-top:.8rem;padding-bottom:.8rem}
.brand{font-weight:800;color:var(--dusk);text-decoration:none;font-size:1.1rem;letter-spacing:.01em}
.brand span{color:var(--ember)}
nav a{margin-left:1rem;color:var(--fg);text-decoration:none;font-weight:600;font-size:.95rem}
nav a:hover{color:var(--ember)}
.banner{background:var(--warn-bg);border-bottom:1px solid var(--warn-line);font-size:.92rem}
.banner .wrap{padding-top:.5rem;padding-bottom:.5rem}
h1{font-size:2rem;line-height:1.2;margin:1.6rem 0 .6rem;color:var(--dusk)}
h2{font-size:1.25rem;margin:1.8rem 0 .5rem;color:var(--dusk)}
.lead{font-size:1.15rem;color:var(--muted);max-width:42rem}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:1rem 1.1rem;margin:.8rem 0}
.card h3{margin:.2rem 0 .3rem;font-size:1.05rem}
.card h3 a{text-decoration:none;color:var(--fg)}
.card h3 a:hover{color:var(--ember)}
.meta{display:flex;flex-wrap:wrap;gap:.35rem;margin:.3rem 0}
.chip{background:var(--chip);border-radius:999px;padding:.1rem .6rem;font-size:.8rem;color:var(--fg)}
.chip.warn{background:var(--warn-bg);border:1px solid var(--warn-line)}
.id{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.85rem;color:var(--muted)}
.tools{display:flex;gap:.6rem;flex-wrap:wrap;margin:1rem 0}
input[type=search],select{font:inherit;padding:.5rem .7rem;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--fg)}
input[type=search]{flex:1;min-width:14rem}
table{border-collapse:collapse;width:100%;font-size:.92rem}
th,td{text-align:left;border-bottom:1px solid var(--line);padding:.4rem .5rem;vertical-align:top}
code,pre{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.88rem}
pre{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:.8rem;overflow:auto}
.notice{background:var(--warn-bg);border:1px solid var(--warn-line);border-radius:8px;padding:.7rem .9rem;margin:1rem 0;font-size:.93rem}
footer{border-top:1px solid var(--line);margin-top:3rem;padding:1.5rem 0 2.5rem;color:var(--muted);font-size:.9rem}
.count{color:var(--muted);font-size:.9rem}
.scroll{overflow-x:auto;-webkit-overflow-scrolling:touch}
.scroll table{min-width:34rem}
img,pre{max-width:100%}
@media (max-width:560px){nav a{margin-left:.7rem}h1{font-size:1.6rem}}
"""

JS = """
(function(){
  var data = JSON.parse(document.getElementById('qtl-data').textContent);
  var q = document.getElementById('q'), kind = document.getElementById('kind'), mat = document.getElementById('maturity');
  var list = document.getElementById('list'), count = document.getElementById('count');
  function esc(s){return String(s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]});}
  function render(){
    var t = q.value.trim().toLowerCase(), k = kind.value, m = mat.value, n = 0, out = '';
    data.forEach(function(e){
      if (k && e.kind !== k) return;
      if (m && e.maturity !== m) return;
      if (t && e.haystack.indexOf(t) === -1) return;
      n++;
      out += '<article class="card"><div class="id">'+esc(e.id)+'</div><h3><a href="e/'+esc(e.id)+'.html">'+esc(e.title)+'</a></h3>'
        + '<div class="meta"><span class="chip">'+esc(e.kind)+'</span>'
        + (e.maturity?'<span class="chip">maturity: '+esc(e.maturity)+'</span>':'')
        + (e.cls?'<span class="chip">'+esc(e.cls)+'</span>':'')
        + '<span class="chip warn">'+esc(e.review)+'</span></div><p>'+esc(e.summary)+'</p></article>';
    });
    list.innerHTML = out || '<p>No entries match.</p>';
    count.textContent = n + ' of ' + data.length + ' entries';
  }
  [q,kind,mat].forEach(function(el){el.addEventListener('input',render);});
  render();
})();
"""


def page(title, body, depth=0, description=""):
    pre = "../" * depth
    repo_link = f'<a href="{esc(REPO_URL)}">GitHub</a>' if REPO_URL else ""
    desc = esc(description or "A free, open catalogue of known weaknesses in post-quantum cryptography, with a dependency scanner.")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{desc}">
<link rel="stylesheet" href="{pre}assets/style.css">
</head>
<body>
<header class="site"><div class="wrap">
<a class="brand" href="{pre}index.html">Quantum Threat <span>Library</span></a>
<nav><a href="{pre}index.html">Entries</a><a href="{pre}use.html">Use it</a><a href="{pre}about.html">About</a>{repo_link}</nav>
</div></header>
<div class="banner"><div class="wrap"><strong>Draft v{esc(__version__)}.</strong> Entries were drafted with an AI assistant, then checked against their cited sources by human reviewers. A second review is still to come. Not a certification.</div></div>
<main class="wrap">
{body}
</main>
<footer><div class="wrap">
<p>Quantum Threat Library is free and open. Code under Apache-2.0, data under CC BY 4.0. Built and maintained by <a href="{MIRSAD_URL}">Mirsad Systems</a>.</p>
<p>{esc(DISCLAIMER)}</p>
</div></footer>
</body>
</html>
"""


def index_page(entries):
    data = []
    for e in entries:
        hay = " ".join([e["id"], e["title"], e["summary"], " ".join(e.get("aliases", [])), " ".join(e.get("algorithms", [])),
                        " ".join(e.get("tags", [])), " ".join(a["package"] for a in e.get("affected", []))]).lower()
        data.append({"id": e["id"], "title": e["title"], "kind": e["kind"], "maturity": e.get("maturity", ""),
                     "cls": e.get("weakness_class", ""), "summary": e["summary"],
                     "review": REVIEW_LABEL[e["review"]["state"]], "haystack": hay})
    data_json = json.dumps(data).replace("</", "<\\/")
    body = f"""
<h1>Known weaknesses in post-quantum cryptography</h1>
<p class="lead">One place to look up broken algorithms, buggy library versions and the deadlines that matter. Free, open and vendor neutral.</p>
<div class="tools">
<input id="q" type="search" placeholder="Search: liboqs, KyberSlash, CVE-2024-36405, HQC..." aria-label="Search entries">
<select id="kind" aria-label="Kind"><option value="">All kinds</option><option value="weakness">Weaknesses</option><option value="standard">Standards</option><option value="deadline">Deadlines</option></select>
<select id="maturity" aria-label="Maturity"><option value="">Any maturity</option><option>theoretical</option><option>feasible</option><option>demonstrated</option><option>realized</option></select>
</div>
<div id="count" class="count"></div>
<div id="list"></div>
<script id="qtl-data" type="application/json">{data_json}</script>
<script src="assets/app.js"></script>
"""
    return page("Quantum Threat Library: known weaknesses in post-quantum cryptography", body)


def fmt_range(r):
    intro, fixed, last = r.get("introduced"), r.get("fixed"), r.get("last_affected")
    has_lo = intro not in (None, "", "0")
    if fixed:
        return f"{intro} up to, not including, {fixed}" if has_lo else f"before {fixed}"
    if last:
        return f"{intro} up to {last}" if has_lo else f"up to {last}"
    return f"{intro} onwards" if has_lo else "see note"


def entry_page(e):
    def chips():
        c = [f'<span class="chip">{esc(e["kind"])}</span>']
        if e.get("maturity"):
            c.append(f'<span class="chip">maturity: {esc(e["maturity"])}</span>')
        if e.get("layer"):
            c.append(f'<span class="chip">{esc(e["layer"])}</span>')
        if e.get("weakness_class"):
            c.append(f'<span class="chip">{esc(e["weakness_class"])}</span>')
        c.append(f'<span class="chip warn">{esc(REVIEW_LABEL[e["review"]["state"]])}</span>')
        return "".join(c)

    parts = [f'<p class="id">{esc(e["id"])} · source published {esc(e["published"])}</p>',
             f'<h1>{esc(e["title"])}</h1>', f'<div class="meta">{chips()}</div>', f'<p class="lead">{esc(e["summary"])}</p>']
    if e.get("details"):
        parts.append(f'<h2>Details</h2><p>{esc(e["details"])}</p>')
    if e.get("algorithms"):
        parts.append(f'<h2>Algorithms</h2><p>{esc(", ".join(e["algorithms"]))}</p>')
    if e.get("affected"):
        rows = []
        for a in e["affected"]:
            if a.get("all_versions"):
                rng = "all versions"
            elif a.get("ranges"):
                rng = "; ".join(fmt_range(r) for r in a["ranges"])
            else:
                rng = "tracked by commit"
            fixc = ", ".join(c[:10] for c in a.get("fix_commits", []))
            rows.append(f'<tr><td>{esc(a["package"])}</td><td>{esc(a["ecosystem"])}</td><td>{esc(rng)}</td>'
                        f'<td>{esc(fixc)}</td><td>{esc(a.get("note", ""))}</td></tr>')
        parts.append('<h2>Affected software</h2><div class="scroll"><table><thead><tr><th>Package</th><th>Ecosystem</th><th>Versions</th><th>Fix commits</th><th>Note</th></tr></thead><tbody>'
                     + "".join(rows) + "</tbody></table></div>")
    if e.get("fix"):
        parts.append(f'<h2>Fix or mitigation</h2><p>{esc(e["fix"])}</p>')
    if e.get("aliases"):
        parts.append(f'<h2>Also known as</h2><p>{esc(", ".join(e["aliases"]))}</p>')
    if e.get("severity"):
        s = e["severity"]
        bits = [f'{k.replace("_", " ")}: {v}' for k, v in s.items()]
        parts.append(f'<h2>Severity (as given by the source)</h2><p>{esc("; ".join(bits))}</p>')
    src = "".join(f'<li><a href="{esc(s["url"])}" rel="noopener">{esc(s["title"])}</a> ({esc(s["type"])})</li>' for s in e["sources"])
    parts.append(f"<h2>Sources</h2><ul>{src}</ul>")
    r = e["review"]
    parts.append(f'<div class="notice"><strong>Review status: {esc(REVIEW_LABEL[r["state"]])}.</strong> '
                 f'Drafted by {esc(r["drafted_by"])}; facts checked against the sources on {esc(r["source_check_date"])}. '
                 f'{esc(r.get("note", ""))} Found a mistake? Please tell us.</div>')
    links = [f'<a href="../api/v1/entries/{esc(e["id"])}.json">JSON</a>']
    if e.get("affected"):
        links.append(f'<a href="../osv/{esc(e["id"])}.json">OSV format (experimental)</a>')
    parts.append(f'<p>Machine-readable: {" · ".join(links)}</p>')
    parts.append('<p><a href="../index.html">← All entries</a></p>')
    return page(f'{e["id"]}: {e["title"]}', "\n".join(parts), depth=1, description=e["summary"])


def about_page():
    repo = f'<a href="{esc(REPO_URL)}">the GitHub repository</a>' if REPO_URL else "the GitHub repository"
    body = f"""
<h1>About the Quantum Threat Library</h1>
<p class="lead">The new encryption that will replace RSA and elliptic curves is not perfect. Some candidates have been broken and some widely used libraries have shipped real bugs. That information is scattered across papers and advisories. QTL puts it in one place, with stable IDs and affected versions.</p>
<h2>What is in it</h2>
<p>Each entry has an ID, a plain summary, the algorithm and software affected, version ranges where the source gives them, the fix, aliases such as CVE, GHSA and RUSTSEC IDs, and the primary sources. Entries also carry a maturity label: <em>theoretical</em> (argued only), <em>feasible</em> (shown on paper), <em>demonstrated</em> (working proof of concept published) or <em>realized</em> (exploited in real systems). IDs carry no meaning.</p>
<h2>What it is not</h2>
<p>It is not a certification and not a complete list. A scan result of "no match" means no known weakness in this scope as of that date. It does not mean a system is secure. It does not replace the CVE, OSV or vendor advisories it links to.</p>
<h2>How it is checked</h2>
<p>Every entry needs at least one primary source. For v{esc(__version__)}, the first entries were drafted with an AI assistant and each fact was checked against its cited source. Each entry carries a review label. Entries show "Human reviewed" once a person has read the primary source, and a second reviewer is added later. We would rather show the status than hide it. Read the AI policy in {repo}.</p>
<h2>Who runs it</h2>
<p>Quantum Threat Library is built and maintained by <a href="{MIRSAD_URL}">Mirsad Systems</a>, a post-quantum readiness advisory in Pakistan. The library is open and free. Mirsad earns its living from advisory work, not from selling entries. We want researchers, students and vendors to contribute and to correct us.</p>
<h2>Licences</h2>
<p>Code: Apache-2.0. Data: CC BY 4.0, please credit "Quantum Threat Library". Source texts we link to belong to their authors.</p>
<h2>Report a problem</h2>
<p>Wrong fact, missing source, new weakness: open an issue or pull request in {repo}, or email <a href="mailto:{esc(SECURITY_CONTACT)}">{esc(SECURITY_CONTACT)}</a>. If you found a new vulnerability in a product, tell the vendor first, then us.</p>
"""
    return page("About: Quantum Threat Library", body)


def use_page():
    repo = esc(REPO_URL) if REPO_URL else "https://github.com/ORG/quantum-threat-library"
    base = esc(BASE_URL) if BASE_URL else "https://YOUR-DOMAIN"
    body = f"""
<h1>Use it in your own tools</h1>
<p class="lead">QTL is data first. Take the feed, check your dependencies, or build it into your scanner.</p>
<h2>1. Check a project</h2>
<pre>git clone {repo}
cd quantum-threat-library
pip install .
qtl scan requirements.txt Cargo.lock package-lock.json go.mod sbom.json
qtl scan --pkg liboqs==0.9.0 --pkg wolfssl==5.8.0</pre>
<p>It reads <code>requirements.txt</code>, <code>Cargo.lock</code>, <code>package-lock.json</code>, <code>go.mod</code> and CycloneDX JSON (SBOM or CBOM). C libraries such as liboqs and wolfSSL are matched by name and version. Add <code>--format json</code> or <code>--format markdown</code> for reports and <code>--fail-on-match</code> to stop a build.</p>
<h2>2. Use the live feed</h2>
<pre>qtl --data {base}/api/v1/entries.json scan sbom.json</pre>
<p>The feed is plain JSON: <a href="api/v1/entries.json">/api/v1/entries.json</a>, one file per entry at <code>/api/v1/entries/QTL-2026-0001.json</code>, and an index at <a href="api/v1/index.json">/api/v1/index.json</a>. Free to use under CC BY 4.0.</p>
<h2>3. GitHub Action</h2>
<pre>- uses: actions/checkout@v4
- uses: ORG/quantum-threat-library@main   # replace ORG with the GitHub owner
  with:
    paths: "requirements.txt Cargo.lock"
    fail-on-match: "false"</pre>
<h2>4. OSV format (experimental)</h2>
<p>Entries that name affected software are also written as OSV records under <code>/osv/</code>. They are not yet accepted by OSV.dev. Rust crates use the standard <code>crates.io</code> ecosystem. C libraries use Git ranges (fix commits) because OSV has no version ecosystem for them.</p>
<h2>Works alongside other tools</h2>
<p>Crypto discovery tools and SBOM generators find which cryptography you use. QTL tells you which post-quantum libraries and algorithms have known weaknesses. Feed a CycloneDX SBOM or CBOM from your favourite generator into <code>qtl scan</code>.</p>
"""
    return page("Use it: Quantum Threat Library", body)


def osv_record(e):
    aff = []
    for a in e.get("affected", []):
        if a["ecosystem"] == "crates.io":
            events = [{"introduced": "0"}]
            if not a.get("all_versions") and a.get("ranges") and a["ranges"][0].get("fixed"):
                events.append({"fixed": a["ranges"][0]["fixed"]})
            aff.append({"package": {"ecosystem": "crates.io", "name": a["package"]},
                        "ranges": [{"type": "SEMVER", "events": events}]})
        elif a.get("repo") and a.get("fix_commits"):
            # OSV GIT ranges need no package block; the repo URL identifies the code.
            aff.append({"ranges": [{"type": "GIT", "repo": a["repo"],
                                    "events": [{"introduced": "0"}, {"fixed": a["fix_commits"][0]}]}],
                        "database_specific": {"package": a["package"], "fix_commits": a["fix_commits"],
                                              "version_ranges": a.get("ranges", [])}})
    if not aff:
        return None
    rec = {
        "schema_version": "1.6.0",
        "id": e["id"],
        "modified": NOW.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "published": e["published"] + "T00:00:00Z",
        "aliases": e.get("aliases", []),
        "summary": e["title"],
        "details": e["summary"] + (" " + e["details"] if e.get("details") else ""),
        "affected": aff,
        "references": [{"type": "ADVISORY" if s["type"] == "primary" else "WEB", "url": s["url"]} for s in e["sources"]],
        "database_specific": {"qtl": {"maturity": e.get("maturity"), "review_state": e["review"]["state"],
                                      "experimental": True, "license": "CC-BY-4.0"}},
    }
    return rec


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main():
    entries = load_entries(str(ROOT / "entries"))
    problems = validate_entries(entries)
    if problems:
        print("\n".join(problems), file=sys.stderr)
        sys.exit(1)

    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()

    write(DIST / "assets" / "style.css", CSS)
    write(DIST / "assets" / "app.js", JS)
    write(DIST / "index.html", index_page(entries))
    write(DIST / "about.html", about_page())
    write(DIST / "use.html", use_page())

    meta = {
        "name": "Quantum Threat Library",
        "version": __version__,
        "schema_version": SCHEMA_VERSION,
        "generated": NOW.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "count": len(entries),
        "license": {"data": "CC-BY-4.0", "code": "Apache-2.0"},
        "disclaimer": DISCLAIMER,
        "maintainer": "Mirsad Systems",
    }
    write(DIST / "api" / "v1" / "index.json", json.dumps(meta, indent=2))
    write(DIST / "api" / "v1" / "entries.json", json.dumps({**meta, "entries": entries}, indent=2, ensure_ascii=False))
    osv_count = 0
    for e in entries:
        write(DIST / "e" / f"{e['id']}.html", entry_page(e))
        write(DIST / "api" / "v1" / "entries" / f"{e['id']}.json", json.dumps(e, indent=2, ensure_ascii=False))
        rec = osv_record(e)
        if rec:
            osv_count += 1
            write(DIST / "osv" / f"{e['id']}.json", json.dumps(rec, indent=2))

    expires = NOW.replace(year=NOW.year + 1).strftime("%Y-%m-%dT%H:%M:%SZ")
    sec = f"Contact: mailto:{SECURITY_CONTACT}\nExpires: {expires}\nPreferred-Languages: en\n"
    if BASE_URL:
        sec += f"Canonical: {BASE_URL}/.well-known/security.txt\n"
    write(DIST / ".well-known" / "security.txt", sec)
    robots = "User-agent: *\nAllow: /\n"
    if BASE_URL:
        robots += f"Sitemap: {BASE_URL}/sitemap.xml\n"
        urls = ["", "about.html", "use.html", "api/v1/entries.json"] + [f"e/{e['id']}.html" for e in entries]
        sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        sm += "".join(f"  <url><loc>{BASE_URL}/{u}</loc></url>\n" for u in urls) + "</urlset>\n"
        write(DIST / "sitemap.xml", sm)
    write(DIST / "robots.txt", robots)

    print(f"Built {len(entries)} entries, {osv_count} OSV records into {DIST}")


if __name__ == "__main__":
    main()
