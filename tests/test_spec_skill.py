import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "plugins/v8ch/skills/spec/SKILL.md"
TEMPLATES = {
    route: ROOT / f"plugins/v8ch/skills/spec/{route}.md"
    for route in ("feature", "change-set", "chore", "spike")
}


def test_route_templates_exist_and_generic_template_is_removed() -> None:
    assert not (SKILL.parent / ("template" + ".md")).exists()
    assert all(path.is_file() for path in TEMPLATES.values())
    assert "template" + ".md" not in SKILL.read_text(encoding="utf-8")


def test_spec_set_contract_is_generated_only_when_needed() -> None:
    skill = _flat(SKILL.read_text(encoding="utf-8"))
    assert "A single-repository spec carries no contract region" in skill
    assert "For a confirmed spec set, generate the shared contract region once" in skill
    assert "Do not emit an empty contract region" in skill
    assert all(
        "## Contract (normative)" not in path.read_text(encoding="utf-8")
        for path in TEMPLATES.values()
    )


def test_acceptance_criteria_reserve_exact_shape_for_interfaces() -> None:
    skill = _flat(SKILL.read_text(encoding="utf-8"))
    assert "observable outcome" in skill
    assert "exact shape only for an interface another consumer depends on" in skill
    assert "Leave the deciding check to the verifier" in skill


def test_save_path_records_open_questions_and_gates_ready() -> None:
    skill = SKILL.read_text(encoding="utf-8")
    flattened = _flat(skill)
    assert (
        "record every unresolved decision that materially affects implementation"
        in flattened
    )
    assert (
        "An item moves to Ready only when its `## Open Questions` section reads `None`"
        in flattened
    )
    for path in TEMPLATES.values():
        template = path.read_text(encoding="utf-8")
        assert re.findall(r"^## .+", template, flags=re.M)[-1] == "## Open Questions"
        assert _section_body(template, "## Open Questions").strip() == "None"


def test_confirmed_spec_set_has_one_contract_section_at_fixed_placement() -> None:
    skill = _flat(SKILL.read_text(encoding="utf-8"))
    assert "Use exactly the selected route template's sections" in skill
    assert (
        "`## Contract (normative)` section immediately after `## Scope` and before "
        "the route's Details section" in skill
    )
    assert "This is the sole exception to the exact-section rule" in skill
    assert "A single-repository spec has no Contract section" in skill
    assert all(
        "## Contract (normative)" not in path.read_text(encoding="utf-8")
        for path in TEMPLATES.values()
    )


EVIDENCE_LABELS = [
    "Decisions:",
    "Codebase findings:",
    "Artifacts:",
    "Research:",
    "Assumptions:",
]


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


def _section_body(text: str, heading: str) -> str:
    lines = text.split("\n")
    start = lines.index(heading)
    for index in range(start + 1, len(lines)):
        if re.match(r"^##\s", lines[index]):
            return "\n".join(lines[start + 1 : index])
    return "\n".join(lines[start + 1 :])


@pytest.mark.parametrize("route", TEMPLATES)
def test_spec_template_starts_with_route_title(route: str) -> None:
    template = TEMPLATES[route].read_text(encoding="utf-8")
    assert template.splitlines()[0] == f"# {route.capitalize()}: <Title>"


@pytest.mark.parametrize("route", TEMPLATES)
def test_spec_template_source_and_evidence_bullets_are_exact_and_ordered(
    route: str,
) -> None:
    template = TEMPLATES[route].read_text(encoding="utf-8")
    headings = [line for line in template.split("\n") if re.match(r"^##\s", line)]
    index = headings.index("## Source and Evidence")

    assert headings.count("## Source and Evidence") == 1
    assert headings[index - 1] == "## Summary"
    assert headings[index + 1] == "## Scope"

    labels = re.findall(
        r"^\s*[-*]\s+([A-Za-z][A-Za-z ]*:)",
        _section_body(template, "## Source and Evidence"),
        flags=re.M,
    )
    assert labels == EVIDENCE_LABELS


def test_spec_skill_documents_evidence_rules() -> None:
    skill = _flat(SKILL.read_text(encoding="utf-8"))

    for label in EVIDENCE_LABELS:
        assert f"`{label}`" in skill
    assert "`None recorded.`" in skill


