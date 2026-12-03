# Findings check

The fresh check agent posts one complete result on the run issue from a scratch
body file and reads back its body and marker before returning its URL. Never
edit or delete a posted result. A failed post or read-back returns `BLOCKED`.

Name the checked findings URL, the complete baseline map and one visible row per
`F-n` and `Q-n`. For each fact give its repository, full baseline or trial SHA,
the command or read performed, observed output or path/line and disposition.
Confirm exactly one disposition per issue question and that every fact used in
the answers and analysis appears in the claims. Missing support is a failed
check, not an invitation to supply the explorer's missing evidence. Do not
judge the analysis or turn an unresolved question into a failed fact.

Include this marker verbatim in shape, filling its placeholders with the actual
identities and adding one `claims` entry per `F-n` and one `questions` entry per
`Q-n`:

```text
<!-- orchestration-result
{"run_id":"<run_id>","role":"check_agent","kind":"check","heads":{"<owner/repo>":"<full baseline SHA>"},"findings_comment":"<URL>","outcome":"pass|fail","claims":[{"id":"F-1","disposition":"pass|fail|not_verified"}],"questions":[{"id":"Q-1","disposition":"answered|options|unresolved|missing"}]}
-->
```

`outcome` is `pass` only when every claim is `pass` and no question is `missing`.
The visible result must also confirm uniqueness of question dispositions and
that the answers/analysis use only listed factual claims. If that check fails,
the overall result is `fail`. Return failures to the same explorer for complete
replacement findings and then check everything again with a fresh check agent.
