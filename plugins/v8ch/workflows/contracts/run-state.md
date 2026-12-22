# Run state and published records

Run state lives on the run issue and the pull requests. Local scratch files are disposable and are never evidence.

## Authorship

The manager coordinates and records; it never writes review or evidence text. A read-only role, such as the plan agent, returns its text and the manager posts it unedited and reads the posted body back. A role with shell access, such as a reviewer, verifier, or chore check agent, posts its own result. The manager links that comment from the coordination record and reads it back. A failed post stops the run `BLOCKED`; the manager posts nothing in its place. The manager authors only its coordination records, terminal snapshot, plan when applicable, retrospective, sponsor decisions it witnesses, and finding disposition comments. Every role follows this rule.

Every fact has one owner. The run issue owns what belongs to the run: why it exists, its criteria, the plan, the coordination record, the snapshot, and the retrospective. Each pull request owns what belongs to its repository: the diff, the review cycles, the verification comment, and the merge. Neither restates the other; they link.

## The run issue

An issue in the resolved `coordination_repository`, created by the sponsor before kickoff. Each repository issue the run needs is one of its sub-issues. The manager reads it and writes comments on it, and never creates, edits, or closes an issue.

Before the run's home is confirmed, there may be no valid run issue to write to. If the run issue cannot be read, `coordination_repository` cannot be resolved or conflicts, or the run issue is outside that repository, the manager posts nothing: no coordination record, terminal snapshot, or retrospective. The terminal output carries the retrospective in the shape below and the signal states why the run stopped. A missing sub-issue for a repository whose `tracking` is `required` is checked after the home is confirmed; that stop uses the valid run issue for its record, snapshot, and retrospective. Each orchestrator's readiness and resolve steps specify its routing and signals.

A run issue can hold several runs: a retry after `NEEDS_REFINEMENT` is a new `run_id` on the same issue, a unit of work split across two pull requests gets one run per pull request, and a corrective run continues a pull request an earlier run left open. Every comment below carries its `run_id`.

## Corrective run

A corrective run is a new `run_id` on the same run issue that continues a pull request an earlier run left open and unmerged, to deliver scope the sponsor added or corrected after that run ended. It is not the next part of a split unit: that part starts only after the earlier one merges, opens its own pull request, and takes a baseline that includes the merge. A corrective run needs no merge, because it changes the pull request the earlier run opened.

- **Declared by the run issue.** A run is corrective only when the run issue's own text says this run continues an earlier run's pull requests. A kickoff, a comment, or an inference from open pull requests never makes it so. When an earlier run on the issue left a pull request open and unmerged and the run issue declares no continuation, readiness stops with `NEEDS_REFINEMENT`: whether to continue that pull request or open a second one is the sponsor's choice.
- **Checked at readiness,** for each pull request continued. It is open and unmerged; a merged one makes this a next-part run, so stop with `NEEDS_REFINEMENT`. Its head equals the `head_sha` in the earlier run's terminal snapshot; a head that moved means another writer pushed, so stop `BLOCKED`, naming the commit.
- **Checkout.** The run checks out the continued branch at that head in each repository's checkout, which must be clean.
- **Record.** Each repository entry carries `continues`: `{"run_id": "<earlier run_id>", "head_sha": "<its snapshot head_sha>"}`, or `null` in a run that continues nothing. `branch` and `pull_request` name the continued ones from the run's first record. `baseline` is the merge base of the continued branch and the default branch, so review and verification cover the whole pull request, not only this run's commits. The earlier run's records, snapshot, and retrospective are its history and are never edited.
- **Bringing the branch current.** When the default branch has moved and the pull request no longer merges cleanly, the builder brings the branch current before implementing. Where the profile's `merge_method` is `rebase`, it rebases the branch onto the default branch and pushes with `--force-with-lease=<branch>:<head_sha>`, the `head_sha` from `continues`. That push is the one force-push a run may make: only of the continued pull request's own branch, never a default branch, and only before this run's first review. Under any other merge method it merges the default branch in. The builder resolves a mechanical conflict, such as two version bumps to the same literal. A conflict whose resolution the acceptance criteria do not settle, because it would change behavior or choose between two rules, is a question for the sponsor, never the builder's call.
- **Plan.** The plan covers every criterion of the run issue as it now reads, earlier and added alike, and names which ones the continued head already satisfies, citing the earlier run's result comment. Citing is not verification: verification still covers every criterion.
- **Implement.** New commits on the continued branch. History is never rewritten except by the rebase above. A release step the pull request already carries past the default branch, such as a version bump, counts for this run and is not repeated.
- **Publish.** No new pull request. Return the continued one to draft and append a record naming it.
- **Review and verification.** The run's review budget is its own, never what the earlier run spent. Review continues the pull request's own history: the review capability's recovered scope, a delta from the last reviewed head, stands, because every cycle is given the current plan and verification still covers every criterion. An unchanged head covered by the latest clean review takes the no-delta path below; a revised plan alone does not require another invocation. Only when the last reviewed head is no longer an ancestor of the branch, as after the rebase above, does the first review cover the full diff from `baseline`. Check every criterion anew, even when the head is unchanged. The one exception is a result carried forward under the next bullet.
- **Verification carried forward.** In a corrective `feature-orchestrate` or `change-set-orchestrate` run, the fresh verifier carries forward a repository's latest verification result, the one whose URL the manager passed, when it confirms all of these at the source: the repository's current head equals the head that result names; its baseline equals the baseline recorded for that result's run; its repository issue body is unchanged since that result was posted; that result's outcome is `pass`; and its carried-forward dispositions and baseline quality comparison satisfy the current proof contract. The verifier then does not rerun that repository's own criteria, Regression Guards or quality commands. Joint criteria are always verified anew: every criterion on the run issue, and every criterion that names, or whose check runs against, more than one participating repository. A sponsor-judged row is carried forward only together with its paired criterion. A repository that misses any condition is verified in full. The verifier still posts a new result comment on the unchanged repository's pull request, with a row for every criterion and, in a feature run, the current complete frozen map. Each carried-forward row keeps its earlier disposition and links the result whose checks actually ran. `chore-orchestrate` carries nothing forward.
- **Terminal.** The run writes its own snapshot and retrospective; the retrospective names the run it continued.

