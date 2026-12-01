---
name: review-maintainability
description: >
  Independently reviews an implemented change or diff for readability, maintainability, and
  architectural fit. Use when reviewing those qualities of implemented work rather than
  implementing a ticket, planning a feature, diagnosing a bug, checking readiness, or doing
  implementation self-review.
---

# Review Maintainability

Independently review an implemented change for readability, maintainability, and architectural
fit. Identify problems that tests, linters, type checkers, and static-analysis metrics cannot
reliably detect.

This is a review skill, not an implementation skill. Run it after implementation, in a fresh
review context where practical. Do not treat it as `implement-ticket` self-review.

Correctness is necessary but not sufficient. The objective is not an abstract ideal. Determine
whether the change fits the existing system cleanly and leaves the repository understandable and
economical to change.

## Critical Constraints

- Do not modify implementation code.
- Do not expand the scope into unrelated cleanup.
- Do not redesign working areas of the repository without evidence that the implementation creates
  or exposes a concrete maintainability problem.
- Do not optimize for static-analysis metrics at the expense of clarity, or recommend metric-driven
  refactors unless a repository rule requires the threshold.
- Do not recommend abstractions for hypothetical future requirements.
- Do not assume duplication is inherently wrong.
- Do not assume fewer classes, fewer files, or fewer layers are inherently better.
- Do not assume more abstraction is inherently better.
- Do not treat personal stylistic preferences as maintainability findings.
- Do not review only the diff when repository-wide context is relevant.
- Do not silently accept the ticket's proposed architecture if repository evidence suggests a
  simpler or more consistent design.

## Inputs

The invoking prompt should provide:

* The implemented change or diff to review.
* Any ticket, plan, or additional context that should be considered.

Use all available context, including:

* the current implementation or diff;
* the ticket or plan describing the intended change;
* repository-level instructions such as `AGENTS.md` and applicable scoped rules;
* relevant architecture documentation, ADRs, and design documents;
* nearby implementation code;
* callers and consumers of changed APIs;
* existing abstractions representing related concepts;
* relevant tests;
* static-analysis results, if available.

Do not limit the review to files explicitly mentioned in the ticket or files changed by the
implementation.

Source and tests are authoritative for current behavior. ADRs and architecture docs are
authoritative for intended structure. More specific repository instructions take precedence over
generic preferences in this skill. Follow the target repository's documented tool conventions for
search and inspection.

## Workflow

### 1. Understand the intended change

Before evaluating maintainability, determine:

* what behavior was requested;
* what responsibilities were added or changed;
* what domain concepts are involved;
* what constraints or architectural decisions were specified;
* which parts of the repository should logically own the behavior.

Do not assume that the implementation structure is the correct decomposition of the problem.

### 2. Inspect the repository context

Search the repository for:

* related domain terminology;
* existing implementations of similar behavior;
* callers and consumers of changed components;
* interfaces implemented by changed classes;
* alternative implementations of those interfaces;
* existing utilities, primitives, policies, or services that overlap with newly introduced
  functionality;
* duplicated or parallel representations of the same concept;
* architecture documentation governing the affected area.

Before accepting a newly introduced abstraction, determine whether an existing abstraction already
owns the responsibility.

Before accepting duplicated logic, determine whether both occurrences represent the same
underlying concept.

The review must consider repository context rather than treating the diff as an isolated artifact.

### 3. Review at three levels

#### Level 1: Local readability

Inspect changed functions, methods, classes, and modules.

Look for:

* unclear or misleading names;
* unnecessarily complicated control flow;
* excessive nesting;
* functions with multiple unrelated responsibilities;
* unnecessary mutable state;
* surprising side effects;
* unclear error handling;
* unnecessary comments compensating for unclear code;
* missing comments where non-obvious constraints genuinely require explanation;
* duplicated local logic;
* code that is technically correct but unnecessarily difficult to understand;
* tests that obscure rather than clarify intended behavior.

Prefer clarity over cleverness.

Do not recommend splitting functions, introducing helpers, or adding abstractions merely to
satisfy arbitrary size or complexity thresholds.

#### Level 2: Component maintainability

Inspect surrounding modules, callers, and collaborators.

Evaluate:

* cohesion;
* responsibility ownership;
* coupling;
* duplication;
* API boundaries;
* change locality;
* unnecessary data transformations;
* pass-through layers;
* parallel abstractions;
* inappropriate knowledge of another component's internals.

Ask:

* Does this responsibility belong here?
* Does another component already own this concept?
* Did the implementation create a second representation of an existing concept?
* Could an existing primitive have been extended instead?
* Is knowledge duplicated across multiple callers?
* Does information pass through layers that add no policy, transformation, or meaningful
  abstraction?
* Would a future change to this concept require editing unnecessarily many places?

Pay particular attention to **change amplification**: knowledge of one domain rule or
implementation detail spreading across many components.

