# Agent Tooling Review

Invoke `v8ch:agent-tooling-review` with a GitHub PR URL or number. Require a clean checkout whose `HEAD` matches the PR head. State the intended behavior when it is not evident from the change. The reviewer reports defects and coverage limits, and posts its report as one PR comment. A missing PR, dirty checkout or head mismatch stops without posting.

Set `review_capability: agent-tooling-review` to use it in `change-set-orchestrate`, `feature-orchestrate`, or `chore-orchestrate`. Each workflow manager follows the shared `workflows/contracts/agent-tooling-review-loop.md` at the plugin root for the bounded review/fix/re-review loop, and its retained builder makes fixes. Reports use severity-derived `clean`, `passing` or `failing` status; there is no score. Standalone invocation still performs one review. The entry document loads only the reference guides relevant to the changed artifacts.

## Requirements

- `git` and authenticated `gh`, with access to the repository and permission to post pull request comments.
- A clean checkout at the PR's full head SHA. Checks use the sandbox without separate authorization.
