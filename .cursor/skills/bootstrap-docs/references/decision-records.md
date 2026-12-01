# Decision Records

Read this file when a significant architectural decision and its rationale are clearly established
and need a record. Do not read it merely to create an ADR directory, and do not introduce ADR
machinery by default.

## Use the repository's existing mechanism

When a significant architectural decision and its rationale are clearly established, preserve that
rationale using the repository's existing decision-record mechanism.

## When an ADR may be appropriate

If the repository has no such mechanism, an ADR may be appropriate when:

* the decision has meaningful alternatives;
* future maintainers could reasonably question why the current design exists;
* changing the decision would have broad consequences;
* the rationale is known rather than inferred.

Do not create ADRs merely to populate an ADR directory. Do not create retrospective ADRs whose
rationale would have to be invented.

When the reason for an existing architecture is unknown, document what exists without fabricating
why.