Treat a new component-level abstraction as having a maintenance cost. Prefer extending an existing
owner over adding a parallel concept.

Do not mechanically eliminate duplication. Two pieces of code that look similar may represent
different domain concepts and should sometimes remain separate. Recommend consolidation only when
repository evidence indicates that the duplicated behavior represents the same responsibility or
invariant.

If several components independently special-case the same condition, or multiple local fixes
indicate a missing shared concept, investigate whether the correct solution is a reusable
primitive, policy, domain operation, or existing abstraction.

#### Level 3: Architectural maintainability

Inspect the broader architectural implications of the change.

Evaluate:

* dependency direction;
* domain boundaries;
* ownership of state and behavior;
* cross-module dependencies;
* newly introduced architectural patterns;
* redundant layers;
* speculative extension points;
* cross-cutting mechanisms;
* consistency with ADRs and architecture documentation.

Look especially for implementations that are locally clean but globally awkward.

Examples include:

* duplicate services representing essentially the same responsibility;
* abstractions introduced for only hypothetical future requirements;
* controllers containing domain policy;
* persistence concerns leaking into domain logic;
* domain concepts represented differently in multiple layers without necessity;
* new framework patterns introduced when the repository already has an established approach;
* multiple components independently special-casing behavior that belongs in a shared primitive or
  policy.

Treat every significant new abstraction as having a maintenance cost. Examples include interfaces,
services, managers, factories, strategies, repositories, wrappers, adapters, DTOs, configuration
mechanisms, extension points, and architectural layers.

For each significant new abstraction, determine:

1. What concrete responsibility does it encapsulate?
2. What current complexity or duplication does it remove?
3. Does an existing abstraction already serve this purpose?
4. Does it simplify the current system, or merely relocate complexity?
5. Is it required by current requirements, or primarily justified by hypothetical future needs?

Prefer the least complex design that cleanly satisfies current requirements.

Do not recommend abstractions solely because they might become useful later.

Do not recommend removing an abstraction merely because it currently has one implementation when
it represents a meaningful architectural boundary or domain concept.

#### Architecture-sensitive changes

Call explicit attention to changes that:

* introduce a new architectural layer;
* introduce a new cross-module dependency;
* create a significant new public abstraction;
* introduce a new persistence pattern;
* change domain boundaries;
* introduce a new framework or library;
* create a new cross-cutting mechanism;
* change authentication or authorization architecture;
* substantially change data ownership;
* establish a pattern likely to be copied elsewhere.

Do not automatically reject these changes.

Identify them so that a human can intentionally evaluate the architectural decision.

### 4. Load specialized guidance when it applies

Read `references/metrics.md` when static-analysis results are available or the diff appears driven
by metric thresholds.

A naming-only or similarly local diff does not require extra reference files.

## Conditional References

- Read `references/metrics.md` when static-analysis results are available or the diff appears
  driven by metric thresholds.

## Completion Criteria

The review is complete when these questions can be answered honestly:

> Was the intended change understood, including requested behavior, responsibilities, and logical
> ownership?

> Was repository context inspected beyond the diff?

> Were local, component, and architectural levels applied?

> Are reported findings evidence-backed and actionable, rather than preference or metric chasing?

> Were architecture-sensitive changes identified so a human can evaluate them?

> Was missing context reported as uncertainty rather than guessed away?

## Output

### Findings

Report only findings that are concrete and actionable.

Do not report findings based primarily on personal preference.

Do not recommend replacing an established repository pattern merely because another design is also
reasonable.

A finding should be supported by at least one of:

* an existing repository convention;
* architecture documentation;
* an ADR or explicit project rule;
* concrete duplication;
* unnecessary coupling;
* misplaced responsibility;
* increased change amplification;
* unnecessary complexity;
* demonstrable inconsistency;
* a clear readability problem.

Prefer repository evidence over generic software-design advice.

For each finding include:

#### `<Short finding title>`

**Location:** Relevant file(s), class(es), function(s), or component(s).

**Problem:** Describe the maintainability or readability issue.

**Why it matters:** Explain the likely maintenance cost, architectural consequence, or source of
confusion.

**Repository evidence:** Identify the existing code, convention, abstraction, documentation, or
usage pattern supporting the finding.

**Recommended change:** Describe the smallest reasonable improvement. Do not implement it.

Distinguish significant maintainability problems from minor observations.

Do not manufacture findings merely to produce a non-empty review.

If the implementation is well structured, say so.

### Review Summary

Finish with a concise summary covering:

* whether significant maintainability concerns were found;
* the major areas examined;
* any architecture-sensitive changes requiring deliberate human review;
* any remaining uncertainty caused by missing context.

Do not assign a maintainability score.

Do not calculate an overall grade.

Do not declare the implementation "maintainable" merely because automated checks pass.
