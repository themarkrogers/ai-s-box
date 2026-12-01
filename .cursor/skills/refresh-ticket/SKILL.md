---
name: refresh-ticket
description: >
  Reconciles an existing feature or bug ticket with the current codebase, including deleting
  it when no remaining work is present. Use when refreshing a docs/FEAT-XX or bug ticket after
  implementation or codebase drift rather than implementing remaining work.
---

# Refresh Ticket

Reconcile the named feature or bug ticket with the current codebase. The ticket is the
persistence artifact.

Tickets describe **current understanding and remaining work**. They are not historical records,
changelogs, implementation journals, or records of how a solution evolved.

## Critical Constraints

- Do not implement remaining work.
- Do not modify unrelated files.
- Do not perform or claim feature or bug verification. Tests are not human verification.
- Do not expand the ticket's scope or introduce speculative improvements.
- Do not rewrite accurate content merely to change wording.
- Do not silently redefine the requested feature or bug fix.

## Inputs

The invoking prompt should provide:

* The path of the feature or bug ticket to refresh.
* Any additional context that should be considered.

Also consider repository instructions such as `AGENTS.md` and any applicable scoped rules.

## Goal

After refresh, the ticket should accurately answer:

> Given the current codebase, what work described by this ticket still remains?

## Workflow

### 1. Orient

Read the whole ticket before modifying it. Treat it as a coherent unit of work. Do not refresh
individual sections independently without understanding their relationship to the overall ticket.

Apply `AGENTS.md` and applicable scoped rules. Follow the target repository's documented tool
conventions for search and inspection.

Identify whether the ticket is a feature ticket or a bug ticket. Do not invent a second heading
scheme.

Read `references/feature-tickets.md` when the ticket is a feature ticket.
Read `references/bug-tickets.md` when the ticket is a bug ticket.

### 2. Inspect

Inspect the relevant current source and tests for the behavior the ticket describes. Treat source
and tests as authoritative for current behavior.

Determine which statements in the ticket are still accurate and which described changes are already
present.

Do not assume the ticket still describes the current codebase merely because it did when written.
Do not assume a change is unimplemented merely because the ticket still lists it.

Be conservative about declaring requirements complete without evidence in the codebase.

### 3. Classify

For each substantive part of the ticket, classify it conceptually as one of the following. Use the
classifications to guide the refresh. Do not add these labels to the ticket unless they are
independently useful to the ticket's content.

**Still Current** -- keep
: The information remains accurate and relevant to remaining work.

**Implemented** -- remove
: The described implementation work is already present in the current codebase.

**Superseded** -- rewrite
: The information no longer accurately describes the codebase, requirements, or remaining
  implementation approach.

**No Longer Relevant** -- remove
: The information may still be true but is no longer useful for understanding or implementing the
  remaining work.

**Still Unresolved** -- keep; treat as still unresolved
: The question, assumption, hypothesis, diagnostic step, or implementation work remains relevant
  and unresolved.

Do not remove work merely because it appears likely to have been implemented. Inspect first. When
it is genuinely unclear whether implementation remains, preserve the requirement and explain the
uncertainty rather than incorrectly deleting it.

Prefer resolving uncertainty through repository inspection. Do not turn ordinary implementation
details into open questions. Do not perform manual verification to resolve uncertainty about
runtime behavior.

### 4. Rewrite remaining work

Remove implemented and no-longer-relevant content from the remaining-work description. Rewrite
superseded content to match the current codebase. Remove proposed implementation steps that are
already present. Remove affected-file entries when no remaining work applies to those files.
Remove entire sections when they no longer contain useful information. Do not preserve completed
work merely to document what was done.

When remaining work is still required but the surrounding codebase has changed, rewrite the
affected portions to match current files, symbols, control flow, APIs, and data models. Revise the
proposed implementation when an earlier prerequisite is already implemented. Remove steps that are
no longer necessary. Adjust remaining steps to use abstractions introduced since the ticket was
written.

Use the original problem, desired behavior, requirements, and subsequent explicit clarifications
to determine what still remains. Do not treat divergence between the current codebase and the
ticket as evidence that the requirement has changed. A requirement is complete when the required
implementation is present, not merely when the codebase has evolved in a different direction. If
the current codebase contradicts a still-valid requirement, update the implementation plan rather
than deleting the requirement.

When rewriting remaining proposed work, prefer functionality, then maintainability/readability,
then incidental preferences. Preserve and strengthen maintainability-relevant guidance that is
still applicable. Remove guidance that would push the implementer toward obsolete local patches
after better abstractions now exist. Prefer remaining-work descriptions that favor reuse and clear
ownership over brittle special-cases. Do not recommend metric-only refactors unless independently
justified by readability or responsibility boundaries.

Describe the **current state and current remaining work**.

Do not write historical transitions such as:

> Originally this used `OldService`, but that was replaced by `NewService`, so now...

Prefer:

> `NewService` owns this responsibility. Extend it to...

Preserve historical information only when it remains necessary to understand a current constraint
or decision.

### 5. Refresh verification criteria

When the ticket contains manual verification criteria, update them to reflect the remaining or
newly implemented behavior. Remove verification criteria that no longer correspond to the ticket's
current requirements. Do not remove useful verification criteria merely because the implementation
appears complete.

Do not perform the verification.

### 6. Finish

If work remains, update the ticket in place.

If no implementation or remediation work described by the ticket appears to remain, read
`references/deletion.md`. Outstanding human verification does not by itself retain the ticket;
deletion does not imply that verification was performed.

Produce the session report. Leave unrelated files untouched.

## Conditional References

- Read `references/feature-tickets.md` when the ticket is a feature ticket.
- Read `references/bug-tickets.md` when the ticket is a bug ticket.
- Read `references/deletion.md` when no implementation or remediation work described by the
  ticket appears to remain.

## Completion Criteria

The refresh is complete when these questions can be answered honestly:

> What work described by this ticket still remains given the current codebase?

> Can everything else be removed without losing information necessary to complete that remaining
> work?

## Output

If work remains:

1. Update the existing ticket in place.
2. Remove stale, completed, superseded, and irrelevant content.
3. Rewrite affected sections so the ticket describes the current state and remaining work.
4. Preserve the ticket's established structure where useful.

If no implementation or remediation work remains:

1. Delete the ticket.
2. Make clear that deletion does not imply that human verification has been performed.

Do not implement remaining work.

Do not modify unrelated files.

After refresh, provide a concise session report covering:

* **Remaining work or deletion** -- major remaining work, or that the ticket was deleted because
  no implementation or remediation work remains.
* **Verified facts** -- what inspection of current source and tests established.
* **Durable knowledge** -- candidates that may belong in `AGENTS.md`, architecture documentation,
  an ADR, API documentation, operational documentation, or another repository-specific source of
  truth (for example, architectural ownership boundaries, non-obvious conventions, integration
  constraints, important invariants, or operational requirements). Do not edit those documents
  unless asked. Do not promote ordinary implementation details or information already documented
  elsewhere.
* **Validation** -- if the ticket was deleted, state that deletion does not imply that human
  verification has been performed.

Do not write a separate always-kept handoff file. The ticket itself is the persistence artifact.
