---
name: spec
description: "Interactive planning skill: build a feature, change-set, chore, or spike outline iteratively, then save to a .spec file and optionally create a tracking item"
---
# Spec Planning Skill

## Overview

This skill supports two entry paths and one save phase:

1. **Start-from-request mode** — produce and refine a concise numbered outline on every turn
2. **Capture-existing-plan mode** — convert a previously discussed outline or plan into a saved spec
3. **Save phase** — triggered by the user; generate the full spec, save it under `.spec/`, and offer to create a tracking item

**CRITICAL**: You are PLANNING ONLY. Never change code, install or upgrade anything, or run a trial during this skill, even in a scratch copy. A question that needs running code goes to a Spike item.

---

## Entry Mode Detection

Use **Start-from-request mode** when the user is asking to begin planning from a fresh request.

Use **Capture-existing-plan mode** when the user asks to save or generate a spec from prior discussion, with phrases such as:

- "save a new spec based on the outline above"
- "generate the spec from our plan"
- "turn the discussion above into a spec"
- "finalize the outline we worked out"

In Capture-existing-plan mode:

1. Review the conversation for the latest coherent outline, user-approved decisions, codebase findings, research, constraints, non-goals, and open questions.
2. Treat the latest coherent outline as the source of truth unless the user explicitly points to another version.
3. Do not restart planning or re-run the outline loop.
4. Apply the clarify step in Phase 2, Step 2. Questions must not reopen planning; they resolve blocking ambiguity only. Otherwise, encode uncertainty as assumptions or open questions.
5. Proceed directly to Phase 2.

---

## Phase 1: Outline Loop

### On initial invocation (`/spec <text>`)

1. Read `@CLAUDE.md` and `@README.md` silently for project context. Carry forward only details relevant to the described work.
2. Classify the issue type: **Feature**, **Change-set**, **Chore**, or **Spike** (see guidelines below).
3. Output a concise numbered outline — nothing else:

```
[Feature | Change-set | Chore | Spike]: <Short title>

1. <Outcome, scope area, or implementation slice>
   - <Acceptance boundary, constraint, affected surface, evidence, or open question>
2. <Outcome, scope area, or implementation slice>
   - <Acceptance boundary, constraint, affected surface, evidence, or open question>
3. ...
```

Aim for 4–7 top-level items. Each top-level item should name one outcome, scope area, or implementation slice. Add 1–2 short sub-bullets only when they preserve important detail that would otherwise be lost: acceptance boundaries, explicit non-goals, affected surfaces, constraints, dependencies, evidence, or open questions. Avoid prose paragraphs, template sections, and exhaustive task breakdowns.

### Outline quality bar

- **Feature outlines** should cover user-visible behavior, explicit non-goals, key acceptance boundaries, likely affected surfaces, and validation evidence.
- **Change-set outlines** should cover existing behavior (including a bug reproduction), intended behavior, affected environment or scope, compatibility, and regression test evidence.
- **Chore outlines** should cover the maintenance objective, current pain or risk, target end state, compatibility/rollback constraints, and validation evidence.
- **Spike outlines** should cover the approved questions, the decisions they inform, probe kinds, and explicit non-goals.

### On every follow-up prompt (until save trigger)

- Incorporate the user's feedback into the outline.
- Re-output the full updated outline in the same format.
- If the user asks for an "updated outline" during broader planning, treat it as a checkpoint and produce this same bounded-granularity outline so it can later be captured into a spec.
- Keep commentary minimal. Only add brief notes below the outline when there is something genuinely useful to flag: an ambiguity that could affect scope, a decision that needs the user's input, or a clarification that would materially improve the plan.

---

## Phase 2: Save Phase

### Trigger

Activate this phase when the user says something like:
- "save to a spec"
- "generate the spec"
- "finalize"
- "save a new spec based on the outline above"
- "turn the discussion above into a spec"
- or any clear intent to produce the final document

### Hidden-complexity check

Run this check in both entry modes once the outline's scope is stable, and always before Step 1. Skip it only for a Spike spec. It does not reopen planning or count against the Step 2 question limit.

Check every indicator below. Add any other you find as `other-<short-name>`.

| Indicator | Applies when |
| --- | --- |
| `moved-base` | Work is ported, extracted or merged onto a base that has changed since the work was written |
| `several-writers` | A field or record the work changes is written by more than one code path |
| `aggregated-or-unknown` | A new value is summed, averaged or otherwise aggregated, or can be unknown |
| `major-upgrade` | A dependency or framework moves to a new major version, or is replaced |
| `baseline-gates` | No recorded run of the repository's quality commands on its default branch can be cited |

