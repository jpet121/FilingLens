# Semantic search — final Standards inspection

Reviewed `git diff 28f5e44..8144016`; prior reports remain intact. No source edits or full-suite reruns were performed.

## Documented-contract breach

**Multiline quoted constraints can change during relative follow-ups.** `filinglens/conversation.py:9` protects quoted spans with `"[^"\n]*"`, excluding line breaks, although the original multiline question field remains supported. `compose_followup()` therefore removes soft years inside a valid multiline exact phrase. Reproduction: original `"2026\nrevenue guidance"` plus `what about last year?` produces `"\nrevenue guidance"\n2025 what about last year?`. The exact quoted year has disappeared. This breaches `docs/semantic-search.md` and `docs/semantic-search-plan.md` requirements to preserve exact phrases and explicit numeric constraints. Protect multiline quoted spans consistently with `strict_match()` and verify through the public follow-up seam.

## Repair closure and remaining checks

The previous autocomplete corpus-decryption risk is repaired: authorized metadata and HMAC topic-existence queries replace per-source loads, policy eligibility is hoisted, and public prototype vectors are reused. The earlier stale-response, malformed-operator and duplicated-policy findings remain repaired. Inspected retention descendants, holds, encrypted vectors, model/digest binding and float16 normalization retain their intended boundaries.

The retained synthetic 15,000-document/five-user receipt reports answer P95 **2.269 s**, predictions **1.018 s**, and search-only **2.095 s** against a **2.000 s** target: the search-only target was missed. The planned quiet repeat and full regression were pending. Both answer phases use a recognized guidance query and its selective HMAC candidate pool; full-vector retrieval for unknown aspects remains outside that timing evidence. These are local HTTP engineering observations, not representative relevance, final-visible performance or firm acceptance.