def test_spec_skill_documents_clarify_gate_and_revision_in_order() -> None:
    raw = SKILL.read_text(encoding="utf-8")
    skill = _flat(raw)

    clarify = raw.index("### Step 2: Clarify")
    gate = raw.index("### Step 3: Pre-save quality gate")
    save = raw.index("### Step 4: Save the file")
    revision = raw.index("### Step 5: Revise an existing spec")

    assert clarify < gate < save < revision
    assert "at most three questions" in skill
    assert "at most once per save" in skill
    assert "At least one explicit non-goal" in skill


def test_hidden_complexity_check_precedes_generation() -> None:
    skill = SKILL.read_text(encoding="utf-8")
    check = skill.index("### Hidden-complexity check")
    generate = skill.index("### Step 1: Generate the spec")
    assert skill.index("### Trigger") < check < generate
    section = skill[check:generate]
    indicators = section.split("An indicator that applies", 1)[0]
    assert re.findall(r"^\| `([a-z-]+)` \|", indicators, flags=re.M) == [
        "several-writers",
        "aggregated-or-unknown",
        "major-upgrade",
    ]
    assert "An indicator that applies is a spike by default." in section
    assert "Treat an indicator you cannot rule out as one that applies." in section
    assert skill.count("PLANNING ONLY") == 1
    assert "even in a scratch copy" in skill
    assert "`major-upgrade` can never be `settled`" in section
    assert "`trial port`, `trial change` or `data probe`" in section


def test_spike_is_in_route_lists_and_guidelines() -> None:
    raw = SKILL.read_text(encoding="utf-8")
    skill = _flat(raw)
    assert "**Spike**:" in _section_body(raw, "## Route Guidelines")
    assert not re.search(
        r"Feature \| Change-set \| Chore[]>]|"
        r"`Feature`, `Change-set`, or `Chore`|"
        r"\*\*Feature\*\*, \*\*Change-set\*\*, or \*\*Chore\*\*",
        skill,
    )


def test_spec_skill_revises_a_conforming_source_spec_in_place() -> None:
    skill = _flat(SKILL.read_text(encoding="utf-8"))

    assert "revise it in place using the selected route template" in skill
    assert "Otherwise save the revision under Step 4" in skill
    assert (
        "Retain its `## Source and Evidence` content and append new evidence" in skill
    )


def test_spec_skill_requires_byte_identical_contracts_before_tracking() -> None:
    skill = _flat(SKILL.read_text(encoding="utf-8"))

    assert "exactly one contract region" in skill
    assert "kebab-case `[a-z0-9-]`" in skill
    assert re.search(r"byte-for-byte, whitespace and line endings\s+included", skill)
    assert "Do not create tracking items" in skill
    assert "Never reconcile or normalize the regions automatically" in skill


def test_spec_edge_cases_are_introduced_risks_and_non_binding() -> None:
    skill = _flat(SKILL.read_text(encoding="utf-8"))
    assert (
        "List an edge case there only when the specified change introduces that "
        "failure mode" in skill
    )
    assert "Put configuration values under `### In Scope`" in skill
    assert "non-binding unless promoted to an acceptance criterion" in skill
    assert all(
        "## Edge Cases and Failure Modes" not in path.read_text(encoding="utf-8")
        for path in TEMPLATES.values()
    )


def test_route_sections_and_evidence_rules() -> None:
    skill = _flat(SKILL.read_text(encoding="utf-8"))
    assert (
        "A command is optional. A guard never merely repeats the quality commands."
        in skill
    )
    expected = {
        "feature": [
            "## Summary",
            "## Source and Evidence",
            "## Scope",
            "## Feature Details",
            "## Acceptance Criteria",
            "## Regression Guards",
            "## Test and Evidence Plan",
            "## Open Questions",
        ],
        "change-set": [
            "## Summary",
            "## Source and Evidence",
            "## Scope",
            "## Change-set Details",
            "## Acceptance Criteria",
            "## Regression Guards",
            "## Open Questions",
        ],
        "chore": [
            "## Summary",
            "## Source and Evidence",
            "## Scope",
            "## Chore Details",
            "## Acceptance Criteria",
            "## Regression Guards",
            "## Implementation Guidance",
            "## Open Questions",
        ],
        "spike": [
            "## Summary",
            "## Source and Evidence",
            "## Scope",
            "## Questions",
            "## Open Questions",
        ],
    }
    for route, path in TEMPLATES.items():
        template = path.read_text(encoding="utf-8")
        assert re.findall(r"^## .+", template, flags=re.M) == expected[route]
        assert "### Out of Scope" in template
        if route == "spike":
            assert "Q-1:" in template
            for field in ("indicator:", "informs:", "probe:"):
                assert field in _section_body(template, "## Questions")
            assert "## Acceptance Criteria" not in template
            assert "## Regression Guards" not in template
        else:
            assert "AC-1 (new):" in template and "AC-2 (changed):" in template
            guards = _section_body(template, "## Regression Guards")
            assert "Specific invariant" in guards
            assert "write None when there are no guards" in guards
            criteria = _section_body(template, "## Acceptance Criteria")
            assert ("— command:" in criteria) == (route == "chore")
        if route == "feature":
            plan = _section_body(template, "## Test and Evidence Plan")
            assert "AC-<n>" in plan
            assert "kind of check:" in plan
            for kind in (
                "rendering test or journey",
                "automated test",
                "assertion or search",
                "inspection",
            ):
                assert kind in plan
        if route == "chore":
            guidance = _section_body(template, "## Implementation Guidance")
            assert "Approach:" in guidance
            assert "Likely areas touched:" in guidance
            assert "Constraints to keep:" in guidance


