# Semantic search — Standards repair follow-up

Reviewed `git diff 8570041..28f5e44`. The original report remains unchanged. No source edits or full-suite reruns were performed for this review.

The two documented-contract breaches are repaired: `clearSearchContext()` now invalidates the request generation and clears pending/results/context; operator detection includes empty values and `strict_match()` rejects them. The added delayed actual-response browser case and public malformed-operator cases target the reported behaviors. Context is additionally bound to the originating authenticated session, and inherited strict constraints are retained during follow-ups.

The possible Duplicated Code finding is resolved through `allows_derived_vectors()`, shared by cleanup, ledger policy replay and semantic eligibility. Cached hybrid retrieval now loads catalog data and encrypted embeddings in batches, hoists source-policy eligibility and scores concatenated vectors together. It preserves catalog eligibility, digest/model binding, encryption and transactional authorization.

## Remaining judgment call / operating risk

**Predictive suggestions still scan the whole corpus.** `search_suggestions.py:81–89` loads/decrypts every eligible full source on each completion request and invokes `permits_embedding()` for each. Following this repair, `semantic_search.py:30–31` delegates that call to `embedding_sources()`, which reloads all policies and control state for every source. Thus the search-answer batching repair does not remove the repeated SQL/decryption work from autocomplete. The schema-wide transaction lock still covers it, so a 15,000-document suggestion request can delay other users' authentication/research/control transactions.

This is a concrete operating risk under the documented 15,000-document/five-user envelope in `docs/language-decision.md`, not a claimed measured latency failure. Hoist permitted source IDs once and bound/reuse source-topic discovery; measure the public suggestions endpoint separately from `/api/v1/queries` before closing this risk.

No remaining hard documented-standard breach was identified in the inspected repair diff. The announced full regression and fresh semantic-volume measurement were still pending when this report was written; earlier receipts are not represented as their results.
