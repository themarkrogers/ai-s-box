# Blockers

Implementation may reveal information that was not apparent during planning.

When new information is compatible with the ticket and can be handled through ordinary engineering
judgment, adapt the implementation and continue.

When new information invalidates a material assumption or exposes an unresolved decision, stop
before making an arbitrary choice. Do not silently rewrite the requirement to make implementation
easier.

Examples include discovering that:

* the requested behavior conflicts with another explicit requirement;
* a supposedly internal change would alter a public contract;
* the proposed data representation cannot support a required behavior;
* authorization behavior is unspecified and materially affected;
* another system actually owns the responsibility the ticket proposes changing;
* a required dependency does not exist and introducing one would constitute a significant
  architectural choice;
* the proposed implementation would require a new architectural layer or dependency direction not
  established by the repository;
* apparently local behavior is actually a cross-cutting domain rule whose ownership is unresolved.

## Blocker Report

Report a concise state snapshot so a later agent inherits facts and decisions, not an unproductive
reasoning path. Do not write a separate always-kept handoff file.

* **Goal** -- the ticket outcome that was being implemented.
* **Current state** -- which portions of the ticket, if any, were implemented before the blocker
  was discovered, and whether the repository was left coherent.
* **Verified facts** -- what was discovered, supported by evidence from the ticket, codebase, or
  repository instructions.
* **Decisions** -- why it blocks responsible implementation, and what decision or clarification is
  needed.
* **Remaining work** -- what is left after the decision is made.
* **Validation** -- how completion should be confirmed after the decision.

If implementation is blocked before changes are made, report the same fields with current state
showing that no code was changed.

## Partial Implementation

Avoid leaving a ticket partially implemented when the remaining work can reasonably be completed.

If a genuine blocker appears after some changes have already been made:

* leave completed changes only when they are coherent and safe on their own;
* avoid leaving the repository knowingly broken;
* revert or adjust incomplete work when necessary to restore coherence;
* report precisely what was and was not implemented.

Do not represent a partially implemented ticket as complete.
