# Spec repair review

Reviewed `git diff 8570041..28f5e44`. The original report remains historical. Current isolated public HTTP probes with the installed local encoder confirm the original unmatched-quote follow-up stays empty, an empty `site:` stays empty, and a new authenticated session receives 403 when referencing the previous session's conversational context. Session checking occurs before replay lookup.

Two concrete context-composition problems remain:

1. **P2 — Inherited valid operators acquire delimiter punctuation.** `filinglens/research.py:702` concatenates `previous + "; Follow up " + question`; `filinglens/semantic_search.py:95` consumes the semicolon as part of the operator value. Spec: “Quotes, exclusions, `site:` and `filetype:` constrain actual source content/URLs” (`docs/semantic-search.md:53`) and “Resolve explicit follow-up context” (`docs/semantic-search-plan.md:9`). Public reproduction ingests an otherwise valid F1 fixture with original URL `https://www.sec.gov/Archives/fictional-source.pdf`: `guidance site:sec.gov` returns it; `what about that?` with its query ID returns no sources because the inherited hostname becomes `sec.gov;`. Keep syntax-aware constraints separate from explanatory concatenation, or use a whitespace delimiter.

2. **P2 — Relative-period rewriting mutates quoted literals.** `filinglens/research.py:679` removes all four-digit years from prior analysis, including inside quotes; the quarter path similarly edits quoted text. Spec: “Automatic fallback … cannot relax … quoted text … periods or negation” (`docs/semantic-search-plan.md:11`). Public reproduction: `"2026" guidance` has zero matching sources; `what about last year?` referencing it changes the quote to `""` and returns F1/F1URL, neither containing the required literal. Preserve hard quoted/operator regions during period resolution; clarify conflicting temporal instructions rather than erase their literal constraints.

No new scope creep established. Full regression and broader corpus/browser measurements are running separately; this report does not assert their outcomes or application acceptance.
