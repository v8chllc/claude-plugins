---
type: Chore
status: <draft | revised | superseded>
version: 1
created: <YYYY-MM-DD>
updated: <YYYY-MM-DD>
source: <start-from-request | capture-existing-plan | revision>
tracking: []
supersedes: null
related: []
---

# Chore: <Title>

## Summary

- Type: Chore
- Intent: <One sentence describing the outcome>
- Value: <Why this matters>
- Context: <Current state and trigger>

## Source and Evidence

- Decisions: <Choices the user made or confirmed during planning>
- Codebase findings: <Observed repository paths, symbols, or behavior>
- Artifacts: <Logs, command output, screenshots, traces, or failing tests>
- Research: <External links or documentation consulted>
- Assumptions: <Statements believed true but not verified>

## Scope

### In Scope

- <Specific behavior, system area, or deliverable>

### Out of Scope

- <Adjacent behavior or cleanup excluded from this item>

### Affected Surfaces

- <UI, API, data model, CLI, docs, CI, dependency, or config>

## Chore Details

- Category: <Refactor | dependency | docs | CI/build | cleanup | performance | security | other>
- Current state: <Debt, friction, outdated dependency, or maintenance gap>
- Desired end state: <Mechanically checkable maintenance outcome>
- Risk if deferred: <Cost, delivery drag, security exposure, or recurring failure>
- Compatibility constraints: <Behavior, API, data, release, or tooling contracts to preserve>

## Acceptance Criteria

- [ ] AC-1 (new): <Observable maintenance outcome> — command: `<deciding command>`
- [ ] AC-2 (changed): <Observable maintenance outcome> — command: `<deciding command>`

## Regression Guards

- [ ] <Existing behavior to preserve> — command: `<command that checks it>`

## Implementation Guidance

- Approach: <Settled design for carrying out the maintenance>
- Likely areas touched: <Repository paths or surfaces expected to change>
- Constraints to keep: <Compatibility, release, or workflow constraints the change must preserve>

## Open Questions

None
