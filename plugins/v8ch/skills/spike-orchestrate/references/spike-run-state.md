# Spike run-state overlay

Use the plugin's shared `workflows/contracts/run-state.md` for authorship, run home, scratch, marker types, append-only publication, relay persistence, sponsor decisions and retrospective. This overlay replaces its delivery-only procedures for `spike-orchestrate`; it changes no other workflow.

## Identity and records

Use only the existing `orchestration-record`, `orchestration-snapshot`, `orchestration-result`, `orchestration-decision` and `orchestration-retrospective` markers. Workflow `spike-orchestrate`, prefix `spike`, heading `Spike`; phases and signals are those in `SKILL.md`. No plan marker or plan publication is used.

In every complete coordination record:

- Set `plan`, `plan_accepted`, and every repository's `work_item`, `pull_request` and `continues` to `null`.
- Omit `review_invocations` and per-repository `additional_review` and `proof_repair`. No review capability, invocation gate, clean-review coverage, corrective run or proof-repair procedure applies. There is no timebox or budget.
- Keep repository identities, baseline SHAs, profile source lists, `relays`, `deferred`, phase and timestamps. Record the resolved default branch and local `spike/<run_id>` branch per repository; before branch creation `branch` is `null`.
- Add top-level `findings_comment` and `check_comment`, initially `null`, then the current read-back URLs. A replacement findings comment invalidates the old check: set `check_comment` to `null` until a fresh check of the complete replacement is posted. Preserve earlier comment identities in visible coordination history.

Every `work_item` remains `null` regardless of profile tracking. The sponsor-created Spike item is the only run issue and has no repository sub-issues. Append complete records at phase changes and when findings/check identities change. A fresh manager resumes from the latest complete record, rereads the issue and current findings/check comments, and never infers success from scratch files.

## Findings and check identity

The explorer posts findings on the run issue in the spec skill's `references/spike-findings.md` format. A check binds the exact current findings URL and the complete baseline map, not the latest comment by inference. The check agent's `heads` contains every participating repository's full baseline SHA; factual rows separately name their baseline or trial commit. Use `references/findings-check.md` in place of the shared delivery-result fields `head_sha` and `criteria`.

The check is `pass` only when all factual claims pass, each question has exactly one valid disposition and none is missing, and the analysis and answers depend only on listed claims. `options` and `unresolved` are valid dispositions. A failed row returns to the retained explorer; replacement findings require a fresh checker to check all rows again. The manager never authors either report. Posting, exact read-back and never-edit/delete rules apply on the run issue just as for shared PR proof comments.

## Cleanup and terminal snapshot

The explorer works only in each repository's own checkout, never an extra exploration worktree. Trial states supporting claims are committed on `spike/<run_id>` before publication. Findings include the evidence and trial diff excerpts needed after branch deletion. No branch is pushed and no PR opens.

On every terminal path, settle all delegated agents and ensure findings are posted before deleting branches when exploration began. A `BLOCKED` run after exploration publishes partial findings with remaining questions `unresolved`. Ask for disposition if the retained explorer cannot publish or an agent cannot be confirmed stopped; never author its findings or declare cleanup complete without proof.

For each repository, inspect status and branch ownership first. Have the retained explorer settle its own uncommitted trial edits before switching branches; preserve unrelated changes and raise unexpected overlapping edits to the sponsor. Switch to the recorded default branch, delete only this run's `spike/<run_id>` (including its unmerged trial commits), and confirm `git status --porcelain` is empty and that branch is absent. Use `git branch -D spike/<run_id>` only for this explicit trial-branch deletion. Never reset or remove another writer's work. If cleanup cannot finish, report `BLOCKED`, never `FINDINGS_READY`.

Snapshot each repository's `head_sha` as its full baseline SHA, with `pull_request`, `review_comment` and `verification_comment` all `null`. Include the current top-level `findings_comment` and `check_comment`, null plan fields, the baseline map, and observed cleanup. Omit review accounting and proof-repair fields as above. Do not represent a deleted trial commit as the delivered head.

`FINDINGS_READY` requires a passing check of the current findings plus clean checkouts on default branches with spike branches deleted; unresolved questions do not prevent it. Move the run issue to in review, append the snapshot once, then post only the retrospective. The sponsor judges analysis and closes the item. Remove scratch after the retrospective under the shared rules; never preserve trial branches as deliverables.
