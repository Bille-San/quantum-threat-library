# Roadmap

Honest and short. Dates are targets.

## Now (v0.1, December 2026)
- 13 entries with primary sources, schema, scanner, site, JSON feed, experimental OSV records.

## Next
- **Human review of every entry** by named reviewers; move entries to `human-reviewed` and then `second-reviewer-checked`.
- Grow to about 100 entries: more implementation CVEs, broken candidates, the standards and deadline spine (NIST, EU, UK, Saudi Arabia, UAE, Pakistan).
- Read each library's own advisory tracker so version ranges are exact (for example the KyberSlash per-library table).
- Apply to OSV.dev as a data source; agree how C libraries are best represented.
- Publish the GitHub Action to the Marketplace once tested on real projects.

## Interoperability
- Accept CBOM output from open-source crypto discovery tools and map results to entries.
- Open issues and pull requests with scanner projects offering the QTL feed as an optional data source.
- Cross-link to CWE, CAPEC and ATT&CK IDs where they fit (ATT&CK is a MITRE trademark; we only map to it).

## Later
- Pakistan and Gulf deadline view.
- Weekly digest of new post-quantum weaknesses.
- A dataset paper describing the schema, method and first results.
- Ask for neutral stewardship (for example a foundation or working group) once there are several maintainers.

## Not planned
- Our own code-scanning engine, user accounts, a hosted database, scores that replace CVSS.
