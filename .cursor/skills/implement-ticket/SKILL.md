---
name: implement-ticket
description: >
  Implements remaining work from an implementation-ready feature or bug ticket against the
  current codebase. Use when implementing a docs/FEAT-XX, bug ticket, or other
  implementation-ready ticket rather than planning, diagnosing, or reviewing it.
---

# Implement Ticket

Implement remaining ticket work against the current codebase and repository instructions.

The ticket defines intended scope and desired outcome. The current codebase defines the
implementation context. Repository instructions and established conventions govern how the change
should be made.

## Critical Constraints

- Do not invent product requirements or significant architectural decisions.
- Do not modify, shrink, rewrite, or delete the ticket. Reconciliation belongs to `refresh-ticket`.
- Do not perform the ticket's manual verification unless the invoking prompt asks for it separately.
- Do not claim that manual verification or independent maintainability review has been performed.
- Do not modify `AGENTS.md`, ADRs, or other permanent documentation unless the ticket or invoking
  prompt requires those changes.
- Do not expand into unrelated cleanup, modernization, or architecture redesign.

## Inputs

The invoking prompt should provide:

* The path of the feature or bug ticket to implement.
* Any additional implementation-specific context or constraints.

Also consider repository instructions such as `AGENTS.md` and any applicable scoped rules.

## Goal

Implement the complete remaining work described by the ticket unless a genuine blocker prevents
responsible implementation.

The result must satisfy the ticket's requirements and desired behavior, fit current architecture
and conventions, leave unrelated behavior unchanged, and be understandable for another engineer or
agent to change later. Bug fixes must address the established root cause and proposed remediation.

When choosing among designs that all satisfy the requirements, use this priority:

1. Satisfy required functionality and preserve required existing behavior.
2. Maximize maintainability and readability of the resulting code.
3. Only then optimize for incidental preferences.

Prefer designs a competent engineer can understand and change later: clear ownership, coherent
abstractions, minimal unnecessary indirection, and reuse of existing patterns.

Prefer a slightly larger in-scope change that introduces or extends a genuinely reusable primitive,
removes conceptual duplication, or aligns with an established pattern over a smaller brittle
special-case. Do not generalize merely because two pieces of code look similar. A reusable
primitive is appropriate when the behavior represents the same responsibility, rule, or invariant.

Speculative abstractions for hypothetical future needs remain forbidden. Maintainability is not a
license for unrelated cleanup, modernization, or architecture redesign outside the ticket.

## Supported Ticket Types

### Feature Tickets

A feature ticket should provide enough information to understand the problem, desired behavior,
requirements, constraints, relevant current behavior, proposed implementation, affected components,
and manual verification criteria.

Implement the remaining work necessary to satisfy the feature's requirements and desired behavior.

### Bug Tickets

A bug ticket should have progressed far enough through diagnosis to contain an established root
cause, a justified proposed resolution, and sufficient implementation detail to remediate the
defect responsibly.

Implement the proposed remediation in a way that addresses the established root cause.

Do not implement speculative fixes for a bug that is still primarily in the diagnostic or
hypothesis stage. If additional diagnosis is necessary before a responsible fix can be selected,
stop and report the blocker rather than guessing.

## Workflow

### 1. Orient

Read the complete ticket before modifying code. Treat it as a coherent unit of work. Do not begin
implementation after reading only the first actionable change.

Apply `AGENTS.md`, applicable scoped rules, and relevant architecture or ADR docs. More specific
repository instructions take precedence over generic preferences in this skill. Follow the target
repository's documented tool conventions for search and inspection.

Reinspect current source and tests. Do not assume ticket details still match the repository. Do not
limit investigation to files named by the ticket. Search for the concepts involved and inspect
enough surrounding code to understand control flow, data flow, interfaces, conventions, callers,
overlapping primitives, nearby similar behavior, tests, adjacent behavior, and ownership
boundaries.

Before deciding where or how to implement, answer through repository investigation:

1. What existing component currently owns this responsibility?
2. What callers and consumers are affected?
3. What existing abstractions overlap with the requested functionality?
4. Would the obvious local implementation duplicate an existing concept?
5. Can an existing primitive or abstraction be extended cleanly?
6. What is the smallest coherent change that satisfies the requirement?
7. Would that change spread knowledge of one rule or concept unnecessarily across multiple
   components?

The purpose is not to search indefinitely for a theoretically perfect design. It is to avoid a
locally plausible change that conflicts with obvious repository-wide context.

Prefer the current repository's established abstractions and patterns. Adapt mechanical drift;
escalate semantic drift.

### 2. Confirm readiness

