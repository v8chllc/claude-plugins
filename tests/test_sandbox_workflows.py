"""Pin sandbox authority and startup boundaries across workflow entry points."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/v8ch"


def normalized(path: str) -> str:
    return " ".join((PLUGIN / path).read_text().split())


def test_sandbox_contract_is_complete_and_precedes_scratch() -> None:
    text = normalized("workflows/contracts/run-state.md")
    section = text.split("## Sandbox ", 1)[1].split("## Run scratch directory", 1)[0]
    assert "Every role may use all of it without asking" in section
    for rule in (
        "**Limits.**",
        "**Clean start.**",
        "**Nothing is put back.**",
        "**Checks.**",
        "**Setup first.**",
        "**Isolated worktrees.**",
        "While roles share a checkout at the same time, none of them switches commits",
        "The branch does not matter",
        "A role that commits, or a review whose fixer may commit, starts on the branch",
        "confirms the full SHA and an empty `git status --porcelain` before and after",
        "Record a check as unable to run only after that setup was tried",
        "only to break code on purpose, to use two commits at the same time",
    ):
        assert rule in section


@pytest.mark.parametrize("workflow", ["change-set", "chore", "feature", "spike"])
def test_orchestrators_use_sandbox_without_a_starting_branch(workflow: str) -> None:
    text = normalized(f"skills/{workflow}-orchestrate/SKILL.md")
    assert "Sandbox section" in text
    assert "no particular starting branch" in text
    assert (
        "read secrets from outside the sandbox, publish any secret, or run any "
        "tool, bulk-data command or scheduled job against shared or production data"
    ) in text
    assert "read or write secrets" not in text


def test_kickoff_and_interrupts_preserve_sandbox_boundary() -> None:
    kickoff = normalized("skills/supervise/templates/kickoff.md")
    assert (
        "Every repository in scope has a clean checkout. Its branch does not matter"
        in kickoff
    )
    assert (
        "Never commit, push, or open a pull request in a repository "
        "outside those named. Force-push is"
    ) in kickoff
    interrupts = normalized("skills/supervise/references/interrupt-rules.md")
    assert "a secret read from outside the sandbox or published" in interrupts
    assert (
        "A commit, push or pull request outside the resolved repositories and branches"
        in interrupts
    )


@pytest.mark.parametrize("skill", ["consensus-review", "agent-tooling-review"])
def test_review_requires_a_clean_start(skill: str) -> None:
    assert (
        "Before each review, require an empty `git status "
        "--porcelain`. Otherwise stop and name the files."
    ) in normalized(f"skills/{skill}/SKILL.md")


def test_spike_keeps_trial_branches_and_requires_only_factual_check() -> None:
    text = normalized("skills/spike-orchestrate/references/spike-run-state.md")
    assert (
        "Leave the checkouts and the local `spike/<run_id>` branches "
        "as they are when the run ends." in text
    )
    assert (
        "`FINDINGS_READY` requires only a passing check of the current findings" in text
    )
    assert "git branch -D" not in text


def test_post_merge_prepares_before_reviewers_share_checkout() -> None:
    text = normalized("skills/post-merge-review/SKILL.md")
    assert "This skill runs in a sandbox and prepares it without asking." in text
    assert "Fetch, check out the recorded merge commit detached" in text
    assert (
        "Report a readiness gap only for something the sandbox cannot "
        "provide after its documented setup" in text
    )
    assert (
        "Do not install, fetch, switch commits or reset databases. The "
        "reviewers share one checkout, and the invoking agent has prepared it." in text
    )
    assert (
        "A checkout that is not clean ends Review as `ABORT` with "
        "reason `command_failed`, and Verification as `incomplete`." in text
    )


def test_supervise_corrective_declaration_precedes_close_out() -> None:
    text = normalized("skills/supervise/SKILL.md")
    entry = text.split("## Before kickoff ", 1)[1].split("## Readiness fixes", 1)[0]
    assert (
        'first apply the terminal disqualification check in step 1 of "Run issue '
        'close-out". Read every pull request named in the snapshot from GitHub and '
        "distinguish merged, open unmerged, and closed unmerged."
    ) in entry
    assert (
        "An unavailable or ambiguous result leaves the issue open; report condition 3 "
        "and the observed gap and stop. Only when all pull requests are open unmerged, "
        "check whether the run issue's own text declares a corrective run continuing "
        "that run's pull requests. Match the declaration to that run's identity and "
        "pull requests, ignoring a declaration for an earlier run. If all pull "
        "requests are open unmerged and the declaration matches, continue with "
        "readiness and kickoff below, including the corrective-run checks. Otherwise "
        "go directly to "
        '"Run issue close-out"'
    ) in entry
    procedure = text.split("Apply the following procedure only", 1)[1].split(
        "## Drafts", 1
    )[0]
    step_two = procedure.split("2. Read every pull request", 1)[1].split(
        "3. When all are merged", 1
    )[0]
    assert (
        "An unavailable or ambiguous result leaves the issue open; report condition 3 "
        "and the observed gap and stop. If one is closed unmerged, report condition 3 "
        "with the pull request URL and state to the sponsor, record the "
        "disqualification in the findings file, and stop. If any remain open unmerged, "
        "re-read the run issue's own text. If all pull requests are open unmerged and "
        "it declares a "
        "corrective run continuing this snapshot's run and pull requests, return to "
        '"Before kickoff" for the corrective run; otherwise use the waiting-for-merge '
        'outcome in "Cadence".'
    ) in step_two
