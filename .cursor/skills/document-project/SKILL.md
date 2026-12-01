---
name: document-project
description: >
  Create or refresh supplementary project documentation from the current codebase using
  Diátaxis. Use when writing or updating tutorials, how-tos, reference, explanation, or the root
  README.md for an existing project rather than establishing a new project's baseline docs
  (`bootstrap-docs`) or doing diagram-only work (`generate-diagrams`).
---

# Document Project

Create or refresh supplementary project documentation based on the current codebase. Use Diátaxis
to separate documentation according to the reader's need rather than according to arbitrary
repository structure.

## Critical Constraints

- Do not invent functionality.
- Do not document speculative architecture as current architecture.
- Do not create documentation solely to populate a Diátaxis quadrant.
- Do not create empty scaffolding.
- Do not perform unrelated application changes while documenting the project.
- Do not treat successful builds or renders as proof that documentation is correct. The user
  remains responsible for confirming that the documentation accurately communicates the intended
  product, workflow, and architecture.

## Inputs

The invoking prompt may name specific pages, audiences, or areas to document. Otherwise inspect
the repository as a whole.

Also consider repository instructions such as `AGENTS.md` and any applicable scoped rules.

Source and tests are authoritative for current behavior. More specific repository instructions
take precedence over generic preferences in this skill.

## Goal

Produce Diátaxis-classified pages that meet a real reader need, describe the current repository,
and do not invent functionality or architecture.

## Documentation Model

Classify documentation according to Diátaxis:

| Mode        | Reader need          | Character                          |
| ----------- | -------------------- | ---------------------------------- |
| Tutorial    | Learning             | Guided experience                  |
| How-to      | Accomplishing a goal | Practical steps                    |
| Reference   | Looking something up | Precise facts                      |
| Explanation | Understanding        | Concepts, rationale, relationships |

The root `README.md` serves as the project's overview and front door.

Not every project requires substantial material in every quadrant.

## Workflow

### 1. Orient

Understand the requested documentation work before changing files.

Apply `AGENTS.md` and applicable scoped rules. More specific repository instructions take
precedence over generic preferences in this skill. Follow the target repository's documented tool
conventions for search and inspection.

### 2. Survey

Inspect the repository before deciding what to document. Use these retrieval paths:

* **Current behavior** -- source, tests, examples, CLI/public APIs, and configuration are
  authoritative for what the system does now.
* **Rationale** -- `README.md`, `AGENTS.md`, ADRs, and architecture docs explain why a structure
  exists. Do not treat them as license to invent a structure the code does not have.
* **Commands and generation** -- the `Makefile` and the documented developer interface.
* **Existing documentation** -- `docs/`, comments, docstrings, and diagrams.

Identify:

* primary audiences;
* common user/developer goals;
* concepts requiring explanation;
* stable surfaces requiring reference;
* existing documentation gaps;
* documentation that is stale;
* documentation whose current location or style does not match its purpose.

Do not assume that a missing Diátaxis quadrant is a documentation gap.

### 3. Identify the need

Every new document must answer:

> What will a reader be able to do or understand after reading this that they cannot easily do or understand now?

If that question has no concrete answer, do not create the document.

Before writing, classify the need.

#### Tutorial

Use a tutorial when the reader is learning through a controlled, successful experience.

Tutorials should:

* guide the reader from beginning to end;
* minimize unnecessary choices;
* produce visible progress;
* teach through doing;
* avoid lengthy conceptual digressions.

Link to explanation and reference instead of embedding them. Do not turn tutorials into exhaustive
reference manuals.

#### How-to Guide

Use a how-to guide when the reader already has context and wants to accomplish a specific goal.

Organize how-to documentation around the user's goal, not around software components.

Prefer goal-oriented titles such as:

* "Configure local authentication"
* "Add a new data source"
* "Deploy the service locally"

over implementation-oriented titles such as:

* "Authentication module"
* "Data source classes"
* "Docker"

When the project uses literate-programming-style documentation, prefer how-to material near the
relevant implementation rather than duplicating it under `docs/`.

Create a standalone how-to page only when it improves discoverability or spans implementation
boundaries.

#### Reference

Use reference documentation for authoritative facts.

Examples include:

* command glossaries;
* configuration options;
* environment variables;
* API surfaces;
* schemas;
* indices;
* supported values;
* file formats.

Reference documentation should optimize for lookup.

Prefer:

* tables;
* concise definitions;
* stable headings;
* predictable organization;
* links to authoritative generated documentation where appropriate.

Do not mix tutorials, architectural essays, or explanation into reference pages when a link is
clearer.

#### Explanation

Use explanation documentation to help readers understand:

* architecture;
* design decisions;
* tradeoffs;
* domain concepts;
* system relationships;
* why the implementation is shaped as it is.

Architecture documentation normally belongs here.

### 4. Plan placement

Before creating a file, determine where it belongs in the existing documentation system.

Prefer the project's established conventions.

A possible structure is:

```text
docs/
├── architecture/
├── tutorials/
├── explanation/
└── reference/
```

This is not a required scaffold.

Do not create empty directories.

Do not move documentation solely to achieve visual symmetry.

If an existing document mixes modes, improve it when doing so materially helps readers. Do not
reorganize unrelated documentation merely because it could theoretically be classified more
cleanly.

### 5. Write

Human-facing documentation should follow these general conventions.

Mechanical Markdown punctuation and line length follow the kit `documentation-style` rule.

#### Start broad

Use the Wikipedia pattern:

1. title;
2. one-sentence definition;
3. short summary;
4. progressively more specific sections;
5. citations/references where appropriate.

A reader should understand the subject before encountering details.

#### Answer the fundamental questions

Where applicable, establish:

