# Public documentation language review

The request used the name “ASD-TSE100.” This report interprets it as ASD-STE100 Simplified Technical English.
The reference is [Issue 9, January 15, 2025](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf).
The official writing sections were inspected for procedures, descriptions, word count and terminology.
The standard itself is not redistributed.

## Scope and result

**Local editorial checklist: 90% — 18 of 20 checks passed.**
This meets the requested 75–100% target on the disclosed checklist.
It is not a percentage of compliance with the full standard.
Full ASD-STE100 compliance and specialist certification remain unverified.

The reviewed files are `README.md`, `START_HERE.md`, `DEMO.txt`, `VERIFICATION.md`,
`SECURITY.md`, `CONTRIBUTING.md`, `THIRD_PARTY_NOTICES.md`, `DEPLOYMENT.md` and `docs/readiness.md`.
The review covers their new explanatory text and instructions.
It excludes exact commands, paths, URLs, identifiers, UI labels, quoted queries, keyword lists and retained historical records.
Frozen requirements, original receipts, licenses and application source are unchanged.

## Checklist

Each check has equal weight. An unverified check receives zero credit.
The checks combine selected writing practices with practical documentation checks.
They do not represent all 53 rules or the full dictionary.

| Check | Result | Evidence |
| --- | --- | --- |
| Purpose appears before detailed operation | Pass | README scenario and local-preview statement |
| Prerequisites appear before setup | Pass | START_HERE prerequisites |
| Procedures use short sentences | Pass | Manual review and conservative word-count screen, with the stated exclusions |
| Descriptions use short sentences | Pass | Manual review against the 25-word descriptive limit |
| Each instruction sentence has one main action | Pass | Setup, shutdown and recording steps |
| Instructions use direct command verbs | Pass | Open, select, type, click, run and verify |
| Procedure sequence follows execution order | Pass | Verify, setup, run, sign in and research |
| Conditions precede conditional actions | Pass | Port, hash, sign-in and rights troubleshooting |
| Paragraphs keep one topic | Pass | Setup, data scope, evidence and limits are separate |
| Descriptive paragraphs have at most six sentences | Pass | Manual paragraph review |
| Semicolons are absent from new prose | Pass | Text scan after splitting the earlier clauses |
| Pronouns have identifiable subjects | Pass | Account, source, application and runtime references reviewed |
| UI labels remain exact | Pass | Comparison with templates and accepted demo steps |
| Commands remain exact | Pass | Comparison with the public setup and test drivers |
| Technical terms have stable meanings | Pass | Term list below and consistent use across the reviewed files |
| Domain keywords describe implemented scope | Pass | README keyword list and capability boundaries |
| Expected results follow the relevant action | Pass | Setup output and recording script |
| Verification claims disclose scope and limits | Pass | Dated local receipts, separate hosted checks and held acceptance |
| All word meanings match the controlled dictionary | Unverified | No complete dictionary or part-of-speech audit |
| All technical noun and verb exceptions are formally validated | Unverified | No specialist validation of the complete software/finance vocabulary |

## Technical terms

| Term | Meaning here |
| --- | --- |
| FilingLens | This local issuer-research application |
| issuer | The company selected for research |
| source | An identified filing or news record with applicable rights |
| citation | A link to the exact supporting source evidence |
| brief | A saved research revision whose claims need verification |
| revision | An immutable version of a saved brief |
| cutoff | The UTC instant used to determine eligible evidence |
| runtime | The private local database, keys, settings and generated files |
| semantic search | Retrieval that uses meaning as well as supported spelling and concept expansion |
| MiniLM | The pinned local embedding model |
| PostgreSQL | The database used by this build |
| source preview | Public source distribution with application acceptance still held |

The terms above aid consistency. They are not a formal dictionary approval.
The main repair removed semicolons and split compound instructions.
The original example questions, exact values and accepted application behavior were preserved.

The deployment continuation received the same scoped review. Its conservative prose screen found no over-20-word sentences or semicolons.
Code, identifiers, table cells, headings and the documented exclusions are outside that screen.
The complete dictionary and technical-exception checks remain unverified, with zero credit.
The new technical terms include OIDC (OpenID Connect), PKCE (proof key for code exchange), TLS, container and operator.
