---
type: Feature
status: <draft | revised | superseded>
version: 1
created: <YYYY-MM-DD>
updated: <YYYY-MM-DD>
source: <start-from-request | capture-existing-plan | revision>
tracking: []
supersedes: null
related: []
---

# Feature: <Title>

## Summary

- Type: Feature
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

## Feature Details

- Users/personas: <Who is served>
- User story: As a <user>, I want <goal>, so that <reason>.
- Behavior changes: <New or changed behavior>
- UX/API/data states: <Loading, empty, error, permission, request/response, persistence, or migration behavior>

## Acceptance Criteria

- [ ] AC-1 (new): <Observable outcome; use (changed) for changed or fixed existing behavior>
- [ ] AC-2 (changed): <Observable outcome; use (new) for added behavior>
- [ ] AC-3 (new): <Outcome only the sponsor can judge> — sponsor judgement: <question> — paired with AC-<n>

For a sponsor judgement checked in a separate environment, append `— checked on: <environment>` and name the environment.

## Regression Guards

- [ ] <Existing behavior to preserve> — command: `<command that checks it>`

## Evidence Statement

- AC-<n> (changed): <Existing tests or journeys superseded by this criterion (deleted, or whose assertion becomes false for its existing input); or say none exist and a test is added. Write `None` when no criterion is (changed).>

## Test and Evidence Plan

- AC-<n>: <Group of criteria by AC-n identifier> — kind of check: <rendering test or journey | automated test | assertion or search | inspection>; <outcome to verify, without prescribing test design>

## Open Questions

None
