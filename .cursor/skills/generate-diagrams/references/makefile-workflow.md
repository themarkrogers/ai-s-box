# Makefile Diagram Workflow

Read this file when `make diagrams` is missing, fails because the target is absent or wired to the
wrong command, or diagram generation exists only under another command.

## Use or integrate the existing generator

If the repository already provides `make diagrams`, use it.

If diagram generation exists under another command, integrate it into `make diagrams` rather than
creating a competing workflow.

## Add a target when none exists

If no target exists, add one using the project's existing tooling where possible.

Do not introduce a new diagram-generation dependency when the repository already has a suitable
one.

## Target quality

The target must be deterministic and safe to rerun.