def test_skill_routes_marks_criteria_and_real_path() -> None:
    skill = _flat(SKILL.read_text(encoding="utf-8"))
    assert "Number every criterion in the issue `AC-n` in sequence" in skill
    assert "`AC-n (new):` or `AC-n (changed):`" in skill
    assert "group every criterion by its `AC-n` identifier" in skill
    assert "state that real path, including the state and operation" in skill
    assert "built by the real operation" in skill
    assert "passing conformance test" in skill
    assert "The fixture is optional" in skill
    assert "adds behavior is a **Feature**" in skill
    assert "changes or corrects existing behavior is a **Change-set**" in skill
    assert "whose every criterion is decided by a command" in skill
    assert "unless the sponsor chooses to split it at spec time" in skill
    assert "including bug fixes" in skill
    assert "State the outcome rather than its implementation or test design" in skill


@pytest.mark.parametrize("route", ("feature", "change-set"))
def test_sponsor_judgement_template_form_and_pair(route: str) -> None:
    template = TEMPLATES[route].read_text(encoding="utf-8")
    criteria = _section_body(template, "## Acceptance Criteria")
    assert (
        "AC-3 (new): <Outcome only the sponsor can judge> — sponsor judgement: "
        "<question> — paired with AC-<n>"
    ) in criteria
    assert "sponsor judgement:" not in TEMPLATES["chore"].read_text(encoding="utf-8")


def test_sponsor_judgement_requires_question_decidable_pair_and_reachability() -> None:
    skill = _flat(SKILL.read_text(encoding="utf-8"))
    assert "sponsor judgement: <question> — paired with AC-<n>" in skill
    assert "Write a specific question" in skill
    assert "Check that the referenced AC exists" in skill
    assert "differs from the sponsor-judged AC" in skill
    assert "has an outcome a check can decide" in skill
    assert "describe how to reach the state being judged" in skill
    assert "reachability check and reproduction steps" in skill


def test_sponsor_judgement_routes_and_preserves_ordinary_criteria() -> None:
    skill = _flat(SKILL.read_text(encoding="utf-8"))
    chore = _section_body(
        TEMPLATES["chore"].read_text(encoding="utf-8"), "## Acceptance Criteria"
    )
    assert "Feature or Change-set, never a Chore" in skill
    assert "Reject sponsor-judged criteria in Chore specs" in skill
    assert "each Chore criterion names its deciding command" in skill
    assert chore.count("— command: `<deciding command>`") == 2


def test_sponsor_judgement_is_reserved_for_pre_merge_review() -> None:
    skill = _flat(SKILL.read_text(encoding="utf-8"))
    assert "The sponsor judges the outcome at pre-merge review" in skill
    assert "A verdict is not a regression test" in skill
    assert "the paired criterion is the lasting guard" in skill
    assert "`pending_sponsor`" not in skill
    assert "`pass`" not in skill


@pytest.mark.parametrize("route", ("feature", "change-set"))
def test_hardware_sponsor_judgement_records_its_check_environment(route: str) -> None:
    skill = _flat(SKILL.read_text(encoding="utf-8"))
    assert "hardware, purchases, push notifications, or a physical device" in skill
    assert (
        "The named environment replaces the reachability check for this form" in skill
    )
    template = TEMPLATES[route].read_text(encoding="utf-8")
    assert "— checked on: <environment>" in template


