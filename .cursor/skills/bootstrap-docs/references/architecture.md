# Architecture Documentation

Read this file when creating or updating architecture documentation because the survey found
enough evidence to describe the architecture.

Do not read `references/decision-records.md` from here unless a significant architectural decision
and its rationale are clearly established and need a record. Do not create an ADR directory as
scaffolding.

## What to document

Architecture documentation should help a human or agent understand:

* major components;
* responsibilities;
* dependency direction;
* important data flows;
* integration boundaries;
* important domain concepts;
* important sources of truth;
* major architectural constraints.

Do not merely reproduce the directory tree. Explain the conceptual structure that makes the
directory tree meaningful.

When the reason for an existing architecture is unknown, document what exists without fabricating
why.

## Domain and conceptual model

When the project contains stable domain concepts whose ownership is important to implementation,
consider documenting a lightweight conceptual model.

For example:

```markdown
## Organization

Represents a customer organization.

Owns:
- membership
- organization-level configuration

Does not own:
- authentication credentials
- billing-provider state

System of record:
- application database

Related external representations:
- identity-provider organization
- CRM account
```

Only document concepts that are sufficiently established. Do not create an elaborate domain model
for a project whose domain is trivial or not yet known.

The purpose is to make responsibility and conceptual ownership visible, not to produce exhaustive
UML.