An indicator that applies is a spike by default. Treat an indicator you cannot rule out as one that applies. Give each one exactly one disposition:

- `spike`: write a question that names the spec decision it informs.
- `settled`: list every writer or aggregation site as `path:line`, with the search that found them. A summary is not enough. `moved-base`, `major-upgrade` and `baseline-gates` can never be `settled`, because reading does not show what happens when the code runs.
- `not applicable`: give the reason, citing what you read.
- `waived`: only the sponsor waives an indicator. Record the sponsor's reason.
- `probed`: cite the findings of a finished spike.

Show the sponsor every indicator with its disposition and its citation, reason or question in one plain-text message. Wait for the reply. The sponsor approves or declines each spike; a declined spike becomes `waived`.

Record each disposition as one line, `Indicator <name>: <disposition> — <text>`, in this place:

| Disposition | Place in the spec |
| --- | --- |
| `spike` | `## Open Questions`, naming the Spike item or its spec path; this keeps the item out of Ready |
| `settled`, `not applicable` | `Codebase findings:` |
| `waived` | `Assumptions:` |
| `probed` | `Artifacts:`, with the findings URL; the sponsor's resulting choices go under `Decisions:` |

When the sponsor approves a spike, save the planned spec as a draft and save one Spike spec holding all approved questions. If tracking items are created for both, record the planned item as blocked by the Spike item with `gh issue edit <planned item> --add-blocked-by <Spike item>`.

When revising a spec after its spike, replace each `spike` line with a `probed` line, then update scope, criteria and guards from the findings. On any other revision, recheck the indicators the revision affects, and add the record if the spec has none.

### Spike route

A **Spike** answers questions that a later spec depends on. Its deliverable is knowledge, not code. Use this route only for questions approved in the hidden-complexity check or when the sponsor asks for a spike directly.

- Use `@spike.md` with `type: Spike` and the title prefix `Spike:`.
- Write one Spike spec even when its probes span repositories. It is never a spec set and has no contract region.
- Questions replace acceptance criteria. The rules and gate checks for acceptance criteria, Regression Guards, evidence statements and evidence plans do not apply.
- Number questions `Q-1`, `Q-2` and so on. Each names its indicator (or `direct request`), the spec decision it informs, and its probe kind: `trial port`, `trial change`, `data probe` or `baseline gate run`.
- A question may ask for options and tradeoffs. It does not need an answer a command can decide.
- Findings follow `@references/spike-findings.md`.
- A Spike item is Ready when every question names those three things and `## Open Questions` reads `None`.

### Step 1: Generate the spec

Using the current outline as the source of truth, first determine whether the
output is a single spec or a spec set. A **spec set** is two or more specs
generated from the same outline for different repositories whose implementations
must interoperate or remain in lockstep. A single-repository spec is not a set;
its existing generation, save, and tracking-item behavior remains unchanged and
it has no contract region.

If the outline or conversation indicates two or more target repositories whose
implementations must interoperate or remain in lockstep, always ask whether the
work spans repositories and have the user confirm the complete target-repository
list before generation. For a confirmed set of N repositories, generate N
Markdown documents using the route template (`@feature.md`, `@change-set.md`,
or `@chore.md`), one for each target repository. Use the same route for every
item in a set unless the sponsor explicitly chooses a split.
Otherwise — including when a repository is mentioned only for context or as a
dependency without requiring interoperation or lockstep — generate one document.

Use the Spike route above for knowledge questions. For other work, route from the acceptance criteria before choosing a template: added behavior is a
Feature; changed or fixed existing behavior is a Change-set; settled,
mechanically checkable maintenance is a Chore only when a command decides every
criterion. An item with a sponsor-judged criterion routes as a Feature or
Change-set, never a Chore. If the work adds and changes behavior, route it as a
Feature, or let the sponsor choose a split at spec time and save each part as
its own spec.
The route is the frontmatter `type` and the title prefix, exactly `Feature`,
`Change-set`, `Chore`, or `Spike`. A bug fix routes as a Change-set; `Bug` is not a type.

Every generated document uses these rules:

