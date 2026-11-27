Spec pass for `89f3ecc..d39ea63`.

Rejection auditing retains its transaction and completes before the denial response is returned. Only the actor ID and error code cross into the worker thread.

The change preserves authorization, mandatory auditing and denial semantics. It adds no SQL/action retry or gate bypass. The new public HTTP regression checks both unrelated-request responsiveness and the original 403 denial.

Spec: 0 remaining findings. All earlier findings remain closed. Read-only review; no tests executed.
