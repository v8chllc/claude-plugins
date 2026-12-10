# Feature verification

Apply `workflows/contracts/verification-base.md` for the shared `AC-n` evidence types, reachability, head identity, and result-comment publication. This reference adds feature coverage checks, dispositions, and gap routing.

The issue's `AC-n` criteria are the claims. One fresh verifier, independent of the builders and reviewers, works at the frozen full-SHA participating commit map. It follows the Sandbox section of `workflows/contracts/run-state.md` and runs the profile quality commands, every Regression Guard command, and the issue's named journeys itself. It reads the current issues, the plan, builders' coverage maps, tests, and its own command output. The manager runs no verification command and authors no result text.

For each check-decided `AC-n`, report `pass`, `gap`, `fail`, or `not_verified` with a one-line locator to a test and output or journey step. `gap` means the behavior appears present but a regression would escape the checks that ran. `fail` requires a demonstrated product defect or broken Regression Guard and its reproduction. `not_verified` means the applicable check could not run; an unrun or broken check returns to the verifier before an outcome is set. A visible-user criterion needs a rendering test or journey step. A check that can skip must show that its query actually ran. When in doubt whether a test would catch a regression, break that behavior in a scratch worktree and see whether the check fails. A criterion whose outcome requires a state reached through an operation needs a check through that operation. A canonical fixture counts when built by that operation, or when a passing conformance test ties it to the operation's output.

For each sponsor-judged `AC-n`, check its paired criterion and cite the exact question, paired identifier and evidence locator. For a `— checked on:` row, verify only the pair and record `pending_sponsor` with the named environment when it passes. For other rows, a passing pair and reachable state permit `pending_sponsor` with reproduction steps at the frozen head. Never give a sponsor row `pass`. When the pair or required reachability fails, the sponsor row is `not_verified`, citing its paired criterion or unreachable state; re-verify it whenever its pair is re-verified.

In every visible feature criterion row, show the criterion's source issue as a
human-readable full `owner/repo#n` beside its local `AC-n`. Two source issues
may each have `AC-1`; keep them as separate visible rows with their respective
source issues. The result marker keeps ordinary local `AC-n` values and has no
new structured row identifier.

## Coverage check

For each check-decided criterion the spec marks new or changed, report both coverage kinds below with their dispositions and evidence in the visible result comment. Show its human-readable source issue `owner/repo#n` beside `AC-n` on every visible coverage row, including skipped rows. Include itemized test-case locators when several cases contribute to a row. A skipped row still states its reason. A repair names the affected criterion or coverage row and its source issue in prose and cites its triggering result comment. A sponsor override names those rows and their dispositions under the head binding in `workflows/contracts/run-state.md`. Neither uses structured coverage-row IDs.

| Kind | Run | Required result | Otherwise |
| --- | --- | --- | --- |
| `frozen-tests` | New or modified tests on frozen code | pass | `fail` |
| `old-code-tests` | Every new or modified test case mapped to the criterion, on old code | fails | `gap` |

A legacy guard case is a case of a modified test whose input is the input the test's
baseline version reads, unchanged at the frozen head. Legacy guard cases are not mapped
to the criterion for `old-code-tests`; they still run in `frozen-tests`, and the
`old-code-tests` row's evidence names each case it excludes. A criterion whose only
mapped cases are legacy guard cases is a `gap` in `old-code-tests`.

A preservation case is a case of a new test that restores an assertion of a deleted old
test, where that assertion still holds at the frozen head. It is not mapped to the
criterion for `old-code-tests` when it passes on old code and fails at the frozen head
once the behavior it guards is broken in a scratch worktree. It still runs in
`frozen-tests`, and the `old-code-tests` row's evidence names the case, the deleted test
and the failing mutation. When no other mapped test case or command for the criterion
fails on old code, `old-code-tests` is a `gap`.

When a new or modified test suite cannot load on old code only because it imports modules the change adds, each of its mapped test cases counts as failing on old code; any other load failure on old code leaves the second row `not_verified`. A retained, unmodified old test is outside the second row. If a run cannot happen, such as a journey on old code, mark that row `not_verified`. Report each applicable row and locator, including skips with their reason.

## Outcome and repair

`pass` requires every check-decided criterion `pass`, every sponsor row `pending_sponsor`, and every guard held. A later sponsor override does not change the verifier outcome. Exclude `pending_sponsor` rows from the overall outcome. Any `gap`, `not_verified`, `fail`, or broken guard yields overall `fail`; name each gap and suggest a test. Return an unrun or broken check to the verifier, without consuming review budget. A product defect returns to the retained builder and review. A `gap` or `not_verified` criterion or coverage row keeps every pull request draft until an `orchestration-decision` marker records and is read back for a sponsor exception: amend the criterion, override with a reason, or stop. An override identifies the exact rows and dispositions, heads, and reason. The manager records it before merge-ready. Any changed head returns through the current-head review gate and a new freeze before verification. A documentation change re-verifies affected criteria and their paired sponsor rows after review; product-code changes receive the full applicable verification. A new verification posts a full result. For an explicit same-run correction with unchanged heads, outcome, row identities, dispositions, sponsor questions, and guard outcomes, reuse the exact existing full results under the shared unchanged-proof rule. Comments are never edited.
