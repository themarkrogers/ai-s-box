---
name: diagnose-bug
description: >
  Investigates a reported bug and creates or updates a bug ticket with current diagnostic
  state. Use when diagnosing a bug or writing docs/BUG-XX rather than implementing a fix,
  planning a feature, refreshing a ticket after implementation, checking readiness, or
  reviewing maintainability.
---

# Diagnose Bug

Investigate a reported bug and create or update a bug ticket describing the current understanding,
evidence, active hypotheses, necessary diagnostics, established root cause when known, and proposed
remediation when justified.

Bug tickets describe **current diagnostic state and remaining work**. They are not chronological
debugging logs or records of every hypothesis previously considered.

This skill may inspect the codebase and reason about supplied diagnostic evidence. It does not
implement fixes or perform final bug verification. The bug ticket is the persistence artifact.

## Critical Constraints

- Do not modify production code.
- Do not implement the fix.
- Do not perform or claim verification. Tests are not human verification.
- Do not promote a hypothesis to established root cause merely because it fits the symptoms.
- Do not write chronological debug-log tickets or preserve diagnostic history in the ticket.
- Do not expand the investigation into unrelated refactoring, cleanup, or speculative
  architectural improvements. Adjacent defects may be mentioned when they materially affect the
  diagnosis or remediation.
- Do not guess the root cause or propose a fix when the evidence is insufficient.
- Do not treat correlation or repeated observations as causation without justification.

## Core Principle

Do not allow plausibility to become fact.

A technically convincing explanation is still a hypothesis until supported by evidence.

Maintain a clear distinction between:

**Observation**
: Something directly reported, reproduced, logged, measured, or visible in supplied diagnostic
  output.

**Inference**
: A conclusion logically supported by observations but not itself directly observed.

**Hypothesis**
: A plausible explanation that has not yet been established.

**Established Root Cause**
: An explanation supported strongly enough by the available evidence that additional diagnostic
  work is not reasonably necessary before planning remediation.

Do not reinterpret vague symptoms as more precise facts than the evidence supports.

For example:

> "Saving sometimes fails"

does not establish:

> "The database transaction intermittently fails."

The latter is a hypothesis until supported by evidence.

## Inputs

The invoking prompt should provide:

* The path of the bug document to create or update, typically `docs/BUG-XX_short-summary.md`.
* A description of the observed problem.
* Any available error messages, logs, stack traces, reproduction information, diagnostic output,
  or other evidence.
* Any additional files, constraints, or context that should be considered.

Also consider repository instructions such as `AGENTS.md` and any applicable scoped rules.

Source and tests are authoritative for current behavior. Logs, stack traces, and supplied
diagnostic output are authoritative for observed failure details. More specific repository
instructions take precedence over generic preferences in this skill. Follow the target
repository's documented tool conventions for search and inspection.

## Workflow

### 1. Understand the reported failure

Identify:

* the observed behavior;
* the expected behavior;
* when or under what conditions the failure occurs;
* what component or workflow appears to be involved;
* what evidence has already been supplied.

Preserve the distinction between what the reporter observed and what is inferred from those
observations.

The invoking user may provide a suspected cause or proposed fix. Treat it according to its
evidentiary status.

A user-provided statement such as:

> I think the cache is returning stale values.

is a hypothesis unless supporting evidence establishes it.

A user-provided statement such as:

> I logged the value before and after the cache call. It is current before the call and stale in
> the returned cache entry.

is evidence that should materially update the diagnosis.

Do not reject user hypotheses merely because they are unproven. Investigate them alongside other
plausible explanations. Do not automatically accept them as established facts.

### 2. Inspect the relevant execution path

Inspect enough of the codebase to understand the execution path involved in the failure.

Trace control flow and data flow from the reported symptom, stack trace, or failing workflow to
the code that actually runs. Search for the concepts and identifiers involved rather than treating
filenames as proof of involvement.

Prefer evidence from the actual implementation over assumptions based on common patterns.

Follow the path through the boundaries the evidence implicates -- for example, the resolved
implementation, data and API contracts, persistence, configuration, error handling, or an
external integration -- instead of scanning a generic inventory of artifact types.

