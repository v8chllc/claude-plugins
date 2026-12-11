# Architecture Standards

## Scope

These standards apply to the Claude Plugins repository. They define structural
boundaries for plugin skills, helper scripts, templates, and agent-owned
workflow interpretation.

## Plugin Paths

Use `${CLAUDE_PLUGIN_ROOT}` in plugin skill, command, and agent Markdown bodies,
in plugin skill `allowed-tools` Bash rules, and in documented configuration
fields such as hook commands and arguments. Use `${CLAUDE_SKILL_DIR}` in skill
Markdown bodies and `allowed-tools` Bash rules. In reference, template, and
contract files opened with `Read`, use paths relative to the plugin root.
See the [plugin manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference#where-each-variable-resolves)
and [skill string substitutions](https://code.claude.com/docs/en/skills#available-string-substitutions).

## Helper Script Boundaries

- Keep helper scripts focused on deterministic infrastructure work: source data,
  normalize unstable tool output, compute mechanical query parameters, render
  deterministic templates, and perform transport operations.
- Do not put subjective interpretation, prioritization, final narrative
  authorship, or business judgment into helper scripts when the source content
  is messy, account-specific, or preference-sensitive.
- For workflows that require judgment, use agent instructions or LLM-facing
  Markdown guidance/templates to define categories, grounding rules, and output
  shape.
- Keep generated evidence and rendered artifacts traceable to source fields so
  an agent can ground interpretive summaries without re-running the source
  integration.
- Prefer scripts that expose narrow, testable contracts and leave summary
  authorship or status determination to the calling skill or agent.
