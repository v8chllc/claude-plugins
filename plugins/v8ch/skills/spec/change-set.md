# Change-set: <Title>

## Summary

- Type: Change-set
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

## Change-set Details

- Existing behavior: <Current behavior. For a bug, include the symptom, reproduction, and actual behavior.>
- Intended behavior: <Observable changed behavior, including the expected behavior for a bug fix.>
- Compatibility constraints: <Behavior, API, data, release, or tooling contracts to preserve>
- Regression evidence: <Tests or journeys that show which behavior the change must preserve>

## Acceptance Criteria

- [ ] AC-1 (new): <Observable outcome; use (changed) for changed or fixed existing behavior>
- [ ] AC-2 (changed): <Observable outcome; use (new) for added behavior>
- [ ] AC-3 (new): <Outcome only the sponsor can judge> — sponsor judgement: <question> — paired with AC-<n>

For a sponsor-judged outcome that needs a named environment, append `— checked on: <environment>` to the paired form above.

## Regression Guards

- [ ] <Specific invariant to preserve, or write None when there are no guards>

## Open Questions

None