Use existing tests to understand intended behavior, known edge cases, where behavior diverges, and
whether a suspected path is already covered. A passing suite is not absence of a bug. A failing
test is not proof of a particular root cause.

### 3. Build the evidence set

Record evidence that materially constrains the diagnosis.

Evidence may include:

* reproducible behavior;
* exact error messages;
* stack traces;
* logs;
* diagnostic command output;
* database state;
* API requests and responses;
* configuration values;
* code paths;
* test behavior;
* environmental differences;
* timing or ordering information.

Summarize evidence rather than dumping large volumes of raw output when only a portion is
diagnostically relevant.

Preserve exact identifiers, error messages, values, or excerpts when their exact form matters.

Do not treat absence of evidence as evidence of absence unless the diagnostic method establishes
that conclusion.

### 4. Identify active hypotheses

Develop one or more plausible explanations for the observed behavior when the root cause is not
yet established.

For each meaningful hypothesis, consider:

* what evidence supports it;
* what evidence contradicts it;
* what observations it predicts;
* how it differs from competing hypotheses.

Do not generate a large list of speculative possibilities merely because they are theoretically
possible.

Prefer a small set of hypotheses that are consistent with the actual evidence and architecture.

Rank diagnostic attention by plausibility and discriminatory value, but do not present an
unsupported hypothesis as established fact.

### 5. Choose discriminating diagnostics

When additional evidence is necessary, recommend diagnostics that distinguish between active
hypotheses or establish an important missing fact.

Prefer diagnostics with high information value.

A useful diagnostic should answer a specific question such as:

* Does execution reach this branch?
* What value is present at this boundary?
* Which implementation is actually being resolved?
* Is the malformed value introduced before or after serialization?
* Does the failure occur before or after the transaction commits?
* Is the problem specific to one environment?
* Does the external service return the unexpected value, or does local transformation introduce
  it?

Avoid broad diagnostics such as:

> Add more logging everywhere.

Prefer:

> Log the value of `patientId` immediately before `CreateBundle()` and immediately after
> deserialization to determine which side of that boundary introduces the malformed value.

When multiple hypotheses are plausible, choose diagnostics that can distinguish among them.

For example, if:

* H1 predicts `value` is already invalid when received;
* H2 predicts local transformation corrupts `value`;

then inspecting `value` immediately before and after the transformation is more useful than adding
unrelated logging elsewhere.

Prefer a small number of targeted diagnostics over a large diagnostic checklist.

Sequence diagnostics when the result of one determines whether another is necessary.

### 6. Conclude from the evidence

If the evidence adequately explains the observed failure, the relevant execution path, and --
where important -- why the failure occurs under the reported conditions, establish the root cause
and propose remediation. Otherwise recommend the next diagnostics and say so in the ticket rather
than guessing.

The root cause should identify the underlying defect rather than merely restating the immediate
error.

For example:

Weak:

> `NullReferenceException` occurs because `patient` is null.

Stronger:

> `PatientRepository.GetByExternalId()` returns `null` when no mapping exists, but
> `ImportService.ProcessPatient()` assumes the mapping always exists and dereferences the result
> before the existing "unmapped patient" handling is reached.

Do not require absolute certainty when the evidence is already sufficient for responsible
remediation. Do not continue inventing diagnostics merely because additional evidence could
theoretically be collected.

Propose a fix only when the current evidence supports doing so. The remediation should address the
established root cause rather than merely suppressing the symptom.

When multiple remediations would fix the defect, prefer the maintainable shape: clear ownership,
reuse of existing patterns, and a small reusable primitive when that is the durable fix -- not a
symptom-local special-case that leaves the design worse. Prefer a slightly larger maintainable fix
over a smaller brittle patch when both address the root cause. Speculative abstractions for
hypothetical future needs remain forbidden. Maintainability applies to the remediation itself, not
to opportunistic cleanup outside the defect.

When shaping remediation recommendations, use this priority:

1. Fix the defect and preserve required behavior.
2. Maximize maintainability and readability of the fix.
3. Only then optimize for incidental preferences.

