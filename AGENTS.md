# Agent Instructions

## Scope

This file is for automation agents working in this repository. For project
overview and everyday commands, read `README.md`. For formatting, linting,
typing, and testing expectations, read `CODING_STANDARDS.md`.

## Working Rules

- Inspect the current repository layout before changing plugin or skill
  structure.
- Prefer minimal, targeted edits that match the existing plugin organization.
- Preserve user-created local files and unrelated worktree changes unless the
  user explicitly asks you to remove or revert them.
- Do not commit generated files such as `.DS_Store`, `__pycache__/`, `*.pyc`,
  `node_modules/`, or tool caches.
- If a plugin introduces its own package metadata or test runner, update the
  relevant documentation alongside the code change.
- Whenever any file under `plugins/<name>/` changes, bump the version in
  `plugins/<name>/.claude-plugin/plugin.json` in the same pull request. A merged
  change with no version bump ships a version already present in installed
  caches, so clients have nothing to refetch and keep running the old code.
  Before merge, confirm the version is higher than the one on current `main`; if
  it is not, bump it again.
- `tests/test_claude_marketplace.py` pins the expected version literally, so it
  moves in the same commit as the bump.

## Agent workflow profile

```yaml
tracking: required
merge_method: rebase
review_capability: agent-tooling-review
quality_commands:
  - npm run lint:md
  - uv run ruff check .
  - uv run ruff format --check .
  - uv run mypy
  - uv run pytest
release_steps:
  - whenever a file under plugins/<name>/ changes, bump the version in
    plugins/<name>/.claude-plugin/plugin.json and the literal version in
    tests/test_claude_marketplace.py in the same pull request
prohibited_actions:
  - never move private vault content into this public repository without an explicit sponsor publication request
  - never merge; the sponsor merges
synchronized_with: v8chllc/codex-plugins
```

## Validation

Run the checks relevant to the files you changed. For broad changes, use the
full quality suite documented in `CODING_STANDARDS.md`.

After changing consensus-review parity inputs, run
`uv run pytest tests/test_consensus_review_parity.py` before the full suite.
For changes to review-invocation counting, use a mixed-author fixture to verify
that otherwise identical valid markers count only when the platform identifies
the authenticated review poster as their author.

The npm overrides for `js-yaml`, `smol-toml`, and `katex` work around
vulnerable transitive dependencies in `markdownlint-cli`. Remove them once a
`markdownlint-cli` release takes fixed versions.
