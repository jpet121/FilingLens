# Semantic search — Standards review

Reviewed `git diff input-baseline...HEAD` (baseline `cb73f402f9546d7e7444ba4ee65821e675657035`), concentrating on `git diff 3f0ae77..HEAD` at `8570041`. This is the independent Standards axis; it does not claim final verification passed.

## Documented-contract breaches

1. **Stale scope can restore cleared context.** `static/desk.js:357–358` installs `change` listeners that only call `clearSearchContext()`. That function clears the ID/widgets without invalidating `generation`; a pending request still enters `if (current === generation)` at lines 310–314, renders the former scope and installs its query ID again. This breaches `docs/semantic-search-plan.md` requirements for stale-request protection and clearing browser context on scope changes. Invalidate pending research and clear its projections when scope changes, including issuer confirmation.

2. **Malformed operators escape fail-closed matching.** `filinglens/semantic_search.py:93–94` recognizes operators only with a nonwhitespace value; line 79 likewise ignores empty/space-separated values. Consequently `guidance unknown:` and `guidance site: unmatched.example` bypass strict filtering. A local parser check returned `(has_strict_constraints=False, strict_match=True)` for both. This breaches `docs/semantic-search.md` (“Unknown operators … fail closed”) and the plan's prohibition on relaxing explicit constraints. Parse and validate operator syntax before broadening.

## Judgment calls / operating risk

3. **Unmeasured serialized corpus scan.** `semantic_search.py:126–137` performs approximately five SQL reads per already-indexed eligible source, including duplicated vector reads and two control reads. `storage.py:72–74` holds the schema-wide advisory lock throughout. At 15,000 eligible sources this means approximately 75,000 SQL round trips before projection; pre-indexing only removes inference. The documented 15,000-document/five-user envelope in `docs/language-decision.md` needs fresh semantic-path measurement. This is a concrete operating risk, not a claimed measured latency failure. Batch loads and hoist invariant control checks.

4. **Possible Duplicated Code.** The `not all(policy.get(use) for use in ("embed", "index", "retain")) or revoked or isolated` purge condition appears in `administration.py:35–41` and `ledger.py:78–85`, with its inverse in `semantic_search.py:16–20`. A shared retention/embedding-policy predicate would reduce the chance that cleanup and recovery replay diverge. This Fowler heuristic is not a hard violation.

Other inspected boundaries retain encrypted vector storage, bound SQL, explicit research-role authorization and policy-replay purging.