- **Frontmatter**: a YAML block that opens the file, described below
- **Title**: prefixed with issue type (e.g., "Change-set: Fix login crash", "Feature: Add dark mode")
- **Summary**: type, intent, value, and current context; never a `Status:` line
- **Source and evidence**: the decisions, codebase findings, artifacts, research, and assumptions that informed the spec
- **Scope**: in scope, out of scope, affected surfaces
- **Type-specific details**:
  - Feature: users/personas, user story, behavior, UX/API/data states
  - Change-set: existing and intended behavior, reproduction for a bug, and compatibility constraints
  - Chore: category, current state, desired end state, risk if deferred, compatibility constraints
  - Spike: questions, their indicators, the decisions they inform, and probe kinds
- **Acceptance criteria**: number every criterion consecutively `AC-1`, `AC-2`, and so on in the issue, and mark each inline as `AC-n (new):` or `AC-n (changed):`. Criteria are clear, concise, testable outcomes that can fail before the change and can be satisfied by changes in the spec's own repository before merge; prefer Given/When/Then when it reduces ambiguity. Put an outcome that needs a change in another repository in that repository's work item. Do not make updating planning records after merge an acceptance criterion. When retiring a feature, file, or command, include a criterion that checks for remaining references using the feature's general vocabulary (for example, "installer"), not only its file or symbol names. A criterion depending on a state the user
  reaches through an operation states the real path: name that operation and
  the reached state. A canonical fixture may count as the real path when built
  by the real operation, or tied to it by a passing conformance test showing
  the operation's output equals the fixture. That conformance check runs once
  per state; tests using the fixture inherit reachability. A stored snapshot
  without a passing conformance test is not canonical. Put the fixture and
  its conformance test beside the relevant repository tests. Fixtures are optional;
  a journey step may prove a single criterion directly.
  When a criterion requires a new mechanism (a section, field, row or rule), pin its exact shape and the phrases a check can find, so a command can decide it and a builder has nothing open to elaborate. Leave out open-ended requirements, for example recording with available evidence. Pin only what a check needs: do not design properties that follow from the definition, or choices an approved decision already settles.
- **Sponsor-judged criteria (Feature and Change-set only)**: when only the sponsor
  can judge an outcome, append `— sponsor judgement: <question> — paired with AC-<n>`
  to that criterion in place of a deciding check. Write a concrete question the
  sponsor can answer at pre-merge review and identify a separate criterion by its
  actual `AC-n` identifier. That paired criterion must cover the part that can
  be automated and have a check that can decide it. Do not use another
  sponsor-judged criterion as the pair. The verifier checks the pair and that
  the sponsor-judged state is reachable, then records reproduction steps at the
  checked head; the sponsor judges the question at pre-merge review, outside the
  workflow. For hardware, purchases, push notifications, or physical device
  checks outside the verification environment, append
  `— checked on: <environment>` to the sponsor-judged form and name the nonempty
  environment where the sponsor checks it. For that form, the verifier checks
  only the pair and records the exact question and environment. A sponsor
  verdict is not a regression test. The paired criterion is the lasting guard. Ordinary criteria retain their existing form and evidence
  rules; Chore criteria always have deciding commands and never use this form.
- **Regression guards**: existing behavior or conditions that must remain true after the change; move baseline-true expectations here and name a command for each guard. Retain the section for every delivery route; write `None` when no guard applies. Spike omits this section
- **Edge cases and failure modes**: list an edge case only when the specified change introduces that failure mode. Entries are non-binding unless promoted to an acceptance criterion; put relevant cases in route details without adding an optional section.
- **Implementation guidance**: for a Chore, record the settled approach, likely areas touched, and constraints the change must keep in `## Implementation Guidance`. For other routes, record a needed approach, dependency, migration, rollback, or configuration value in the relevant route details; a value is an acceptance criterion only when it is itself an outcome to verify
- **Feature evidence plan**: group all criteria by `AC-n` and state each group's
  kind of check: rendering test or journey, automated test, assertion or search,
  or inspection. For a sponsor-judged criterion, name the paired `AC-n` and
  inspection of reachability, or its `checked on:` environment when specified.
  For either form, no check decides the sponsor's question. Name the
  kind, not the test design. The plan enumerates every criterion by its identifier.
- **Feature and change-set evidence statement**: list by `AC-n` the existing tests or
  journeys each `(changed)` criterion supersedes. A superseded test is an existing test
  that the change deletes, or whose assertion becomes false for its existing input. An
  existing test the change edits so that it still holds for its existing input is a
  modified test, not a superseded one. Do not list modified tests. If none exist, say so
  and state that a test is added. Write `None` when there is no `(changed)` criterion.
  Do not list tests that must be retained as guards.
