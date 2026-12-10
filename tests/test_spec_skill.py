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
    skill = SKILL.read_text(encoding="utf-8")
    assert "For a spec set only, generate one non-empty shared contract region" in skill
    assert all(
        "## Contract (normative)" not in path.read_text(encoding="utf-8")
        for path in TEMPLATES.values()
    )


def test_skill_documents_mechanism_shape_rule() -> None:
    skill = SKILL.read_text(encoding="utf-8")
    assert (
        "When a criterion requires a new mechanism (a section, field, row or rule), "
        "pin its exact shape and the phrases a check can find, so a command can "
        "decide it and a builder has nothing open to elaborate." in skill
    )
    assert (
        "Leave out open-ended requirements, for example recording with available "
        "evidence." in skill
    )
    assert (
        "Pin only what a check needs: do not design properties that follow from "
        "the definition, or choices an approved decision already settles." in skill
    )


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
    assert (
        "A confirmed spec set adds exactly one section beyond the route template"
        in skill
    )
    assert (
        "`## Contract (normative)`, immediately after `## Scope` and before "
        "the route details" in skill
    )
    assert "a single spec does not add it" in skill
    assert "Do not add other sections" in skill
    assert all(
        "## Contract (normative)" not in path.read_text(encoding="utf-8")
        for path in TEMPLATES.values()
    )


FRONTMATTER_KEYS = [
    "type",
    "status",
    "version",
    "created",
    "updated",
    "source",
    "tracking",
    "supersedes",
    "related",
]

EVIDENCE_LABELS = [
    "Decisions:",
    "Codebase findings:",
    "Artifacts:",
    "Research:",
    "Assumptions:",
]


def _template_frontmatter_lines(route: str) -> list[str]:
    lines = TEMPLATES[route].read_text(encoding="utf-8").split("\n")
    assert lines[0] == "---"
    end = lines.index("---", 1)
    return lines[1:end]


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
def test_spec_template_frontmatter_has_exact_key_set_and_order(route: str) -> None:
    keys = [
        match.group(1)
        for match in (
            re.match(r"^([A-Za-z_][A-Za-z0-9_]*):", line)
            for line in _template_frontmatter_lines(route)
        )
        if match
    ]

    assert keys == FRONTMATTER_KEYS


@pytest.mark.parametrize("route", TEMPLATES)
def test_spec_template_frontmatter_precedes_title_and_drops_summary_status(
    route: str,
) -> None:
    template = TEMPLATES[route].read_text(encoding="utf-8")
    lines = template.split("\n")
    end = lines.index("---", 1)

    assert lines[end + 1] == ""
    assert lines[end + 2].startswith("# ")
    assert not re.search(
        r"^\s*[-*]?\s*Status:", _section_body(template, "## Summary"), flags=re.M
    )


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


def test_spec_skill_documents_frontmatter_and_evidence_rules() -> None:
    skill = _flat(SKILL.read_text(encoding="utf-8"))

    for key in FRONTMATTER_KEYS:
        assert f"`{key}`" in skill
    for label in EVIDENCE_LABELS:
        assert f"`{label}`" in skill
    assert "`None recorded.`" in skill
    assert "The `## Summary` section carries no `Status:` line." in skill


def test_spec_skill_documents_clarify_gate_and_revision_in_order() -> None:
    raw = SKILL.read_text(encoding="utf-8")
    skill = _flat(raw)

    clarify = raw.index("### Step 2: Clarify")
    gate = raw.index("### Step 3: Pre-save quality gate")
    save = raw.index("### Step 4: Save the file")
    revision = raw.index("### Step 5: Revising an existing spec")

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
        "moved-base",
        "several-writers",
        "aggregated-or-unknown",
        "major-upgrade",
        "baseline-gates",
    ]
    assert "An indicator that applies is a spike by default." in section
    assert "Treat an indicator you cannot rule out as one that applies." in section
    assert skill.count("PLANNING ONLY") == 1
    assert "even in a scratch copy" in skill


def test_spike_is_in_route_lists_and_guidelines() -> None:
    raw = SKILL.read_text(encoding="utf-8")
    skill = _flat(raw)
    assert "**Spike**:" in _section_body(raw, "## Issue Type Guidelines")
    assert not re.search(
        r"Feature \| Change-set \| Chore[]>]|"
        r"`Feature`, `Change-set`, or `Chore`|"
        r"\*\*Feature\*\*, \*\*Change-set\*\*, or \*\*Chore\*\*",
        skill,
    )


def test_spec_skill_documents_in_place_revision_field_rules() -> None:
    skill = _flat(SKILL.read_text(encoding="utf-8"))

    assert (
        "Preserve `created`, `version`, and `supersedes` unchanged. Set `updated`"
        " to the current date, `status` to `revised`, and `source` to `revision`."
        in skill
    )
    assert "append new evidence rather than replacing it" in skill


def test_spec_skill_documents_superseding_revision_field_rules() -> None:
    skill = _flat(SKILL.read_text(encoding="utf-8"))

    assert "`version` is the prior document's `version` plus one" in skill
    assert (
        "`supersedes` is the prior document's bare filename, with no directory"
        " component" in skill
    )
    assert (
        "`created` is the current date, its `updated` equals its `created`,"
        " its `status` is `draft`, and its `source` is `revision`" in skill
    )
    assert "set its `status` to `superseded`" in skill
    assert "Never delete the prior file." in skill


def test_spec_skill_requires_byte_identical_contracts_before_tracking() -> None:
    skill = " ".join(SKILL.read_text(encoding="utf-8").splitlines())

    assert "exactly one contract region" in skill
    assert "kebab-case `[a-z0-9-]`" in skill
    assert re.search(r"byte-for-byte, whitespace and line endings\s+included", skill)
    assert "do not create tracking items" in skill
    assert "Never reconcile a mismatch automatically" in skill