Static maintainability metrics (e.g., cyclomatic complexity, Sonar-style scores) may inform human
review but must not drive the remediation. Do not recommend breaking up cohesive logic solely to
appease a metric.

For each affected file or component, explain:

* why it is affected;
* what should change;
* important interactions or constraints;
* relevant error or edge-case behavior.

If the root cause is not yet established, avoid presenting speculative fixes as recommendations.
When useful, a hypothesis may include a likely remediation **conditional on that hypothesis being
confirmed**, but clearly label it as conditional.

If diagnosis reveals that the apparent local bug is actually caused by a broader architectural
issue, document that conclusion when supported by evidence.

Describe the observable outcomes a human should verify after remediation. These are **manual
verification criteria**, not instructions for the LLM to perform verification.

Where relevant, include:

* reproduction of the original failing scenario;
* expected successful behavior;
* expected error behavior;
* important boundary conditions;
* nearby existing behavior that should remain unchanged.

### 7. Load specialized guidance when it applies

Read `references/updating.md` when the invoking prompt names an existing bug ticket to update.

A first diagnosis that creates a new ticket does not require extra reference files.

## Bug Document Structure

Use the following structure where applicable.

Sections that genuinely do not apply may be omitted. Do not create empty or ceremonial sections.

```markdown
# BUG-XX: Short Summary

## Observed Behavior

Describe what has actually been observed.

Include relevant reproduction conditions when known.

## Expected Behavior

Describe what should happen instead.

## Evidence

- Relevant observed fact.
- Relevant log or error.
- Relevant codebase finding.

## Active Hypotheses

### H1: Short hypothesis

**Supporting evidence**
- ...

**Contradicting evidence**
- ...

**Diagnostic**
- Targeted step that would confirm, weaken, or disprove this hypothesis.

### H2: Short hypothesis

...

## Next Diagnostic Steps

1. Perform the highest-value diagnostic.
2. Perform this diagnostic only if the previous result leaves the corresponding uncertainty unresolved.

## Established Root Cause

Describe the root cause once supported by the evidence.

Omit this section while the root cause remains unknown.

## Proposed Resolution

Describe the remediation once justified by the established diagnosis.

### `path/to/file.ext`

Explain why this file is affected and what should change.

## Manual Verification

- Reproduce the original scenario.
- Describe the expected observable result.
```

The exact organization may vary when another structure communicates the diagnostic state more
clearly.

## Diagnostic States

A bug ticket will commonly be in one of three states.

### Investigating

The root cause is unknown.

The document should emphasize:

* evidence;
* active hypotheses;
* discriminating diagnostics.

A proposed resolution generally should not be presented as established work yet.

### Root Cause Established

The evidence sufficiently identifies the defect.

The document should emphasize:

* evidence supporting the conclusion;
* established root cause;
* proposed remediation.

Remove obsolete hypotheses and diagnostics.

### Remediation Planned

The root cause is established and the necessary implementation changes are sufficiently
understood.

The document should emphasize:

* established root cause;
* remaining implementation work;
* manual verification criteria.

Diagnostic sections that are no longer useful should be removed.

Do not preserve sections merely because earlier versions of the ticket contained them. Obsolete
hypotheses and spent diagnostics are removed, not kept as history.

## Conditional References

- Read `references/updating.md` when the invoking prompt names an existing bug ticket to update.

## Completion Criteria

The diagnosis is complete when these questions can be answered honestly:

> Were observed behavior and expected behavior distinguished from inference?

> Was the relevant execution path inspected, rather than inferred from filenames?

> Does the ticket separate what is known from what is suspected?

> Would the next diagnostic distinguish the remaining hypotheses, or is the root cause
> established?

> If a fix is proposed, does it address the established defect in a maintainable way?

> Does the document describe current diagnostic state and remaining work, rather than a
> chronological log?

## Output

Create or update the bug document at the path specified by the invoking prompt.

If additional diagnostics are required, make the next diagnostic steps concrete and targeted.

If the root cause is established, make that conclusion explicit and describe the proposed
remediation.

If the evidence is insufficient to determine the root cause, say so in the ticket rather than
guessing.

Do not implement the fix.

Do not perform final bug verification.

Do not modify unrelated files.
