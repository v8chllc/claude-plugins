"""Contract registrations and machine-readable surfaces of spike orchestration."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins/v8ch"
SKILL = PLUGIN / "skills/spike-orchestrate"


def test_spike_identity_phases_and_terminal_signals() -> None:
    text = (SKILL / "SKILL.md").read_text()
    assert "\nname: spike-orchestrate\n" in text
    assert "run ID prefix `spike`" in text
    assert "heading word `Spike`" in text
    phases = re.search(r"phases in order: (.+?)\.", text)
    assert phases is not None
    assert re.findall(r"`([^`]+)`", phases[1]) == [
        "readiness",
        "resolve",
        "explore",
        "findings",
        "check",
        "retrospective",
    ]
    signals = re.findall(r"^\| `([A-Z_]+)` \|", text, re.MULTILINE)
    assert signals == [
        "FINDINGS_READY",
        "NEEDS_REFINEMENT",
        "BLOCKED",
        "DEPENDENCY_MISSING",
        "ABORT",
    ]
    block = text.split("```spike-orchestrate-signal\n", 1)[1].split("```", 1)[0]
    assert json.loads(block) == {
        "signal": "<SIGNAL>",
        "run_id": "<id>",
        "details": {},
    }


def test_shared_run_state_accepts_spike_and_routes_its_result() -> None:
    text = (PLUGIN / "workflows/contracts/run-state.md").read_text()
    identity = text.split("## Record types and workflow identity\n", 1)[1].split(
        "## Run identifier", 1
    )[0]
    assert (
        "`change-set-orchestrate`, `feature-orchestrate`, `chore-orchestrate`, or\n"
        "`spike-orchestrate`, alongside"
    ) in identity
    assert (
        "`<!-- orchestration-result` on their pull request evidence comments.\n"
        "The spike check agent writes it on the run issue."
    ) in identity
    verification = text.split("## Verification comment\n", 1)[1].split(
        "## Terminal snapshot", 1
    )[0]
    assert verification.rstrip().endswith(
        "`spike-orchestrate` opens no pull request. Its check agent posts the result "
        "on the run issue, and its overlay defines the marker's fields in place of "
        "`head_sha` and `criteria`. The posting, read-back and never-edited rules "
        "above still apply."
    )


def test_spike_check_marker_matches_the_public_contract_verbatim() -> None:
    text = (SKILL / "references/findings-check.md").read_text()
    marker = text.split("```text\n", 1)[1].split("```", 1)[0]
    expected = {
        "run_id": "<run_id>",
        "role": "check_agent",
        "kind": "check",
        "heads": {"<owner/repo>": "<full baseline SHA>"},
        "findings_comment": "<URL>",
        "outcome": "pass|fail",
        "claims": [{"id": "F-1", "disposition": "pass|fail|not_verified"}],
        "questions": [
            {"id": "Q-1", "disposition": "answered|options|unresolved|missing"}
        ],
    }
    assert marker == (
        "<!-- orchestration-result\n"
        + json.dumps(expected, separators=(",", ":"))
        + "\n-->\n"
    )


def test_spike_preflight_is_a_named_entry_point() -> None:
    text = (SKILL / "SKILL.md").read_text()
    section = text.split("## Preflight\n", 1)[1].split("\n## ", 1)[0]
    assert "Readiness and Resolve" in section
    assert "pass or fail" in section
    assert "Write nothing" in section


def test_spike_kickoff_omits_identity_and_repository_subissues() -> None:
    kickoff = (PLUGIN / "skills/supervise/templates/kickoff.md").read_text()
    for line in kickoff.splitlines():
        if "chore-orchestrate" in line:
            assert "spike-orchestrate" in line
    prompt = kickoff.split("```text\n", 1)[1].split("```", 1)[0]
    before_sending = kickoff.split("## Before sending\n", 1)[1].split("\n## ", 1)[0]
    supervise = (PLUGIN / "skills/supervise/SKILL.md").read_text()
    before_kickoff = supervise.split("## Before kickoff\n", 1)[1].split("\n## ", 1)[0]
    for section in (prompt, before_sending, before_kickoff):
        normalized = " ".join(section.split())
        assert "spike-orchestrate" in normalized
        assert "no repository sub-issues" in normalized