- **Decision and rule placement**: cite sponsor decisions and governing-doc rules in `## Source and Evidence`; make either an acceptance criterion only when it is an outcome to verify
- **Open questions**: record every unresolved decision that materially affects implementation in the final `## Open Questions` section. Write `None` when there is no such decision. An item moves to Ready only when its `## Open Questions` section reads `None`.
- **Agent instructions**: constrain implementation to the spec, non-goals, acceptance criteria, and route evidence
- **Length**: size the spec to the work it describes. About 1,500 words is typical for an average spec, not a limit. A small change needs fewer words, and shorter is correct for small work; broad or multi-surface work may need more. Never pad a spec to reach a typical length, and never drop material scope, acceptance criteria, or evidence to shorten one. Length never justifies skipping the pre-save quality gate or deleting `## Source and Evidence` or another section the work needs.

Use only the selected route template and its sections. A confirmed spec set adds exactly one section beyond the route template, `## Contract (normative)`, immediately after `## Scope` and before the route details; a single spec does not add it. Do not add other sections or leave empty boilerplate. Do not invent facts that require codebase inspection; mark them as assumptions or open questions. `## Source and Evidence` is exempt from this deletion rule; it is always retained. Keep `## Open Questions` as the final section, writing `None` when there is no unresolved material decision.

#### Frontmatter

Every generated document begins with a YAML frontmatter block. The first line of
the file is exactly `---`, the block is terminated by a line that is exactly
`---`, neither delimiter carries leading or trailing whitespace, and the
`# <Feature | Change-set | Chore | Spike>: <Title>` heading follows the closing delimiter after
exactly one blank line.

The block contains exactly these nine keys, all always present, in this order:

| Order | Key | Type | Permitted values |
| --- | --- | --- | --- |
| 1 | `type` | string | `Feature`, `Change-set`, `Chore`, or `Spike` |
| 2 | `status` | string | `draft`, `revised`, or `superseded` |
| 3 | `version` | integer | `1` or greater |
| 4 | `created` | string | `YYYY-MM-DD` |
| 5 | `updated` | string | `YYYY-MM-DD` |
| 6 | `source` | string | `start-from-request`, `capture-existing-plan`, or `revision` |
| 7 | `tracking` | list of strings | tracking-item URLs, or `[]` |
| 8 | `supersedes` | string or null | a prior spec filename, or `null` |
| 9 | `related` | list of strings | free text or URLs, or `[]` |

- Emitting a key not in this list, omitting a key from this list, or reordering
  the keys is invalid.
- `created` and `updated` are `YYYY-MM-DD`: four digits, hyphen, two digits,
  hyphen, two digits, zero-padded, with no time component and no timezone
  suffix. Any other encoding, including a full timestamp, is rejected.
- A key with no value is emitted with an explicit empty value — `null` for
  scalars, `[]` for lists. A key is never omitted, and a scalar key is never
  emitted as an empty string.
- `type` is capitalized exactly as shown and matches the type word in the
  document title. `status` and `source` are lowercase exactly as shown.
- Frontmatter is the single source of truth for type and status. The
  `## Summary` section carries no `Status:` line.
- A document that violates any of these rules is invalid; correct it before
  reporting the save as complete.

For a new save, `version` is `1`, `status` is `draft`, `created` and `updated`
are both the current date, `supersedes` is `null`, and `source` is
`start-from-request` or `capture-existing-plan` per the entry mode. Set
`tracking` after a tracking item is created, otherwise leave it as `[]`.

#### Source and Evidence

Every generated document contains exactly one `## Source and Evidence` section,
placed immediately after `## Summary` and immediately before `## Scope`, with
these five labelled bullets, always present and in this order:

1. `Decisions:` — choices the user made or confirmed during planning.
2. `Codebase findings:` — file paths, symbols, or behavior observed by reading
   the repository.
3. `Artifacts:` — logs, command output, screenshots, traces, or failing tests.
4. `Research:` — external links or documentation consulted.
5. `Assumptions:` — statements believed true but not verified.

- Never invent evidence. A bullet with nothing verified is written as
  `None recorded.` It is not deleted, and it is not filled with plausible
  content.
- Anything that would require codebase inspection to confirm, and was not
  inspected, belongs under `Assumptions:` or the selected route's existing
  details, never under `Codebase findings:` or `Artifacts:`.

