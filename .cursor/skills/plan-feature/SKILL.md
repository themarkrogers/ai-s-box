---
name: plan-feature
description: >
  Creates or updates an implementation-ready feature ticket from a requested behavioral change
  and the current codebase. Use when planning a feature, writing or updating docs/FEAT-XX, or
  turning a requested change into remaining-work rather than implementing it.
---

# Plan Feature

The feature ticket describes **remaining work required to implement the requested behavior**. It is
not a historical record, changelog, implementation journal, or record of previous decisions.

This skill is the playbook for creating or updating a single implementation-ready feature ticket.
The ticket is the persistence artifact. Do not produce a separate in-session survey or planning
brief.

## Critical Constraints

- Do not implement the feature.
- Do not invent requirements or significant architectural decisions.
- Do not modify unrelated files.
- Do not perform or claim post-implementation verification.
- Do not turn the ticket into a changelog, investigation journal, or line-by-line recipe.

## Inputs

The invoking prompt should provide:

* The path of the feature document to create or update, typically `docs/FEAT-XX_short-summary.md`.
* A description of the requested feature or behavioral change.
* Any additional files, requirements, constraints, or context that should be considered.

Also consider repository instructions such as `AGENTS.md` and any applicable scoped rules.

## Goal

A competent engineer can implement the work from the ticket, repository instructions, and the
codebase without inventing product requirements or resolving unstated architecture.

## Process

### 1. Understand the Request

Identify the underlying problem and desired behavior before designing a solution.

Do not immediately translate the user's requested behavior into code changes. Do not invent
requirements.

Separate:

* explicit requirements from the invoking prompt;
* behavior implied by existing system conventions;
* implementation choices;
* assumptions;
* unresolved questions.

When the request describes a proposed implementation rather than a desired behavior, determine
whether that proposal is itself a requirement or merely one possible way to achieve the outcome.

### 2. Investigate the Current Codebase

Inspect the relevant current system before proposing changes. **Current Behavior** in the ticket is
the high-signal result of this inspection: how the relevant system works now, and which parts
matter. Use identifiers and pointers to code or docs, not pasted investigation.

Depending on the feature, inspect:

* entry points and call sites;
* interfaces, domain models, and API contracts;
* persistence, configuration, and frontend state;
* error handling, tests, and generated code;
* adjacent implementations of similar behavior.

Prefer established project conventions and existing abstractions unless the feature provides a
reason to depart from them.

Do not mark a file in-scope only because its name sounds relevant. Establish its role by inspecting
the code.

### 3. Problem and Desired Behavior

**Problem** is independent of the proposed implementation. State the missing capability, incorrect
or insufficient behavior, or required new behavior as observable system or user behavior.

**Desired Behavior** is what should be true when the work is done, also as observable behavior.

### 4. Knowns

Distinguish:

**Requirements**
: Behavior explicitly required by the request or unambiguously established by repository context.

**Constraints**
: Existing architectural, compatibility, security, API, dependency, or repository constraints that
  limit the solution space.

**Assumptions**
: Things believed to be true or reasonable but not established as requirements.

**Open Questions**
: Product or architectural decisions that must be resolved before implementation can proceed safely.

Do not disguise assumptions as requirements.

Do not manufacture open questions for ordinary implementation details that a competent engineer can
resolve using existing code conventions and engineering judgment. If uncertainty can reasonably be
resolved from existing code, repository conventions, or straightforward investigation, investigate
it rather than escalating.

Include an open question only when different reasonable answers would produce meaningfully
different externally observable behavior, architecture, data representation, compatibility,
security characteristics, or scope.

Omit **Non-Goals**, **Constraints**, **Assumptions**, and **Open Questions** when they are empty.
Do not create ceremonial sections.

### 5. Design the Implementation

Once the problem and relevant current behavior are understood, propose an implementation.

When multiple approaches would satisfy the requirements, use this priority: functionality first,
then maintainability and readability, then incidental preferences. Choose the maintainable option:
clear ownership, reuse of existing patterns, minimal unnecessary indirection, and designs a later
engineer can change safely.

Prefer the smallest *maintainable* coherent change that satisfies the requirements and fits the
existing architecture. Prefer a slightly larger change that introduces or extends a reusable
primitive, removes duplication, or aligns with an established pattern over a smaller brittle
special-case. Speculative abstractions for hypothetical future needs remain forbidden.

Note architectural ownership and reuse opportunities rather than describing only a local patch
when that local patch would create known maintainability debt.

Encode that priority in the proposed approach so a later `implement-ticket` run inherits it. Point
at files, symbols, APIs, configuration keys, database objects, and other identifiers rather than
pasting large excerpts.

For each affected area (file, component, subsystem, or responsibility), explain:

* why it is affected;
* what should change;
* important interactions with other components;
* any non-obvious constraints or edge cases.

Be specific enough to guide implementation without becoming a line-by-line coding recipe.

Do not include speculative changes that are not needed to satisfy the feature.

Do not create abstractions, configuration, extension points, or generalized infrastructure solely
for hypothetical future requirements unless the requested feature requires them.

Do not recommend metric-only refactors (e.g., break up a function solely to reduce cyclomatic
complexity) unless that change is independently justified by readability or responsibility
boundaries. Static maintainability metrics may inform human review but must not be treated as
goals to optimize in the ticket.

Do not add ceremonial maintainability scorecards or mandatory maintainability metric sections to
the feature document.

### 6. Manual Verification

Describe observable outcomes a **human** should verify after implementation. This skill does not
perform that verification and must not claim the feature has been verified.

Focus on behavior rather than implementation details. Where relevant, include:

* normal behavior;
* important boundary conditions;
* error behavior;
* interactions with existing behavior that must remain unchanged.

## Feature Document Structure

Use this heading contract. Extra sections added by other skills (e.g., `Dependencies` from
`decompose-plan`) are allowed; this skill does not define them.

Omit inapplicable sections. **Proposed Implementation** may be grouped by subsystem, component, or
responsibility instead of strictly by file.

```markdown
# FEAT-XX: Short Summary

## Problem

## Desired Behavior

## Current Behavior

## Requirements

## Non-Goals

## Constraints

## Assumptions

## Open Questions

## Proposed Implementation

### `path/or/subsystem`

## Manual Verification
```

The ticket is later-agent context. Keep high-signal remaining work.

Do not include:

* a history of how the plan evolved;
* superseded requirements;
* rejected approaches unless remaining work still depends on understanding the rejection;
* completed work that no longer affects remaining implementation;
* conversational commentary;
* speculative future enhancements;
* generic software-engineering advice;
* information already established by repository-level instructions unless it directly affects
  this feature.

**Updates.** When new information supersedes old, rewrite the affected section so the document
describes current remaining work. Do not append correction notes or preserve obsolete states for
history.

## Readiness

The ticket is implementation-ready when a competent engineer can implement it using the document,
repository instructions, existing codebase, and ordinary engineering judgment **without inventing
product requirements or resolving significant unstated architectural decisions**.

It does not need to prescribe every implementation detail. If unresolved questions prevent
readiness, document them rather than guessing.

## Output

Create or update the feature document at the path specified by the invoking prompt.

Do not implement the feature, perform or claim verification, or modify unrelated files.
