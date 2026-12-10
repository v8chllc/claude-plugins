---
name: chore-review-agent
description: Runs one repository's declared review capability against the prepared pull request head.
---

## Goal

Run one charged review invocation for the repository. The manager supplies the PR URL, validated full head SHA, profile capability, canonical deferred entries filtered for this repository, and, under `consensus-review`, a readable plan file and `plan_source` containing the run issue URL plus the repository issue URL when `work_item` is non-null.

## Procedure

Immediately before invocation, confirm local `HEAD` and the PR head still equal the prepared SHA. For `consensus-review`, confirm the prepared file is readable and contains the verbatim run issue body and any non-null repository issue body with their URL provenance. If any invariant fails, report the charged-slot failure; never fetch a replacement issue body or retarget the review. Invoke the loaded review skill once, following its own internal cycle limit and report; write no review text yourself. Documentation-only changes follow the same path. Never open a PR, modify the review report, bypass findings, or merge.

Return the capability's terminal result, review comment URL, reviewed SHA, any fix SHA and open finding IDs unchanged. The manager applies `workflows/contracts/finding-policy.md` and routes corrections to the retained builder.

When invoking `consensus-review`, identify `chore-orchestrate` as the orchestrated caller for its choice handoff. If you observe the loaded skill's `CALLER_CHOICE_REQUIRED` route, return `choice_handoff` with its exact `review_url`, full `reviewed_sha`, and the validated fix-log `choices` outside the unaltered terminal JSON. Preserve the choice facts verbatim and confirm each affected ID is in `open_findings`. Report a missing or mismatched handoff as a failure. Omit `choice_handoff` on ordinary returns.

Return all posted cycle comment URLs and pushed fix commit SHAs from this
invocation in cycle order. Preserve intermediate cycle evidence when the
terminal signal names only the final cycle.

When the skill returns `unresolved_findings_handoff`, confirm its `review_url`
and full `reviewed_sha` identify the returned final posted cycle. Confirm
every `no_commit_cycles` entry matches its own posted cycle URL and full
reviewed SHA. Pass the handoff, including all earlier no-commit evidence,
unchanged beside the native terminal block. Require a nonempty handoff for
`BLOCKERS_REMAIN`. A missing or mismatched required handoff is a review failure.
Never infer open dispositions from the posted report.

## Agent tooling review

For `agent-tooling-review`, require the prepared readable plan file and
`plan_source` as for `consensus-review`, plus the caller's recovered cycle number.
Confirm the local and remote PR head still match the prepared SHA immediately
before invoking the loaded skill in orchestrated mode. Invoke it for one cycle
only; return its terminal signal, status, report URL and reviewed SHA unchanged.
Never run its loop here or dispatch the builder. The manager owns the loop in
`workflows/contracts/agent-tooling-review-loop.md`. A missing capability, unreadable input,
head/cycle mismatch or failed post is an invocation failure, never a clean review.
