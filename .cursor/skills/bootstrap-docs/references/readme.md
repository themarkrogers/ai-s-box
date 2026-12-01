# README Playbook

Read this file when writing the root `README.md`, before treating that file as finished.

`README.md` is the project's front door for humans. It is not a fifth Diátaxis quadrant, and it is
not exhaustive reference. Apply this playbook on one pass. Do not invent examples, commands,
screenshots, audiences, or capabilities the repository does not support.

## Front-door test

From the first screen, before badges, install steps, architecture, language choice, or benchmarks,
a newcomer can answer:

* What is this?
* Why might I care, and who is it for?
* What do I give it, and what do I get back?

The first substantive sentence names what the project is, specifically enough that a newcomer can
decide whether to keep reading.

## Order

Prefer this order. Omit a part the repository cannot support. Do not fabricate a substitute.

1. Title.
2. One-sentence definition that names the thing and the outcome: a concrete subject, the form it
   takes, and what the reader can do with it. Not a slogan, and not an implementation history.
   This sentence comes before badges, install steps, architecture, language evangelism, and
   benchmarks.
3. A few "you are here if..." situations, when the repository supports them. These say who it is
   for and what they can accomplish, using concrete situations the repository supports.
4. One worked example: input, then observable output. Use the smallest real example the repository
   has, and state the result in prose. The reader sees that result before the internals. If no
   runnable example exists, omit the example.
5. A result figure when the result is something a person looks at. See Figures.
6. The shortest real path that actually runs that example. Commands and paths must be ones the
   repository has.
7. A short "how it works" that links to architecture or explanation for the mechanism.
8. A documentation map of pages that exist.
9. License, when one exists.

Only include sections the project justifies.

## Figures

When the result is visible (a GUI, a rendered page, a plot, or a CLI transcript), show that result
next to the example. The figure is the output of the adjacent example, or the page has a clearly
labeled gallery of real outputs.

Do not put a screenshot of a different screen under a snippet. Do not invent a screenshot, a URL,
or an attribution. If the repository has neither a capturable result nor an existing screenshot,
omit the figure.

A decorative or humorous image does not satisfy this rule, and it does not replace a missing
result figure. A library or tool with no visible result still needs the definition, the audience,
and one input-to-output example when the repository has one. It does not need a screenshot.

## Keep out of the README

When the project has a deeper page, or this task should add one, keep the following off the front
door. Left there, they turn the README into a book:

* API and binding catalogs;
* per-language tutorial suites;
* benchmark tables and competitive performance claims;
* environment-variable and build-option catalogs;
* repository layout dumps.

Link to those pages. The README keeps the short "how it works" pointer and the documentation map.
A project small enough that the README is the only doc may keep a short form of this material.

Do not delete accurate facts to make the page shorter. Relocate material that fails this list into
the appropriate existing doc, or add a link target only when that target is real. Do not invent a
docs tree to hold the overflow.

## Voice

Use plain technical prose about capabilities the repository has. State what it does. Do not pitch,
set a scene, use superlatives, or rank the project against competitors.

Do not assume the reader already knows the niche. The first sentence carries it.

Repeating the core idea as definition, example, and role is useful. Repeating a pitch across many
synonymous sections is not.

## Length

Keep sections short: about one screenful, or roughly 50 lines, where practical. Keep lines to
about 120 characters. These are readability guidelines, not mechanical limits.

A contents list is for a README that is already long because the project has many real entry
points. It is not a reason to add chapters. Do not add a table of contents or a multi-part README
in order to have one.

## Incorporation

On a refresh, keep accurate existing facts. Move material that does not belong on the front door,
as Keep out of the README describes. Do not invent an example, command, screenshot, audience, or
capability to fill a gap. Omit the missing part instead.