## What each skill names

This contract is shared by every orchestrator skill. Each skill's `SKILL.md` has a "Run records" section that names four things:

- its **workflow**, the skill's own name, recorded in the required `workflow` JSON field;
- its **run identifier prefix**;
- its **heading word**, used in the plan and retrospective headings;
- its **phases**, the values `phase` may take, in workflow order;

plus any **extra record fields** it adds, and its proof comment. The examples below use `change-set-orchestrate`, whose `workflow` is `change-set-orchestrate`, whose prefix is `change-set`, and whose heading word is `Change Set`.

## Record types and workflow identity

Every orchestrator writes the same two exact markers: `<!-- orchestration-record`
for a coordination record and `<!-- orchestration-snapshot` for a terminal snapshot.
The manager also writes `<!-- orchestration-retrospective` on its retrospective;
change-set and feature managers write `<!-- orchestration-plan` on each accepted
plan revision. A decision's witness writes `<!-- orchestration-decision` on the
run issue. The change-set and feature verifiers and the chore check agent write
`<!-- orchestration-result` on their pull request evidence comments.
The spike check agent writes it on the run issue.
The review
capability's own marker continues to identify each review report.
The JSON object inside every orchestration marker requires `run_id` and `role`. A code-bound decision or result for one repository requires its full 40-character `head_sha`; a decision covering several repositories' code carries a sorted `heads` map from full `owner/repo` names to full 40-character SHAs. A feature result additionally carries the complete `frozen_commits` map. The terminal snapshot binds code through the full `head_sha` in each applicable `repos` entry. The plan and retrospective markers make no independent current-head code claim. The writer sets `role` to `manager`, `supervisor`, `verifier`, or `check_agent` as assigned below. Markers are records, not authority: a role value describes its claimed writer and grants no permission or authenticated identity. Scope authority stays with sponsor-approved issue-body edits, and merge authority stays with the sponsor.

The JSON object inside the coordination and snapshot markers requires `workflow`, exactly one of
`change-set-orchestrate`, `feature-orchestrate`, `chore-orchestrate`, or
`spike-orchestrate`, alongside
the required fields documented below. Each skill declares its own value; the
marker identifies the record type, never the workflow. Workflow-specific phases
and extra fields are interpreted using `workflow`.

Consumers select the exact marker for the record type, parse its JSON, and select
the current `run_id`; a snapshot is never a coordination record. Require a valid
`workflow` matching the run's selected skill and reject a missing, unknown, or
mismatched value rather than inferring it from the run ID. Resume from the latest
complete coordination record for that run and workflow.

This is a breaking format change: writers and readers use only these shared
markers, with no legacy-marker compatibility. Historical comments remain
unchanged. Roll out between runs with no pending corrective run dependent on the
previous format.

## Run identifier

One `run_id` per invocation: `<prefix>-<UTC YYYYMMDDTHHMMSSZ>`, such as `change-set-20260915T142530Z`. A correction after a terminal signal starts a new `run_id` and never edits an earlier record.

## Sandbox

