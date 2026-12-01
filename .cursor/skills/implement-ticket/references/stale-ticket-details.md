# Stale Ticket Details

A ticket may reference renamed files, moved symbols, refactored abstractions, or implementation
details that have since changed.

Do not stop merely because such details are stale.

Resolve straightforward drift from the current codebase and continue when the intended change
remains clear.

For example, if a ticket says:

> Update `OldPatientService.GetPatient()`.

and the codebase has straightforwardly renamed that service to `PatientService`, use the current
implementation.

However, if `OldPatientService` was replaced by an architecture in which responsibility is split
between several services and choosing where the feature belongs is a significant design decision,
do not arbitrarily choose one.

Distinguish **mechanical drift** from **semantic drift**.

## Mechanical Drift

Examples:

* renamed symbol;
* moved file;
* equivalent helper extracted;
* changed test location;
* straightforward signature change.

Adapt and continue.

## Semantic Drift

Examples:

* changed architectural ownership;
* changed public contract;
* changed data model;
* changed security model;
* removed capability on which the plan depends;
* new behavior that conflicts with a requirement.

Evaluate whether ordinary engineering judgment is sufficient.

If not, report a blocker.
