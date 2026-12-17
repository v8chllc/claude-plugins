---
name: spec
description: "Interactive planning skill: build a feature, change-set, chore, or spike outline iteratively, then save to a .spec file and optionally create a tracking item"
---
# Spec Planning Skill

## Overview

This skill supports two entry paths and one save phase:

1. **Start-from-request mode** — produce and refine a concise numbered outline on every turn
2. **Capture-existing-plan mode** — convert a previously discussed outline or plan into a saved spec
3. **Save phase** — triggered by the user; generate one spec per target repository, verify any shared contract, and offer to create tracking items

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
4. Ask clarification questions only under the bounds in Phase 2, Step 2, and never in a way that reopens planning. Otherwise, encode uncertainty as assumptions.
5. Proceed directly to Phase 2.

---

## Phase 1: Outline Loop

### On initial invocation (`/spec <text>`)

1. Read `@CLAUDE.md` and `@README.md` silently for project context. Carry forward only details relevant to the described work.
2. Route the item from its criteria as **Feature**, **Change-set**, **Chore**, or **Spike** (see guidelines below).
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
- **Change-set outlines** should cover existing behavior, intended behavior,
  affected scope, compatibility, and regression test evidence. For a bug fix,
  include the symptom, reproduction, and expected and actual behavior.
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
| `several-writers` | A field or record the work changes is written by more than one code path |
| `aggregated-or-unknown` | A new value is summed, averaged or otherwise aggregated, or can be unknown |
| `major-upgrade` | A dependency or framework moves to a new major version, or is replaced |

An indicator that applies is a spike by default. Treat an indicator you cannot rule out as one that applies. Give each one exactly one disposition:

- `spike`: write a question that names the spec decision it informs.
- `settled`: list every writer or aggregation site as `path:line`, with the search that found them. A summary is not enough. Only `major-upgrade` can never be `settled`, because reading does not show what happens when the code runs.
- `not applicable`: give the reason, citing what you read.
- `waived`: only the sponsor waives an indicator. Record the sponsor's reason.
- `probed`: cite the findings of a finished spike.

If at least one indicator is proposed as `spike`, show the sponsor every indicator
with its disposition and its citation, reason or question in one plain-text
message and wait for the reply. The sponsor approves or declines each spike;
a declined spike becomes `waived`. When no indicator is proposed as `spike`,
record every disposition in its required place and continue without waiting.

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
- Questions replace acceptance criteria. The rules and gate checks for acceptance criteria, Regression Guards and evidence plans do not apply.
- Number questions `Q-1`, `Q-2` and so on. Each names its indicator (or `direct request`), the spec decision it informs, and its probe kind: `trial port`, `trial change` or `data probe`.
- A question may ask for options and tradeoffs. It does not need an answer a command can decide.
- Findings follow `@references/spike-findings.md`.
- A Spike item is Ready when every question names those three things and `## Open Questions` reads `None`.

### Step 1: Generate the spec

Using the current outline as the source of truth, first determine whether the work
targets one repository or a spec set. A **spec set** is two or more specs generated
from a single outline, each targeting a different repository, whose implementations
must interoperate or remain in lockstep.

- If the outline names or implies more than one repository, ask whether the work is
  a spec set and ask the user to confirm the complete target-repository list before
  generating files. Do not infer a partial target list.
- A single-repository spec carries no contract region: produce
  one Markdown document using the template selected by the route, omit the `## Contract (normative)`
  section, and continue with the existing save and tracking-item flow.
- For a confirmed set of N repositories, produce N Markdown documents from the one
  outline using the template selected by the route, with one document targeted to each repository. Keep
  repository-specific implementation guidance outside the contract region.

Use the Spike route above for knowledge questions. For other work, choose exactly one route from the criteria before writing any spec. Work that
adds behavior is a **Feature**; work that changes or corrects existing behavior
is a **Change-set**. Settled maintenance is a **Chore** only when every criterion
is mechanically checkable and a command decides it. Work that both adds and
changes behavior is a **Feature**, unless the sponsor chooses to split it at
spec time; save each part as its own spec with its own route. A large change
that is effectively new behavior is the sponsor's decision at spec time.
An item with a sponsor-judged criterion is a Feature or Change-set, never a
Chore. Route from the underlying behavior, even when its final presentation or
wording needs the sponsor's judgement.
Select `@feature.md`, `@change-set.md`, `@chore.md`, or `@spike.md` for that route. The
title starts with the route name. Do not combine
route templates or add optional sections to them. A confirmed spec set adds
only the required `## Contract (normative)` section described below.