def test_spec_criteria_stay_with_repository_and_before_merge() -> None:
    skill = _flat(SKILL.read_text(encoding="utf-8"))

    assert (
        "must be satisfiable by changes in the spec's own repository before merge"
        in skill
    )
    assert (
        "Put an outcome that needs another repository's change in that "
        "repository's work item" in skill
    )
    assert (
        "Do not make updating planning records after merge an acceptance criterion"
        in skill
    )


def test_spec_decisions_rules_and_values_are_placed_by_purpose() -> None:
    skill = _flat(SKILL.read_text(encoding="utf-8"))

    assert (
        "Cite sponsor decisions and governing-document rules here rather than "
        "restating them as outcomes" in skill
    )
    assert (
        "Make a sponsor decision, governing-document rule, or configuration value "
        "a criterion only when it is an outcome to verify" in skill
    )
    assert "keep all five `## Source and Evidence` bullets" in skill


APPROVED_TYPICAL = "About 1,500 words is typical for an average spec"
LENGTH_GUIDANCE = [
    "size the spec to the work it describes",
    APPROVED_TYPICAL + ", not a limit",
    "A small change needs fewer words",
    "shorter is correct for small work",
    "broad or multi-surface work may need more",
    "Never pad a spec to reach a typical length",
    "never drop material scope, acceptance criteria, or evidence to shorten",
    "never justifies skipping the pre-save quality gate or deleting"
    " `## Source and Evidence`"
    " or another section the work needs",
]

# The Length bullet cannot contain a cap term, even without a count. The
# outside-bullet guard also uses these terms when a count follows one.
_CAP_TERMS = (
    r"ceiling",
    r"max(?:imum)?(?:\s+of)?",
    r"exceed\w*",
    r"limit\w*(?:\s+to)?",
    r"capp?(?:ed|s)?(?:\s+at)?",
    r"at most",
    r"no more than",
)
# These comparatives are prohibited in the Length bullet. Outside it, they
# signal a cap when followed by a count or "the typical length".
_COMPARATIVES = (
    r"under",
    r"below",
    r"over",
    r"fewer than",
    r"less than",
    r"up to",
)

# Both the Length bullet and the rest-of-skill guard use this count fragment.
# It covers representative numeric, abbreviated, and spelled-out counts;
# CAP_WITH_COUNT also accepts a spelled-out count without "words" when the
# count ends a clause or in hundred/thousand, preserving "at most three
# questions" elsewhere.
_NUMBER_WORD = (
    r"one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|"
    r"fifteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|"
    r"hundred|thousand"
)
_NUMERIC_COUNT = r"\d[\d,]*(?:\.\d+)?\s*k?"
_SPELLED_COUNT = r"(?:" + _NUMBER_WORD + r")(?:[\s-]+(?:" + _NUMBER_WORD + r"))*"
WORD_COUNT = re.compile(
    r"\b(?:" + _NUMERIC_COUNT + "|" + _SPELLED_COUNT + r")\s+words?\b",
    flags=re.I,
)
CAP_WITH_COUNT = re.compile(
    r"\b(?:"
    + "|".join(_CAP_TERMS + _COMPARATIVES)
    + r")\b\s+(?:"
    + _NUMERIC_COUNT
    + r"\b(?:\s+words?\b)?|"
    + _SPELLED_COUNT
    + r"\b(?:\s+words?\b|(?=\s*(?:[.;:!?]|$))|(?:(?<=hundred)|(?<=thousand)))|"
    + r"(?:the\s+)?typical\s+length\b)",
    flags=re.I,
)
CAP_WORDS = re.compile(
    r"\b(?:" + "|".join(_CAP_TERMS + _COMPARATIVES) + r")\b", flags=re.I
)
# The outside-bullet and quality-gate guards share exactly this vocabulary.
LENGTH_VERBS = re.compile(r"\b(?:shorten\w*|trim\w*)\b", flags=re.I)
SLUG_TRIMMING = (
    "Generate `<slug>` from the full spec title by: lowercasing; replacing"
    " spaces and punctuation runs with single hyphens; removing characters"
    " except `a-z`, `0-9`, `-`; collapsing repeated hyphens; trimming"
    " leading/trailing hyphens; truncating to ~50 characters at a word boundary."
)


def _split_length_bullet(raw: str) -> tuple[str, str]:
    """Return the Length bullet and the rest of the skill, both flattened.

    The bullet runs from the line starting `- **Length**:` through each
    following indented continuation line. It is empty when no such line exists.
    """
    lines = raw.split("\n")
    starts = [i for i, line in enumerate(lines) if line.startswith("- **Length**:")]
    if not starts:
        return "", _flat(raw)
    start = starts[0]
    end = start + 1
    while end < len(lines) and re.match(r"^\s", lines[end]):
        end += 1
    bullet = "\n".join(lines[start:end])
    rest = "\n".join(lines[:start] + lines[end:])
    return _flat(bullet), _flat(rest)


