# Shared verification base

`feature-orchestrate` and `change-set-orchestrate` use this contract for the parts of verification they share. Their own verification references define layouts and workflow-specific checks.

## Criteria and evidence

A feature or change-set criterion may end with `— sponsor judgement: <question>`. The question must be nonempty, and the issue must name a separate, check-decided `AC-n` criterion paired with it. Readiness rejects either omission. The full form for a check the sponsor performs in a named environment is `— sponsor judgement: <question> — paired with AC-<n> — checked on: <environment>`. Use `— checked on: <environment>` only on a sponsor-judged criterion, with nonempty text naming the environment. Chore does not accept this form: every chore criterion remains command-decided. A criterion without this form follows the ordinary verification rules below.

For a sponsor-judged criterion carrying `— checked on:`, verify only its paired criterion. If the pair passes, record `pending_sponsor` with the exact sponsor question, the pair and its evidence, and `checked on: <environment>`. A pair that does not pass leaves the sponsor row `not_verified` with reason `check could not run here` and evidence about the pair. This form requires no verifier reachability check.

For any other sponsor-judged criterion, verify that its paired criterion passes and that the state the sponsor must judge is reachable at the checked full head. Record the operation or journey steps that reproduce that state at that head, the paired criterion identifier and evidence locator, and the exact question. Give the sponsor-judged row `pending_sponsor`, never a verifier's `pass`, only when the paired criterion is `pass` and the judged state is reachable. Otherwise give the sponsor row `not_verified`, record `check could not run here` and cite the paired criterion's disposition and evidence or the unreachable state, and state what would make judgement possible. A pending row is excluded from the workflow's overall verification result and does not stop the run from reaching merge-ready. The sponsor judges it during pre-merge review at the merge-ready head. A failed judgement is fixed by a corrective run continuing the open pull request. The verdict is not a regression test; the paired criterion is the lasting guard. For either sponsor-judged form, whenever a paired criterion is re-verified, re-verify its sponsor-judged row at the same head; never carry forward an earlier `pending_sponsor` disposition without its pair.

### Sponsor prerequisite failure

The advisory treatment of check-decided rows does not waive a sponsor row's
passing pair or required reachability. If either prerequisite is missing,
the verifier first resolves any check or setup problem and retries the
affected check. A reproduced product defect follows the workflow's existing
verification repair route. If the prerequisite is still missing without a
product defect to repair, stop `VERIFICATION_FAILED`, naming the sponsor row,
its missing prerequisite and what was tried. A missing sponsor prerequisite
does not create an in-run sponsor checkpoint.

Read each current issue criterion by its `AC-n` identifier. Run the applicable check at the current full head SHA, unless its row is carried forward under the run-state contract's Corrective run section, inspect its output, and give the criterion a locator to that check and output. A visible-user criterion needs a rendering test or journey step. A check that can skip must show that its query actually ran. When in doubt whether a test would catch a regression, break the behavior in a scratch worktree and see whether the check fails.

A criterion whose outcome requires a state reached through an operation needs a check through that operation. A canonical fixture counts when built by that operation, or when a passing conformance test ties it to the operation's output. If the real path cannot run, use the workflow's unverified disposition; a direct-state fixture alone does not establish the criterion.

## Head and record

The independent verifier works at a clean checkout of the current reviewed or frozen full SHA. A moved head invalidates the result; the workflow's review and head-change rules determine the next step. The verifier authors and posts its own result comment from a body file with `gh pr comment --body-file`, reads the posted body back, and returns the exact comment URL and checked SHA. A failed post or read-back stops `BLOCKED`; the manager posts no substitute evidence.

## Independent criterion and guard checks

For change-set and feature, the verifier chooses a deciding check per observable
criterion. Earlier issue commands or evidence plans can inform the choice.
Run the chosen check against the baseline and the head and inspect the evidence.
A head result that shows the criterion met is `pass`. When it also passes on
the baseline, note `already held at baseline`. A check that shows the criterion
unmet at the head is `fail`. If the row cannot be decided after trying to
resolve the check or its setup, record `not_verified` with one of two reasons,
`check could not run here` or `criterion is ambiguous`, and say what was tried.
When the baseline criterion check alone cannot run, report that limitation
without discarding a decisive check at the head. The baseline quality commands
follow the separate Baseline quality gate in `run-state.md`.

Keep one bound check per shared criterion. Give every applicable verifier the
same check and sibling pull request identifiers at their recorded heads. An
interaction criterion needs a joint check that exercises the repositories
together. If the bound check cannot run on every applicable head, all
applicable proofs record `not_verified` with the reason.

Check every Regression Guard at the head. Use an available command or choose an
inspection or check that establishes the invariant. `None` means no guards.
Report each check, whether the guard held, and its evidence outside the
criterion dispositions. A broken guard cannot pass verification.

## Result content

The visible summary names the head and result and lists every `pending_sponsor` row with its exact question and each `not_verified` row with its reason and attempted check. The detailed record names each `AC-n`, its disposition and locator, the commands run, exit status, inspected output, Regression Guards and profile quality commands. Label every quoted output block `Full output` or `Excerpt`. Mark every cut, including the beginning or end, with `[… <n> lines omitted]` and the exact count. A summary never substitutes for inspected output.