* What is this?
* What can someone accomplish with it?
* Who is it for?
* Why does it exist?
* Where does it fit into the larger system?

Do not force all five questions into every document.

#### Keep readers oriented

Use public-speaking techniques in prose.

**Roadmap:** tell readers what the document will cover when the structure is not obvious.

**Signpost:** use headings and transitions to show where the reader is.

A reader scrolling through the page should regularly encounter meaningful headings.

As a guideline:

* keep sections around one screenful where practical;
* approximately 50 lines or fewer per section.

Do not distort good prose merely to satisfy these approximate limits.

#### Use deliberate redundancy

Do not optimize documentation for saying every fact exactly once.

For important or ambiguous concepts, two or three examples from different perspectives may
communicate the underlying idea more precisely than a single abstract statement.

Avoid pointless repetition, but permit useful reinforcement.

#### Use visuals

Technical visuals should earn their place.

Use:

* tables for structured comparison/reference;
* code examples for executable concepts.

Do not use a diagram where two sentences are clearer.

For substantial human-facing pages, consider an amusing or memorable image near the top when
appropriate. Possible sources include XKCD and Wikimedia Commons. Only use externally sourced
media when its license permits the intended use and required attribution can be preserved. That
humorous image does not satisfy the root `README.md` result-figure rule.

#### Root README

The encyclopedia, signposting, and redundancy rules above still apply to the root `README.md`.

The root README is in scope when the invoker asked for it, or when a whole-repository
documentation pass finds that it fails the front-door test. A whole-repository pass reads
`../bootstrap-docs/references/readme.md` to apply that test. When the README is in scope, apply
the rest of the playbook. It wins on order, examples, figures, and what stays out. Restructure a
failing README and relocate accurate detail. Do not delete accurate facts to make the page
shorter. Do not load the rest of `bootstrap-docs`. Do not take on its survey questions,
`AGENTS.md` work, Makefile work, or ADR work.

A request to add or refresh some other page only adds a discoverability link. It does not
restructure the README. Do not paste a new page's body into the README to add a link.

### 6. Link

Documentation should be navigable.

When adding a page:

* link to it from the nearest appropriate overview or index;
* add a README link when the page represents major project documentation, without pasting that
  page's body into the README and without restructuring the README unless it is in scope;
* link to authoritative reference rather than copying large reference sections;
* link to explanation from tutorials/how-tos when readers may need conceptual background;
* link to goal-oriented instructions from reference when readers may need to perform an
  operation.

Avoid orphaned documents. Do not duplicate large bodies of authoritative information.

### 7. Diagrams

When documentation requires a new or changed PlantUML, C4, or Mermaid diagram, follow
`generate-diagrams`.

Do not introduce diagrams merely to decorate documentation.

### 8. Refresh existing material

When updating existing documentation, reconcile it with the current repository. Skip this step
when the work creates only new pages.

When the root `README.md` is in scope and fails the front-door test, restructure it and relocate
accurate detail as `../bootstrap-docs/references/readme.md` describes. Do not delete accurate facts
to make the page shorter. When this task is some other page, add the discoverability link only.
Do not restructure the README.

Remove:

* stale instructions;
* commands that no longer exist;
* obsolete architectural descriptions;
* duplicated sections that no longer serve a purpose;
* references to removed features.

Preserve useful historical rationale only when it helps explain the current system.

Documentation should primarily describe the current state.

Do not turn ordinary documentation into a changelog.

### 9. Validate, then report

1. Check factual claims against repository evidence.
2. Check commands against the actual build/development interface.
3. Check internal links where practical.
4. If the repository already documents a docs-build or link-check command, run it. Otherwise skip
   and say so. Do not invent a checker.
5. If PlantUML/C4 sources changed, follow `generate-diagrams` for generation and `make diagrams`
   when that command exists and is in scope. Skip when diagram work was not in scope or the
   command does not exist. Do not invent a checker.
6. Confirm new or changed pages are discoverable from an appropriate parent page.
7. Re-read each document according to its intended Diátaxis mode.
8. Remove empty or speculative sections.
9. Review the final diff for unrelated documentation churn.
10. When the root `README.md` was in scope, confirm it meets the front-door test. When the task
    did not include that file, confirm it was not rewritten, apart from a discoverability link.

Do not equate successful rendering with human verification.

Then produce the session report in Output.

## Conditional References

- When creating or refreshing the root `README.md`, read `../bootstrap-docs/references/readme.md`
  and apply it. Do not read the rest of `bootstrap-docs`. Do not take on its survey questions,
  `AGENTS.md` work, Makefile work, or ADR work.
- Follow `generate-diagrams` when documentation requires a new or changed PlantUML, C4, or
  Mermaid diagram.

## Completion Criteria

The work is complete when:

* each new or changed page answers a concrete reader need and matches its Diátaxis mode;
* when the root `README.md` was in scope, it meets the front-door test;
* when the task did not include the root `README.md`, that file was not rewritten, apart from a
  discoverability link;
* claims match repository evidence, and no functionality or architecture was invented;
* pages are discoverable from an appropriate parent;
* empty scaffolding and speculative sections are absent;
* documented docs-build, link-check, or `make diagrams` commands were run when they exist and
  are in scope, or skipped with that absence reported.

## Output

After the documentation work, provide a concise session report covering:

* **Goal** -- what documentation work was requested.
* **Current state** -- which pages were created, updated, or left unchanged.
* **Verified facts** -- repository evidence that justified the documentation claims.
* **Decisions** -- Diátaxis classification, placement, and omitted quadrants or pages.
* **Remaining work** -- gaps left unfilled because they were not real information needs.
* **Validation** -- commands run, results, and any skipped checks because no command exists.

Do not write a separate always-kept handoff file. The written documentation and this report are
the persistence.