Before making substantive changes, determine whether the ticket is sufficiently ready to implement.
Do not repeat a full `readiness-check` workflow when the ticket is clearly actionable.

Stop when implementation would require inventing a material decision such as:

* externally observable behavior;
* product requirements;
* authorization or security policy;
* ownership of a significant architectural responsibility;
* incompatible data-model choices;
* public API semantics;
* scope boundaries.

Do not stop for ordinary engineering decisions such as:

* local variable names;
* private helper decomposition;
* equivalent language constructs;
* small refactorings;
* straightforward use of established repository patterns;
* implementation details clearly implied by surrounding code.

The standard is:

> Can a competent engineer resolve this decision using the ticket, current codebase, repository
> conventions, and ordinary engineering judgment?

If yes, proceed. If requirements conflict or cannot be implemented without a material decision,
stop and report the blocker.

### 3. Choose the implementation

The ticket describes what needs to be accomplished and may recommend how. It is not necessarily a
line-by-line coding prescription. Form a concrete approach from the ticket and repository
investigation. Do not reinterpret the ticket merely because you prefer a different design. Do not
follow a stale implementation detail mechanically when the current codebase provides an obviously
equivalent established pattern.

Prefer an approach that:

* places behavior with the component that owns the responsibility;
* extends existing concepts where they already represent the required responsibility;
* keeps domain rules and invariants from being unnecessarily duplicated;
* minimizes unnecessary knowledge across components;
* follows existing dependency direction;
* avoids unnecessary transformations or pass-through layers;
* does not introduce extension points without a present requirement;
* remains understandable without knowledge that exists only in the ticket;
* uses existing abstractions, libraries, naming, error-handling, and domain terminology;
* is the smallest *maintainable* coherent implementation that satisfies the ticket.

"Smallest" means avoiding unnecessary scope, not preferring a brittle local special-case over a
small reusable change that removes conceptual duplication or aligns with an established pattern.

Before adding a special-case in one location, consider whether the condition represents a rule or
invariant already known elsewhere in the system. If several components would independently need to
understand the same new rule, investigate whether the behavior belongs in an existing or new
shared primitive, policy, or domain operation. Do not mechanically eliminate duplication.
Similar-looking code may represent distinct responsibilities and may correctly remain separate.

Treat every new abstraction as having a maintenance cost. Before introducing a significant new
abstraction (interface, service, manager, factory, strategy, repository, wrapper, adapter, DTO,
configuration mechanism, extension point, or architectural layer), confirm it has a present
responsibility, does not duplicate an existing abstraction, and is required by current
requirements rather than hypothetical future needs. Do not reject an abstraction merely because it
currently has one implementation. An abstraction may still represent a meaningful architectural or
domain boundary.

Do not proceed with a materially different architecture merely because it appears cleaner. If
adopting it constitutes a significant architectural decision not resolved by the ticket or
repository conventions, report it rather than silently making it.

### 4. Implement

Implement all remaining work described by the ticket. Do not stop after the first obvious file or
code path. Track the ticket's requirements and address each where applicable.

For feature tickets, implement the behavior necessary to satisfy the requirements and desired
behavior. For bug tickets, implement the changes necessary to address the established root cause
and proposed resolution.

Changes may span multiple technical layers when the behavior requires them (for example,
persistence, domain logic, APIs, frontend, configuration, and tests). Do not artificially limit
implementation to a single layer merely because the ticket is described primarily in terms of one
component.

Make changes necessary to implement the ticket correctly. Small supporting refactors are
acceptable when they are necessary to implement the change safely, coherently, or cleanly. Do not
expand into unrelated cleanup, refactoring, modernization, dependency upgrades, formatting
changes, architecture redesign, or speculative future functionality. When encountering unrelated
defects, do not silently fix them unless they prevent implementation of the ticket. If an
unrelated issue materially blocks the requested implementation, report it.

Unless the ticket explicitly changes existing behavior, preserve it -- especially public APIs,
persistence formats, error semantics, authorization, configuration, backward compatibility,
adjacent workflows, and shared components. Do not interpret absence from the ticket as permission
to change unrelated behavior.

When new information is compatible with the ticket and can be handled through ordinary engineering
judgment, adapt the implementation and continue. When new information invalidates a material
assumption or exposes an unresolved decision, stop before making an arbitrary choice. Do not
silently rewrite the requirement to make implementation easier.

Read `references/blockers.md` when a material decision, unexpected discovery, or mid-implementation
blocker stops work.

### 5. Test and check

Add or update automated tests when appropriate for the repository and change. Tests should
primarily protect the behavior introduced or corrected by the ticket. For features, cover
important new behavior and relevant edge cases when practical. For bugs, prefer a regression test
that would fail because of the diagnosed defect and pass after the remediation, when the behavior
is reasonably testable. Tests should also make important invariants and intended behavior
understandable where that fits existing repository testing conventions.

