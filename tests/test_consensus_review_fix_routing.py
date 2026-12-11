"""Guard terminal fix routing in the consensus-review skill."""

from pathlib import Path

SKILL = (
    Path(__file__).resolve().parent.parent
    / "plugins/v8ch/skills/consensus-review/SKILL.md"
)


def test_blockers_remain_signal_covers_unproven_mutations() -> None:
    text = SKILL.read_text(encoding="utf-8")
    row = next(
        line for line in text.splitlines() if line.startswith("| `BLOCKERS_REMAIN` |")
    )
    assert "`MUTATION_UNPROVEN`" in row


def test_terminal_fix_outcomes_precede_budget_check() -> None:
    text = SKILL.read_text(encoding="utf-8")
    routing = text.split("`passing` or `failing` — run", 1)[1].split("\n\n", 1)[0]
    assert (
        0
        <= routing.find("`MUTATION_UNPROVEN`")
        < routing.find("`QUALITY_FAILURES`")
        < routing.find("review again if the budget allows")
    )
