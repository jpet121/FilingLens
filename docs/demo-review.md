# Independent review of the repeatable demo

Applied the installed Matt Pocock `code-review` instructions with fresh, parallel Standards and Spec agents. Approved fixed point: `input-baseline` (`cb73f402f9546d7e7444ba4ee65821e675657035`); `git diff input-baseline...HEAD` was nonempty. The focused addendum was `git diff f6e8798...d5ad563`, followed by review of `d5ad563..f057fff` and subsequent repairs. Prior reviewed work and findings remain in the existing review documents. Neither reviewer edited files or fabricated test execution.

## Standards

Initial report: one P1 documented breach. `tests/browser_demo.py` recorded `str(error)` after filling a private password. Playwright action exceptions can include the filled value in their call log, conflicting with `CODING_STANDARDS.md`: “Keep credentials, rejected inputs and restricted text out of logs.”

Repair: failure receipts now contain a fixed stage and exception class. They never serialize raw Playwright exceptions. Successful runs record only the JavaScript error count. The retained initial browser failures concern copy readiness and test-only axe injection, and are checked for credential values before packaging.

Independent follow-up: **Standards pass for `d5ad563..f057fff`**. The P1 was closed; no additional documented breach or actionable smell was identified. CLI authorization, scoped projections and public workflow reuse remain intact. The reviewer also considered the full twelve-smell baseline required by the installed skill; repository rules take precedence over those heuristics.

## Spec

Initial report: two P2 findings. The specification required checking “every applicable user/issuer/recipe,” but preflight inferred its roster only from credentials that remained on disk. It also checked any owned draft/submitted work instead of the current rehearsal’s promised examples, so unrelated older drafts could mask consumed prepared work.

Repairs: an explicit eleven-account recording roster is checked independently of private credentials, including role, scope and required demo issuer grants. Current-run links must retain the expected author, label and actual status for every promised state. Public HTTP reads verify linked saved work; supervisor queues must include current-run submissions by another author. Tests retain a red READY for the incomplete roster, then a green BLOCKED result. A consumed current draft is detected even when an older draft remains, and the guide requests a new rehearsal.

The independent follow-up closed both original findings and found one residual P2: `evidence_validity="corrected"` was allowed by preflight even though submit/review require `"current"`. A post-cutoff correction can preserve historical readable claims while making the advertised workflow action fail with `SOURCE_CHANGED`.

Repair: all linked current-run work requires current evidence. Each offered current-run review submission is opened through public HTTP and checked for submitted status, current evidence and supported claims. The completed red regression showed the queue case incorrectly passing; the overall fixture was already blocked because the correction invalidated an accepted example. The green regression passed after the repair (`evidence/demo/corrected-work-green.xml`). Earlier red attempts that failed during setup are retained separately and are not claimed as evidence of this specific defect.

Independent final follow-up: **Spec pass for `f057fff..f9c4cfd`**; both original P2 findings and the residual correction finding are closed. No concrete missing behavior, incorrect implementation, scope creep or role-scope bypass remained. The Standards reviewer independently passed the same final diff, including the narrow authored CLI diagnostics and exception-category/trace-only logger.

Final review totals: **Standards 0 remaining findings; Spec 0 remaining findings.** Runtime test results and any unresolved environment observations are separate from this source review. Live, human, firm operating, application acceptance and release gates remain held throughout.

## Regression repair and final review

The full 121-case regression detected a CLI name collision: the demo branch assigned an SSL object to local `context`, shadowing the imported proof-context function. The existing Owner restoration test reproduced `UnboundLocalError` (`owner-restore-focused.xml`). Renaming the SSL variable to `tls_context` repaired it. All **13 control tests passed** afterward (`control-repair-green.xml`), including signed, category-bound restoration and unauthorized/invalid-receipt denials. No restoration gate was bypassed.

The full run recorded **120 passes and one detected failure**. Per-case current passing receipts combine that run with the 13 post-repair control checks; this is explicitly not a claim that a second full 121/121 run occurred. The final HTTPS rehearsal binds the repaired source artifact.

Browser correctness assertions now wait for page load and allow 20 seconds for an accepted 15-second request budget. The separate endpoint deadline/performance tests retain their original thresholds. A prior 20/22 native run and a subsequent 20/20 focused Edge transition probe are retained; the final all-account Chrome/Edge run passed 22/22 with no JavaScript errors and no automated axe violations at 320 pixels.

Both fresh reviewers independently passed `f9c4cfd..c127ad6`: **Standards 0 remaining findings; Spec 0 remaining findings**. The CLI repair preserves authorization and signed restoration. Browser verification changes do not alter application timing limits. See `evidence/demo/transient-observation.json` for the separately retained, unreproduced isolated-test 503 observation; no speculative cause or fix is asserted.

## Database startup and cross-user isolation repair

A subsequent live preflight correctly returned BLOCKED on a read timeout and two connection timeouts. The safe server logger captured `OperationalError`; PostgreSQL recorded Windows child startup allocation failures. A real TLS PostgreSQL connection through a transparent local network-fault proxy reproduced the failure mode. Two further public HTTP tests reproduced cross-user freezes during authentication and mandatory denial auditing. These were actual requests against real encrypted database records, without internal mocks or database assertions.

Connection startup now has a two-second timeout and one retry before any transaction exists. SQL, actions and provider calls are never retried. Session lookup and rejection auditing each create and close their transaction in a worker thread; only plain values cross the boundary. Auditing still completes before a denial is returned, and failures remain closed. All three regressions passed; the real post-repair preflight passed 222 checks and all 22 native account/browser journeys passed.

Independent final reviews passed `c127ad6..89f3ecc` and `89f3ecc..d39ea63`: **Standards 0 remaining findings; Spec 0 remaining findings**. Both reviewers explicitly checked transaction ownership, confidentiality, fresh role/source checks, mandatory auditing and the absence of action retries or gate bypasses. Final reports are retained separately in `evidence/demo/review-standards.md` and `review-spec.md`. The final full regression passed **124/124 cases** in `evidence/demo/full-suite-final.xml`; earlier failed and interrupted runs remain historical evidence. The pinned TestClient deprecation and one Pydantic alias-metadata warning are recorded maintenance observations; the affected concurrent-review and strict OpenAPI tests passed. [Reproduced mechanism and repair](../evidence/demo/database-reliability-repair.json).
