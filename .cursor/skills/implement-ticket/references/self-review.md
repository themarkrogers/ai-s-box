# Implementation Self-Review

Before declaring the implementation complete, review the changes just made in repository context.

This is an implementation self-review intended to catch obvious maintainability problems before
handing the change to independent review. It is not a substitute for a dedicated
`review-maintainability` workflow when one is part of the development process.

Do not treat static complexity or maintainability metrics as acceptance criteria for this review.

## New Abstractions

If the implementation introduced a significant new abstraction, confirm:

1. What concrete responsibility does it encapsulate?
2. What present complexity, duplication, or architectural boundary justifies it?
3. Whether an existing abstraction already serves that purpose.
4. Whether it simplifies the current system rather than merely relocating complexity.
5. Whether it is required by current requirements rather than hypothetical future needs.

## Three Levels

### Local

Inspect changed functions, classes, and modules for:

* unclear naming;
* unnecessarily complicated control flow;
* excessive nesting;
* unrelated responsibilities;
* surprising side effects;
* unnecessary mutable state;
* duplicated local logic;
* unclear error handling;
* comments compensating for unnecessarily obscure code.

Prefer clarity over cleverness.

### Component

Inspect nearby callers, collaborators, and abstractions for:

* duplicate or near-duplicate concepts;
* responsibilities placed in the wrong component;
* brittle special-cases;
* unnecessary coupling;
* unnecessary transformations;
* pass-through layers that add no meaningful policy or abstraction;
* knowledge of one rule unnecessarily spread across multiple components;
* missed opportunities to extend an established primitive or abstraction.

Ask:

> If this concept changes again, how many places would need to change, and is that number inherent
> to the requirement or caused by this implementation?

### Architecture

Consider whether the change:

* violates established dependency direction;
* introduces a parallel architectural pattern;
* changes responsibility ownership;
* creates unnecessary layers or extension points;
* introduces a significant cross-module dependency;
* leaks persistence, transport, framework, or infrastructure concerns across established
  boundaries;
* establishes a new pattern likely to be copied elsewhere.

Do not redesign the architecture during this review.

If a small in-scope adjustment would improve maintainability without changing required behavior or
expanding into unrelated redesign, make that adjustment before finishing.

If resolving a discovered concern would require a significant architectural decision outside the
authority of the ticket, report it rather than silently redesigning the system.

Do not manufacture improvements merely because this review step exists. A clean implementation may
require no additional changes.

## Architecture-Sensitive Decisions

Before finishing, identify whether the implementation:

* introduced a new architectural layer;
* introduced a new cross-module dependency;
* created a significant new public abstraction;
* introduced a new persistence pattern;
* changed a domain boundary;
* introduced a new framework or library;
* created a new cross-cutting mechanism;
* changed authentication or authorization architecture;
* substantially changed data ownership;
* established a new pattern likely to be copied elsewhere.

These changes are not automatically wrong.

If such a decision was explicitly required by the ticket or clearly established by repository
architecture, proceed and mention the important decision in the final summary.

If such a decision was necessary but not actually resolved by the ticket, repository instructions,
or existing architecture, treat it as a potential blocker rather than silently assuming
architectural authority.

## Relationship to Maintainability Review

This skill is responsible for producing a maintainable implementation and performing a reasonable
self-review before completion.

It is not responsible for providing independent architectural approval of its own work.

When the development workflow includes `review-maintainability`, that workflow should run after
implementation in a fresh review context where practical.

The independent reviewer should be free to inspect the repository beyond the changed files and
challenge:

* responsibility placement;
* abstraction choices;
* conceptual duplication;
* coupling;
* change amplification;
* architectural fit.

Do not attempt to preempt that review by adding speculative abstractions or broad refactors.

The objective during implementation is to make the best repository-informed engineering decision
available within the authority of the ticket, then leave the resulting change in a form that can be
independently evaluated.
