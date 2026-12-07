# AI policy

We say plainly how AI is used in this project.

## What happened in v0.1

- The scanner, site generator, schema and tests were written with an AI assistant (Claude, by Anthropic), directed and reviewed by the maintainer.
- The 13 first entries were drafted with the same assistant. Each fact was checked against the cited primary source (OSV or CVE records, IACR ePrint abstracts, NIST's project page) on 2026-12-07.
- On 2026-12-07 human researchers reviewed all 13 entries against the primary sources. Every entry now shows `review.state: human-reviewed`. The reviewers' names are to be published. No entry has had a second review yet.

## Rules going forward

1. **Status is visible.** `review.state` is one of `ai-drafted-pending-human-review`, `human-reviewed`, `second-reviewer-checked`. Only a human can move an entry up.
2. **Human review means reading the primary source**, not only the entry. The reviewer's name goes in `review.reviewed_by`.
3. **Contributors must say if they used AI** for an entry or for code, in the pull request description.
4. **Sources decide.** An entry may not state anything its cited sources do not support. If unsure, leave it out or mark it unverified in `review.note`.
5. **Funded or grant work:** where a funder's policy limits generative AI, the human maintainers will rewrite entries by hand before claiming them as human-written, and will state the AI use in the proposal.

Questions or objections are welcome as issues.