A run works in its sandbox: the workspace that holds its repository checkouts, with their dependencies, env files, local services, databases and devices. Every role may use all of it without asking, and no such use is a deviation, whichever repository it belongs to. That includes switching commits, installing dependencies, using env files, starting services and devices, running local jobs, and migrating, seeding, resetting or deleting local databases.

- **Limits.** Shared and production data stay off limits, and secrets are never published. The only exception is a `spike-orchestrate` data probe making read-only calls to an external API or MCP server whose service and operations the Ready Spike item's `### In Scope` names, subject to stricter repository profile prohibitions and the existing checkpointed probe authorization. The explorer uses the tool's existing connection without reading or publishing credentials. Writes and unnamed services or operations remain forbidden; the check agent never calls the service. Each repository has one writer. While roles share a checkout at the same time, none of them switches commits, installs dependencies or resets a database.
- **Clean start.** A run needs an empty `git status --porcelain` in every checkout when it starts. Otherwise it stops and names the files. The branch does not matter: the run fetches and checks out what it needs. Changes the run made itself never stop it: it commits or discards them.
- **Nothing is put back.** Each role checks out what it needs when it starts. No role returns a branch, dependencies or a database to an earlier state. A role that commits, or a review whose fixer may commit, starts on the branch, not detached.
- **Checks.** A verifying or checking role checks out the exact commit, detached, in the repository's own checkout. It confirms the full SHA and an empty `git status --porcelain` before and after its checks. To run one commit's tests on another commit's code, it places the committed test files in the checkout, runs them and discards them.
- **Setup first.** When a commit needs different dependencies or migrations, use the repository's documented setup. Record a check as unable to run only after that setup was tried in the sandbox.
- **Isolated worktrees.** Create one, under the run scratch directory, only to break code on purpose, to use two commits at the same time, or for another stated reason the sandbox cannot do the check. Record the reason with the result.

## Baseline quality

In change-set, feature, and chore readiness, resolve the quality commands and
baseline for every repository before implementation. In a new run this is the
fetched default-branch head. For a corrective run it is the continued head's
merge base with the fetched default branch. Run the profile's complete quality
commands against that exact commit in its clean checkout, including documented
setup when needed. Then restore the continued branch at the checked head when
applicable. If a baseline command cannot complete after setup, stop
`QUALITY_FAILURES` before implementation and name the repository and command.
A command that completes and reports failing checks has a usable baseline.

The manager records each repository's **baseline failure list** as
`baseline_failures` in its entry in the coordination record. Each entry is
`{"command":"<profile command>","error":"<stable failure identity>","file":"<repository-relative file, or null>"}`.
Record every failing check or test. Include its test, check or diagnostic
identifier and error detail needed to distinguish unrelated failures. Omit
line and column numbers, absolute paths and volatile runtime text. Use a null
file only when the command reports no file for the failure. Use `[]` for a
completed baseline with zero failures, and `null` until the list is complete.
Preserve the list in subsequent complete records for the same baseline.

Compare head failures with the list by **error and file** while retaining the
command for provenance and retry. A head failure absent from the list is new.
**Re-run once** the failing command or test before counting a new failure.
Count only new failures that persist. A matching head failure is pre-existing
and leaves the gate passing. For example, the same diagnostic on a different
line in the same file matches, while a different diagnostic in that file is new.
Report both the persistent new failures and the remaining pre-existing
failures at the tested head. A failed head command that still cannot complete
after documented setup and the retry is a quality failure, since a completed
check is needed for the comparison. An incomplete baseline or head quality
command produces a failed quality row in final proof. Report the exact
command, which checkout was affected, and the inspected diagnostics. Route
that result to `QUALITY_FAILURES`.

The manager prepares the recorded list for the retained builder and gives it to
the orchestrated consensus-review wrapper as a separate input. The wrapper
passes it through the skill to its fixer. Independent verifiers and the chore
check agent use the baseline SHA and run the baseline commands themselves.
When verification cannot complete a baseline command, surface that command as
`QUALITY_FAILURES`. Where corrective verification is carried forward, reuse the
quality result at its identical head and baseline under the corrective-run
contract.

## Run scratch directory

Every temporary file a run writes lives in one directory, `.local/runs/<run_id>/`, under the directory the manager's session starts in: the prepared plan file, comment bodies written for `--body-file`, check scripts and their output, and any baseline or scratch checkout. No temporary file goes anywhere else, so one removal leaves nothing behind.

