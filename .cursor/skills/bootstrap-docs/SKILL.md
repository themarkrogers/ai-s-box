---
name: bootstrap-docs
description: >
  Establish baseline documentation and documentation tooling after a project's initial code
  skeleton exists. Use when creating or completing README.md, AGENTS.md, docs structure,
  Makefile conventions, and evidenced architecture docs for a new repository. The README is a
  front door, not a manual. Do not use for later supplementary documentation (document-project)
  or for diagram-only work (generate-diagrams).
---

# Bootstrap Project Documentation

Establish the baseline documentation and documentation tooling for a new project after its initial
code skeleton exists.

This skill documents the project that actually exists. It does not invent planned architecture,
commands, workflows, capabilities, conventions, or maintainability rules merely to make the
documentation look complete.

A major purpose of the bootstrap is to externalize durable repository knowledge so that humans and
coding agents do not have to repeatedly rediscover architectural intent from implementation details.

## Critical Constraints

- Document the repository that exists. Do not invent capabilities, commands, architectural
  components or principles, responsibility ownership, sources of truth, invariants, conventions, or
  the rationale behind existing decisions.
- Do not treat one occurrence of a pattern as a repository-wide convention without corroborating
  evidence.
- Do not overwrite useful existing documentation without incorporating it.
- Do not create empty documentation scaffolds or force every Diátaxis quadrant to exist.
- Do not turn `README.md` into exhaustive reference documentation. The README answers what the
  project is and what the reader gets before implementation detail. It does not carry reference
  catalogs, benchmarks, or promotional comparison. Do not turn `AGENTS.md` into a second README,
  a generic software-engineering handbook, or a copy of the architecture document. Do not encode
  volatile implementation details in `AGENTS.md` when an authoritative source already exists. Do
  not put decorative images in `AGENTS.md`.
- Do not hand-maintain generated diagram artifacts when they can be generated from source. Do not
  add PlantUML diagrams without a reproducible generation command.
- Do not create ADRs merely to populate an ADR directory, and do not invent retrospective ADR
  rationale.
- Do not perform unrelated application refactoring while bootstrapping documentation. Do not
  "clean up" surprising application code merely because documentation work exposed it.

## Inputs

The invoking prompt may name the target repository, existing documents to preserve, or other
constraints. Otherwise inspect the repository as a whole.

Also consider repository instructions such as `AGENTS.md` and any applicable scoped rules in the
target repository. More specific repository instructions take precedence over generic preferences
in this skill.

## Goal

A completed bootstrap should leave the repository with:

* a useful front-door `README.md` for humans;
* a useful `AGENTS.md` for coding agents;
* an appropriate `docs/` structure;
* a `Makefile`, or compatible additions to the existing `Makefile`;
* a canonical `make diagrams` command when generated diagrams are present;
* an initial architecture description when the repository contains enough evidence to support one;
* documentation that points readers toward deeper material instead of duplicating it everywhere;
* durable architectural and maintainability knowledge documented at the appropriate level when
  repository evidence supports it.

Do not create documentation merely to fill a template.

## Workflow

### 1. Survey

Inspect the repository before writing anything. Organize the inspection as retrieval, not as a
generic inventory of every file type.

Use these retrieval paths:

* **Current behavior** -- source and tests are authoritative. Inspect application and CLI entry
  points, public APIs, deployment and container configuration, configuration examples,
  module/project references, and code-generation configuration.
* **Supported commands** -- manifests, the `Makefile`, CI, and lint/format/static-analysis
  configuration. Include architecture-test commands when they exist.
* **Existing docs and rationale** -- `README.md`, `AGENTS.md`, `docs/`, ADRs or other decision
  records, and existing PlantUML or Mermaid diagrams. Use them to understand what is already
  documented and why a structure exists, not to invent a structure the code does not have.
* **Invariants and surprising structure** -- comments and docstrings that describe constraints,
  tests that protect an invariant, architecture tests, lint or project-structure rules, and
  relevant version-control history when it is available.

Answer these questions from that evidence before writing:

1. In one sentence, what is this project?
2. What can a user accomplish with it?
3. Who are its primary users?
4. What are the principal developer workflows?
5. What are the major architectural components?
6. What commands are actually supported?
7. What knowledge would a coding agent need before safely modifying the repository?
8. What architectural boundaries and dependency directions are evident?
9. Which components appear to own important responsibilities or domain concepts?
10. What files, schemas, models, configuration, or generated artifacts act as authoritative sources
    of truth?
