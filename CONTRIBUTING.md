# Contributing

Thank you. The library is only as good as its checking.

## Add or fix an entry

1. Copy an existing file in `entries/` to the next free ID `QTL-YYYY-NNNN.yaml`. IDs carry no meaning.
2. Write the summary in your own words. Short quotes are fine; do not paste long text from sources.
3. Cite at least one **primary** source (the paper, the vendor or maintainer advisory, the CVE/OSV/RustSec record). Secondary sources are extra.
4. Fill `affected` only with what the source states. Never guess version ranges. If the range is unknown, leave `ranges` empty and explain in `note`.
5. Set `maturity` honestly: theoretical, feasible, demonstrated or realized. If the label is your judgement and not the source's, say so in `review.note`.
6. Run `python -m qtl validate` and `python -m unittest discover -s tests`.
7. Open a pull request.

## Review

- New entries start as `ai-drafted-pending-human-review` if AI was used, otherwise ask a maintainer to review.
- A reviewer must read the primary source. Reviewers add their name to `review.reviewed_by` and change `review.state`.
- Wording rule: say "no known weakness in this scope as of this date", never "secure", "safe", "compliant" or "certified".

## Sign-off (DCO)

Sign every commit with `git commit -s`. This adds `Signed-off-by: Your Name <you@example.com>`, which means you agree to the [Developer Certificate of Origin](https://developercertificate.org/). You keep your copyright. Code is Apache-2.0 and data is CC BY 4.0.

## AI use

Say in the pull request if you used AI. See [AI_POLICY.md](AI_POLICY.md).

## Conduct

Be kind and specific. We follow the [Contributor Covenant 2.1](https://www.contributor-covenant.org/version/2/1/code_of_conduct/).