For a spec set only, generate one non-empty shared contract region under the
`## Contract (normative)` section immediately after `## Scope`, retain it as
one exact string, and copy that same string into every generated spec. Never
regenerate, customize, or reformat the region per repository.

The shared region must:

- sit under a `## Contract (normative)` heading;
- use exactly one matching marker pair per spec, with each marker alone on its
  own line:

  ```text
  <!-- contract:begin <ID> -->
  <!-- contract:end <ID> -->
  ```

- replace `<ID>` with one shared artifact name in kebab-case `[a-z0-9-]`;
- open by stating that the region is normative, byte-identical across the set,
  overrides conflicting text elsewhere in the item, and must be edited
  identically in every item;
- pin every element crossing the boundary, including names, types, optional vs.
  null vs. omitted values, string encodings, filename and path patterns,
  ordering, and rejection rules;
- contain no repository-specific values; when a legitimate value varies by
  repository, state the complete permitted set instead of one repository's
  choice; and
- state that the contract region outranks every other section, including
  summary, scope, acceptance criteria, and implementation guidance.

A named standard alone is not a sufficiently precise encoding. If the shared
artifact is underspecified or its contract content would be empty, prompt the
user to define it instead of emitting the set.

### Step 2: Clarify

Before running the quality gate, ask clarification questions only within these
bounds:

- Ask only when the ambiguity is material: without an answer, the saved document
  would be wrong about scope, expected behavior, acceptance criteria, or
  evidence.
- Ask at most three questions, in one batch, and ask that batch at most once per
  save.
- Never ask about non-material ambiguity. Record it as an `Assumptions:` bullet
  or in the selected route's existing details instead.
- In Capture-existing-plan mode the questions must not reopen planning; they
  resolve the blocking ambiguity only.

### Step 3: Pre-save quality gate

Before writing any document to disk, run these checks in this order. Each is
either satisfied or converted, never silently skipped:

1. Scope is stated and bounded.
2. At least one explicit non-goal is recorded under `### Out of Scope`; every delivery route retains `## Regression Guards` with named commands or `None`; Spike omits it.
3. Every acceptance criterion has a consecutive `AC-n` identifier and an inline `(new)` or `(changed)` marker, and is testable — it names an observable outcome, not
   an intention — and can fail before the change. Move any criterion or clause
   that is already true at baseline to `## Regression Guards`. When retiring a
   feature, file, or command, include a criterion that checks for remaining
   references using the feature's general vocabulary (for example,
   "installer"), not only its file or symbol names. Reject a sponsor-judged
   criterion without a concrete question or an explicit paired `AC-n` in the
   same document. Reject a pair that is missing, sponsor-judged itself, or does
   not cover the part a check can decide. Reject sponsor-judged Chore criteria.
4. The feature evidence plan names every `AC-n` and each group's kind of check.
   The feature or change-set evidence statement names superseded tests for each
   `(changed)` criterion, or says none exist and a test is added; it says `None`
   when no criterion is `(changed)`. Every chore criterion names its deciding
   command. A sponsor-judged Feature or Change-set criterion names its pair and
   either a reachability inspection or its `checked on:` environment. The
   question is reserved for pre-merge review.
5. `## Source and Evidence` is populated as described above.
6. Record every unresolved decision that materially affects implementation in `## Open Questions`, or write `None` there. Keep the item out of Ready until that section reads `None`.

7. Every indicator in the hidden-complexity check has one recorded disposition in its required place. For a Spike spec, check instead that every `Q-n` names its indicator or `direct request`, its decision and its probe kind.

A check that cannot be satisfied from available information is converted into an
`Assumptions:` bullet, a route-details entry, or an `## Open Questions` entry
when it is an unresolved material decision, and the save proceeds. The
gate never expands the document into an implementation plan, a task breakdown,
or a dependency ordering, and it never blocks a save on a non-material gap.

### Step 4: Save the file

Run `date +%Y-%m-%d-%H%M%S` once to get the current timestamp. For a single
spec, create `<workspace root>/.spec/` if needed, then save to
`<workspace root>/.spec/<timestamp>-<slug>.md`. For a spec set, create `.spec/`
in each confirmed target repository if needed and save that repository's spec
there. Use the same timestamp and slug for every file in the set; identical
filenames in different repositories are expected.

Generate `<slug>` from the full spec title by: lowercasing; replacing spaces and punctuation runs with single hyphens; removing characters except `a-z`, `0-9`, `-`; collapsing repeated hyphens; trimming leading/trailing hyphens; truncating to ~50 characters at a word boundary.

