"""Pin the multi-instance finding rules in the shipped review prompts."""

import re
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/v8ch"
AGENTS = PLUGIN / "agents"


def test_correctness_reviewer_searches_within_the_diff() -> None:
    text = (AGENTS / "correctness-reviewer.md").read_text(encoding="utf-8")
    instructions, stop = text.split("## Stop rule")
    sweep = " ".join(instructions.split())

    assert (
        "search the diff under review for other instances of the same defect" in sweep
    )
    assert (
        "Search changed lines and include unchanged code only when the diff breaks it"
        in sweep
    )
    assert "Confirm each instance and report one finding for the defect" in sweep
    assert (
        "List every confirmed instance in its `**Location:**` field as "
        "repository-relative `path:line` entries separated by semicolons" in sweep
    )
    assert (
        "Revisit files you already judged only to search the diff for other "
        "instances of a reported defect" in " ".join(stop.split())
    )


def test_review_synthesizer_keeps_confirmed_instances_in_order() -> None:
    text = (AGENTS / "review-synthesizer.md").read_text(encoding="utf-8")
    instructions, output = text.split("## Output", 1)
    rules = " ".join(instructions.split())

    assert (
        "Merge matching findings into one. Collect every cited location in the "
        "order first listed across the input reports" in rules
    )
    assert (
        "Check each listed instance against the code, including instances of findings "
        "raised by only one reviewer. Keep every confirmed instance, deduplicated in "
        "first-listed order, in the one finding" in rules
    )
    assert (
        "List every retained instance in the finding's `**Location:**` field" in rules
    )
    example = re.search(
        r"^\*\*Location:\*\* ([\w./-]+:\d+); ([\w./-]+:\d+)$", output, re.M
    )
    assert example is not None
    assert example[1] != example[2]


def test_consensus_review_fixer_dispositions_cover_every_instance() -> None:
    text = (AGENTS / "consensus-review-fixer.md").read_text(encoding="utf-8")
    dispositions = text.split("## Dispositions", 1)[1].split("## Scope rule", 1)[0]
    repair = text.split("## Step 2", 1)[1].split("## Step 3", 1)[0]
    validate = text.split("## Step 3", 1)[1].split("## Step 4", 1)[0]
    rules = " ".join(dispositions.split())

    assert (
        "**`fixed`** — every listed instance is closed and the finding is proven "
        "under Step 3" in rules
    )
    assert (
        "**`partial`** — some of the finding is closed and some remains. Name every "
        "listed instance that remains open" in rules
    )
    assert "read every cited location" in repair
    assert "correct at each repaired instance" in repair
    assert "Apply the proof rules below once per finding" in validate
    assert (
        "Record an author verification in the fix log, naming the finding ID, "
        "the inspected correction, and why it closes the repaired instances"
        in " ".join(validate.split())
    )
    log_example = text.split("## Author Verifications", 1)[1].split(
        "## Work Items Required", 1
    )[0]
    assert "why it closes the repaired instances" in log_example


def test_both_review_skills_use_the_shared_reviewer_and_synthesizer() -> None:
    for skill_name in ("consensus-review", "post-merge-review"):
        text = (PLUGIN / "skills" / skill_name / "SKILL.md").read_text(encoding="utf-8")
        assert "`v8ch:correctness-reviewer`" in text
        assert "`v8ch:review-synthesizer`" in text
