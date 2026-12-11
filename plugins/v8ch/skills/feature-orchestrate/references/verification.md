# Feature verification

Apply `workflows/contracts/verification-base.md` for independent checks, reachability, head identity and result publication.

One fresh verifier, independent of builders and reviewers, reads the current issues and runs its criterion checks at the baseline and frozen full-SHA participating commit map. Run quality commands under the Baseline quality gate in `workflows/contracts/run-state.md`, check each Regression Guard and run each named journey. The manager runs no verification command and authors no result text. A canonical fixture counts when built by the operation, or when a passing conformance test ties it to the operation's output.

For each check-decided `AC-n`, give the disposition defined in the shared base and a locator to the check and its evidence. Bind one check per shared criterion across applicable heads. A reproduced product defect is `fail` with its reproduction. A dual pass receives the note `already held at baseline`. An undecidable row is `not_verified` with its reason and what you tried.

For each sponsor-judged `AC-n`, check its paired criterion and cite the exact question, paired identifier and evidence locator. For a `— checked on:` row, verify only the pair and record `pending_sponsor` with the named environment when it passes. For other rows, a passing pair and reachable state permit `pending_sponsor` with reproduction steps at the frozen head. Never give a sponsor row `pass`. If the pair does not pass or required reachability is unavailable, follow the shared sponsor prerequisite failure rule. When a prerequisite remains missing after retry, the sponsor row is `fail` with the missing prerequisite, attempted checks and evidence. Re-verify it whenever its pair is re-verified.

In every visible feature criterion row, show the criterion's source issue as a
human-readable full `owner/repo#n` beside its local `AC-n`. Two source issues
may each have `AC-1`; keep them as separate visible rows with their respective
source issues. The result marker keeps ordinary local `AC-n` values and has no
new structured row identifier.

## Outcome

`pass` requires each check-decided row to be `pass` or `not_verified`, each
sponsor row to be `pending_sponsor`, each guard to hold, and the quality gate
to pass. Follow the shared sponsor prerequisite failure route when a sponsor
row cannot be judged. A failed criterion or guard returns to the retained
builder and review. List each `not_verified` row and its reason for pre-merge
review. A changed head returns through review before freeze and verification.
A documentation change re-verifies affected criteria and their paired sponsor
rows. A product-code change receives full applicable verification.

A new verification posts a full result. A correction that changes a Regression Guard
or profile quality command outcome at the same frozen map posts a full
superseding comment. For an explicit same-run correction
that preserves the heads, outcome, row identities, dispositions, undecidable
reasons, sponsor questions, and guard and quality outcomes, use the existing
proof under the shared run-state rule. Comments are never edited.
