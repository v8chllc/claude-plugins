# Fix Workflow

Repairs the findings from one review cycle, validates the result with the
repository's own quality commands, commits directly with `git`, and pushes to the
PR/MR head branch.

This workflow is PR/MR-only. It runs when the
synthesized status is `passing` or `failing` and Step 9 of the skill did not
return the advisory handoff. A `clean` review skips it.

Fix evidence lives in the commit body. No fix-validation comment is posted, and
no other skill is invoked.

## Step 1 — Invoke the fixer

Invoke `v8ch:consensus-review-fixer` with:

- the synthesized report for the current cycle;
- the run's acceptance criteria, Regression Guards, and supplied plan;
- `RECOVERED_CONTEXT`;
- the cycle number;
- the scratch directory for the fix log;
- the repository directory and the absolute skill directory;
- the explicit orchestrated caller, if supplied.

The fixer gives every current finding exactly one disposition — `fixed`,
`declined`, `partial`, or `work-item-required` — applies the in-scope changes,
runs the repository's documented quality commands plus repair-appropriate proof,
and writes one fix log holding everything the commit body needs.

The raw score is the only threshold input. There are no fix modes, no target
thresholds, and no score-gap targeting.

The fixer ends on one word: `COMPLETE`, `MUTATION_UNPROVEN`, or
`QUALITY_FAILURES`, or `CALLER_CHOICE_REQUIRED` for an orchestrated choice.

## Step 2 — Read the fixer's result

The fixer returns a fix-log path and one terminal word. It never emits a signal:
this workflow returns an outcome, and the orchestrator emits the run's single
terminal signal.

- **`CALLER_CHOICE_REQUIRED`** — the fixer returns an unsettled in-scope choice
  to the orchestrated caller. Confirm the local and remote heads still match
  the reviewed SHA and the checkout is clean. Read the fixer's assigned
  current-cycle fix log in scratch. Require nonempty `choices` with each
  `finding_id` present in the posted finding sections, nonempty `diagnosis`,
  `reproduction`, and `choice` strings, at least two distinct nonempty
  `options` strings, and a `protected_class` of `safety`, `privacy`,
  `authorization`, `data_loss` or `null`. Confirm the diagnosis and
  reproduction describe the inspected failure path at the reviewed head and
  the options answer the recorded choice. Reject ungrounded facts and duplicate
  finding ID and choice pairs. If a head, clean checkout, or log check fails, stop with
  `ABORT` and `reason` `command_failed`. Otherwise return the outcome and
  exact validated `choices` to the skill for its advisory handoff. Skip repair
  validation, commit and push.
- **`COMPLETE`** — every current finding carries a disposition, every applied
  text-only repair has author verification, every applied code or configuration
  repair has a confirmed mutation check, and the quality commands passed.
  Continue to Step 3, including when the only applied repairs are
  author-verified text-only repairs.
- **`MUTATION_UNPROVEN`** — an applied code or configuration repair (`fixed`, or
  `partial` where that content changed) has a mutation check the fixer could not
  confirm. Preserve the affected finding IDs and continue to Step 5 without
  committing. A text-only repair never causes this outcome. A `declined` or
  `work-item-required` finding applies no repair and needs no proof.
- **`QUALITY_FAILURES`** — the repository's quality commands still fail and the
  fixer could not resolve them. Preserve the failed commands and continue to
  Step 5 without committing.

  Leave the fixer's edits in the working tree. They are most of a repair, and
  discarding them loses work with no record. State in the final report that the
  tree holds uncommitted changes and name them: a PR/MR re-run reviews the
  platform diff, so those edits are **not** in the next cycle's scope. Commit or
  discard them before re-running.
- **No files changed** — `git status --porcelain` is empty. Nothing is committed
  or pushed, so `PUSH_COMPLETE`, which reports pushed commits, never applies.
  Use an empty SHA list and continue to Step 5 with the recorded dispositions.
  Return `NO_CHANGE` when none remains unresolved.

For a trusted `orchestrated_caller`, validate every logged decline against
the exact posted finding and reviewed SHA. If it lacks a reproduction and its
observed result, fails to disprove the finding, or is prohibited by the
shared finding policy, keep the ID unresolved. Insufficient decline evidence
does not invalidate the handoff identity. Distinguish these rows from validated
declines in the commit's disposition evidence when a commit is made.

## Step 3 — Commit