- The manager creates it at readiness, once the run's home is confirmed and before it posts anything, with `mkdir -p -m 700 ".local/runs/<run_id>"`, then `printf '*\n' > ".local/runs/<run_id>/.gitignore"`, so no repository reports the run's files as changes. It gives the directory's absolute path to every agent and skill the run dispatches. A resuming manager derives the same path from the `run_id` and the same starting directory, and creates it again if it is gone.
- An agent writes its temporary files only there, in a subdirectory named for its role and round, such as `verify-1/`. It never writes them to a checkout's tracked files, and never removes the directory. A baseline or scratch checkout there is always a Git worktree or clone, never a plain copy of files: tools that honor `.gitignore` skip a plain copy and report success with nothing checked.
- Published text never names the directory's absolute path. Cite a scratch file by its path inside the directory, such as `verify-1/checks.py`, and publish its content wherever a reader needs to re-run it.
- The manager removes the directory once, after the retrospective is posted, on every terminal path that created it: `rm -r -- ".local/runs/<run_id>"` from the same starting directory, then `git -C <checkout> worktree prune` in each repository checkout, so no worktree stays registered there. A file removed sooner, such as the prepared plan file, is removed with `rm -- <file>`.
- Never remove with `-f`, `--force`, or a short-flag group that contains `f`, such as `-rf`. Codex refuses a forced `rm` when approvals are off, as they are for a headless manager, so a run that relies on one leaves its files behind.

## Coordination record

A marker comment on the run issue, **appended** at every phase change and whenever a pull request opens. Never edit one. Each marker is complete, not a delta: a fresh manager resumes from the latest marker for the current `run_id`, and the earlier markers are the run's history.

```text
**change-set-orchestrate** run change-set-20260915T142530Z — phase `implement`

<!-- orchestration-record
{"workflow":"change-set-orchestrate","run_id":"change-set-20260915T142530Z","role":"manager","phase":"implement","repos":[{"name":"<owner/repo>","work_item":"<repository issue URL, or null>","baseline":"<sha>","baseline_failures":[],"branch":"<branch>","pull_request":null,"continues":null}],"plan":"<plan comment URL, or null>","plan_accepted":true,"relays":[{"approved_at":"2026-09-15T14:24:00Z","draft":null,"summary":"<what direction changed>"}],"deferred":[],"updated":"2026-09-15T14:25:30Z"}
-->
```

- The visible line is for a reader scrolling the issue; the marker below it is what a manager parses.
- `phase` is one of the phases the skill names. Publish precedes review in every skill: the review capability posts to a pull request and cannot create one, so a run that reviews first has no thread to post to, no fix loop, and no re-review.
- `work_item` is the repository's issue, a sub-issue of the run issue, or `null` where that repository's `tracking` is `none`.
- `plan` links the current plan revision. The plan's text lives only in that comment.
- **Clean-review coverage and no-delta record.** On resumption, reconcile any posted review without a completion record as described below before applying this rule. The current pull request head is covered only when it equals the reviewed head SHA named by the latest clean review comment on that pull request. Identify completed reviews from the manager-owned coordination records across runs on this pull request, in record-append order; the last completed review wins across reviewers and capabilities. Under `consensus-review`, a clean result requires a posted final-cycle comment URL and a terminal `REVIEW_COMPLETE` with a clean status or a `REVIEW_COMPLETE_WITH_FINDINGS` whose returned findings are all `declined` or `deferred` in the posted disposition comment that the advisory handoff below requires. Under `agent-tooling-review` or `content-review`, a clean result requires the latest posted cycle report at the current full head, its successful terminal signal, no open blocking or major finding, and a terminal disposition for findings outside the Noted list across all cycles, as `severity-review-loop.md` defines. `NO_DIFF`, an acknowledgment, a pending review, and any other `REVIEW_COMPLETE_WITH_FINDINGS` result never establish coverage. If the latest completed review’s result, head, or comment identity is missing or ambiguous, treat the head as uncovered. A clean review of an older head cannot cover a different current head, and an earlier clean comment cannot override a later review that changed the review state. Before starting a review invocation, the manager checks that identity and, when it matches, appends a distinct no-delta comment to the pull request naming the covering review comment URL and the unchanged head SHA. This is a no-delta record, not a review cycle or a new review comment; it does not count toward the review budget. Link the no-delta URL in the visible text of the next complete coordination record, without changing the record schema. For a revised plan, compare the unchanged pull request diff against every revised criterion, record the comparison and plan revision in that no-delta comment, and proceed to verification only if the diff still satisfies the plan. The sponsor may explicitly order a fresh review of the unchanged head; record that direction and use the normal review invocation gate. A moved or uncovered head requires review.
- `relays` is an append-only list of sponsor relays received by this manager, each `{"approved_at":"<UTC timestamp>","draft":"<path, or null>","summary":"<what direction changed>"}`. The next coordination record after receipt includes the new entry and preserves earlier ones. The status block for that turn names the same relay. The supervisor's local verbatim relay log is separate from this published summary.
- The baseline failure list is part of each delivery repository entry after readiness. See Baseline quality.
- `continues` names the earlier run and head a corrective run continues, or `null`; see Corrective run.
- `updated` is the UTC time the marker is written, read from the clock at write time (`date -u +%Y-%m-%dT%H:%M:%SZ`), never estimated or copied from an earlier record.
- `deferred` holds manager-owned records of scope pushed out of this run:
  `{"summary": "...", "reason": "...", "work_item": null, "repository": null}`. The optional `repository` is an `owner/repo` string naming one member of `repos`; absent or `null` means run-wide. A value outside the participating repositories is a record error the manager reports, never silently drops. Before each review invocation, prepare a filtered input of the unchanged canonical list containing only entries for that repository and run-wide entries. Never remove or edit an entry to tailor the review input. In a single-repository run the input remains the same list unless an entry explicitly names a different repository, which is a record error. The builder
  prepares the record and the manager preserves it. An authorized supervisor
  independently corroborates confirmed findings and may create separately
  tracked Backlog follow-ups under the supervise skill; when there is no
  supervisor, the sponsor receives the record. The manager and builder do not
  create issues. A follow-up issue is a separate planning artifact: its URL
  stays in the supervisor's local finding-to-issue mapping and sponsor report,
  never written back into this active run's `deferred` record, issue body,
  coordination comments, plan, snapshot, or pull request evidence.
