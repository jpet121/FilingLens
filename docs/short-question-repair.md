# Short change-question repair

The reported `What changed?` request returned `abstained`, no source matches and no material statements even though the selected issuer had eligible evidence. The same HTTP request with only the question changed to `What is the full-year revenue guidance?` returned F1/N1 and two independently supported positions. The current clock/staleness warning was therefore not the cause of the empty search.

Reused approved T01/T03, their unchanged requirements and the existing public HTTP/browser test seams. No new issue, baseline approval, compilation, discovery or prototype was introduced. The installed Matt Pocock diagnosis, implement, TDD and two-axis code-review instructions were explicitly applied. The first regression run had two failures for short-question variants and one passing unsupported-topic guard; red evidence is retained.

## Diagnosis

The ranked hypotheses were literal-only retrieval, a named-topic requirement in rendering, and cutoff filtering. The controlled public HTTP comparison falsified cutoff filtering. Inspection confirmed the remaining two causes: the HMAC keyword search looked for the word `changed`, and canonical guidance rendering required `guidance` in the question. The fixture's statements need not contain a user's generic change verb.

The reproduction was narrowed to one selected issuer, one cutoff and the accepted filing/news pair; the unrelated 10-Q selection from the screenshot was unnecessary. Both positions were retained to verify the required conflict behavior. Further bisection or temporary logging was unnecessary because the controlled comparison isolated the query path deterministically. No secrets or authentication headers were captured.

## Resulting behavior

A bounded general issuer-change question uses current eligible parent passages ordered by verified availability and stable ID, capped at twelve. This runs after the existing issuer, rights, form, availability and cutoff filters. The query persists its overview intent and retrieval configuration version. Specific unsupported topics retain the narrower lexical path.

The renderer still accepts only independently verified source-bound records. It preserves the filing/news conflict and explicitly identifies the missing comparison baseline, returning partial results rather than inventing a time-based change. Queries without supported statements abstain. Synthesis stops preserve search; current rights and metadata-only restrictions still apply on reopen and replay.

The UI identifies historical example data and formats its age in readable days/minutes. Backend lag, health, cutoff and operating thresholds are unchanged. No live feed, provider integration or acceptance gate was enabled.

## Standards

Fresh independent reviewer: “Standards pass: no documented breaches or actionable Fowler smells identified in `git diff fde21ec...HEAD` and relevant dependencies.” Bound SQL, eligibility, current rights, replay authorization, immutable sources and transactional audit were checked. No edits or tests were performed by the reviewer.

## Spec

Fresh independent reviewer: “Spec pass: no concrete missing behavior, incorrect implementation, or scope creep found in `git diff fde21ec...HEAD`.” The reviewer confirmed supported statements/conflicts, the comparison gap, topic narrowing, cutoff/correction eligibility, current-rights projection and synthesis-disabled behavior. Existing live/human acceptance gates remain held.

The skill's approved full comparison point `input-baseline` resolved and its full diff was nonempty; this follow-up inspected the new delta from the previously reviewed handoff `fde21ec`. Prior review records remain unchanged. Findings: Standards 0, Spec 0.

## Verification

`evidence/followup-change-request/` contains the red run, controlled HTTPS diagnosis, first green run, affected checks, full-suite receipt, typecheck, frozen-input recheck, native Chrome/Edge results and screenshots. Native browser checks exercise the original question with the original selected filters, inspect F1, return focus and preserve the question. No throwaway instrumentation was added.

The updated local server uses the existing private database and runtime. User records, sessions, keys and frozen input artifacts were preserved. Earlier empty query snapshots retain their pinned evidence selection; running research again creates a query with the repaired retrieval behavior.

Final results: full suite **107 passed** in 434.55 seconds; affected query/claim/contract run **29 passed**; Chrome and Edge short-question journeys passed; Python typechecking and all seven frozen-core identities passed. The 15,000-document fixture also retained the twelve-passage bound and stable latest-source ordering. No live/human acceptance claim is made.
