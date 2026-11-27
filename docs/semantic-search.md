# Meaning-aware search

The research question and issuer lookup support incomplete wording and spelling mistakes. Research combines an actual local sentence encoder with literal retrieval, domain vocabulary expansion and source-bound answer validation. Issuer lookup uses dated exact, prefix, fuzzy and local semantic name matching and always requires confirmation. A current legal name can help find its registered, dated CIK without inventing a historical alias. Neither field searches other users' histories or external trending/location feeds.

Suggestions appear while typing. Use **Alt+Down** to focus the first suggestion, arrows to move, Enter to select and Escape to close and return to the field. Selecting a question fills it; **Run research** executes it. The original multiline question field remains available. A selected issuer is confirmed explicitly. Reset clears suggestions, results and conversation context. Changing issuer, cutoff, source filters or display zone clears context; changed permissions or serving controls clear protected suggestions/results.

Try these with the historical demo cutoff `2026-11-20T18:00:00Z` and a permitted issuer:

| Type | Input | Expected behavior |
|---|---|---|
| Issuer lookup | `Aldar Systms` | Suggest Alder Systems for confirmation, where entitled. |
| Question completion | `where are sal` | Offer a full-year guidance question, where eligible guidance sources exist. |
| Typo tolerance, 8-K | `revnue guidnce?` | Disclose both corrections and return qualified, cited guidance. |
| Paraphrase, 8-K | `where are sales expected to land this year?` | Interpret annual revenue guidance, retaining the original wording and year. |
| Financial paraphrase, 10-Q | `Second quarter sales versus the same quarter last year` | Calculate from verified Q2 cells; show exact amounts and periods. |
| Follow-up after a Q2 comparison | `how much did it go up?` | Use that user's previous compatible query, disclose context and retain its verified operands. |
| Ambiguous, after Reset | `numbers?` | Ask which topic/period, with selectable full questions. |
| Unsupported | `full-year revenue guidance and EBITDA` | Show supported guidance with an explicit EBITDA evidence gap. |
| Strict | `"xzqv992_unindexed_string" guidance` | Abstain with no matching documents; never drop the quoted phrase. |

Administrative accounts retain their existing workspaces and cannot use research/suggestion APIs. The outside-scope research account sees only its own granted issuer. Similarity is a retrieval heuristic, not a probability, financial forecast or verification of a claim. Source excerpts may be returned without an answer when no closed source-bound extractor can establish the requested conclusion. Conflicts and missing evidence remain visible. Incomplete semantic indexing and model unavailability are disclosed; literal retrieval remains available.

## Model and setup

Python remains the accepted implementation language. It runs the local CPU ONNX encoder, existing exact-Decimal financial rules and PostgreSQL transactions without introducing another service or language. No language switch is justified for this build.

Model: `sentence-transformers/all-MiniLM-L6-v2`, Apache-2.0, pinned revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`. This is a BERT-family sentence encoder, not Google MUM or a generative language model. The pinned official model card and config accompany the downloaded weights. The setup script verifies published/pinned SHA-256 hashes for every asset, downloads atomically and reuses correct existing files. Inference disables ONNX telemetry, runs on CPU and sends no questions or source text to a provider. Only initial public asset download needs network access. Model weights live outside the source archive.

New Windows setup includes model installation:

```powershell
python scripts/dev.py setup
python scripts/dev.py run
```

To upgrade an existing runtime, preserve its passwords, keys, PostgreSQL database and independent control ledger:

```powershell
.runtime/venv/Scripts/python.exe -m pip install -r requirements-lock.txt
.runtime/venv/Scripts/python.exe scripts/model_setup.py --runtime .runtime
```

Substitute the actual private runtime path when using `.local-runtime.json`. Restart the application after updating its dependencies/environment. For an existing PostgreSQL installation on another host, install the same lockfile, run `scripts/model_setup.py --model-dir PRIVATE_MODEL_DIRECTORY`, and set `FILINGLENS_SEMANTIC_MODEL` to that directory alongside the documented database/home settings. Missing or corrupt assets cause an authored fallback notice, not remote inference.

For a large corpus, finish semantic indexing locally before the rehearsal. Authenticate with the existing Operator credential via a private password file:

```powershell
python scripts/dev.py cli index-search --actor operator --password-file PRIVATE_PASSWORD_FILE
```

Interactive retrieval can populate up to 64 missing source vectors in one request; beyond that it reports incomplete indexing. The CLI indexes all permitted retained versions. Stored vectors are encrypted application records tied to source digest and pinned model, using a versioned float16 representation and renormalized float32 similarity scoring. Financial cells retain exact Decimal arithmetic. There is no global in-memory source-vector cache. Current issuer, source, cutoff, version, rights and incident restrictions apply before ranking. Fully understood supported intents use a selective expanded lexical pool before semantic reranking; unknown aspects and missing precise matches use the full eligible semantic pool. Embedding/index/retention revocation purges derived vectors; external control replay reapplies those purges after backup recovery. Retention redaction removes duplicated interpreted questions and context references from queries, dependent follow-ups and brief snapshots.

Quotes, exclusions, `site:` and `filetype:` constrain actual source content/URLs. Missing original URLs do not acquire invented file/domain matches. Unknown operators and unmatched quotes fail closed. Soft wording may broaden, but explicit permissions, issuer/date/form selections, requested metrics, years, quarters, amounts and negation are preserved. Follow-up context is an explicit same-author query ID, compatible filters and current rights, not a guess from the most recent global request.

## Verification and boundaries

Public HTTP/CLI checks are in `tests/test_semantic_search.py`; real installed Chrome/Edge checks are in `tests/browser_semantic.py`. Reproduce the latter after starting the app:

```powershell
.runtime/venv/Scripts/python.exe tests/browser_semantic.py --runtime .runtime
```

Actual red/green, regression, browser and review evidence is recorded under `evidence/semantic-search` and in the semantic completion ledger. These are local engineering checks. Representative corpus relevance, human semantic grading, manual assistive technology, application acceptance, firm deployment and release retain their separate gates. No live feed, external model, investment forecast or deferred export capability is enabled.
