# Quantum Threat Library (QTL)

A free, open catalogue of **known weaknesses in post-quantum cryptography**, with a small scanner that checks your dependencies against it.

> **Status: draft v0.1.** 13 entries. Every entry cites a primary source and was checked against it, The entries were **drafted with an AI assistant and then reviewed by human researchers** against the primary sources. A second review is still to come. Each entry shows its state in `review.state`. QTL is **not a certification**. "No match" does not mean "secure".

Built and maintained by [Mirsad Systems](https://mirsadsystems.com). Contributions and corrections are welcome.

## Why

The algorithms replacing RSA and elliptic curves are not perfect. Some candidates were broken (SIKE, Rainbow). Widely used libraries shipped real bugs (KyberSlash, liboqs, wolfSSL). That knowledge sits in papers, vendor advisories and scattered database records. As far as we could find, nothing lists them in one place with stable IDs, affected versions and fixes. QTL aims to be that place, and to work with the tools people already use rather than replace them.

## What is in an entry

`entries/QTL-YYYY-NNNN.yaml`, checked by [`qtl/entry.schema.json`](qtl/entry.schema.json):

- an ID (numbers carry no meaning), title, plain summary, source publication date
- `kind`: weakness, standard, deadline or timeline
- `layer` and `weakness_class` (where it lives and what kind it is)
- `maturity`: **theoretical** (argued only), **feasible** (shown on paper), **demonstrated** (working proof of concept published), **realized** (exploited in real systems)
- `affected`: packages with version ranges and fix commits where the source gives them
- `aliases` (CVE, GHSA, RUSTSEC), `severity` as given by the source, `fix`, `sources` (at least one primary)
- `review`: who drafted it, when sources were checked, who reviewed it

## Use it

```bash
git clone <this repository>
cd quantum-threat-library
pip install .

qtl list
qtl show CVE-2024-36405                       # by ID or alias
qtl scan requirements.txt Cargo.lock package-lock.json go.mod sbom.json
qtl scan --pkg liboqs==0.9.0 --pkg wolfssl==5.8.0
qtl scan sbom.json --format markdown --fail-on-match
qtl --data https://YOUR-DOMAIN/api/v1/entries.json scan sbom.json   # use the live feed
```

The scanner reads `requirements.txt`, `Cargo.lock`, `package-lock.json`, `go.mod` and CycloneDX JSON (SBOM or CBOM). C libraries such as liboqs and wolfSSL are matched by name and version. Entries tracked only by commit (for example the Kyber reference code) cannot be matched by version and are not reported by the scanner.

## Works with other tools

QTL is a **data layer**. It does not try to discover cryptography in your code or probe your servers. Other open-source projects do that well (crypto discovery and CBOM generators, TLS and SSH scanners). Use them to find out what you run, then check it here.

- **Feed**: `/api/v1/entries.json` and one JSON file per entry. CC BY 4.0.
- **CycloneDX in**: `qtl scan` accepts CycloneDX SBOM and CBOM JSON.
- **OSV out (experimental)**: `osv/*.json` in OSV format. Not yet accepted by OSV.dev. Rust crates use the `crates.io` ecosystem; C libraries use Git ranges.
- **GitHub Action**: see [`action.yml`](action.yml).
- **Aliases**: every entry lists its CVE, GHSA and RUSTSEC IDs so QTL data joins to the databases you already use.

## Build the site

```bash
python tools/build_site.py          # writes dist/
QTL_REPO_URL=https://github.com/ORG/REPO QTL_BASE_URL=https://YOUR-DOMAIN python tools/build_site.py
python -m unittest discover -s tests
python -m qtl validate
```

## Contribute

Read [CONTRIBUTING.md](CONTRIBUTING.md) and [AI_POLICY.md](AI_POLICY.md). Short version: add a YAML file, cite a primary source, sign off your commits (DCO), say if you used AI.

## Licences

- Code: [Apache-2.0](LICENSE)
- Data (`entries/`, `dist/api`, `dist/osv`): [CC BY 4.0](DATA_LICENSE.md). Please credit "Quantum Threat Library".

## Disclaimer

QTL is provided as is, without warranty. It is not a certification, an audit or security advice. Entries summarise third-party sources, which remain the authority. Check the cited source before acting.
