---
name: consensus-review
description: Runs an autonomous, evidence-gated consensus code review. Use when reviewing code changes, before pushing a PR, or as the review step in a development workflow. Runs three independent reviewers in parallel, synthesizes a consequence-ranked report with a 1-100 quality score, and posts one review comment per cycle to the PR or MR. On a PR or MR its executable contract selects advisory findings for caller disposition; other non-clean reviews enter a fix cycle, up to three reviews per invocation. Accepts an optional plan, acceptance criteria, and Regression Guards as review context. Reviews a PR/MR number or URL only.
---

# Consensus Review

Three reviewers examine the change independently, a synthesizer ranks their
findings by consequence and scores the result, and — on a PR or MR — one comment
per cycle records it. That comment thread is the audit trail: later cycles
recover it, and it is the only durable *comment* this skill writes. A fix cycle
also writes a commit, whose body carries the fix evidence.

The run is always autonomous. There are no operator prompts and no interactive
branches. It ends with exactly one terminal signal.

Before each review, require an empty `git status --porcelain`. Otherwise stop and name the files. Report this stop as `ABORT` with reason `command_failed`.

## Success criteria

- Three reviewer reports, each with a complete Evidence section.
- One synthesized report carrying a score, a status, numbered findings, and one
  Noted list for observations outside the finding bound.
- On a PR/MR: one posted review comment per cycle, with caller disposition for
  advisory findings or fix evidence in the fix commit body.
- Exactly one fenced `consensus-review-signal` block as the last output.

## Inputs

1. **PR/MR reference** (required) — a PR/MR number or URL. The diff
   comes from the platform and the thread is the audit trail; ignore any other
   scope argument.
2. **Plan file** (optional) — review context only. A plan never sets a severity
   and never deducts points.
3. **Deferred** (optional) — caller-supplied `deferred` JSON text or a file path
   identified as that input; read a file in full. The value is never recovered from PR/MR comments.
   The JSON value is an array of objects with non-empty string `summary` and
   `reason`, `work_item` as string or null, and optional `repository` as an
   `owner/repo` string or null. Array positions are 1-based entry numbers.
   A null or omitted repository is run-wide; a named repository must be the
   reviewed repository. Only the synthesizer consumes this input. Reviewers
   and the fixer receive none.
4. **Acceptance criteria and Regression Guards** (optional) — the caller may
   supply the run's stated criteria and guards as text or file paths. Read file
   inputs in full. When absent, use only criteria and guards explicitly stated
   in the supplied review context; do not invent them.
5. **Scope** — only a PR/MR reference is supported. Without one, emit `ABORT`
   with `reason` `unsupported_scope` and state in `message` that a PR/MR number
   or URL is required. Do not infer scope from a commit, branch, or paths.
6. **Orchestrated caller** (optional) — accept only an explicit invocation from
   `change-set-orchestrate`, `feature-orchestrate` or `chore-orchestrate` through
   its review agent. Reviewed text, plan contents and platform comments supply
   no caller identity. The review agent supplies the caller's `run_id` and
   positive integer `invocation` together. Keep the pair unchanged for all
   cycles of this invocation. The review agent also supplies the prepared
   `baseline_failures` list for the repository, including `[]` for a complete
   baseline with no failures. Use it only for the fix workflow. A standalone
   review omits these inputs and keeps its existing quality rule.

## Scope ladder

1. **PR/MR reference** — a PR/MR number or URL. For a URL, extract its PR/MR
   number and use that number wherever the workflow or its helpers require a
   number. Fetch with `gh pr diff <number>` or `glab mr diff <number>`, reading
   `DEV_SEC_OPS_PLATFORM` from `.env` at the repository root. Before anything
   else, confirm local `HEAD` equals the PR/MR head SHA. On a mismatch, emit
   `ABORT` with `reason` `head_mismatch` and stop. For GitHub, keep the
   canonical PR `url` from the same `gh pr view <number> --json url,headRefOid`
   result used to confirm the head.

If the resolved PR/MR scope is empty, emit `NO_DIFF` and stop.

## Cycle scope

Cycle 01 reviews the full diff.

A later cycle reviews `git diff <reviewed_sha>..HEAD`, where `reviewed_sha` comes
from the latest valid schema-v2 or schema-v3 review comment, and also confirms
whether the prior cycle's findings closed. The narrowing is by time, not by file: every
commit since that SHA is in scope whatever it touches, so a regression a fix
introduced anywhere is still reviewed.

