# Exact-demo review and repairs

Installed code-review workflow: approved fixed point `input-baseline` (`cb73f402f9546d7e7444ba4ee65821e675657035`), `git diff input-baseline...HEAD` and corresponding commit list. Prior implementation was independently reviewed through `e4991af`; this continuation is inspected as `git diff e4991af...HEAD`. Standards and Spec agents began with fresh contexts. No frozen input, original acceptance statement or release gate changed.

## Standards — initial independent report

No findings in `e4991af...fd229f8`.

`tests/browser_demo_script.py` exercises the approved browser seam with literal demo expectations, protects credentials from recorded failures, and labels results without claiming acceptance or release evidence. `docs/demo-script-rehearsal.md` preserves the established scope and evidence limitations.

No documented-standard violations or actionable baseline smells found. This review was read-only; no tests or servers were started.

## Spec — initial independent report

Two missing/partial verification findings, neither a demonstrated product defect:

- Step 6 requires “with Cedar’s own sources and amounts.” The rehearsal checked Cedar’s issuer option/selection, shared percentages, qualifier and citations, but not the returned sources’ issuer or issuer-specific amounts. Verify the source identity and current/prior amounts for both comparisons.
- Step 5 states “Reset starts a new conversation.” Clearing visible fields/results did not establish that subsequent research omitted prior context. Observe the next request or submit the same follow-up and verify no inherited comparison.

Scope creep: none. No demonstrated product defect in this initial continuation diff. Live evidence was incomplete at initial review; the report did not assert a complete passing run.

## Rehearsal finding and repairs

The first complete exact-script run recorded 30/30 research issuer/account/browser journeys passing and all six operational-account journeys failing at immediate Sign out after returning from the guide. The deterministic public-browser regression holds delivery of the actual authenticated session GET response, then clicks Sign out. Before repair all four actor/browser cases failed: DELETE was sent before CSRF initialization (403 observed in Chrome). `api` had exempted all session requests from initialization, although only the sign-in POST needs that exemption. The repair makes DELETE await the existing session promise. It changes no authentication or server CSRF rule. All four focused cases then passed, with one successful DELETE each. No application Python, model, fact, source or data configuration changed.

Spec evidence repairs use the actual public passage responses from citation clicks to assert issuer identity and literal financial operands/periods, and independently check the displayed amounts. After Reset an additional probe sends `what about 2025?` without a context identifier and verifies no inherited financial comparison. The exact positive script still has five answered questions per research journey. The extra probe is deliberately incomplete: either clarification or abstention is valid; neither is presented as a positive demo result. The initial stronger harness over-specified Clarify, while the application truthfully abstained without context. That harness failure is retained separately and the assertion now tests the requested no-inheritance contract.

Two early delayed-session harness attempts failed at the wait helper before exercising Sign out. They are not counted as application red evidence. The corrected polling harness preserves CSP and the actual four-case before/after evidence. Earlier failures remain under `evidence/demo-script`.

## Standards — independent repair review

No Standards findings in `e4991af...310d4e2`.

The session DELETE guard preserves server authorization and CSRF rules. Its focused regression exercises the approved browser seam with the actual session response. Strengthened demo assertions use literal issuer-specific operands and periods; retained records distinguish application failures, harness failures and repaired evidence.

No documented-standard violations or actionable baseline smells found. Read-only review; no tests, servers or data changes. Full rehearsal completion remains unverified by this review.

## Spec — independent repair review

No remaining Spec findings in `git diff e4991af...310d4e2`.

(a) Missing/partial requirements: The two earlier verification gaps are closed. “With Cedar’s own sources and amounts” now has citation issuer checks plus independent literal financial operands and periods. “Reset starts a new conversation” now has an additional request check proving omission of the context identifier and absence of inherited comparison results.

(b) Scope creep: None. The focused delayed-session regression and Reset probe directly support the instruction to “make sure every step returns the expected results … Fix anything that doesn’t work.”

(c) Wrong implementations: None found. The sign-out repair correctly restricts the session-initialization exemption to the login POST, allowing authenticated DELETE to await its CSRF token. It preserves server authentication and CSRF rules. Reusing browser context across sign-outs also exercises the requested account transitions.

Inspected evidence records four passing delayed-session cases and three passing strengthened research smoke journeys. The final full 36-case rehearsal was not yet available; this review does not claim its completion.

Final review totals: Standards **0** findings; Spec **0** remaining findings (**2** initial evidence gaps repaired). The separately recorded full rehearsal result establishes execution completion; the independent reviews above establish code/spec inspection only.

## Loading-window follow-up

The subsequent stronger full run recorded **35/36** passing journeys, with all research results correct and one Edge operator Sign out timeout after guide navigation. There was no visible application error. That receipt remains `after-csrf-fix-before-loading-guard.json`; it is not a passing full run. Its precise lost-click cause is an inference because that run did not capture the DELETE response.

A separate deterministic public-browser test holds the actual action-script request while rendering the authenticated page. It demonstrated that Sign out was enabled before its handler existed (**4/4 red** cases). The button now starts disabled and becomes enabled immediately after its click handler is registered. Then the prior CSRF/session await applies. The action-script test passed **4/4** after repair; it uses the actual asset and running authenticated application. This closes the independently demonstrated early-click window without changing server security rules or the positive script. The exact driver additionally records Sign out as its own step and safe DELETE status observations. The final full suites are rerun after both guards; earlier full and focused receipts are retained.

## Standards — final loading-guard review

No Standards findings in `e4991af...2f8b2e4`, including the incremental loading guard.

The template disables Sign out until its handler is registered; the existing session guard then awaits CSRF initialization. The focused regression uses the actual delayed asset and authenticated DELETE, matching the approved browser seam. Evidence preserves failures and distinguishes demonstrated behavior from inferred causes.

No documented-standard violations or actionable baseline smells found. Read-only review; final full-suite completion remains unverified by this review.

## Spec — final loading-guard review

Zero remaining Spec findings in `e4991af...2f8b2e4`, including the incremental loading-window repair.

(a) Missing/partial requirements: None found in the inspected implementation. Earlier source-isolation and Reset verification gaps remain addressed.

(b) Scope creep: None. Disabling Sign out until its handler exists directly supports the requested “Sign out” transitions and “Fix anything that doesn’t work.” The focused regression exercises that demonstrated loading window using the actual application asset.

(c) Wrong implementations: None found. The template initially disables Sign out; JavaScript enables it immediately after registering the handler. The existing session-initialization guard then supplies the CSRF token before DELETE. Neither repair changes authentication, permissions or source behavior.

The prior 35/36 rehearsal remains a failed run. Its precise Edge timeout cause is appropriately described as an inference, separate from the independently reproduced loading-window defect. The final full rehearsal and fresh-browser results remain pending; this code inspection does not establish their completion.

Final inspected-code totals: Standards **0** findings; Spec **0** remaining findings. Current execution completion requires the separate full passing receipts on the final reviewed asset.
