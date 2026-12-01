---
name: readiness-check
description: >
  Evaluates whether a feature ticket or plan document is ready for implementation.
  Use when checking a docs/FEAT-XX, PLAN, or other plan document for blocking gaps
  before implementation.
---

# Readiness Check

Evaluate whether a feature or plan document is a sufficient basis for implementation. This skill
does not implement the feature, modify the planning document, or verify an implementation.

## Critical Constraints

- Do not implement the feature.
- Do not modify any files, including the planning document.
- Do not execute the feature's manual verification.
- Do not invent answers to blocking questions merely to produce READY.
- Do not expand the requested scope or introduce speculative future requirements.
- Do not confuse disagreement with a viable approach with lack of readiness.
- Do not manufacture blocking questions from ordinary implementation details.
- Do not treat missing maintainability metrics or scorecards as blocking.
- Be skeptical, not pedantic. Look for hidden decisions, but do not optimize for finding problems.
  A check that always produces questions is not useful.

## Inputs

The invoking prompt should provide:

* The path of the feature or plan document to review.
* Any additional files, requirements, clarifications, or context that should be considered.

Also consider repository instructions such as `AGENTS.md` and any applicable scoped rules.

## Goal

Decide whether a competent engineer can implement the documented work using the document,
repository instructions, current codebase, and ordinary engineering judgment **without inventing
product requirements or resolving significant unstated architectural decisions**.

A competent engineer retains ordinary discretion. Do not attempt to eliminate every implementation
decision.

## Process

### 1. Read the Document as a Whole

Understand the problem, desired behavior, requirements, scope, constraints, assumptions, open
questions, and proposed implementation. Do not evaluate sentences in isolation.

FEAT ticket shape is defined by `plan-feature`. Do not clone that heading template here. For PLAN
or other plan documents, read the analogous content even if the headings differ. Missing headings
are not automatically blocking when the analogous content is present.

### 2. Inspect the Relevant Codebase

Validate current-behavior claims and proposed ownership against source and tests. Those are
authoritative for what the system does now. Verify that named files, symbols, APIs, and abstractions
still exist and mean what the document assumes.

Inspect enough surrounding code to judge coherence. Stop short of a general code review.

Do not assume the document is still accurate because it was accurate when written.

Prefer resolving uncertainty through repository inspection over asking the user questions the
codebase can answer. Prefer established conventions over requiring explicit specification of
ordinary implementation details.

### 3. Evaluate Readiness

Check the following once. Do not invent additional requirements merely because they might be
desirable. Do not require unnecessary precision when existing behavior or conventions already
answer the question.

* **Problem, behavior, and scope.** These are clear enough that two reasonable readings would not
  produce meaningfully different outcomes. Important out-of-scope behavior is identifiable when
  the document states it.
* **Requirements.** Internally consistent, consistent with desired behavior, concrete enough to
  guide implementation, and distinguishable from assumptions and implementation suggestions. Watch
  for requirements that silently depend on undefined behavior, contradictions within the document,
  and contradictions with the current codebase.
* **Unknowns.** Look for assumptions presented as facts. Resolve significant uncertainty through
  the document, repository instructions, the current codebase, established conventions, or ordinary
  judgment. If so, it is generally not blocking. It may block when different reasonable answers
  would change behavior, architecture, data representation, compatibility, security, or scope --
  including unresolved product or architectural decisions, unstated material assumptions, missing
  information that would force guessing, or scope boundaries unclear enough to change the work.
* **Proposed implementation.** Viable in the current system and actually satisfies the stated
  requirements. Look for overlooked participants, stale or misunderstood ownership, control- or
  data-flow errors, conflicts with architectural boundaries, and changes that indicate the problem
  was misunderstood.

  When judging that proposal, prefer functionality, then maintainability/readability, then
  incidental preferences. Flag plans that mandate unnecessary layers, duplication, or metric-driven
  churn (e.g., splitting cohesive logic solely to reduce cyclomatic complexity) that an implementer
  cannot responsibly avoid -- those are blocking. Note mild special-cases as non-blocking
  observations. Do not fail for missing metric scorecards. Static maintainability metrics are not
  readiness criteria. Do not reject a viable approach because another could also work. The question
  is whether the proposal is viable and sufficiently specified, not whether it is the only possible
  or theoretically optimal design.