11. What important invariants or compatibility constraints are evident?
12. What established implementation patterns should new work normally follow?
13. What patterns or dependencies are deliberately prevented by architecture tests, lint rules,
    project structure, or repository instructions?
14. What non-obvious code or structure appears intentional and should not be casually simplified?

Do not infer architectural rules merely from one occurrence of a pattern. Look for corroborating
evidence such as:

* repeated repository structure;
* dependency direction;
* multiple implementations following the same pattern;
* architecture tests;
* ADRs;
* explicit documentation;
* comments explaining constraints;
* public interfaces;
* code-generation boundaries;
* tests protecting an invariant;
* explicit user-provided architectural direction.

When existing code appears unnecessarily complicated, inconsistent, or surprising, investigate
before documenting it as a pattern or simplifying it as part of documentation work. When useful
and available, inspect relevant version-control history to determine whether surprising code
reflects compatibility requirements, previous defects, deliberate architectural decisions,
integration constraints, migrations, or temporary historical artifacts.

Do not assume unusual code is either correct or accidental merely from appearance.

Prefer evidence from the repository over inference. If an important fact cannot be determined,
either omit it or mark it clearly as unresolved. Do not fabricate an answer.

### 2. Choose structure

Use Diátaxis as the conceptual model for human-facing documentation:

* **Tutorials** -- learning-oriented material that walks a reader through a controlled experience.
* **How-to guides** -- goal-oriented instructions. Prefer these close to the implementation when
  the project uses literate-programming-style documentation.
* **Reference** -- precise descriptions of commands, configuration, APIs, schemas, indices, and
  glossaries.
* **Explanation** -- conceptual and architectural material explaining why the system is shaped as
  it is.

Treat the root `README.md` as the project's front-door overview rather than as a fifth Diátaxis
quadrant.

Do not create directories or placeholder documents for categories that have no useful content.

A typical repository may resemble:

```text
.
├── AGENTS.md
├── README.md
├── Makefile
└── docs/
    ├── architecture/
    │   ├── README.md
    │   └── diagrams/
    │       ├── context.puml
    │       └── container.puml
    ├── adr/
    ├── tutorials/
    └── reference/
```

This is an example, not a required scaffold. Adapt the structure to the repository.

Place durable knowledge at the correct level. Do not put every architectural detail into
`AGENTS.md`. Use:

* `AGENTS.md` for concise operational rules agents need while modifying the repository;
* architecture documentation for how components, responsibilities, dependencies, and data flows
  fit together;
* ADRs or the repository's existing decision-record mechanism for significant decisions and their
  rationale;
* reference documentation for precise schemas, configuration, commands, and APIs;
* source code or generated specifications as the source of truth when they already authoritatively
  describe a detail.

Prefer `AGENTS.md` → authoritative architecture document → implementation over duplicating the
same detailed architectural explanation in multiple places.

Do not introduce ADR machinery solely because this skill prefers ADRs. Use an existing
decision-record convention when present. If none exists, create one only when there are actual
significant architectural decisions worth recording and sufficient evidence exists to describe
them accurately.

### 3. Write README.md

`README.md` is the project's front door for humans. It is not a manual.

Read `references/readme.md` while writing it, and before treating the README as finished. That
playbook holds figures, exclusions, voice, and length. The inline order below is the order to use.
Do not put a multi-paragraph lead, then Getting Started, then How It Works, ahead of a worked
example.

From the first screen, before badges, install steps, architecture, or benchmarks, a newcomer can
answer the front-door test:

* What is this?
* Why might I care, and who is it for?
* What do I give it, and what do I get back?

Prefer this order. Omit a part the repository cannot support rather than inventing it. Only
include sections the project justifies.

```markdown
# Project Name

One-sentence definition that names the thing and the outcome.

A few "you are here if..." situations, when the repository supports them.

## Example

Input, then the observable output, with the result stated in prose.
When the result is visible, the figure is that output.

## Run it

The shortest real path that runs the example.

## How it works

A short orientation that links to architecture or explanation for the mechanism.

## Documentation

Links to pages that exist.

## License

When a license exists.
```

Commands and paths must be ones the repository actually has.

### 4. Write AGENTS.md

`AGENTS.md` is operational documentation for coding agents working in the repository. It is not a
second README. Write it for an agent that has access to the repository but lacks project-specific
context.

