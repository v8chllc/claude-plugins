# Spike findings

Post the findings as one comment on the Spike item, in this shape:

```markdown
### Spike findings — <run ID, or manual>

**Baseline:** <owner/repo> at <full SHA>, one entry per repository

#### Questions

- Q-1: <answered | options | unresolved> — <the answer, the options' names, or what was tried and why it stayed open> (F-1, F-2)

#### Claims

- F-1: <one factual claim> — observed at: <baseline | trial> — evidence: <command and output, or path:line>

#### Analysis

<Options with tradeoffs and a recommendation, citing the F-n claims they rest on>

#### New questions

- <Question found along the way, or None>
```

- Give every `Q-n` in the item exactly one disposition. `options` and `unresolved` are valid results.
- Stop when every question has a disposition. Record new questions; do not pursue them.
- Put every fact the answers or analysis depend on under Claims. Analysis is judgment and needs no command.
- Make the findings stand alone, because trial branches stay local. A `trial` claim includes the diff excerpt needed to understand it, with secrets and personal data omitted.
- For each external response a claim depends on, save the response, operation called, inputs and time in a file with secrets removed. Commit it on the local `spike/<run_id>` branch, never push that branch, and cite the full commit SHA and repository-relative path as `trial` evidence. Omit personal data from responses in the posted findings, including diff excerpts.
- Cite repository-relative paths. Never include secrets or personal data.
- Never edit posted findings. Post a complete replacement that links the one it replaces.