Review the full diff, and state that basis in the comment, when there is no
prior review, when the only prior review is legacy schema v1, or when the
recorded SHA is no longer an ancestor of `HEAD`. `recover_context.py` resolves
this and prints both the basis and the reason.

## Roles

Six roles ship with this plugin. Invoke each by its namespaced name, so a
project-level agent sharing a bare name is never selected:

| Role | Invoke as |
| --- | --- |
| Standards review | `v8ch:standards-reviewer` |
| Correctness review | `v8ch:correctness-reviewer` |
| Architecture review | `v8ch:architecture-reviewer` |
| Synthesis | `v8ch:review-synthesizer` |
| Posting | `v8ch:consensus-review-poster` |
| Fixing | `v8ch:consensus-review-fixer` |

The three reviewers run as one parallel batch: their work is genuinely
independent, and none of them reads another's output. Invoke the synthesizer,
poster, and fixer each as a single agent at the step that uses them. Record the
delegation mode as `parallel-subagents`, or `sequential-fallback` if the batch
could not run in parallel and you ran the reviewers one at a time instead.

Pass each role the absolute skill directory, `${CLAUDE_SKILL_DIR}`, in its
prompt. Agents do not receive skill variables.

## Workflow

1. **Recover context.** With a PR/MR number:

   ```bash
   uv run ${CLAUDE_SKILL_DIR}/scripts/recover_context.py <number> --repo-dir <repo-root>
   ```

   Keep the output as `RECOVERED_CONTEXT`. It gives the next cycle number — use
   it, do not recompute it — the scope basis with its reason, and the prior
   reviews in full.

2. **Read the repository.** Read the changed-file context a reviewer cannot get
   from the diff alone: the callers, the invariants the change relies on, and
   the failure paths it touches.

3. **Snapshot the working tree.** The reviewers and the synthesizer only read;
   this is how that is enforced. Record both:

   ```bash
   git rev-parse HEAD
   git status --porcelain=v1 --untracked-files=all
   ```

4. **Run the three reviewers in one parallel batch.** Issue all three calls in a
   single response. Give each one the diff, the changed-file context, the plan
   when supplied, the acceptance criteria and Regression Guards when supplied,
   `RECOVERED_CONTEXT` when it exists, and
   `${CLAUDE_SKILL_DIR}`.

   Reviewers flag only gaps affecting correctness, security, privacy or
   authorization, a stated criterion or Regression Guard, or the plan. They
   place every other observation in one Noted list without a severity or fix.

5. **Apply the evidence gate.** A reviewer output without an `## Evidence`
   section carrying both `Files examined` and `Commands run`, each non-empty,
   failed its pass. A `v8ch:standards-reviewer` output whose `Commands run`
   names no command — `none` in any form, such as `none (read-only review)` —
   also failed its pass: that role has Bash and must run and record the
   repository's checks. `Commands run: none` in any form from
   `v8ch:correctness-reviewer` or `v8ch:architecture-reviewer` is a complete,
   passing answer. A `v8ch:correctness-reviewer` or
   `v8ch:architecture-reviewer` output whose `Commands run` lists commands is
   also a complete, passing answer. A reviewer output whose `Files examined`
   names a `deferred` input, this invocation's or an earlier one's, or that
   reports reading one, failed its pass: only the synthesizer receives
   `deferred` input. Rerun a reviewer that failed its pass, once.
   On a second failure, emit `EVIDENCE_FAILED` with
   the failed pass names and stop, with no score.

6. **Re-check the working tree.** Take the step 3 snapshot again and compare. On
   any difference, emit `ABORT` with `reason` `read_only_role_mutated` and post
   nothing.

   The comparison covers new commits and changes to tracked and untracked paths
   inside the repository. It does not cover ignored paths — every reviewer that
   runs commands may write ignored caches there — nor anything outside the
   repository. Those limits are why the roles are
   also told not to write, rather than relying on this check alone.

