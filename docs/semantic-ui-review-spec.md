# Semantic UI spec review

Reviewed `git diff a17c6b0..d769a46`. **Zero concrete spec findings in this six-file delta.** No source edits or test execution performed during this review.

The suggestion panels now position against their existing issuer/question containers as overlays, so hiding them does not change the research form's document flow. Existing IDs, confirmation buttons, keyboard handlers and accessible descriptions remain intact; the question's explanatory text stays in normal flow. The styling retains the established palette and provides 44-pixel suggestion targets. This is consistent with the requirement for predictive completion in both fields with keyboard access and explicit issuer confirmation.

The demo correction test now chooses a source that is both referenced by an actual saved-brief claim and present in the demo fixture corpus. It no longer assumes semantic ranking puts a particular source family first. It still ingests a correction, asserts the brief becomes corrected, and checks that owned-work and review-queue preflight checks fail. The underlying acceptance assertion remains meaningful.

Browser checks now exercise a visible suggestion panel before clicking Run, use realistic mouse timing, and distinguish the explicit historical-year follow-up outcome. Failure diagnostics retain only structural request metadata, HTTP statuses and existing rendered outcome labels, without raw questions, source text, credentials or context IDs.

The intermittent missing-submit mechanism remains unproven: an old-CSS replay also passed. The overlay change is therefore a plausible interaction repair requiring the planned final browser rerun, not evidence of a deterministically reproduced root cause. Final full regression, all-user browser results and quiet timing measurements remain separate. The retained 2.095-second search-only observation still misses its two-second target until superseding evidence is available. No application acceptance or release is asserted.