- A skill's extra record fields sit beside these. They never rename or repurpose a shared one.
- The record holds identity — URLs, SHAs, branch names — and the run's own state. It never copies a pull request's state, such as open, a review score, or check results; read those from the pull request.
- Only the manager writes markers, one at a time.

### Review invocation gate

On resumption, reconcile any review report from the authenticated poster
described below for this run whose invocation has no completion record,
before deciding clean-review coverage or whether the budget is spent.
Recover the review agent's actual
returned terminal result and match its reviewed head and comment URLs to the
posted review. Follow the capability's normal handoff and append the one
completion record when the invocation ends. If the agent is still running or
its result is unavailable, record which posted review awaits the agent's result
and hold further dispatch and verification. A review marker alone cannot
supply a terminal result or establish clean coverage.

Before a new review invocation, apply the clean-review coverage and no-delta
rule above, unless the sponsor explicitly ordered review. Resolve the pull
request from the latest record. Read all pages of the pull request's comments.
Resolve the authenticated GitHub review poster login via `gh api user --jq .login`.
For all review capabilities, consider only comments whose platform-reported
author matches that login. If the login cannot be resolved, report the gap and
hold dispatch. Count distinct `invocation` values in valid consensus-review,
agent-tooling-review and content-review markers whose `run_id` equals this run's. A marker without
the pair does not contribute to the count. Check that the count is below the
repository's review budget, then use count plus one as the next `invocation`.
Pass that number and the run's `run_id` to the review agent. All cycles in this
invocation use the same pair, including each agent-tooling-review or content-review cycle after a
fix. An invocation that posts no comment is not counted.

Validate every `deferred.repository` against the run's repository set and pass
only entries for this repository and run-wide entries without changing the
canonical list. Read the PR's current head from the platform, confirm it equals
local `HEAD`, and pass the matching SHA to the review agent. Fetch the latest
coordination record's plan comment verbatim into a readable, non-empty scratch
file and pass it with `plan_source` set to `supplied: <plan comment URL>`. For a
workflow without a plan comment, follow its run-state overlay for issue-body
context. Repeat these checks for each new invocation and use the latest plan
revision and observed head.

For a change-set or feature consensus-review invocation, also put the applicable
Acceptance Criteria and Regression Guards sections from the run issue and the
repository work item into a separate, non-empty readable scratch file. Label
each source with its issue URL, preserve its wording and `AC-n` identifiers
verbatim, and omit only absent sections. Include any shared criteria and guards
from the run issue alongside the repository sections. Pass this file as the
skill's criteria and guards input. Also pass the repository's recorded baseline failure list as a separate `baseline_failures` input to the wrapper and skill. A missing or incomplete list stops dispatch. Remove the prepared files with `rm -- <file>`
when the review returns or dispatch is abandoned. For agent-tooling-review or content-review,
recover the next cycle number through the capability's bundled poster before
each cycle dispatch as `severity-review-loop.md` defines.

After each invocation returns, append one complete coordination record whose
visible text names the reviewed head, the terminal signal, and the review
comment URL or URLs. This record is the source for clean-review coverage. Use
the invocation count for budget usage and the completed result and posted
report for reviewed coverage.

### Advisory consensus-review handoff