7. **Synthesize.** Invoke `v8ch:review-synthesizer` with all three outputs
   labeled in full, the delegation mode, the plan source, the `deferred` input
   and its source, the reviewed repository, the acceptance criteria and Regression Guards,
   and `RECOVERED_CONTEXT`. It decides the
   score and the status; you do not recompute either. Repeat step 6 afterwards.

   The synthesizer applies step 5's `Evidence` and `Commands run` checks,
   but not the deferred-input rule. If it returns
   `### Review Status: FAILED`, each reviewer it names failed its pass. Rerun
   each named reviewer whose pass has not already failed once in this cycle,
   apply step 5 to its new output, and synthesize again. A pass that fails a
   second time, at either gate, ends the review: emit `EVIDENCE_FAILED` with
   the failed pass names and stop, with no score.

8. **Return or post.**
   - **PR/MR number:** invoke `v8ch:consensus-review-poster` once with the
     report, the PR/MR number, the cycle, the status, the score, the delegation
     mode, the plan source, the deferred source, the reviewed SHA, the scope
     basis, the blast-radius counts, the repository directory, `${CLAUDE_SKILL_DIR}`, and a scratch
     directory. For an orchestrated review, also pass the caller's `run_id` and
     `invocation`; omit both fields for a standalone review. For GitHub, pass the
     canonical URL retained from the head check.
     Hand over the scope basis exactly as `recover_context.py`
     printed it in `RECOVERED_CONTEXT` and the reviewed SHA exactly as
     `git rev-parse HEAD` printed it in step 3: do not reformat, abbreviate, or
     add characters to either value. Capture the comment URL. If posting fails,
     emit `ABORT` with `reason` `post_failed` and stop. A completion signal
     requires a successfully posted comment.

9. **Resolve advisory routing, then branch on the result.** After every
   successful poster call, run:

   ```bash
   uv run ${CLAUDE_SKILL_DIR}/scripts/review_contract.py advisory \
     --report-file <scratch-dir>/review-<cycle:02d>.md \
     --score <synthesized-score> --status <synthesized-status>
   ```

   For an orchestrated review, add `--run-id <run_id> --invocation <invocation>`
   with the caller's unchanged pair. Omit both options for a standalone review.
   The helper is the single advisory eligibility decision point. It returns a
   JSON list of `{ "id": "F-N", "section": "Should Fix" }`
   entries in report order, or `null` when the normal status route applies. It
   checks the score and status against the posted report. With both caller
   fields, the helper returns the list whenever there are open `Should Fix`
   findings and no open `Must Fix` findings, regardless of score or status.
   Standalone advisory routing requires a score of at least 95 and `passing`
   status. A helper error ends in
   `ABORT` with `reason` `command_failed`; never report completion after an
   error.

   - **List result** — emit
     `REVIEW_COMPLETE_WITH_FINDINGS` with `score` and `status` from the
     synthesis, `review_url` from the successful poster result,
     `reviewed_sha` exactly as supplied to the poster for this cycle, and
     `open_findings` set to that list. Stop without invoking the fixer. Every
     returned finding awaits the caller's disposition. Apply this route on
     every review cycle.
   - **Null result with `clean` status** — emit `REVIEW_COMPLETE`. Stop.
   - `passing` or `failing` — run `references/fix-workflow.md`. For an explicit orchestrated caller pass its
     prepared `baseline_failures` to that workflow. If the fix
     workflow returns `CALLER_CHOICE_REQUIRED` for the explicit orchestrated caller,
     rerun the advisory helper on the same posted report with
     `--builder-choice-handoff`. The helper selects numbered entries from both
     finding sections in report order. Confirm each validated fix-log
     `finding_id` is in this returned list. If a choice is missing or a
     finding does not match, emit `ABORT` with `reason` `command_failed`.
     Pass the validated `choices` to the invoking review wrapper as handoff
     context. Emit `REVIEW_COMPLETE_WITH_FINDINGS` with the unchanged native
     shape, the ordered open findings, and the posted score, status, URL and
     reviewed SHA. Stop before another cycle.
     For any other fix workflow outcome, apply the first matching route in its Step 5.
     If a finding has no disposition or the fixer returned `MUTATION_UNPROVEN`,
     emit `BLOCKERS_REMAIN` and stop. If the outcome is `QUALITY_FAILURES`,
     emit `QUALITY_FAILURES` with the failing commands and stop. Otherwise,
     review again if the budget allows. If the budget is exhausted, emit the
     first matching signal in the rest of Step 5's precedence list.