Apply these content rules to every generated spec:

- **Title**: the first line is `# <Type>: <Title>`, with the route name as `<Type>`.
- **Summary**: type, intent, value, and current context
- **Source and evidence**: exactly one `## Source and Evidence` section, placed
  immediately after `## Summary` and immediately before `## Scope`, containing
  these five labelled bullets, always present and in this order: `Decisions:`
  (choices the user made or confirmed during planning), `Codebase findings:`
  (file paths, symbols, or behavior observed by reading the repository),
  `Artifacts:` (logs, command output, screenshots, traces, or failing tests),
  `Research:` (external links or documentation consulted), and `Assumptions:`
  (statements believed true but not verified). Never invent evidence: a bullet
  with nothing verified is written as `None recorded.` — it is not deleted and it
  is not filled with plausible content. Anything that would require codebase
  inspection to confirm, and was not inspected, belongs under `Assumptions:`,
  never under `Codebase findings:` or `Artifacts:`.
  Read every repository you cite under `Codebase findings:` from its default
  branch as it stands on its remote: fetch first, and read without changing any
  checkout or working tree. End the findings read from each repository with
  `Read at <remote>/<branch> <short commit>.`, using the commit you read; a
  revision keeps each retained `Read at` line with the findings it covers.
  Cite
  sponsor decisions and governing-document rules here rather than restating
  them as outcomes.
- **Scope**: in scope, out of scope, affected surfaces. Put configuration values under `### In Scope` unless they are outcomes to verify. List an edge case there only when the specified change introduces that failure mode; entries are non-binding unless promoted to an acceptance criterion.
- **Route-specific details**:
  - Feature: users/personas, user story, behavior, UX/API/data states
  - Change-set: existing behavior, intended behavior, affected scope, compatibility, and regression test evidence; for a bug fix, include the symptom, reproduction, and expected and actual behavior
  - Chore: category, current state, desired end state, risk if deferred, compatibility constraints
  - Spike: questions, their indicators, the decisions they inform, and probe kinds
- **Acceptance criteria**: clear, concise, observable outcomes; prefer Given/When/Then when it reduces ambiguity. Number every criterion in the issue `AC-n` in sequence, and mark it inline `AC-n (new):` or `AC-n (changed):` for every route. A criterion that depends on a state the user reaches through an operation must state that real path, including the state and operation. A canonical fixture may count as the real path when built by the real operation or tied to its output by a passing conformance test beside the fixture; a stored snapshot without that test does not count. The fixture is optional; a journey step may be simpler. Every criterion must be satisfiable by changes in the spec's own repository before merge. Put an outcome that needs another repository's change in that repository's work item. Do not make updating planning records after merge an acceptance criterion. Make a sponsor decision, governing-document rule, or configuration value a criterion only when it is an outcome to verify. When the work retires a feature, file, or command, include a criterion checking for remaining references by the feature's general vocabulary (for example, "installer"), not only its file or symbol names. Pin the exact shape only for an interface another consumer depends on. Leave the deciding check to the verifier, except that each Chore criterion names its deciding command. State the outcome rather than its implementation or test design.
- **Sponsor-judged criteria (Feature and Change-set only)**: when an outcome can
  only be judged by the sponsor, end the criterion with
  `— sponsor judgement: <question> — paired with AC-<n>` in place of a deciding
  check. Write a specific question the sponsor can answer at pre-merge review,
  and name a separate criterion whose check decides the part that can be
  automated. The paired criterion must describe that checkable outcome; the
  sponsor-judged criterion must describe how to reach the state being judged.
  The sponsor judges the outcome at pre-merge review. A verdict is not a
  regression test, so the paired criterion is the lasting guard.
  When the sponsor must check hardware, purchases, push notifications, or a
  physical device, use `— sponsor judgement: <question> — paired with AC-<n> — checked on: <environment>`.
  Name the environment in nonempty text. Use `— checked on:` only on a
  sponsor-judged criterion. The named environment replaces the reachability
  check for this form. Keep the paired criterion.