`REVIEW_COMPLETE_WITH_FINDINGS` is a completed, posted review of `reviewed_sha`, with the posted report's `score` and `status`. Its `review_url` names the report; `open_findings` gives ordered `{id, section}` pairs. An ordinary advisory return has `passing` or `failing` status and `Should Fix` entries only. When an orchestrated fix needs a choice the issue leaves open, the handoff returns entries from both finding sections, as applicable, without applying or committing a repair. For this route require the review wrapper's separate `choice_handoff` containing the exact `review_url` and full `reviewed_sha` it observed for `CALLER_CHOICE_REQUIRED`, plus the validated `choices` from that invocation's fix log. The URL and SHA must match the terminal signal and posted review. Each choice identifies its `finding_id` in both the posted review and `open_findings` and gives a nonempty `diagnosis`, `reproduction`, and `choice`, at least two distinct nonempty `options`, and `protected_class` of `safety`, `privacy`, `authorization`, `data_loss`, or `null`. Require at least one choice and reject duplicate finding ID and choice pairs. Without matching provenance and validated choice facts, stop before repair or verification on a builder-choice handoff or any `Must Fix` entry.

Apply the choice handling in `finding-policy.md` to each affected finding before authorizing its repair. Treat the fix-log facts as evidence and evaluate the proposed choice against approved scope and the protected categories. Ask the sponsor about a protected choice and record their decision before authorizing that repair. For another in-scope choice, apply the retained builder's existing choice or send the validated context to that builder to make and report one. Verification waits while any required disposition remains open or a protected choice awaits the sponsor. Confirm that the pull request's current head and local `HEAD` both equal `reviewed_sha` before deciding or verifying; a mismatch returns to the review invocation gate. Read the report at `review_url` for the finding text. Do not infer a clean review from the passing score alone.

For each returned finding, record exactly one decision on the pull request against `reviewed_sha`: `declined` only with a reproduction showing the finding is wrong, `deferred` with a work-item record in the run's `deferred` list, `fix_requested`, or escalated to the sponsor with a `orchestration-decision` marker. Record all IDs and sections in signal order and post the complete disposition comment before verification. A decision to defer without a filed issue still gets a work-item record for the authorized supervisor or sponsor; the manager does not create the issue. A `fix_requested` decision is provisional; `declined` and `deferred` are terminal. If any ID is missing, duplicated, or undecided, stop before verification. A head with all findings declined or deferred may continue to verification or scope on that same reviewed SHA. That review is then the clean review covering that head for freeze and merge-ready.