Stage the fixer's changes and create one conventional commit directly with
`git`. Do not invoke a commit-composing skill.

If `git commit` fails because the command itself was malformed, such as with
incompatible options, correct the command and run it again. Any other non-zero
`git commit` is `ABORT` with `reason` `command_failed`; put the command and its
stderr in `message`. Nothing is pushed.

The commit body records:

- the raw score and the cycle number;
- every finding's disposition;
- the quality commands and their results;
- one mutation check per code or configuration repair;
- the separate author-verification section for every text-only repair, with
  finding IDs and inspected corrections;
- the work-item records the fixer wrote under `## Work Items Required`.

## Step 4 — Push

Verify the current branch equals the PR/MR head ref:

- `github`: `gh pr view <number> --json headRefName -q .headRefName`
- `gitlab`: `glab mr view <number> -F json | jq -r .source_branch`

On a mismatch, `ABORT` with `reason` `branch_mismatch` and do not push. If the
query itself fails, `ABORT` with `reason` `command_failed` and do not push: an
unanswered query is not a matching branch.

Push to an explicit remote and ref rather than relying on the branch's upstream,
which may point at a fork or a stale remote:

```bash
git push origin HEAD:<head-ref>
```

A non-zero push is `ABORT` with `reason` `command_failed`. The commit exists
locally in that case, so name its SHA in `message`; the work is not lost, it is
unpushed.

On success, capture the pushed commit SHAs.

## Step 5 — Return to the orchestrator

Report the outcome, the pushed SHAs (or an empty list), and the work-item
records.

For a trusted `orchestrated_caller`, apply Step 2’s decline validation to every
ordinary fix outcome, including when nothing was committed. Return the
unresolved finding IDs from this cycle. Match the fix log's Dispositions and Mutation Checks to the
numbered findings in the exact posted report. Reject unknown or duplicate
disposition IDs, invalid dispositions, and missing or contradictory proof for
an ID reported as mutation-unproven. A missing disposition leaves its finding
unresolved. Include rejected declines, `partial`, `work-item-required`, and
mutation-unproven findings, and any `fixed` finding whose repair did not land on the remote PR/MR
head. Exclude findings with a validated `declined` disposition and findings
whose verified repairs landed. Return the unique IDs in posted report order.
For example, if F-1 is declined with reproduction and F-2 has an unconfirmed
mutation check, the `MUTATION_UNPROVEN` outcome commits nothing and returns
`["F-2"]`. A missing or mismatched report or fix-log identity, or invalid
mutation evidence for the handoff, returns `ABORT` with
`reason: command_failed` and the concrete gap.

For each ordinary fix cycle that commits nothing under a trusted
`orchestrated_caller`, also return the validated `declined` rows from the fix
log as `{finding_id, reproduction}` pairs. Each reproduction must demonstrate
why the finding is wrong at the reviewed SHA and meet the shared finding
policy. Include an empty list if there are no declined rows. A declined row
without sufficient evidence remains unresolved. A `work-item-required`
disposition remains open until the caller records an authorized disposition.
Return these facts before continuing to the next cycle. The log is scratch
data and the posted review predates the dispositions.

The orchestrator routes, in this order — the first match wins, so two
identical runs cannot end on different signals:

1. The fix log leaves a current finding with no disposition, or the fixer
   returned `MUTATION_UNPROVEN` — `BLOCKERS_REMAIN`, naming those findings,
   whatever the budget allows.
2. Outcome `QUALITY_FAILURES` — `QUALITY_FAILURES` with the failing commands.
3. Budget remaining — start the next review cycle rather than ending the run.
4. Budget exhausted with unresolved dispositions — `BLOCKERS_REMAIN`,
   including standalone `partial` or `work-item-required` findings. Under a trusted
   `orchestrated_caller`, use the validated unresolved IDs, including rejected
   declines. For example, a reason-only decline for F-1 with no commit leaves
   F-1 open and returns `BLOCKERS_REMAIN` at the budget edge.
5. Budget exhausted, commits were pushed, no `clean` review — `PUSH_COMPLETE`.
6. Budget exhausted, nothing was committed (outcome `NO_CHANGE`) —
   `MAX_REVIEWS_REACHED`. `PUSH_COMPLETE` reports pushed commits and never
   applies here.

## Work items

This skill never creates tracking items. It carries the fixer's work-item
records into the commit body and into the terminal signal's `work_items` list,
and stops there.
