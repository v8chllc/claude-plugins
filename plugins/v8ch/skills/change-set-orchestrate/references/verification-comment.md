# Verification comment

The comment that records `change-set-orchestrate`'s verification of one pull request. The shared run-state contract (`workflows/contracts/run-state.md`) names this comment in the terminal snapshot as `verification_comment`.

Use `workflows/contracts/verification-base.md` for the common evidence and publication rules; this reference defines the change-set layout and proof identity.

Posted by the verify agent under the posting and read-back rule in `workflows/contracts/run-state.md`:

```markdown
### Change Set verification — run <run_id>, head <short sha>

**Head:** `<sha>` — **Supersedes:** <URL of the verification comment this replaces, or none>

<!-- orchestration-result
{"run_id":"<run_id>","role":"verifier","kind":"verification","head_sha":"<full sha>","outcome":"pass|fail","criteria":[{"id":"AC-1","disposition":"pass|fail|not_verified|pending_sponsor","question":null}]}
-->
**Supports:** <when this full comment carries a criterion recheck: this comment, row <k>; omit otherwise>

- **Failures:** <each `fail` criterion, missing sponsor prerequisite, and broken guard, or none>
- **Not verified:** <each `not_verified` row, its reason and what the verifier tried, or none>
- **Pending sponsor judgement:** <every `pending_sponsor` row number, `AC-n`, and exact question, with `checked on: <environment>` where applicable; or none>
- **Conclusion:** <one line: overall outcome under the shared verification rules, including guard and quality outcomes>
- **Result:** <when this comment carries a recheck: what it ran and showed; omit otherwise>

<details><summary>Criteria, checks, and evidence — head <short sha></summary>

**Inputs:** <exactly what the verifier was given: run ID, run issue URL, repository, pull request, head SHA, and the recorded baseline SHA>
**Shared inputs:** <for shared criteria only: the bound check and sibling identifiers (repository, pull request number, recorded head SHA); otherwise none>

| # | Criterion | Check | Disposition | Head | Evidence |
| --- | --- | --- | --- | --- | --- |
| <row number; one row per criterion> | <criterion text, verbatim> | <the check that would show it unmet> | pass \| fail \| not_verified \| pending_sponsor | <short sha the disposition was reached at> | <path:line, link, or the row's block under Evidence below; a replaced row begins "replaces <old disposition> at <old sha>"> |

**Baseline:** <recorded full baseline SHA>
**Quality commands:** <each command> — <baseline and head quality result; output under Evidence>
**Pre-existing failures:** <command, error and file for each remaining baseline failure, or none>
**Replaced checks:** <criterion — original check — reason for the replacement, or none>
**Observations:** <anything checked outside every criterion, and each regression guard run at the head, each numbered, its evidence under Evidence, or none>

<details><summary>Evidence</summary>

**Row <k>:** <the baseline and head check and inspected evidence for the row numbered <k> in the table, fenced with the command, exit status, and inspected output>

**Quality command <n>:** <the command and its inspected output at the baseline and head, including retry when required, fenced with the command, exit status, and inspected output>

**Observation <n>:** <the check or inspection and supporting evidence, including command, exit status, and inspected output when used>

</details>

<details><summary>Check scripts</summary>

<the full text of every check script run, fenced with the command, exit status, and inspected output>

</details>

</details>

<details><summary>Recheck evidence — row <k>; omit this section when there is no criterion recheck</summary>

**Ran at:** `<sha>`

<the command and its inspected output, and full text of every check script it ran, fenced with the command, exit status, and inspected output>

</details>
```

- `pending_sponsor` is excluded from the conclusion about whether check-decided criteria passed. Its Evidence cell identifies the passing paired `AC-n` and its locator. For a `— checked on:` row, record the exact question and named environment. For any other sponsor row, include the reachability check and reproduction steps at this head. If a sponsor prerequisite remains unavailable after the shared retry, show `fail` for that row with the missing prerequisite, attempted checks and evidence. Re-verify this row whenever its paired criterion is re-verified.
- A row is replaced, never duplicated, when its criterion is verified again; the new row's Evidence cell begins "replaces <old disposition> at <old sha>", which is how the earlier disposition is retired.
- A shared criterion uses the one bound check across every applicable recorded head; if it cannot run on one, each applicable proof records `not_verified`. An interaction criterion cites joint evidence exercising the repositories together. Sibling pull requests are read-only inputs only for shared criteria.
- A disposition with no evidence is invalid. An exit code counts only when the agent inspected the output it refers to.
- For `not_verified`, report `check could not run here` or `criterion is ambiguous`, and what the verifier tried.
- Note `already held at baseline` when the check passes at both revisions.
- A claim outside every criterion is an observation, never a row: it takes no disposition and counts toward no criterion.
- The heading, full head, and bullets are the visible summary; everything inside `<details>` is the complete record. A blank line follows every `<summary>` line. The verifier reads every collapsed section it consumes; the visible summary never substitutes for evidence. Each quoted command output and check script goes in its own fence longer than any run of backticks or tildes inside it, with the command and exit status. Label each block `Full output` or `Excerpt`; mark every cut, including a cut at the beginning or end, with `[… <n> lines omitted]` and an exact count. A split comment repeats the summary and identifies `**Part:** <k> of <m> of <first-part URL>` on later parts.
- A regression guard, from an issue's Regression Guards section, is an observation, never a row: its check ran at the head, with its result and supporting evidence. It needs no baseline failure and takes no disposition.

A supplemental criterion recheck supports a named criterion row at the pull request's current head and is never posted as a standalone comment. Include evidence for a guard recheck under its observation and for a quality recheck under its quality command. A verification at a new head or a correction that changes a disposition or undecidable reason posts a full superseding comment. A same-head correction that changes a Regression Guard or profile quality command outcome also posts a full superseding comment. A correction with unchanged proof under the shared run-state rule, including unchanged guard and quality outcomes, is not posted.

## Returned proof identity

A full comment returns its own URL as `proof_comment_url` with `proof_disposition: posted`. For an explicit same-run correction with unchanged proof under the shared rule, including unchanged guard and quality outcomes, return `proof_disposition: unchanged` and the existing validated `proof_comment_url` with the checked dispositions. A failed identity lookup, failed post, or untyped no-post return supplies no proof identity. The orchestrator records the returned full comment URL.

The verifier writes the marker on every full verification comment, including a failing result. Fill `criteria` from all current-head rows. A `pending_sponsor` row uses its exact question.

In a corrective run, a row carried forward under the shared run-state contract keeps its earlier disposition, and its evidence is `carried forward from <result URL>`, where the URL is the result whose checks ran. State the same for that repository's Regression Guards and quality commands.