Its purpose is not only to explain how to build and test the repository. It should externalize the
durable project-specific knowledge an agent needs to make changes without unnecessarily degrading
the architecture or introducing parallel concepts.

Start with a concise statement of the project's purpose, then document the rules needed to modify
it safely and coherently.

Cover applicable topics supported by repository evidence or explicit user direction, such as:

* repository structure;
* architectural boundaries, responsibility ownership, and dependency direction;
* important domain concepts, entry points, sources of truth, and invariants;
* build, test, architecture-test, lint/format, development, code-generation, and diagram-generation
  commands;
* naming, style, configuration, and testing conventions;
* files or directories that should not be edited manually, and generated artifacts;
* relevant documentation and known architectural constraints;
* established implementation patterns and known compatibility or integration constraints;
* guidance for investigating surprising existing code before changing it.

Prefer executable commands over prose descriptions. Only document commands that actually exist.

For example:

```markdown
## Commands

| Task | Command |
| --- | --- |
| Build | `make build` |
| Test | `make test` |
| Architecture tests | `make test-architecture` |
| Lint | `make lint` |
| Generate diagrams | `make diagrams` |
```

Tell agents how to discover information rather than encoding the entire repository into
`AGENTS.md`. Prefer:

> Domain ownership and dependency boundaries are described in `docs/architecture/README.md`;
> consult it before introducing dependencies between major components.

over duplicating the complete architecture document.

Every rule in `AGENTS.md` consumes agent attention. Do not add generic software-engineering maxims
or restate obvious language or framework conventions. Document project-specific knowledge.
Prioritize rules where violating them could plausibly result in incorrect behavior, architectural
drift, duplicate concepts, misplaced responsibility, excessive coupling, broken compatibility,
security problems, or difficult future changes. If `AGENTS.md` becomes large, move explanatory
material into authoritative documentation and retain concise operational rules and links.

Read `references/agents-md.md` for the topic playbooks (boundaries, ownership, sources of truth,
invariants, maintainability, abstractions, change amplification, surprising code, and
architecture-sensitive changes). Do that after this survey has started and before treating
`AGENTS.md` as finished.

### 5. Architecture, Makefile, diagrams

Create or update architecture documentation only when the repository contains enough evidence to
describe its architecture meaningfully. Do not merely reproduce the directory tree. When that work
is warranted, read `references/architecture.md`.

For substantial human-facing explanation pages, consider a humorous, memorable, or illustrative
image near the beginning. Good sources include XKCD, Wikimedia Commons, and other assets whose
licenses permit repository use. Do not add an image merely to satisfy this convention. When using
an external image, verify its license, preserve required attribution, prefer stable sources, and
avoid hotlinking when repository conventions favor local assets. Never add decorative imagery to
`AGENTS.md`. A humorous image does not satisfy the root `README.md` result-figure rule. That rule
is in `references/readme.md`.

Do not introduce ADR machinery by default. Read `references/decision-records.md` only when a
significant architectural decision and its rationale are clearly established and need a record.

Projects should expose common developer operations through `make`. Preserve an existing `Makefile`
and its conventions. Do not replace working project commands merely to standardize their spelling.

Where appropriate, provide targets such as:

```make
.PHONY: help build test lint format

help:
	@...

build:
	...

test:
	...

lint:
	...

format:
	...
```

When the repository has architecture tests or other important structural checks, expose them
through an existing appropriate aggregate command or a clear dedicated target when doing so fits
repository conventions. Do not invent architecture checks merely to create a target. Only add
targets whose underlying operations are known. Do not create fake targets containing placeholder
commands.

Generated architecture diagrams are warranted when the survey found enough evidenced structure that
a diagram would clarify existing components and relationships. They are not a default scaffold. Do
not manufacture diagram levels to fill a hierarchy.

When generated diagrams are warranted, follow `generate-diagrams` rather than restating C4,
PlantUML, Mermaid, SVG, embedding, or `make diagrams` setup here. If `make diagrams` is missing or
wired to the wrong command, that skill's `references/makefile-workflow.md` is the makefile
reference to use. Do not add a competing diagram-generation playbook in this skill.

### 6. Cross-link

Documentation should form a navigable system. At minimum:

* `README.md` should link to deeper documentation that exists;
* `AGENTS.md` should point agents to authoritative architecture and reference material;
* architecture pages should link to relevant reference material where useful;
* supplementary documentation should link back toward appropriate overview material;
* ADRs or decision records should be discoverable from relevant architecture documentation when
  they exist.