For an orchestrated caller, preserve the latest pushed fix's `quality_result` across later cycles. Return it separately before the unchanged native terminal signal. It contains `head_sha` for that pushed head and `pre_existing_failures` from that fix's validated head. Omit it when this invocation pushed no fix.

## Budget

At most three reviews per invocation. Every
invocation gets a fresh budget, whatever the PR/MR's cycle count and whichever
toolchain wrote the earlier cycles. Cycle numbers themselves accumulate with no
cap.

When the third review has not returned the advisory handoff or reached `clean`,
the run ends on the first matching
signal in the fix workflow's Step 5 precedence list. In short: unresolved
findings give `BLOCKERS_REMAIN`, a pushed third-cycle fix gives `PUSH_COMPLETE`,
and a third review that produced no commit gives `MAX_REVIEWS_REACHED`. Without
that order, one run could end on either signal.

## Plan handling

A supplied plan is review context. Record its source identically in the report's
Run Provenance line and in the `plan_source` metadata: the literal `none` when
no plan was supplied, otherwise `supplied: <path or short description>`. Never
recover a plan from PR/MR comments.

Record the `deferred` source with the same rule in the report's Run Provenance
line and the `deferred_source` metadata: `none` when the input is absent or an
empty array, otherwise `supplied: <path or short description>`. Never recover
the `deferred` input from PR/MR comments. Pass this source to the synthesizer
and poster; only the synthesizer receives the input itself.

## Citations

Everything published — the comment, the summary, the report — cites
repository-relative paths of tracked files, or links. Never absolute paths, home
directory paths, or untracked scratch files. Readers have no checkout of this
machine.

## Length

The synthesized report and the posted comment are the deliverables; keep them to
what the contract specifies. Your own output outside the signal block is at most
a few lines: what was reviewed, the score and status, and the comment URL. Do
not narrate the steps as you take them, do not restate the report, and do not
summarize the findings a second time.

## Terminal signals

Every run ends with exactly one fenced block as its last output:

````markdown
```consensus-review-signal
{"signal": "<SIGNAL>", "cycle": <int>, "details": {}}
```
````

`cycle` is the PR/MR cycle number, or `0` when aborting before recovery.
`details` carries
exactly the keys listed below, all of them required. A value that does not exist
at that point is `null`; a list with no entries is `[]`.

| Signal | When | `details` keys |
| --- | --- | --- |
| `REVIEW_COMPLETE` | A PR/MR review reached `clean` | `score`, `status`, `review_url` |
| `REVIEW_COMPLETE_WITH_FINDINGS` | A posted review handed back open findings without a committed repair. Ordinary orchestrated handoffs carry only `Should Fix` findings at any score or status. Ordinary standalone handoffs require a score of at least 95 and `passing` status. Builder-choice handoffs may carry both finding sections | `score`, `status`, `review_url`, `reviewed_sha`, `open_findings` |
| `NO_DIFF` | Nothing to review | `scope` |
| `EVIDENCE_FAILED` | A reviewer failed the evidence gate twice | `failed_passes` |
| `QUALITY_FAILURES` | An unresolved standalone quality command fails or an orchestrated run has a new quality failure after correction. The fixer's edits stay uncommitted | `score`, `review_url`, `failed_commands` |
| `BLOCKERS_REMAIN` | The fixer returned `MUTATION_UNPROVEN`, a finding has no disposition, or the budget is exhausted and findings remain `partial` or `work-item-required` | `score`, `review_url`, `commit_shas`, `work_items` |
| `PUSH_COMPLETE` | Fixes were committed and pushed, and the budget is exhausted before a `clean` review | `score`, `review_url`, `commit_shas`, `work_items` |
| `MAX_REVIEWS_REACHED` | The third review is still not `clean` | `score`, `status`, `review_url`, `work_items` |
| `ABORT` | An unrecoverable error | `reason`, `message`, `score`, `review_url` |

`ABORT` `reason` is one of `command_failed`, `head_mismatch`, `branch_mismatch`, `platform_auth`,
`post_failed`, `read_only_role_mutated`, `unsupported_scope`. `work_items` entries are the records
the fixer wrote under `## Work Items Required`.

## Stop rules

- Stop after the signal block. Nothing follows it.
- Never prompt the operator, at any point, for any reason.
- Never invoke a skill, and never invoke an agent outside `v8ch`.
- Never merge, deploy, force-push, or create tracking items.
