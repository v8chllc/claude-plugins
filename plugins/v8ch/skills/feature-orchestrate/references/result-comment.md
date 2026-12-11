# Feature result comment

Use `workflows/contracts/verification-base.md` for the common evidence and publication rules; this reference defines the feature layout and outcome fields.

The fresh verifier posts one result comment per affected pull request after running the checks. It never delegates evidence writing to the manager. A failing result is posted as well. Each comment carries the complete frozen participating commit map; for a shared criterion, the locator names the one check that exercised the applicable repositories together at those heads.

````markdown
### Feature verification — run <run_id>

**Participating commits:** <sorted owner/repo: full SHA map>
**Outcome:** pass | fail

<!-- orchestration-result
{"run_id":"<run_id>","role":"verifier","kind":"verification","head_sha":"<this pull request full sha>","frozen_commits":{"<owner/repo>":"<full sha>"},"outcome":"pass|fail","criteria":[{"id":"AC-1","disposition":"pass|fail|not_verified|pending_sponsor","question":null}]}
-->
**Supersedes:** <prior result URL, or none>

| Source issue | Criterion | Verdict | Locator |
| --- | --- | --- | --- |
| `<owner/repo#n>` | AC-1 | pass \| fail \| not_verified \| pending_sponsor | <baseline and head evidence locator, including baseline pass note or undecidable reason where applicable> |

**Pending sponsor judgement:** <every `pending_sponsor` AC-n and its exact question, passing paired criterion and locator, and reproduction steps at the frozen head or the row's `checked on:` environment; or none>
**Regression Guards:** <each check or inspection — held or broken — evidence locator>
**Quality commands:** <each command — baseline and head evidence locator — quality result>
**Pre-existing failures:** <command, error and file for each remaining baseline failure, or none>
**Not verified:** <each undecidable row, its reason and what the verifier tried, or none>
**Failures and evidence:** <AC-n or guard — reproduction or missing sponsor prerequisite with attempted checks and evidence, or none>

<details><summary>Command evidence</summary>

**Full output — <command>**
```text
<complete inspected output>
```

**Excerpt — <command>**
```text
<quoted output before cut>
[… <n> lines omitted]
<quoted output after cut>
```

</details>
````

The visible summary lists each `pending_sponsor` row and exact question and each `not_verified` row and reason. Use the feature verification reference to compute overall outcome. A check-decided `not_verified` row does not fail verification.

Label every quoted block `Full output` or `Excerpt`. Mark every cut, including the beginning or end of a log, with `[… <n> lines omitted]`; count omitted lines exactly. A summary never stands in for output. Include the command, exit status, and enough quoted output to substantiate each locator. If a full output is too long, use a linked append-only comment and cite it from the result. The verifier writes the body to a file, posts with `gh pr comment --body-file`, reads the posted body back, and returns the exact comment URL, outcome, and head map. Failed post or read-back stops `BLOCKED`.

Return a full comment URL with `proof_disposition: posted`. A correction that changes a Regression Guard or profile quality command outcome at the same frozen map posts a full superseding comment. An explicit same-run correction with unchanged proof, including unchanged guard and quality outcomes, returns `proof_disposition: unchanged` and the accepted full proof URLs without posting, under the shared run-state contract.

The verifier writes the marker on every result comment, including a failing result. Fill `criteria` from all current-head `AC-n` rows; a `pending_sponsor` row uses its exact question. Show each row's source issue as human-readable `owner/repo#n` beside `AC-n` in the visible table. If `owner/alpha#11` and `owner/beta#22` both define `AC-1`, show two distinct visible rows, one under each source issue. Use local criterion IDs in the result marker. `head_sha` equals this pull request's entry in `frozen_commits`.

In a corrective run, a row carried forward under the shared run-state contract keeps its earlier disposition, and its evidence is `carried forward from <result URL>`, where the URL is the result whose checks ran. State the same for that repository's Regression Guards and quality commands.