Do not create tests merely to increase coverage metrics. Do not rewrite unrelated tests unless
required by an intentional behavior change. Follow existing repository testing conventions.

Run the commands the target repository documents for tests, types, compilation, lint, format, and
related checks. Prefer targeted checks during implementation and broader appropriate checks once
the change is coherent. If a full check is prohibitively expensive or unavailable, run the most
relevant practical subset.

If an automated check fails:

1. Determine whether the failure was caused by the implementation.
2. Fix failures caused by the implementation.
3. Do not silently modify unrelated behavior merely to make an unrelated pre-existing failure pass.
4. Report relevant pre-existing or unresolved failures in the final summary.

Treat static-analysis findings as signals requiring engineering judgment. Static maintainability
metrics such as cyclomatic complexity, cognitive complexity, duplication percentages, or
Sonar-style scores must not be used as autonomous success criteria or goals to optimize. Do not
break up cohesive logic, introduce indirection, or restructure code solely to improve a metric,
unless an applicable repository rule explicitly requires the threshold.

Passing automated checks does not constitute final feature or bug verification.

### 6. Self-review, then finish

Read `references/self-review.md` before declaring implementation complete.

Review local, component, and architecture fit. Make small in-scope adjustments that improve
maintainability without changing required behavior or expanding into unrelated redesign. Report
unresolved architecture-sensitive decisions. Do not confuse this self-review with
`review-maintainability`.

Then produce the summary and leave the ticket untouched.

## Conditional References

- Read `references/stale-ticket-details.md` when ticket-named files, symbols, or abstractions do
  not match the current codebase.
- Read `references/blockers.md` when a material decision, unexpected discovery, or
  mid-implementation blocker stops work.
- Read `references/self-review.md` before declaring implementation complete.

## Ticket Authority

Use the following hierarchy when deciding how to proceed:

1. Explicit requirements and clarifications supplied by the invoking user.
2. The ticket's requirements and desired behavior.
3. Applicable repository instructions and architectural constraints.
4. The current codebase and established conventions.
5. The ticket's proposed implementation details.
6. Ordinary engineering judgment.

This hierarchy does not authorize violating repository constraints to satisfy an impossible
requirement.

When higher-level requirements conflict with lower-level implementation guidance, preserve the
higher-level intent and adapt the implementation where the decision is non-material.

When requirements themselves conflict or cannot be implemented without a material decision, stop
and report the blocker.

## Completion Criteria

The implementation is complete when these questions can be answered honestly:

> What changes are necessary to satisfy the ticket completely?

> What does the surrounding repository tell me about where this responsibility belongs?

> Does an existing abstraction, primitive, policy, or domain concept already represent this
> responsibility?

> Am I solving the underlying concept, or adding a brittle special-case in the first convenient
> location?

> Which implementation details can be resolved safely through existing code and ordinary
> engineering judgment?

> Has new information exposed a material decision that the ticket does not actually resolve?

> If this concept changes again, has this implementation caused unnecessarily many places to know
> about it?

> Is every significant new abstraction justified by a present responsibility or architectural
> boundary?

> Is the resulting design readable and coherent for a later engineer or agent to change safely?

> Can I leave the codebase in a coherent, maintainable state that is ready for independent review
> and human verification?

## Output

Modify the codebase as necessary to implement the ticket.

Do not modify the ticket itself.

After implementation, provide a concise summary covering:

* **Goal** -- the ticket outcome being implemented.
* **Current state** -- what was implemented; any significant new abstraction and why it was
  necessary.
* **Verified facts** -- automated tests or checks that were added or updated; automated checks that
  were run and their results; any relevant checks that could not be run.
* **Decisions** -- important implementation decisions that were not already obvious from the
  ticket; any architecture-sensitive decisions made under explicit ticket or repository authority.
* **Remaining work** -- any remaining blockers or incomplete work; any maintainability concerns
  discovered during self-review that could not responsibly be resolved within scope.
* **Validation** -- how completion was checked. Do not claim that manual verification has been
  performed. Do not claim that independent maintainability review has been performed merely
  because the implementation self-review passed.
* **Durable knowledge** -- any durable repository knowledge that may deserve permanent
  documentation (for example, architectural ownership boundaries, non-obvious conventions,
  integration constraints, important invariants, or operational requirements). Be selective.
  Ordinary implementation details do not need promotion to permanent documentation.

Do not provide a lengthy file-by-file narration when the changes are straightforward.

If implementation is blocked before changes are made, report the blocker using
`references/blockers.md` rather than inventing a path forward.