- **Regression guards**: under `## Regression Guards`, list specific invariants to preserve in plain language. A command is optional. A guard never merely repeats the quality commands. Keep the section for delivery routes and write `None` when there are no guards. Spike omits this section. When a spec set includes two repositories and either one's repository profile names the other in `synchronized_with`, resolved the way Step 7 resolves the tracking fields, add this guard to every spec in the set: "Files present in both repositories that are byte-identical before the change stay byte-identical after it; files that differ keep only the differences they had before, plus any per-toolchain adaptation the spec names."
- **Chore implementation guidance**: record the settled approach, likely areas touched, and constraints the change must keep in `## Implementation Guidance` before `## Open Questions`.
- **Feature evidence plan**: group every criterion by its `AC-n` identifier and state each group's kind of check: rendering test or journey, automated test, assertion or search, or inspection. Name the kind of check, not its test design.
- **Sponsor-judged evidence**: in a Feature evidence plan, identify the paired
  criterion's deciding check and the sponsor-judged criterion's reachability
  check and reproduction steps. For a Change-set, retain that pairing and
  reachability in the acceptance criteria so the delivery workflow can prepare
  the sponsor's review. For a row carrying `— checked on:`, name its sponsor
  environment and the paired check without requiring a verifier reachability check.
- **Open questions**: record every unresolved decision that materially affects implementation in the final `## Open Questions` section. Write `None` when there is no such decision. An item moves to Ready only when its `## Open Questions` section reads `None`.
- **Length**: size the spec to the work it describes. About 1,500 words is
  typical for an average spec, not a limit. A small change needs fewer words,
  and shorter is correct for small work; broad or multi-surface work may need
  more. Never pad a spec to reach a typical length, and never drop material
  scope, acceptance criteria, or evidence to shorten one. Length
  never justifies skipping the pre-save quality gate or deleting
  `## Source and Evidence` or another section the work needs.

Use exactly the selected route template's sections, with no optional sections.
For a confirmed spec set only, add the required `## Contract (normative)`
section immediately after `## Scope` and before the route's Details section.
This is the sole exception to the exact-section rule. A single-repository spec
has no Contract section. Keep `## Open Questions` as the final section.
Do not invent facts that require codebase inspection; mark them as assumptions
and keep all five `## Source and Evidence` bullets.

For a confirmed spec set, generate the shared contract region once and copy that
exact string into every spec. Never regenerate, adapt, or reformat it per repository.
Each generated spec must contain exactly one contract region under that
`## Contract (normative)` heading, delimited by HTML comments alone on their own
lines:

```text
<!-- contract:begin <ID> -->
<shared normative content>
<!-- contract:end <ID> -->
```

- Replace `<ID>` with one shared identifier that names the shared artifact, is
  kebab-case `[a-z0-9-]`, and is identical across the set. The begin and end IDs
  must match.
- Open the region content by stating that it is normative, byte-identical across
  the set, and overrides conflicting text elsewhere in the item. The contract
  region outranks every other section, including summary, scope, acceptance
  criteria, and implementation guidance.
- Pin every element crossing the boundary: names, types, the distinction between
  optional, null, and omitted, string encodings, filename and path patterns,
  ordering, and rejection rules. A named standard alone is not an encoding.
- Include no repository-specific values. If a value legitimately differs by
  repository, state the complete permitted set in the shared region.
- Do not emit an empty contract region. Ask the user to define the shared artifact
  when the contract content is missing or underspecified.

### Step 2: Clarify (bounded)

Before running the quality gate, you may ask clarification questions, bounded as
follows:

- Ask only when the ambiguity is material: without an answer, the saved document
  would be wrong about scope, expected behavior, acceptance criteria, or
  evidence.
- Ask at most three questions, in one batch, and ask that batch at most once per
  save.
- Never ask about non-material ambiguity. Record it as an `Assumptions:` bullet instead.
- In Capture-existing-plan mode the questions must not reopen planning; resolve
  the blocking ambiguity only.

### Step 3: Pre-save quality gate

Before writing any document to disk, run these checks in this order. Each is
either satisfied or converted — never silently skipped:

1. Scope is stated and bounded.
2. At least one explicit non-goal is recorded under `### Out of Scope`.
3. Every acceptance criterion states an observable outcome. Require `AC-n (new):` or `AC-n (changed):` on every criterion, and
   ensure every state-dependent criterion names the real operation that reaches
   the state. When the work retires a
   feature, file, or command, a criterion must check for remaining references
   by the feature's general vocabulary (for example, "installer"), not only
   its file or symbol names.
   For every sponsor-judged criterion, reject an empty or missing question or
   a missing `paired with AC-<n>` reference. Check that the referenced AC exists,
   differs from the sponsor-judged AC, and has an outcome a check can decide.
   Reject sponsor-judged criteria in Chore specs. Reject `— checked on:` on
   other criteria or with an empty environment.