def test_spec_edge_cases_are_introduced_risks_and_non_binding() -> None:
    skill = _flat(SKILL.read_text(encoding="utf-8"))
    assert (
        "list an edge case only when the specified change introduces that failure mode"
        in skill
    )
    assert "non-binding unless promoted to an acceptance criterion" in skill
    assert all(
        "## Edge Cases and Failure Modes" not in path.read_text(encoding="utf-8")
        for path in TEMPLATES.values()
    )


def test_route_sections_and_evidence_rules() -> None:
    expected = {
        "feature": [
            "## Summary",
            "## Source and Evidence",
            "## Scope",
            "## Feature Details",
            "## Acceptance Criteria",
            "## Regression Guards",
            "## Evidence Statement",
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
            "## Evidence Statement",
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
            assert "command:" in _section_body(template, "## Regression Guards")
        assert (
            f"type: {route.title() if route != 'change-set' else 'Change-set'}"
            in template
        )
        if route in ("feature", "change-set"):
            statement = _section_body(template, "## Evidence Statement")
            assert "AC-<n> (changed):" in statement
            assert "none exist and a test is added" in statement
            assert "`None` when no criterion is (changed)" in statement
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
    assert "number every criterion consecutively `AC-1`, `AC-2`" in skill
    assert "`AC-n (new):` or `AC-n (changed):`" in skill
    assert "group all criteria by `AC-n`" in skill
    assert "name that operation and the reached state" in skill
    assert "built by the real operation" in skill
    assert "passing conformance test" in skill
    assert "Fixtures are optional" in skill
    assert "added behavior is a Feature" in skill
    assert "changed or fixed existing behavior is a Change-set" in skill
    assert "a command decides every criterion" in skill
    assert "sponsor choose a split at spec time" in skill
    assert "`Bug` is not a type" in skill
    assert "without prescribing how to prove" not in skill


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
    assert "in place of a deciding check" in skill
    assert "concrete question" in skill
    assert "same document" in skill
    assert "missing, sponsor-judged itself" in skill
    assert "part a check can decide" in skill
    assert "sponsor-judged state is reachable" in skill
    assert "reproduction steps at the checked head" in skill


def test_sponsor_judgement_routes_and_preserves_ordinary_criteria() -> None:
    skill = _flat(SKILL.read_text(encoding="utf-8"))
    chore = _section_body(
        TEMPLATES["chore"].read_text(encoding="utf-8"), "## Acceptance Criteria"
    )
    assert "Feature or Change-set, never a Chore" in skill
    assert "Reject sponsor-judged Chore criteria" in skill
    assert "Ordinary criteria retain their existing form and evidence rules" in skill
    assert chore.count("— command: `<deciding command>`") == 2


def test_sponsor_judgement_is_reserved_for_pre_merge_review() -> None:
    skill = _flat(SKILL.read_text(encoding="utf-8"))
    assert (
        "sponsor judges the question at pre-merge review, outside the workflow" in skill
    )
    assert "A sponsor verdict is not a regression test" in skill
    assert "The paired criterion is the lasting guard" in skill
    assert "no check decides the sponsor's question" in skill


@pytest.mark.parametrize("route", ("feature", "change-set"))
def test_hardware_sponsor_judgement_records_its_check_environment(route: str) -> None:
    skill = _flat(SKILL.read_text(encoding="utf-8"))
    assert "hardware, purchases, push notifications, or physical device" in skill
    assert "the verifier checks only the pair" in skill
    template = TEMPLATES[route].read_text(encoding="utf-8")
    assert "— checked on: <environment>" in template


def test_spec_criteria_stay_with_repository_and_before_merge() -> None:
    skill = _flat(SKILL.read_text(encoding="utf-8"))

    assert (
        "can be satisfied by changes in the spec's own repository before merge" in skill
    )
    assert (
        "Put an outcome that needs a change in another repository in that "
        "repository's work item" in skill
    )
    assert (
        "Do not make updating planning records after merge an acceptance criterion"
        in skill
    )


def test_spec_decisions_rules_and_values_are_placed_by_purpose() -> None:
    skill = _flat(SKILL.read_text(encoding="utf-8"))

    assert (
        "cite sponsor decisions and governing-doc rules in `## Source and Evidence`"
        in skill
    )
    assert (
        "a value is an acceptance criterion only when it is itself an outcome to verify"
        in skill
    )
    assert (
        "make either an acceptance criterion only when it is an outcome to verify"
        in skill
    )
    assert (
        "`## Source and Evidence` is exempt from this deletion rule; "
        "it is always retained" in skill
    )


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
    approved = APPROVED_TYPICAL + ", not a limit"
    assert raw.count(approved) == 1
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


def test_evidence_statement_defines_superseded_tests() -> None:
    skill = _flat(SKILL.read_text(encoding="utf-8"))
    assert (
        "each `(changed)` criterion supersedes. A superseded test is an existing test "
        "that the change deletes, or whose assertion becomes false for its existing "
        "input. An existing test the change edits so that it still holds for its "
        "existing input is a modified test, not a superseded one. Do not list "
        "modified tests. "
    ).strip() in skill


@pytest.mark.parametrize("route", ("feature", "change-set"))
def test_evidence_statement_placeholder_defines_superseded_tests(route: str) -> None:
    statement = _section_body(
        TEMPLATES[route].read_text(encoding="utf-8"), "## Evidence Statement"
    )
    assert (
        "Existing tests or journeys superseded by this criterion "
        "(deleted, or whose assertion becomes false for its existing input)"
    ) in _flat(statement)