* **Manual verification.** If present, criteria match important behavior. Flag omission only when
  an important requirement would be hard to evaluate after implementation. Do not execute them.
  Do not require exhaustive test cases.

### 4. Readiness Brief

Before writing the verdict, record a concise in-session brief. Do not commit it as a `docs/`
artifact.

* verified facts vs document claims;
* named files, symbols, APIs, and current-behavior claims checked;
* candidate issues;
* blocking vs non-blocking classification.

Mark hypotheses separately from verified facts. Write READY or NOT READY from this brief.

### 5. Classify

An issue is **blocking** when implementation would require the engineer to make a material decision
that should instead be established before implementation.

Examples include:

* ambiguous externally observable behavior;
* contradictory requirements;
* unresolved security or authorization behavior;
* multiple plausible data models with materially different consequences;
* uncertainty about which system owns a responsibility;
* a proposed approach that conflicts with the actual architecture;
* missing information that changes the scope of the feature.

An issue is **non-blocking** when it can reasonably be resolved during implementation through
existing conventions or ordinary engineering judgment.

Examples include:

* local variable names;
* exact private helper decomposition;
* minor refactoring choices;
* placement of small implementation details when project conventions are clear;
* equivalent library or language constructs;
* incidental formatting;
* other decisions that do not materially affect behavior, architecture, compatibility, security,
  or scope;
* a proposed approach that works but encourages mild duplication or a local special-case that an
  implementer can responsibly replace with a small reusable primitive using ordinary judgment.

Do not manufacture blocking questions from non-blocking implementation details.

## Completion

The document is ready when:

* the problem and desired behavior are sufficiently clear;
* requirements do not contain material contradictions or ambiguities;
* significant assumptions are identified or can be resolved from existing context;
* no unresolved question requires inventing product behavior;
* no unresolved architectural decision materially changes the solution;
* the proposed implementation is compatible with the current codebase;
* the remaining decisions fall within ordinary engineering judgment.

Readiness does not require every implementation detail, every edge case already established by
existing behavior, elimination of all uncertainty, exhaustive test plans, or certainty that the
proposed implementation is the best possible one. The standard is implementation readiness, not
specification perfection.

## Output

Return one of the following conclusions.

### Ready

Use when there are no blocking issues.

State clearly that the document is ready for implementation.

Briefly mention any important non-blocking observations only when they would materially help the
implementer. Do not create commentary merely to fill the response.

Example:

```text
READY

`docs/FEAT-01_short-summary.md` is ready for implementation.

No unresolved product or architectural decisions require clarification before implementation.
```

### Not Ready

Use when one or more blocking issues remain.

State clearly that the document is not ready and list the blocking issues.

For each blocking issue, explain:

* what is unresolved or contradictory;
* why it matters to implementation;
* what decision or information is needed.

When useful, mention the relevant files, symbols, requirements, or sections that exposed the issue.

Example:

```text
NOT READY

1. Session expiration behavior is ambiguous.

   The document requires sessions to expire after 30 minutes but does not
   establish whether this means 30 minutes after authentication or 30
   minutes of inactivity.

   These behaviors require different implementations and produce
   different user-visible behavior.

   Needed: Decide whether the timeout is absolute or inactivity-based.

2. The proposed implementation assumes `SessionService` owns refresh-token
   rotation, but the current implementation performs rotation in
   `TokenService`.

   Needed: Either update the proposed implementation to use the existing
   ownership boundary or explicitly decide to move that responsibility.
```

Do not rewrite the planning document as part of the readiness check. The invoking user can provide
clarifications and use the appropriate planning skill to incorporate them.
