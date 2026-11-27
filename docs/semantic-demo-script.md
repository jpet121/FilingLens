# FilingLens: short semantic-search demo

Open **https://127.0.0.1:8843** and refresh once. Use the existing local passwords. This is fictional historical demo data; no live feed is connected.

1. **Sign in as `analyst`.** Set UTC cutoff to **`2026-11-20T18:00:00Z`**. In **Find issuer**, type **`Aldar Systms`**. Choose **Alder Systems · 0000123456** from the suggestions. The issuer changes only after your confirmation.
2. **Show predictive completion.** Select **8-K and amendments**. In Research question, type **`where are sal`**. Press **Alt+Down**, then **Enter** to select the guidance question. Click **Run research**. Expect **Answered**, qualified guidance and Inspect citation buttons.
3. **Show typo tolerance.** Replace the question with **`revnue guidnce?`** and click **Run research**. Expect both corrections to be displayed and the supported guidance statement, including **“assuming timely renewal of the supply contract.”** Open an **Inspect** citation, then press Escape to return.
4. **Show a conversational paraphrase.** Type **`where are sales expected to land this year?`** and run it. Expect an interpretation about 2026 full-year revenue guidance, with the original wording preserved and cited source support.
5. **Show exact financial answers and a follow-up.** Select **10-Q and amendments**. Run **`Compare Q2 2026 revenue year over year`**. Expect **30.00%**. Then type **`what about 2025?`** and run again. Expect **33.33%**, using the 2025/2024 comparison. A context notice explains the follow-up. Reset starts a new conversation.
6. **Show the separate user scope.** Sign out and sign in as **`outsider`**. Type **`Cedar`** in Find issuer and confirm **Cedar Systems · 0000777777**. Repeat steps 3–5 with the same cutoff. Expect the same statuses/percentages, with Cedar’s own sources and amounts. Alder and Alpine are unavailable to this account.
7. **Show another research user.** Sign out and use **`analyst2`**, or either Supervisor. Repeat the Alder steps; choose **Alpine Systems** to demonstrate the second permitted issuer. These accounts have the same search capabilities within their granted scope.
8. **Show operational roles separately.** `operator`, `compliance` and `owner` retain their populated role-specific views and have no research search boxes. Use **Demo guide** for their existing operational/report/audit walkthroughs.

Autocomplete fills a question; it does not execute it. Explicit filters and quotations remain constraints. Unsupported questions may correctly produce Partial, Clarify, source-only results or abstention. The positive phrases above use the prepared demo corpus; check **Demo guide** before recording after changes to data, permissions or controls.

Rehearsal verified 2026-11-27: all 11 accounts in Chrome and Edge, 36/36 issuer/account journeys. Refresh the app to load the repaired Sign out interaction. Exact positive steps above are unchanged; see [the rehearsal record](demo-script-rehearsal.md).

Visual refresh verified: the same steps, labels, inputs and positive results passed across all eleven accounts in Chrome/Edge. Refresh the app to load the charcoal/gold workspace. See [the design ledger](design-refresh-completion.md).
