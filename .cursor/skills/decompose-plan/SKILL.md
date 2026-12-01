---
name: decompose-plan
description: >
  Decomposes a large implementation plan into coherent, implementation-ready feature tickets.
  Use when splitting a docs/PLAN-XX (or similar) into feature tickets rather than planning a
  single feature, implementing a ticket, checking readiness, or refreshing a ticket.
---

# Decompose Plan

Decompose a large implementation plan into the smallest reasonable set of coherent,
implementation-ready feature tickets. This skill creates planning artifacts. It does not implement
the plan or its tickets.

## Critical Constraints

- Do not implement the plan or its tickets.
- Do not add requirements that are absent from the PLAN and unsupported by the current codebase.
- Do not split by technical layer, or combine work only because files or technologies coincide.
- Do not create micro-tickets or speculative tickets for possible future needs.
- Do not rewrite or strip the PLAN.
- Do not silently drop requirements or park them in a catch-all leftovers ticket.
- Do not invent dependencies or guess answers that would change several ticket boundaries.
- Do not perform or claim post-implementation verification.

## Inputs

The invoking prompt should provide:

* The path of the plan document to decompose, typically `docs/PLAN-XX_project-name.md`.
* The naming or numbering scheme for the resulting feature documents, if it cannot be inferred.
* Any additional constraints or context relevant to decomposition.

Also consider repository instructions such as `AGENTS.md` and any applicable scoped rules.

## Goal

Produce feature tickets that cover the plan as coherent vertical slices of behavior or
responsibility, with explicit dependencies, each implementable without rereading or cloning the
PLAN.

## Workflow

### 1. Understand the plan

Read the complete plan before choosing ticket boundaries. Do not start tickets from early sections
only. Do not preserve the PLAN's section boundaries when better implementation boundaries exist.

Identify problems, desired behavior, user-visible capabilities, architectural / data / API
changes, constraints, non-goals, assumptions, open questions, and cross-cutting concerns.
Understand how the proposed pieces interact before deciding where boundaries belong.

Apply `AGENTS.md` and applicable scoped rules. More specific repository instructions take
precedence over generic preferences in this skill.

### 2. Inspect the codebase

Map the plan onto existing architecture. Follow the target repository's documented tool
conventions for search and inspection. Do not implement.

Use these retrieval paths:

* **Current behavior** -- source and tests are authoritative. Inspect the code that actually runs
  to see how the plan maps onto existing applications, services, interfaces, and ownership
  boundaries.
* **Rationale** -- ADRs and architecture documentation. Use them to understand why a structure
  exists, not to invent a structure the code does not have.
* **Plan intent** -- the PLAN document. It defines the initiative; inspection checks how that
  intent maps onto the current system.

Use this investigation to avoid ticket boundaries based on incorrect assumptions about the
architecture.

### 3. Name capabilities

Before creating tickets, name the meaningful capabilities the plan introduces or changes.

Prefer user- or system-level capabilities, such as:

* a user can perform a new operation;
* the system supports a new lifecycle;
* an existing workflow gains new behavior;
* a service gains a coherent responsibility;
* a new integration becomes usable;
* a data concept becomes supported end-to-end.

Do not begin with technical-layer buckets such as database, backend, frontend, tests, models, API,
or configuration. Those changes may all belong to a single feature when they collectively
implement one coherent behavior.

Prefer **vertical slices** that leave the system in a coherent state and implement an independently
understandable capability.

For example, avoid decomposition like:

```text
FEAT-01: Database changes
FEAT-02: Backend changes
FEAT-03: Frontend changes
FEAT-04: Tests
```

when those changes collectively implement one behavior.

Prefer something like:

```text
FEAT-01: Support creating saved searches
FEAT-02: Support editing and deleting saved searches
FEAT-03: Use saved searches when creating reports
```

when those represent meaningful capabilities and sensible implementation boundaries.

### 4. Choose boundaries, size, and foundational work

Optimize for coherent implementation boundaries, not ticket count.

A good feature ticket generally has a clear purpose, a recognizable behavioral outcome, cohesive
implementation changes, reasonably understandable dependencies, and a scope that can be
implemented without simultaneously implementing unrelated work.

Split a ticket when it contains multiple capabilities that can reasonably be implemented
independently, have different dependencies, require substantially different reasoning, could be
completed without leaving the other capability partially implemented, or would make the ticket
difficult to understand as a single unit.

Keep work together when splitting it would create artificial intermediate states or tightly coupled
tickets that provide no meaningful independent capability.

Do not create micro-tickets for individual files, classes, database migrations, endpoints, UI
components, tests, minor refactors, documentation, or configuration unless one of those genuinely
represents an independent capability or prerequisite required by the plan.

Among decompositions that all cover the plan, prefer the one that yields more maintainable
tickets: clear ownership, shared primitives over duplicated special-cases, and less pressure on
later implementers toward tunnel-vision patches. Priority: satisfy the plan's required
functionality; then maximize maintainability of the resulting ticket set; then incidental
preferences. Do not split work solely to improve a static metric (e.g., cyclomatic complexity).

Some plans require foundational work before meaningful vertical features can be implemented, such
as a new core abstraction, a new external integration, shared infrastructure required by several
otherwise independent features, or a change to a central data representation.

A foundational ticket is acceptable when the work is genuinely shared and separating it prevents
duplication or incoherent feature tickets. Prefer a shared primitive when it prevents duplicated
special-cases across later tickets. Do not manufacture infrastructure tickets merely to preserve
technical-layer decomposition. Do not create foundational abstractions for hypothetical future
needs that no listed ticket requires.