def _assert_no_hard_word_cap(raw: str) -> None:
    bullet, rest = _split_length_bullet(raw)
    rest_without_slug_rule = rest.replace(SLUG_TRIMMING, "", 1)
    approved_bullet = bullet.replace(APPROVED_TYPICAL + ", not a limit", "", 1)

    # These checks cover explicit counts, length wording, and inflected trim or
    # shorten instructions outside the bullet. Only the known slug rule is exempt.
    assert not WORD_COUNT.search(rest_without_slug_rule)
    assert not CAP_WITH_COUNT.search(rest_without_slug_rule)
    assert not re.search(r"\blength\b", rest_without_slug_rule, flags=re.I)
    assert not LENGTH_VERBS.search(rest_without_slug_rule)
    # Any remaining digit or spelled-out word count is a Length-bullet count.
    assert not re.search(r"\d", approved_bullet)
    assert not WORD_COUNT.search(approved_bullet)
    # Cap and comparative vocabulary cannot set a rule in the Length bullet.
    assert not CAP_WORDS.search(approved_bullet)

    # The gate separately rejects count, length, and the same inflected verbs.
    start = raw.index("### Step 3: Pre-save quality gate")
    end = raw.index("### Step 4: Save the file")
    assert start < end
    gate = raw[start:end]
    assert "Before writing any document to disk" in gate
    assert not re.search(r"\bwords?\b|\blength\b", gate, flags=re.I)
    assert not LENGTH_VERBS.search(gate)


def test_spec_skill_has_no_hard_word_cap() -> None:
    _assert_no_hard_word_cap(SKILL.read_text(encoding="utf-8"))


def _assert_sizes_specs_to_the_work(raw: str) -> None:
    bullet = _split_length_bullet(raw)[0]
    assert bullet, "SKILL.md has no '- **Length**:' bullet"
    for phrase in LENGTH_GUIDANCE:
        assert phrase in bullet


def test_spec_skill_sizes_specs_to_the_work() -> None:
    _assert_sizes_specs_to_the_work(SKILL.read_text(encoding="utf-8"))
    assert (
        "never drop material scope, acceptance criteria, edge cases"
        not in _split_length_bullet(SKILL.read_text(encoding="utf-8"))[0]
    )


@pytest.mark.parametrize(
    ("case", "inserted_rule"),
    [
        ("relative_typical_length", "Keep specs under the typical length."),
        ("bare_numeric_count", "Keep specs to 1000."),
        ("spelled_out_count", "Keep specs at one thousand words."),
        ("abbreviated_count", "Keep specs at 1k words."),
        ("outside_bare_numeric_count", "Keep specs under 1000."),
        ("outside_wordless_spelled_count", "Keep specs under one thousand."),
        (
            "outside_wordless_spelled_count_with_clause",
            "Keep specs under one thousand, even for large work.",
        ),
        (
            "outside_wordless_spelled_count_with_qualifier",
            "Keep specs under one thousand for review.",
        ),
        ("trimmed_outside_bullet", "Trimmed specs are preferred."),
        ("trims_outside_bullet", "Trims long sections."),
        ("quality_gate_trim", "Trim the spec to fit."),
        ("original_hard_cap", "Maximum 1,500 words."),
        ("removed_guidance", ""),
    ],
)
def test_spec_length_mutations(case: str, inserted_rule: str) -> None:
    raw = SKILL.read_text(encoding="utf-8")
    phrase = APPROVED_TYPICAL + ", not a limit"
    matches = re.findall(r"\s+".join(map(re.escape, phrase.split())), raw)
    assert len(matches) == 1
    approved = matches[0]
    if case == "removed_guidance":
        mutated = raw.replace(approved, "", 1)
    elif case == "quality_gate_trim":
        heading = "### Step 3: Pre-save quality gate"
        mutated = raw.replace(heading, heading + "\n\n" + inserted_rule, 1)
    elif case.endswith("outside_bullet") or case.startswith("outside_"):
        mutated = raw + "\n" + inserted_rule + "\n"
    else:
        mutated = raw.replace(approved, approved + " " + inserted_rule, 1)

    assert mutated != raw
    with pytest.raises(AssertionError):
        _assert_no_hard_word_cap(mutated)
        _assert_sizes_specs_to_the_work(mutated)
