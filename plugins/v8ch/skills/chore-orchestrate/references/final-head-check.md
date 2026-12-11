# Chore check agent final-head check

At each pull request's current head, check out that commit under the Sandbox section of `workflows/contracts/run-state.md`. Record its full SHA and check that `git status --porcelain` is empty before and after running checks. Run one concrete deciding command per acceptance criterion. Check each Regression Guard with its supplied command or an independent check or inspection. Run every resolved profile quality command at this run's recorded baseline SHA and the final head under the Baseline quality gate in `workflows/contracts/run-state.md`. Quote enough actual output to support each result. Mark an unavailable criterion or guard command `not_verified`. If any criterion cannot be decided this way, stop `NOT_APPLICABLE` with `abandoned_mid_run` and name `change-set-orchestrate`. Record a baseline quality command that cannot complete, or a head quality command that cannot complete after its required retry, as a failed quality row with its command, phase and diagnostic.

Post one full comment per pull request from a body file with `--body-file` and read it back. A changed head invalidates the table, including a documentation-only head. Do not take the PR out of draft until all rows pass and review and required gates cover the same SHA.

```markdown
### Chore final-head check — run <run_id>

**Head:** <full SHA>

<!-- orchestration-result
{"run_id":"<run_id>","role":"check_agent","kind":"check","head_sha":"<full SHA>","outcome":"pass|fail","criteria":[{"id":"AC-1","disposition":"pass|fail|not_verified","question":null}]}
-->
**Worktree:** clean before and after checks

| Item | Command | Result | Output |
| --- | --- | --- | --- |
| AC-1 | `<exact command>` | pass/fail/not_verified | <labelled fenced output block below> |
| Guard: <name> | <check or inspection> | pass/fail/not_verified | <labelled fenced output block below> |
| Quality: <name> | `<exact command>` | pass/fail (list pre-existing failures separately) | <labelled fenced output block below> |

<details><summary>Output</summary>

**AC-1:** <command, exit status and inspected output in one fence>

**Guard: <name>:** <check or inspection and evidence, including command and exit status when used>

**Quality: <name>:** <command, phase, exit status when available and inspected output or diagnostic in one fence>

</details>
```

Include every applicable criterion, guard and quality command, even when there are no guards. The check agent owns the table and its comment; the builder's earlier test report does not substitute for it. The manager links the returned comment URL from the coordination record and reads the posted body back. A failed post or read-back stops `BLOCKED`; the manager never posts substitute evidence.

Label each quoted output block `Full output` or `Excerpt`, as the change-set verifier's `references/verification-comment.md` does. Mark every cut, including a cut at the beginning or end, with `[… <n> lines omitted]` and the exact count. Put the command and exit status in the same fence as the inspected output. Use a fence longer than any run of backticks or tildes inside it.

The check agent writes the marker on its full final-head table. Fill `criteria` from every `AC-n` row, excluding guards and quality commands. List each remaining pre-existing failure by command, error and file outside the criteria table. Set `outcome` to `pass` only when every criterion passes, every Regression Guard holds, and the quality gate passes; otherwise set `fail`.