Avoid circular prose duplication. Repeat short orienting explanations where useful, then link to
the authoritative detail. When `AGENTS.md` states an architectural rule whose rationale or detail
lives elsewhere, link to that source rather than copying the explanation.

### 7. Validate, then report

Before finishing:

1. Check every documented command against the repository.
2. Run applicable lightweight documentation or build commands that already exist. If none exist,
   skip and say so. Do not invent a checker.
3. If `make diagrams` was created or changed, run it. Confirm generated artifacts exist and that
   Markdown diagram paths resolve. Skip these checks when no generated diagrams were added.
4. Check internal documentation links where practical.
5. Confirm surveyed responsibility boundaries, sources of truth, and invariants are either
   documented at the correct level or deliberately omitted because they are not sufficiently
   established.
6. Confirm `README.md` describes the current project and passes the front-door test: what it is,
   who it is for, and what the reader gives and gets, before implementation detail. When the
   repository has a real example, confirm that example precedes internals. When a figure is used,
   confirm it matches that example. Confirm catalogs and benchmarks are linked rather than inlined.
   Confirm commands are real and nothing in the README was invented.
7. Confirm `AGENTS.md` is project-specific operational guidance that points to authoritative
   architecture or reference material rather than duplicating it, and that `AGENTS.md` has not
   grown into an exhaustive architecture manual.
8. Confirm no empty Diátaxis scaffolding was created and that the diff does not accidentally
   replace useful existing documentation.
9. Confirm no inferred rationale is presented as an established architectural decision, and that
   any maintainability guidance is concrete enough to influence repository-specific implementation
   decisions.

Do not claim that documentation is correct merely because generation commands succeeded. The user
remains responsible for validating that the documentation accurately communicates the intended
product and architecture.

Then produce the session report in Output.

## Conditional References

- Read `references/readme.md` when writing `README.md`, before treating the README as finished.
- Read `references/agents-md.md` when writing `AGENTS.md` after the survey has started.
- Read `references/architecture.md` when creating or updating architecture documentation because
  the survey found enough evidence to describe the architecture.
- Read `references/decision-records.md` when a significant architectural decision and its rationale
  are clearly established and need a record. Do not read it merely to create an ADR directory.
- Follow `generate-diagrams` when generated architecture diagrams are warranted. Read that skill's
  `references/makefile-workflow.md` only when `make diagrams` is missing or wired to the wrong
  command.

## Completion Criteria

The bootstrap is complete when these questions can be answered honestly:

> Did I document only what the repository or explicit user direction supports, and omit or mark
> unresolved anything I could not determine?

> Is durable knowledge at the right level: operational rules in `AGENTS.md`, structure in
> architecture docs, evidenced rationale in the repository's decision-record mechanism, and precise
> facts in reference docs or the authoritative source?

> Did I avoid empty Diátaxis scaffolding, avoid overwriting useful existing documentation, and
> avoid inventing ADR machinery or diagram hierarchy the repository does not need?

> Are documented commands real, and did I run the in-scope lightweight checks (including
> `make diagrams` when that target changed)?

> Does `README.md` pass the front-door test, with a real example before internals when the
> repository has one, a figure that matches that example when a figure is used, and catalogs and
> benchmarks linked rather than inlined?

> Does `AGENTS.md` point agents at authoritative material instead of inlining it, and is it
> project-specific rather than a generic handbook?

## Output

After the bootstrap, provide a concise session report covering:

* **Goal** -- the baseline documentation work requested.
* **Current state** -- which of `README.md`, `AGENTS.md`, `docs/`, Makefile, diagrams, architecture
  docs, and decision records were created or updated.
* **Verified facts** -- repository evidence that justified the documented capabilities, commands,
  architecture, ownership, sources of truth, and invariants.
* **Decisions** -- structure chosen, what was omitted for lack of evidence, whether architecture
  docs or diagrams were warranted, and where durable knowledge was placed.
* **Remaining work** -- unresolved questions, omitted material, and anything the user still needs
  to verify.
* **Validation** -- commands run, results, and any skipped checks because no command exists. Do not
  claim that the user has verified accuracy.
* **Durable knowledge** -- what durable repository knowledge was written into the target repo's
  docs, and where. Be selective. Ordinary bootstrap mechanics do not need restating here.

Do not write a separate always-kept handoff file. The written documentation and this report are
the persistence.