Before offering to create any tracking item for a spec set, verify the saved
files mechanically:

1. Scan each file line by line while tracking fenced code blocks. Treat a marker
   as a delimiter only when it is an exact HTML-comment line outside a fence;
   marker examples inside fenced code blocks are prose, not delimiters.
2. Require exactly one contract region in each spec, with one begin marker and
   one later end marker whose IDs match the set's shared `<ID>`. The shared
   `<ID>` must match the documented kebab-case syntax `[a-z0-9-]`; an `<ID>`
   that does not match this syntax is invalid. The extracted contract content
   between the begin and end markers (excluding the marker lines themselves)
   must not be empty; empty contract content is invalid. Missing, malformed,
   duplicated, out-of-order, or mismatched markers are invalid.
3. Extract the outermost marker pair from the begin delimiter through the end
   delimiter, including the delimiter lines and their original bytes.
4. Compare the extracted regions byte-for-byte, whitespace and line endings
   included. Report the shared `<ID>` and a digest when they match.
5. On any mismatch or invalid region, do not create tracking items. Report every
   differing or invalid spec and stop. Never reconcile a mismatch automatically;
   deciding the correct contract is the author's responsibility.

### Step 5: Revising an existing spec

When the user asks to revise a spec that already exists under `.spec/` — "revise
that spec", "update the spec with this", "supersede that spec" — this step
replaces Step 4. Read the existing file before producing any revised content,
then ask the user which of the two outcomes they want:

**In-place update** — rewrite the existing file. Preserve `created`, `version`,
and `supersedes` unchanged. Set `updated` to the current date, `status` to
`revised`, and `source` to `revision`. Retain the existing
`## Source and Evidence` content and append new evidence rather than replacing
it.

**Superseding save** — write a new file under Step 4's naming rules. Its
`version` is the prior document's `version` plus one. Its `supersedes` is the
prior document's bare filename, with no directory component. Its `created` is
the current date, its `updated` equals its `created`, its `status` is `draft`,
and its `source` is `revision`. Carry the prior document's
`## Source and Evidence` content forward. Retain the prior file on disk, set its
`status` to `superseded`, and set its `updated` to the current date. Never
delete the prior file.

A revision changes only source-spec content. It never introduces a patch spec,
an implementation plan, or a task breakdown. Steps 2 and 3 apply to a revision
exactly as they do to a new save.

Specs saved before this format existed have no frontmatter and no
`## Source and Evidence` section. Do not migrate them and do not reject them on
read. Revising such a document produces a conforming document: supply `created`
from the document's filename timestamp date, treat the prior document's
`version` as `1`, and write `None recorded.` for evidence bullets that cannot be
reconstructed.

### Step 6: Prompt for tracking item creation

After a single spec is saved, or after a spec set is saved and passes byte-level
verification, ask the user:

> Spec saved to `<path>`. Would you like to create a tracking item from this spec: GitHub repo issue, GitHub project item, or none?

For a single spec, run the selected operation below. For a set, apply the user's
choice to each target repository and create one tracking item per repository
using that repository's saved spec. For GitHub operations on a set, add explicit
`--repo <owner>/<repo>` targeting so each command operates on the correct
repository:

- **GitHub repo issue**: `gh issue create --title "<spec title>" --body-file <path>` (for a set: add `--repo <owner>/<repo>`)
- **GitHub issue added to a project**: ask for the project title if needed, then run `gh issue create --title "<spec title>" --body-file <path> --project "<project title>"` (for a set: add `--repo <owner>/<repo>`)
- **GitHub project draft item**: ask for the project number and owner if needed, then run `gh project item-create <project-number> --owner <owner> --title "<spec title>" --body "$(cat <path>)"` (for a set: ensure the item title and body reference that specific target repository's spec)
- **None / decline**: acknowledge and stop

Do not create a tracking item by default; wait for the user's choice.

If the user declines, retain the saved and verified specs without creating
items. If creation succeeds for only part of a set, report exactly which
repositories and item URLs succeeded and which failed, then stop without
silently retrying.

---

## Issue Type Guidelines

**Feature**: Added behavior, including work that both adds and changes behavior unless the sponsor splits it.

**Change-set**: Changed or fixed existing behavior, including bug fixes.

**Chore**: Settled maintenance whose every criterion a command decides.

**Spike**: Approved questions whose knowledge deliverable informs a later spec or decision; use `@spike.md`.

---

## Initial Issue Description

$ARGUMENTS
