# Semantic UI — Standards repair review

Reviewed `git diff a17c6b0..d769a46`. No source edits or full-suite runs were performed. **No new concrete documented-standard breach or actionable Fowler smell identified.** Earlier code findings remain closed.

The correction regression now selects an actual supported evidence ID from its declared demo corpus before creating the correction. It retains the public ingestion/brief/preflight assertions and removes an incidental dependence on which valid source ranks first. Runtime business rules are unchanged.

Suggestion regions now use positioned overlays, so opening/closing them no longer changes the form's document-flow height. Existing region names, keyboard handlers, colors and visible focus styling remain; suggestion buttons retain a 44-pixel minimum height and the popup can scroll. This is a reasonable repair for the inferred blur/layout interaction. An old-CSS smoke pass means that cause has not been established by deterministic reproduction; the report must not present it as such. Real-browser checks should confirm pointer selection, keyboard traversal and popup overflow at narrow/zoomed layouts.

Added browser diagnostics persist only request-presence/context flags, question lengths, HTTP statuses, outcome headings and fence failures. They avoid credentials, raw questions, source text and raw browser exceptions. The popup-visible assertion and 100-ms pointer press exercise a realistic pending-completion state without altering product authority.

The observed full run had **150 passing tests and one test-fixture selection failure**; the repaired affected case passed separately. The new all-user browser run and complete 151-test rerun were pending at review time. Retain earlier browser failures and the search-only **2.095 s** versus **2.000 s** miss. The quiet performance repeat remains pending; selective-guidance HTTP timings do not establish arbitrary full-vector, final-visible or firm performance acceptance.