For `fix_requested`, before dispatching a selected repair, check it against the evidence sources the sponsor approved (the approved issue text and the run's recorded `orchestration-decision` markers and relays). Send only the selected IDs, their report text, and any validated choice context or sponsor choice that applies to those selected IDs to the retained builder. The builder makes only those changes and commits a new head. Before dispatching the next review, the manager records any builder choices from this repair in the pull request body. Append the coordination record for that correction, then use the normal review invocation gate to prepare and invoke a fresh review of the new head. Never re-invoke an unchanged head to clear advisory findings, and never verify, scope, or freeze the builder's unreviewed head. After a completed review passes on the repair head and no longer returns a selected original finding, post a terminal disposition comment marking each such finding `fixed`; name its repair commit and the fresh review's `reviewed_sha`. Verification and scope remain blocked until every provisional `fix_requested` entry has this terminal record. The fresh review can return the advisory signal again; apply this section to its open findings and repeat within the remaining budget. If no invocation remains, apply the spent-budget stop before assigning any builder change that would leave an unreviewed head.

### Spent consensus-review budget

When the `consensus-review` budget is spent and a finding that needs a disposition under the finding policy remains open, stop `BLOCKED`. Use the finding IDs still open in the final invocation's posted report and any finding IDs that the manager's existing disposition records still show as open. Set `details.question` to exactly `Review budget spent with open findings: <finding IDs>`. If no finding remains open but the current head lacks a clean review, stop `BLOCKED` and identify the uncovered head in `details.question`.

## Plan comment

Posted on the run issue once the plan is accepted, before implementation. A correction round posts the next revision as a new comment; an earlier revision is never edited.

```markdown
### <heading word> plan — run <run_id>, revision <n>

<the accepted plan, as the plan agent returned it>

<!-- orchestration-plan
{"run_id":"<run_id>","role":"manager","workflow":"change-set-orchestrate|feature-orchestrate","revision":1,"written":"<UTC>"}
-->
```

The manager appends this marker to every accepted plan revision, after the
unaltered plan text. `revision` is the heading's integer revision; the plan
records intended work and makes no current-head code claim. A corrective plan
that cites an earlier result still leaves code coverage to current-head review
and verification.

## Pull request body

Each pull request links both ways:

- `Closes #<n>` for its own repository issue, when `work_item` is not `null` and this pull request completes that issue. Same repository only. When a unit of work is split across pull requests, only the last one closes the issue; each earlier one names it on a plain line, `Part of #<n>`, so merging it leaves the issue open for the rest.
- A `## Builder choices` section. Include one bullet per choice stating what the builder chose and what it did not choose, or `None` when there are no choices. Builders report choices to the manager, who updates the section before the next review or verification.
- One plain line naming the run issue: `Run: <run issue URL>`. Never a closing keyword: a cross-repository keyword closes the run issue when the first pull request of a pair merges.

Maintain a `## Pre-existing failures` section listing the remaining baseline
failures at the current pull request head by command, error and file. Omit the
section when no pre-existing failures remain. At publication use the builder's
current-head quality results. Refresh it from current-head quality results
after a repair or new proof, including when the consensus-review fixer changes
the head. Read the current head and remaining failures from the applicable
role result before updating the body.

## Verification comment

Each skill names the comment its verifier or check agent posts, and the terminal snapshot links its full URL as `verification_comment`. Every full proof comment carries exactly one `orchestration-result` marker with `run_id`, `role`, `kind`, `head_sha`, `outcome`, and `criteria`. `kind` is `verification` with `role: verifier` for change-set and feature, or `check` with `role: check_agent` for chore. `outcome` is `pass` or `fail` for feature, change-set, and chore, according to their full table. `criteria` is an ordered array with exactly one entry per current `AC-n`: `{"id":"AC-1","disposition":"pass|fail|not_verified|pending_sponsor","question":null}`. A `pending_sponsor` entry has its exact nonempty sponsor question instead of `null`. The marker's dispositions agree with the visible current-head table; regression guards and quality commands stay in that table, outside `criteria`. A feature result also includes `frozen_commits`, the full participating commit map; `head_sha` equals this pull request's entry. Feature criterion rows show their human-readable source issue `owner/repo#n` beside local `AC-n` in the visible result comment, outside the marker. A superseding full proof gets a new marker. The posting role writes its own body to a file, posts it with `--body-file`, and reads the posted body back; the manager never authors evidence. A failed post or read-back stops `BLOCKED`. A comment is never edited or deleted. For feature runs, the fresh verifier returns one result URL per affected pull request, the frozen commit map, and `pass` or `fail`. The manager verifies each returned URL and head before recording it. For change-set and chore, route only from the returned full proof comment URL, never the latest comment.

For change-set or feature, an explicit same-run correction may return `proof_disposition: unchanged` and the already accepted full proof URL or URLs without posting. The manager supplies those exact URLs when assigning the correction. Use this return only after reading back the existing full proofs, corroborating the same run, pull requests, full heads and frozen map where applicable, and confirming that the corrected check preserves every row identity and disposition, including undecidable reasons and pending sponsor questions and environments, and any guard and quality outcomes. The manager reads the same URLs back again, validates their identities against the live heads and uses their existing dispositions for routing. A new verification, a new head or frozen map, or a correction that changes a disposition, a `not_verified` reason, a Regression Guard outcome, or a profile quality command outcome requires a full proof with `proof_disposition: posted`. This includes a same-run correction at the same head or frozen map that changes only a Regression Guard or profile quality command outcome. Failed lookup, failed post, missing or mismatched identity, or an unspecified no-post return remains `BLOCKED`.

`spike-orchestrate` opens no pull request. Its check agent posts the result on the run issue, and its overlay defines the marker's fields in place of `head_sha` and `criteria`. The posting, read-back and never-edited rules above still apply.

## Terminal snapshot

Appended to the run issue once, when the run reaches its terminal signal, and never edited. Before appending it, settle every delegated agent the manager started: each has returned, or has been stopped with the stop recorded in the final coordination record. If an agent cannot be confirmed stopped, append a coordination record naming each unsettled agent and the failed stop as a `BLOCKED` hold, ask the sponsor for disposition, and leave the terminal snapshot pending until every agent is settled. A run that stops before its home is confirmed, as described above, appends none. It freezes what the sponsor is handed. For feature and change-set runs, include every `pending_sponsor` row with its exact question in the terminal snapshot at the checked head; these rows are pre-merge review inputs and never a verification result or sponsor checkpoint in this run. The terminal snapshot is the run's last record; after it, post nothing else to the run issue except the retrospective.

```text
**change-set-orchestrate** run change-set-20260915T142530Z — terminal `READY_TO_MERGE`

<!-- orchestration-snapshot
{"workflow":"change-set-orchestrate","run_id":"change-set-20260915T142530Z","role":"manager","signal":"READY_TO_MERGE","repos":[{"name":"<repo>","pull_request":"<URL>","head_sha":"<sha>","review_comment":"<URL of the final review comment, or null>","verification_comment":"<URL, or null>","pending_sponsor":[]}],"written":"2026-09-15T16:02:11Z"}
-->
```

Merge commits are not recorded: the sponsor merges after the run ends, and the pull request records the merge.

## Retrospective

One comment on the run issue per terminal path, including failures and blocked runs, except when the run stops before its home is confirmed as described above. Settle every delegated agent before the terminal snapshot. An unsettled agent takes the `BLOCKED` hold above; do not post a retrospective or terminal snapshot while its stop remains unconfirmed. After the snapshot, the retrospective is the only run-issue post. On a pre-home stop, put the retrospective in terminal output in the same shape, and post no comment. Every posted retrospective includes the marker below; a terminal-output-only retrospective has no posted marker:

```markdown
### <heading word> retrospective — run <run_id>

**Outcome:** <signal>

**Observations**

- <observation> — Adopt | Revise | Defer | Reject — <owner and the check that will confirm it, for Adopt and Revise>

<!-- orchestration-retrospective
{"run_id":"<run_id>","role":"manager","workflow":"<workflow>","signal":"<terminal signal>","written":"<UTC>"}
-->
```

No transcripts, no raw logs, and no restating the diff. An `Adopt` or `Revise` observation without an owner and a future check is incomplete.
The retrospective marker records the run's terminal signal after the
terminal snapshot and makes no independent current-head code claim. The snapshot's `repos` entries carry those full heads.

## Feature participating-set identity

For `feature-orchestrate`, the manager adds `frozen_commits` to complete coordination records and the terminal snapshot: a sorted map of every participating full `owner/repo` name to full 40-character SHAs, or `null` before freeze. Each repository entry has `frozen_sha`, `outcome`, and `result_comment_url`; the latter two are `null` before verification. Feature records carry top-level `waiting_on: null` or a sponsor question. When non-null, `frozen_sha` equals its map entry and the result URL points to the verifier's comment at that map. `slices` is an ordered list of repository and commit pairs. The terminal snapshot includes `outcome`, the verifier's `verification_comment` URL, and every `pending_sponsor` row and question. Any participating head change invalidates verification at the old head.

Every changed head requires a new current-head review. Re-freeze all participating heads before verification. Documentation changes re-verify affected criteria and paired sponsor rows, while product-code changes receive full applicable verification.

A check-decided `not_verified` row never keeps a pull request in draft. List each such row
and its reason in the visible verification comment and terminal output for
pre-merge review. A failed criterion, failed guard, or persistent new quality
failure follows that workflow's existing repair or stop route. Sponsor-judged
rows still require `pending_sponsor` with the passing pair and any required
reachability evidence before merge-ready. If a sponsor row lacks those
prerequisites, follow the sponsor prerequisite failure route in
`verification-base.md`.

## Sponsor decision marker

Once a run exists, every sponsor decision made in a supervisor session or applied through an issue-body
edit is witnessed by the supervisor, who must append one `orchestration-decision`
comment on the run issue. When the sponsor answers a manager's own question,
the manager must append this marker. The witness posts from a body file and
reads back the comment before linking it. No witness edits an earlier marker.
Before a run exists, post no marker and never invent or borrow a run ID. Apply
approved scope edits to the owning issue, and put process direction in the kickoff.
Never re-issue a decision or result marker only to fix its format when its meaning is clear; the next coordination record notes the correction.

```text
**supervise** — sponsor decision D-2

<!-- orchestration-decision
{"run_id":"<run_id>","role":"supervisor","id":"D-2","repository":"<owner/repo, or null>","head_sha":null,"decision":"<exact decision>","binds":"criterion|guard|process","amends":"<edited issue URL, or null>","source":{"kind":"comment","url":"<sponsor comment URL>"},"decided_at":"<UTC>","written":"<UTC>"}
-->
```

For a manager-witnessed answer, set `role` to `manager` and use the same schema.
For a decision tied to one reviewed pull request head, including a finding
escalation against `reviewed_sha`, set `repository` to that full `owner/repo`
and `head_sha` to the exact full 40-character reviewed SHA. A later head does
not inherit the decision. For a decision jointly tied to several reviewed
heads, set `repository` and `head_sha` to `null` and add `heads`, a sorted map
of every applicable `owner/repo` to its full 40-character SHA. A process
decision or sponsor-approved issue-body edit that does not cover a code head
sets `head_sha` to `null` and omits `heads`. Do not infer a code head from the
decision's posting time, source URL, repository alone, or a later snapshot.
`id` is `D-n`, unique and increasing on the run issue, including corrective
runs. `binds` is `criterion`, `guard`, or `process`; the first two require
`amends` to name the sponsor-approved edited issue. For `process`, `amends`
names the issue whose process text was edited, or is `null` when none was. `source` is a
sponsor comment URL or `{"kind":"session"}`. The marker records a witnessed
choice; the role field and comment author do not authenticate or grant authority.
