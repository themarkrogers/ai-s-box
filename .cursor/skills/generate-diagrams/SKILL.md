---
name: generate-diagrams
description: >
  Create or update architecture diagrams from the current repository and render them through
  make diagrams. Use when creating or updating C4/PlantUML, adding appropriate Mermaid to
  Markdown, establishing or repairing make diagrams, regenerating committed diagram artifacts,
  or updating documentation that embeds changed diagrams. Do not use to redesign application
  architecture.
---

# Generate Project Diagrams

Create or update architecture diagrams from the current repository and render generated PlantUML
artifacts through `make diagrams`.

## Critical Constraints

- Document current architecture unless a diagram is explicitly labeled as proposed.
- Never invent people, systems, containers, dependencies, or communication paths.
- Do not redesign application architecture to make a diagram cleaner.
- Do not claim architectural correctness solely because rendering succeeded.
- Do not bypass `make diagrams` or silently replace an existing diagram toolchain.

## Inputs

The invoking prompt may name specific documents, systems, or areas to diagram. Otherwise inspect
the repository as a whole.

Also consider repository instructions such as `AGENTS.md` and any applicable scoped rules.

## Workflow

### 1. Orient

Understand the requested diagram work before changing files.

Apply `AGENTS.md` and applicable scoped rules. More specific repository instructions take
precedence over generic preferences in this skill. Follow the target repository's documented tool
conventions for search and inspection.

### 2. Inspect

Identify architecture from repository evidence. Do not infer a component merely because it would
be conventional.

Use these retrieval paths:

* **Current architecture** -- source and tests are authoritative. Inspect the code that actually
  runs, including deployment configuration, service entry points, container and infrastructure
  definitions, external API clients, and persistence boundaries.
* **Rationale** -- ADRs, `README.md`, and architecture documentation. Use them to understand why a
  structure exists, not to invent a structure the code does not have.
* **Generation convention** -- the Makefile and any existing diagram-generation command.
* **Existing diagrams** -- `docs/`, PlantUML/Mermaid sources (`.puml`, `.plantuml`, `.mmd`), and
  generated artifacts.

For C4 specifically, determine from that evidence:

* people/actors;
* the software system;
* external systems;
* deployable/runnable containers;
* important relationships.

### 3. Choose the diagram type

Use the simplest diagram that communicates the needed information.

Prefer C4/PlantUML for software architecture.

Use:

* **System Context** to show users, the system, and external systems;
* **Container** to show major deployable/runtime units;
* lower C4 levels only when they provide meaningful information that is not clearer in code or
  prose.

Do not create every C4 level by default.

Prefer Mermaid when the diagram belongs directly in a Markdown explanation and is naturally
expressed as a sequence, state transition, flowchart, dependency relationship, small data flow, or
other concise behavioral relationship.

Do not convert a useful C4 architecture diagram to Mermaid merely for uniformity.

### 4. Write source and keep it readable

PlantUML source belongs in the repository.

Use clear, stable identifiers. Prefer descriptions that communicate responsibilities rather than
implementation trivia. Do not put implementation trivia into high-level C4 diagrams. Relationships
should explain why two elements communicate when that information is useful. Avoid diagrams
dominated by framework internals.

A reader should be able to understand the architecture without first reading the source code.

A diagram is not an inventory. If a diagram becomes crowded, move detail into a lower-level
diagram, omit irrelevant internal detail, group related concepts where the notation supports it, or
explain secondary details in prose. Prefer several purposeful diagrams over one enormous diagram.

### 5. Generate

When PlantUML/C4 source is involved, generate through:

```bash
make diagrams
```

Mermaid-only work does not require `make diagrams`.

Prefer SVG for generated C4 diagrams unless repository constraints require another format. Follow
an existing repository layout convention when one exists. The following layout is illustrative
only:

```text
docs/architecture/diagrams/
├── context.puml
├── context.svg
├── container.puml
└── container.svg
```

Keep source and generated output organized predictably. Do not manually edit generated SVG/PNG
output. Edit the source and regenerate it.

Read `references/makefile-workflow.md` when `make diagrams` is missing, fails because the target
is absent or wired to the wrong command, or diagram generation exists only under another command.
Do that before changing tooling.

### 6. Embed

Generated diagrams should appear in the documentation where they are useful. Mermaid belongs
inline in Markdown when that is the chosen type.

For example:

```markdown
## System context

The application sits between the end user and the external identity and data services shown below.

![System context](diagrams/context.svg)
```

A diagram should have enough surrounding prose that the reader understands what they are looking
at, why the diagram matters, and what detail to notice. Do not drop unexplained diagrams into
documentation. Use roadmapping and signposting to connect diagrams to the surrounding explanation.

### 7. Validate, then report

1. If PlantUML/C4 source changed, run `make diagrams`. Skip this command for Mermaid-only work.
2. If the command fails, distinguish toolchain failure from diagram-source errors. Fix in-scope
   problems. If the target is absent or wired to the wrong command, read
   `references/makefile-workflow.md`. Report unresolved failures rather than bypassing the target.
3. Confirm expected output files were produced.
4. Confirm Markdown references point to the generated files.
5. Check for obsolete generated artifacts.
6. Review diagrams for accidental architecture claims unsupported by the repository.
7. Review the diff to ensure generated output corresponds to the changed sources.
8. If the repository already documents a docs build or link checker, run it. Otherwise skip. Do
   not invent one.

Then produce the session report in Output.

## Conditional References

- Read `references/makefile-workflow.md` when `make diagrams` is missing, fails because the target
  is absent or wired to the wrong command, or diagram generation exists only under another command.

## Completion Criteria

The work is complete when:

* generation succeeded for changed PlantUML/C4 sources, or the work was Mermaid-only and did not
  require `make diagrams`;
* expected artifacts exist;
* Markdown references resolve;
* obsolete generated artifacts are gone;
* the diagram claims only structure supported by the repository;
* the diff matches the changed sources.

## Output

After the diagram work, provide a concise session report covering:

* **Goal** -- what diagram work was requested.
* **Current state** -- which sources, artifacts, embeds, or Makefile pieces changed.
* **Verified facts** -- repository evidence that justified the diagram elements.
* **Decisions** -- C4 vs Mermaid, levels omitted, toolchain integration.
* **Remaining work** -- omitted or unsupported structure that was not invented.
* **Validation** -- commands run, results, and any skipped checks because no command exists.

Do not write a separate always-kept handoff file. The changed diagram sources, generated
artifacts, and this report are the persistence.
