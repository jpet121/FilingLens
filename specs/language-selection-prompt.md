# Codex prompt — Choose Go, Python, or Rust

Act as the principal engineer for this project. Use the supplied requirements, approval records and repository to choose Go, Python, Rust, or a justified combination. Give one recommendation and explain the evidence that supports it.

## 1. Establish the decision scope

- Read the governing requirements and applicable repository instructions. Identify the required platforms, deployment model, integrations, performance targets, security boundaries, acceptance tests and build authority.
- Distinguish mandatory constraints from preferences and assumptions. If a language is already mandated or the stack is approved, treat that as a constraint. Present any change as a proposal that needs the applicable approval.
- For an existing application, assess reuse, migration cost and behavior that callers depend on. For a new application, assess which ecosystem best supports the hardest required work.
- Use available evidence first. If a missing fact could reverse the recommendation, state the assumption or run a small, authorized check. Ask only when a material decision cannot be made from the available evidence.

## 2. Compare the candidates

Compare Go, Python and Rust against the same project criteria. Rank the criteria by their impact on the requirements. Explain which criteria decided the result.

| Criterion | What to check |
|---|---|
| Required capabilities | Fit for the hardest workflows. Check needed libraries, SDKs, parsers, databases, UI integration and platform support. |
| Correctness and security | Check exact arithmetic, data representation, concurrency, failure recovery, memory safety and enforceable boundaries where they matter. |
| Runtime and workload | Assess latency, throughput, memory, startup and concurrency on the intended workload. Distinguish measured results from estimates. |
| Delivery and operations | Assess build and packaging on the required platforms, deployment dependencies, observability, debugging and patching. |
| Engineering effort | Assess team skills, existing code, test tooling, time to verify acceptance, maintenance cost and migration risk. |

Reject any candidate that fails a hard requirement. If none qualifies, identify the constraint and the smallest decision needed. If multiple qualify, pick the candidate with the strongest fit and lowest delivery and maintenance risk. Language popularity and general benchmark rankings carry no decision weight unless they bear on a stated requirement. If a dependency or platform claim decides the choice, verify it against the repository, a small test or primary documentation.

## 3. Decide whether to mix languages

Start with one primary language. Add a second or third only when it solves a distinct requirement or gives a clear benefit that justifies its ongoing cost. Evaluate the actual component. The API, parser, desktop app, worker, analytics and verification tools can have different needs.

For each added language, specify the component, the reason, and the ownership boundary. Name the interface and versioning method. Define validation, error handling, retry behavior and cross-language tests where applicable. State which runtimes and dependencies ship to users and which are used only in development or CI. Keep each runtime business rule under one owner. An independent reference test may calculate expected results separately. Its independence comes from its evidence and method.

A hybrid is optional. An existing library, SDK or required platform can justify a mix before profiling. Use representative measurements when speed or resource use is the reason to add a language.

## 4. Return the decision and act within scope

Return:

1. **Recommendation.** Name the primary language, any additional languages and their responsibilities.
2. **Decision table.** Compare the viable choices against the decisive requirements. Cite requirement IDs and repository files when available. Explain any hard disqualification.
3. **Evidence and trade-offs.** State the main benefits, costs and assumptions. Identify what evidence would change the decision.
4. **Build and verification impact.** Describe the deployment shape and the checks needed to prove the choice meets acceptance. For a mix, include the integration boundary and the required runtime dependencies.
5. **Execution status.** If implementation was requested and authorized, continue with the agreed build process. Where a gate remains open, report the exact blocker and continue any authorized validation that can advance the work.

Preserve locked requirements, IDs, exclusions and acceptance thresholds. Record an approved language choice in the technical design or architecture decision record when the project uses one. The choice itself grants no build or release authority.