4. `## Source and Evidence` is populated per the content rules above.
5. Every unresolved decision that materially affects implementation is resolved
   through bounded clarification or recorded in `## Open Questions`. Write
   `None` there when none remain, and keep the item out of Ready until then.
6. The route follows the criteria, and the spec has exactly the selected
   template's sections. A confirmed spec set has only one additional section:
   `## Contract (normative)` immediately after `## Scope` and before the route's
   Details section; a single-repository spec has
   no Contract section. For Feature, the evidence plan enumerates every `AC-n` and names
   the kind of check. For Chore, each criterion has
   a deciding command. For delivery routes, check that Regression Guards lists
   concrete invariants or reads `None`.
7. Every indicator in the hidden-complexity check has one recorded disposition in its required place. For a Spike spec, check instead that every `Q-n` names its indicator or `direct request`, its decision and its probe kind.

Correct an invalid route, section layout or criterion form before saving.
A gap in available information is converted into an
`Assumptions:` bullet or an `## Open Questions` entry when it is an unresolved
material decision, and the save proceeds. The
gate never expands the document into an implementation plan, a task breakdown, or
a dependency ordering, and it never blocks a save on a non-material gap.

### Step 4: Save the file

Save every spec under `.spec/` at the root of the repository where the skill
runs. Run `date +%Y-%m-%d-%H%M%S` once to get the timestamp.
Name a single spec `<timestamp>-<slug>.md`. Name each spec in a set
`<timestamp>-<repository name>-<slug>.md`, using the target repository name
without its owner. Use the same timestamp and slug for the whole set.

Generate `<slug>` from the full spec title by: lowercasing; replacing spaces and punctuation runs with single hyphens; removing characters except `a-z`, `0-9`, `-`; collapsing repeated hyphens; trimming leading/trailing hyphens; truncating to ~50 characters at a word boundary.

Before writing any member of a set, resolve the destination for every target
and check whether any two destinations identify the same file under the local
filesystem's path rules, including case-insensitive paths and existing aliases.
If they collide, report the conflicting repositories and paths and stop before
saving or filing. Keep the prescribed filenames.
Once the checks succeed, create `.spec/` if needed and save the specs.

### Step 5: Revise an existing spec

Read the existing source spec and use the selected route template to prepare the
revision. Retain its `## Source and Evidence` content and append new evidence.
Add that section when absent, using `None recorded.` for evidence that cannot be
reconstructed. Apply Steps 2 and 3 to the revision exactly as for a new save
before writing it.

If the source is already at the Step 4 save location with the correct filename
form, revise it in place using the selected route template. Otherwise save the
revision under Step 4. For a set, retain the shared timestamp and slug when
revising in place. If the set needs a new save location or filename, save all
members together under Step 4. Apply Step 4's destination check to all members
before any revision write, including an in-place set revision. The check is
between targets, so an in-place revision can update its own source. Include
every member in Step 6.

A revision changes only source-spec content. It never introduces a patch spec, an
implementation plan, or a task breakdown.

### Step 6: Verify a spec set

Skip this step for a single spec. Verify a spec set after writing every member,
including when the sponsor declines tracking items.

1. Scan each saved file line by line, tracking fenced code blocks. A delimiter
   counts only when it is an exact HTML-comment line in the format in Step 1,
   outside a fence.
2. Require exactly one region per spec, with a begin marker and a later end
   marker using the same nonempty ID. The ID matches `[a-z0-9-]+`. Require
   nonempty content between the two markers. Treat missing, malformed, duplicate,
   out-of-order or mismatched markers as invalid.
3. Extract each region from the begin marker through the end marker, preserving
   the delimiter lines and their original bytes. Compare the regions
   byte-for-byte, whitespace and line endings included.
4. On success, report the shared `<ID>` and a digest of the verified region.
   On failure, report every differing or invalid spec and stop. Do not create
   tracking items. Never reconcile or normalize the regions automatically.

### Step 7: Create tracking items

Report every saved path and list every hidden-complexity disposition in the save
report before creating any tracking item. Include the shared ID and digest for a
verified set.

#### Resolve the tracking profile and ask