When foundational work has no meaningful standalone user-visible behavior, explain why it deserves
an independent ticket and which later tickets depend on it.

### 5. Dependencies and coverage

For each dependency, distinguish:

**Hard dependency**
: A ticket cannot reasonably be implemented until another ticket is complete.

**Ordering preference**
: Implementing another ticket first would be convenient, but is not required.

Do not invent dependencies merely because tickets touch related code. Prefer decomposition that
minimizes hard dependencies when doing so does not damage cohesion. Use dependencies deliberately
rather than forcing every ticket into a linear sequence.

Avoid circular dependencies. If two proposed tickets require each other to be meaningful or
implementable, reconsider whether they should be one ticket.

Before writing feature documents, account for the entire plan. Every required behavior or
necessary implementation change should be assigned to a feature ticket, explicitly identified as
already satisfied by the current codebase, or explicitly excluded because it is outside the
requested decomposition.

Do not silently drop small or cross-cutting requirements. Assign concerns such as authorization,
error behavior, compatibility, configuration, shared domain rules, observability, and data
consistency to the ticket or tickets where they must actually be implemented. Do not create a
miscellaneous catch-all ticket merely to hold requirements that were not thoughtfully assigned.

Feature tickets should not independently claim ownership of the same implementation work. Context
overlap is acceptable and often necessary. Duplication of responsibility is not.

If multiple tickets depend on the same behavior, determine whether one ticket should establish it
and others depend on it, whether it belongs in a foundational ticket, whether the proposed tickets
should be merged, or whether the shared concern naturally belongs in each ticket's own
implementation. The implementer should be able to tell which ticket is responsible for making each
substantive change.

### 6. Open questions

Do not hide unresolved decisions by distributing them among feature tickets.

If an unresolved question affects only one ticket, include it in that ticket.

If an unresolved question affects the decomposition itself or materially changes several ticket
boundaries, do not guess. Report the blocking question instead of creating a decomposition that
depends on an arbitrary answer.

If the uncertainty can reasonably be resolved from the codebase, repository conventions, or
straightforward investigation, investigate it rather than escalating it.

### 7. Decomposition brief

After analysis (plan, codebase, candidate boundaries, and coverage) and before writing feature
documents, record a concise in-session decomposition brief covering:

* named capabilities;
* proposed tickets and what each owns;
* hard vs preferred dependencies;
* coverage of the plan, including cross-cutting concerns;
* blockers.

Write tickets from that brief. Do not commit the brief as a `docs/` artifact. The feature tickets
are the persistence artifact.

### 8. Create tickets

Create each feature ticket at the path implied by the invoking prompt and repository conventions.

Follow `plan-feature` for ticket document structure, omission rules, and implementation-proposal
style. Do not copy that heading template here. `plan-feature` owns how to write a single ticket;
this skill owns the ticket set, the decomposition brief, and when to add `Dependencies`.

Where meaningful dependencies exist, add a `Dependencies` section. Do not add that section when
the ticket has no meaningful dependencies.

For example:

```markdown
# FEAT-03: Use Saved Searches When Creating Reports

## Problem

...

## Desired Behavior

...

## Requirements

...

## Dependencies

- **FEAT-01: Support Creating Saved Searches**: Hard dependency. Reports require persisted
  saved-search definitions.

## Proposed Implementation

...

## Manual Verification

...
```

Each ticket should stand on its own sufficiently for implementation while retaining relevant
context from the larger plan. Include why the ticket exists, what behavior it owns, relevant
constraints, dependencies on other tickets, and its implementation scope.

Do not require the implementer to reread the PLAN merely to understand the ticket's requirements.
Do not duplicate the entire PLAN into every ticket.

The PLAN remains the definition of the larger initiative. The feature tickets describe the
implementable units that collectively realize it. Implementing all generated feature tickets
should satisfy the remaining implementation requirements of the PLAN.

## Completion Criteria

The decomposition is complete when these questions can be answered honestly:

**Completeness.** If every feature ticket were implemented, would the entire plan be implemented?

**Cohesion.** Does each ticket describe one coherent capability or responsibility, rather than
items connected only because they appear near each other in the PLAN?

**Independence.** Can tickets that do not have genuine dependencies be implemented independently?

**Verticality.** Do tickets represent behavior across whatever technical layers are necessary to
implement that behavior, rather than database / backend / frontend / test buckets?

**Ownership.** For every substantive requirement, is it clear which ticket owns its
implementation?

**Duplication.** Would two tickets independently implement the same substantive behavior?

**Size.** Is any ticket so large that it contains multiple independently meaningful capabilities,
or so small that it represents an implementation detail rather than a meaningful unit of work?

**Intermediate coherence.** After each ticket is implemented, does the repository remain in a
coherent state, rather than holding half a feature because the rest was assigned to another layer?

**Blockers.** Were questions that would change several ticket boundaries reported rather than
guessed?

## Output

Create the necessary feature documents. Do not implement any feature. Do not write a separate
always-kept handoff file. The feature tickets are the persistence artifact.

After creating the documents, provide a concise session report covering:

* **Goal** -- the plan being decomposed.
* **Current state** -- which feature documents were created and a one-sentence responsibility for
  each.
* **Verified facts** -- plan requirements assigned, already satisfied, or explicitly excluded;
  relevant codebase mapping.
* **Decisions** -- ticket boundaries; any foundational ticket and why; hard dependencies.
* **Remaining work** -- blocking questions that prevented complete decomposition.
* **Validation** -- that the completion questions were applied. Do not claim the tickets were
  implemented or verified.

Do not produce a lengthy restatement of the feature documents.
