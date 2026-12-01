# AGENTS.md Topic Playbooks

Read this file when writing `AGENTS.md` after the survey has started.

Use these playbooks only for topics the survey actually supports. Do not invent ownership,
sources of truth, invariants, abstraction philosophy, or maintainability rules. Phrase every rule
in terms of the actual repository.

## Architectural boundaries

When the repository provides sufficient evidence, document important dependency and ownership
rules explicitly.

For example:

```markdown
## Architecture

Dependency direction:

`API -> Application -> Domain`

`Infrastructure` implements interfaces owned by the inner layers.

The Domain layer must not depend on API or Infrastructure.

Business rules belong in Domain or Application according to the responsibility documented in
`docs/architecture/README.md`.
```

This is only an example. Do not impose layered architecture on a repository that does not use it.

Prefer concrete repository-specific rules such as:

> Feature modules may communicate through their public exports but must not import another
> feature's internal modules.

over vague guidance such as:

> Maintain loose coupling.

Where an architectural rule is machine-enforced, identify the relevant check or command when
useful.

## Responsibility ownership

Document ownership when it is both important and supported by evidence.

For example:

```markdown
## Responsibility ownership

- Authentication identities are owned by the identity integration layer.
- Application users and organization membership are owned by the application database.
- API controllers translate HTTP concerns and delegate business behavior.
- Persistence implementations live under `Infrastructure`; domain logic must not depend on them.
```

The goal is to help an agent answer:

> Where does this behavior belong?

Do not attempt to catalog every class or function. Focus on boundaries where misunderstanding
ownership would likely produce duplicate concepts, inappropriate dependencies, or cross-layer
leakage.

## Sources of truth

Identify authoritative representations when they matter to safe modification. Examples may include
OpenAPI specifications, database migration definitions, domain models, generated clients,
configuration schemas, protocol definitions, infrastructure definitions, external identity
systems, and canonical registries.

Prefer:

> API schemas live under `src/contracts/`; treat them as the source of truth for external request
> and response shapes.

over:

> The `FooRequest` object has properties X, Y, and Z...

when those details are already maintained authoritatively elsewhere.

Where multiple representations intentionally exist, explain which one is authoritative and which
are derived.

## Invariants and non-obvious constraints

Document important constraints that agents could otherwise violate while making a locally
reasonable change. Examples include compatibility requirements, transaction boundaries, ordering
requirements, security boundaries, data ownership rules, required idempotency, generated-code
boundaries, synchronization relationships, persistence invariants, and external integration
assumptions.

Prefer concrete statements:

> Persist the database record before publishing its corresponding event because consumers may
> immediately query the record.

over:

> Be careful about event ordering.

Only document invariants that are supported by evidence.

## Maintainability guidance

Do not fill `AGENTS.md` with generic clean-code advice. Document project-specific guidance that
helps agents preserve the repository's conceptual integrity.

When supported by the repository, guidance may include:

* prefer extending an established abstraction over creating a parallel abstraction for the same
  responsibility;
* search for existing implementations of a domain concept before introducing a new representation;
* keep behavior with the component that owns the relevant responsibility;
* preserve established dependency direction;
* avoid bypassing public module boundaries;
* avoid duplicating domain rules across callers;
* avoid introducing a new architectural pattern when the repository already has an established one;
* treat significant new cross-module dependencies or architectural layers as deliberate design
  decisions rather than incidental implementation details.

Prefer:

> Authorization policy is centralized under `src/auth/policies/`. Extend an existing policy or add
> a policy there rather than performing role checks directly in controllers.

over:

> Avoid duplication and use good abstractions.

## Abstraction guidance

Where the repository has a clear philosophy about abstractions, document it.

For example:

> Before introducing another `*Service`, inspect the existing application services and domain
> operations. Services in this repository represent application use cases, not generic collections
> of helper methods.

or:

> Interfaces are used at external-system boundaries. Do not introduce interfaces for ordinary
> internal classes solely to permit mocking.

Do not invent an abstraction philosophy when the repository does not provide evidence for one.
Avoid generic rules such as "always prefer composition over inheritance" unless the repository
explicitly establishes such a convention.

## Change amplification

Where a domain rule or system concept has an established owner, tell agents to modify that owner
rather than reproduce the rule at each consumer.

For example:

> Subscription eligibility is owned by `SubscriptionPolicy`. Consumers should ask the policy
> rather than independently reproducing eligibility conditions.

This type of guidance is especially valuable because duplicated knowledge may remain locally
readable and pass all automated quality checks while making future changes unnecessarily expensive.

Do not create a generic "DRY at all costs" rule. Similar-looking code may represent different
responsibilities.

## Investigating surprising code

Include guidance telling agents not to casually "clean up" non-obvious code.

For example:

```markdown
## Before simplifying surprising code

When existing code appears unnecessarily complicated, inconsistent, or unusual:

1. inspect callers, tests, and adjacent implementations;
2. check relevant architecture or reference documentation;
3. inspect relevant Git history when the reason remains unclear;
4. look for compatibility, migration, integration, or historical constraints.

Do not simplify surprising code merely because a locally cleaner implementation exists.
```

This guidance is broadly useful, but adapt or omit references to tools such as Git when they are
not available or relevant to the repository.

## Architecture-sensitive changes

When appropriate for the repository, identify categories of changes that deserve deliberate
architectural consideration. These may include:

* introducing a new architectural layer;
* introducing a new cross-module dependency;
* introducing a significant public abstraction;
* changing persistence patterns;
* changing domain ownership;
* introducing a new framework or major dependency;
* introducing a cross-cutting mechanism;
* changing authentication or authorization architecture;
* changing data ownership;
* establishing a new pattern likely to be copied elsewhere.

Do not prohibit these changes unless repository policy prohibits them. The purpose is to prevent
an agent from treating a consequential architectural decision as an incidental implementation
detail.

Where the repository has an ADR or design-review process, point agents toward it.