For each target repository, resolve `tracking` and `coordination_repository`
field by field. Read its steering file's repository profile first. When the
skill runs from a workspace holding the target repository, fill any missing
field from that workspace steering file's matching named child block, then
its child repository defaults. Use `required` for unstated `tracking`.
Apart from the Phase 1 project-context reads, read only steering files for
profile guidance outside this skill.

For a set, require one coordination repository to resolve for every target
before offering coordination filing. When the targets resolve to different
repositories, or some resolve a coordination repository and others do not,
report each target and its resolved destination or absence, and stop without
offering filing or making any external changes.

When a coordination repository resolves for the work, ask exactly:

> Create tracking items: new coordination issue, add to existing coordination issue `<URL>`, or none?

When no target resolves a coordination repository, ask exactly:

> Create a repository issue, or none?

Create nothing until the sponsor chooses. If the choice is none, retain the
saved specs and stop. For a set mixing `tracking: none` and `tracking: required`,
ask the sponsor how to proceed before creating anything. Resolve Status,
Priority and labels without asking the sponsor.

#### Check the filing destinations

A Spike requires a coordination repository. If none resolved, report the
missing destination and keep the saved Spike without filing it.

For a coordination choice, find the one board that holds the coordination
repository's open issues. Ask the sponsor which board to use if there is no
such board or more than one. Use an existing coordination issue only if it is
open, belongs to the resolved coordination repository, and is on the board.
If validation fails, stop and report before creating sub-issues.

When all targets have `tracking: none` and several saved specs could supply
the coordination issue body, ask the sponsor which one to use. For Spike and
other forms without sub-issues, reuse a selected existing issue only if its
body already matches the selected spec. Otherwise stop and report the
mismatch. Reuse keeps the existing body intact.

Before any GitHub mutation, use live destination metadata to check visibility
and audience for the entire selected filing. Compare each destination's
audience with the authorized audience of every planned issue title and body,
including the saved specs, the overview or Parts additions, and the repository
names, URLs and work summaries they disclose. Check the labels, board placement and any
parent or blocking links, including what each endpoint would expose. Confirm
publication authorization separately from the filing choice.
If the audience is uncertain or any write would disclose material outside its
authorized audience, report the boundary privately to the sponsor and stop
before creating, editing, labelling, adding to a board or linking any item.
Keep the required bodies intact. Reapply the check if material or its
destination changes before publication.

#### File the selected items

For the repository-issue choice, file each selected spec in its target
repository with its saved body, using
`gh issue create --repo <owner/repo> --title "<spec title>" --body-file <spec path>`.

For a coordination choice, use the applicable form:

- **Spike**: File one issue in the coordination repository with its Spike spec
  as the body and no sub-issues. When tracking both a planned item and its
  Spike, record the blocking dependency from the hidden-complexity check.
- **All targets have `tracking: none`**: Use the spec itself as the coordination
  issue body, with no sub-issues.
- **Repository sub-issues**: Create one issue per target repository whose
  `tracking` is `required`, with its saved spec as the body. For a new coordination
  issue, fill the title and body from `@coordination.md`, including one Parts
  line per created sub-issue, and file it in the resolved coordination repository.
  Attach each sub-issue with
  `gh issue edit <coordination issue> --add-sub-issue <issue URL>`. For an
  existing coordination issue, reread its live body immediately before editing.
  Append one Parts line per new sub-issue using the format from
  `@coordination.md`, adding that section if needed. Preserve the rest of the
  body. Add a sub-issue to the board only when it lives in the coordination
  repository.

Add a new coordination issue to the board with Status `Backlog`. Choose its
Priority from the board options based on urgency and delivery impact. Apply
one repository-scope label per participating repository to the coordination
issue, using each repository name without its owner and creating missing
labels. Preserve an existing coordination item's Status and Priority.

Read back every created or edited issue body and match it to its source file.
Verify each sub-issue's parent and the coordination issue's Status and
Priority. Report every URL. On partial creation, stop without retrying.
Report which repositories and item URLs succeeded and which failed, and
identify any items that were not attempted.

---

## Route Guidelines

**Feature**: Criteria add behavior, including an addition mixed with changes to existing behavior.

**Change-set**: Criteria change or correct existing behavior, including bug fixes, refinements, and behavior-changing tech debt work.

**Chore**: Settled maintenance such as dependency, documentation, build, or style work whose every criterion is decided by a command.

**Spike**: Approved questions whose knowledge deliverable informs a later spec or decision; use `@spike.md`.

---

## Initial Issue Description

$ARGUMENTS
