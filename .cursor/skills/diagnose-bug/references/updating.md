# Updating Existing Bug Tickets

Read this file when the invoking prompt names an existing bug ticket to update.

Treat newly supplied diagnostic information as evidence to reconcile with the current ticket.
Incorporate the new evidence into the entire diagnosis, not only the sections that mention it.

1. Read the existing ticket.
2. Inspect the relevant current code.
3. Incorporate the new evidence.
4. For each active hypothesis, determine whether the new evidence supports it, weakens it,
   disproves it, or leaves it unresolved.
5. Remove disproven or irrelevant hypotheses.
6. Remove diagnostic steps that have already served their purpose.
7. Add or update remaining diagnostics only when meaningful uncertainty remains.
8. Establish the root cause if the evidence now supports it.
9. Add or update the proposed resolution if justified.
10. Rewrite the document as a current-state diagnosis rather than appending a diagnostic history.

Do not preserve a chronological record such as:

> First we thought X, then diagnostic A showed Y, then we considered Z...

Prefer:

> Evidence shows Y. The remaining plausible explanation is Z.

Historical diagnostic reasoning belongs in version-control history, not the current bug ticket.

Do not preserve obsolete sections.

Do not add sections such as:

* Diagnostic History;
* Previous Hypotheses;
* Earlier Findings;
* Changes Since Last Investigation.

Version control already provides that history.
