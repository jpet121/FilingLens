# Coding standards

Python owns runtime business rules. Use exact Decimal strings for finance and money, aware UTC instants for time, and closed request models without implicit coercion. SQL parameters must be bound. Authenticate and authorize every request; roles never imply source rights. Escape HTML and deny unapproved external destinations. Keep credentials, rejected inputs and restricted text out of logs.

Use one transactional service boundary for JSON and browser actions. Transactions must couple state, replay receipts and audit. Replays reauthorize and rebuild projections. Source and claim records are immutable; review decisions bind exact revisions. No user interface or fixture adapter may grant production authority. Do not claim live, human, performance or acceptance evidence from replay.

Tests exercise the user-approved public seams and use literal expected results from the accepted cases. Follow the installed tdd skill one failing behavior at a time. Reviews use the installed code-review skill with separate Standards and Spec reports. Retain failed checks and repaired findings in evidence.
