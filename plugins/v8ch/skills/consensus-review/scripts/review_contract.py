"""Executable consensus-review v3 contract for the Claude Code plugin.

Holds the scoring rules (C-1) and the audit-metadata schema (C-5) that
``post_review_comment.py`` and ``recover_context.py`` share. Keeping both in one
module is what makes a rendered comment recoverable by the sibling toolchain:
the Codex copy in ``v8chllc/codex-plugins`` is byte-identical to this file apart
from this docstring, which ``parity-manifest.json`` enforces in both
repositories.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 3
COMMENT_MARKER = "consensus-review"
COMMENT_TYPE = "review"

SEVERITIES: tuple[str, ...] = ("CRITICAL", "HIGH", "MEDIUM", "LOW")
SEVERITY_DEDUCTIONS: dict[str, int] = {
    "CRITICAL": 20,
    "HIGH": 10,
    "MEDIUM": 5,
    "LOW": 2,
}

MUST_FIX = "must-fix"
SHOULD_FIX = "should-fix"
PLAN_NOTE = "plan-note"
SECTIONS: tuple[str, ...] = (MUST_FIX, SHOULD_FIX, PLAN_NOTE)
BLOCKING_SECTIONS: frozenset[str] = frozenset({MUST_FIX, SHOULD_FIX})

SCORE_MAX = 100
SCORE_FLOOR = 1
CLEAN_MIN_SCORE = 95
PASSING_MIN_SCORE = 85

STATUS_CLEAN = "clean"
STATUS_PASSING = "passing"
STATUS_FAILING = "failing"
STATUSES: tuple[str, ...] = (STATUS_CLEAN, STATUS_PASSING, STATUS_FAILING)

STATUS_LABELS: dict[str, str] = {
    STATUS_CLEAN: "Fully Clean",
    STATUS_PASSING: "Passing",
    STATUS_FAILING: "Failing",
}

DELEGATION_MODES: tuple[str, ...] = ("parallel-subagents", "sequential-fallback")

NO_PLAN_SOURCE = "none"
SUPPLIED_PLAN_PREFIX = "supplied: "

FULL_DIFF = "full-diff"
DELTA_SINCE_PREFIX = "delta-since:"

METADATA_KEYS: frozenset[str] = frozenset(
    {
        "cycle",
        "delegation_mode",
        "files_touched",
        "findings_closed",
        "findings_opened",
        "plan_source",
        "deferred_source",
        "reviewed_sha",
        "schema_version",
        "scope_basis",
        "score",
        "status",
        "type",
    }
)
SCHEMA_2_KEYS = METADATA_KEYS - {"deferred_source"}
INVOCATION_KEYS = frozenset({"run_id", "invocation"})
COUNT_KEYS: tuple[str, ...] = ("files_touched", "findings_opened", "findings_closed")

_WINDOWS_DRIVE_RE = re.compile(r"^[A-Za-z]:[\\/]")

SHA_RE = re.compile(r"^[0-9a-f]{7,40}$")
QUALITY_SCORE_RE = re.compile(r"^### Quality Score:\s*(\d+)/100\b", re.MULTILINE)
REPORT_STATUS_RE = re.compile(
    r"^### Quality Score:\s*\d+/100\s+—\s+(Fully Clean|Passing|Failing)\s*$",
    re.MULTILINE,
)
FINDING_HEADING_RE = re.compile(r"^#### \[(F-\d+)\] \[[A-Z]+\] ", re.MULTILINE)
FENCE_OPEN_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
METADATA_BLOCK_RE = re.compile(
    rf"<!--\s*{COMMENT_MARKER}\s*(.*?)\s*-->",
    re.DOTALL,
)


class ContractError(ValueError):
    """Raised when a value violates the consensus-review v3 contract."""


@dataclass(frozen=True)
class Finding:
    """One emitted finding, as the synthesizer classified it.

    ``severity`` is required everywhere except Plan Notes, which carry no
    severity tag and never deduct.
    """

    identifier: str
    section: str
    severity: str | None = None

    def __post_init__(self) -> None:
        if self.section not in SECTIONS:
            raise ContractError(
                f"Unknown section '{self.section}'; expected one of "
                f"{', '.join(SECTIONS)}."
            )
        if self.section == PLAN_NOTE:
            if self.severity is not None:
                raise ContractError(
                    f"Plan note '{self.identifier}' must not carry a severity."
                )
            return
        if self.severity not in SEVERITIES:
            raise ContractError(
                f"Finding '{self.identifier}' has severity {self.severity!r}; "
                f"expected one of {', '.join(SEVERITIES)}."
            )


def deduction(finding: Finding) -> int:
    """Return the points a single finding deducts.

    Plan Notes deduct nothing. Reviewer count is not an input: a finding
    raised once deducts exactly what the same finding raised three times
    deducts.
    """
    if finding.section == PLAN_NOTE:
        return 0
    return SEVERITY_DEDUCTIONS[str(finding.severity)]


def score_findings(findings: Iterable[Finding]) -> int:
    """Score a report: start at 100, deduct once per emitted defect, floor at 1."""
    total = SCORE_MAX - sum(deduction(finding) for finding in findings)
    return max(total, SCORE_FLOOR)


def review_status(score: int, findings: Iterable[Finding]) -> str:
    """Return the single status for a score and its findings.

    The three statuses are mutually exclusive: ``clean`` needs both a score of
    95 or more and no open Must Fix or Should Fix finding, so a high score with
    an open blocker is ``passing`` rather than ``clean``.
    """
    if score < PASSING_MIN_SCORE:
        return STATUS_FAILING
    has_blocker = any(finding.section in BLOCKING_SECTIONS for finding in findings)
    if score >= CLEAN_MIN_SCORE and not has_blocker:
        return STATUS_CLEAN
    return STATUS_PASSING


def status_label(status: str) -> str:
    """Return the report heading label for a status."""
    try:
        return STATUS_LABELS[status]
    except KeyError:
        raise ContractError(f"Unknown status '{status}'.") from None


def extract_quality_score(report_text: str) -> int | None:
    """Return the raw score from a synthesized report heading, if present."""
    match = QUALITY_SCORE_RE.search(report_text)
    return int(match.group(1)) if match else None


def _structural_markdown_lines(report_text: str) -> Iterable[str]:
    """Yield report lines outside fenced code blocks.

    Quoted finding headings are report evidence, not advisory routing input.
    """
    fence_character: str | None = None
    fence_length = 0
    for line in report_text.splitlines():
        if fence_character is not None:
            closing_fence = re.compile(
                rf"^ {{0,3}}{re.escape(fence_character)}{{{fence_length},}}[ \t]*$"
            )
            if closing_fence.match(line):
                fence_character = None
                fence_length = 0
            continue
        match = FENCE_OPEN_RE.match(line)
        if match is not None:
            marker, info = match.groups()
            if marker[0] == "~" or "`" not in info:
                fence_character = marker[0]
                fence_length = len(marker)
                continue
        yield line


def advisory_open_findings(
    report_text: str,
    *,
    score: int,
    status: str,
    run_id: str | None = None,
    invocation: int | None = None,
    builder_choice_handoff: bool = False,
) -> list[dict[str, str]] | None:
    """Return the ordered advisory handoff, or None when the fix loop applies.

    The posted report owns finding prose. This reads only its numbered headings
    and refuses a handoff when the report's score or status contradicts metadata.
    """
    if extract_quality_score(report_text) != score:
        raise ContractError("The report score and review metadata disagree.")
    report_status = REPORT_STATUS_RE.search(report_text)
    if report_status is None or report_status.group(1) != status_label(status):
        raise ContractError("The report status and review metadata disagree.")
    if any(
        line.strip() == "### Latent Findings"
        for line in _structural_markdown_lines(report_text)
    ):
        raise ContractError("A new report cannot contain a Latent Findings section.")
    orchestrated = run_id is not None and invocation is not None
    if builder_choice_handoff:
        if status == STATUS_CLEAN:
            raise ContractError("A clean review cannot hand back builder choices.")
    elif not orchestrated and (score < CLEAN_MIN_SCORE or status != STATUS_PASSING):
        return None

    sections: dict[str, list[str]] = {
        "Must Fix": [],
        "Should Fix": [],
    }
    current_section: str | None = None
    ordered: list[dict[str, str]] = []
    for line in _structural_markdown_lines(report_text):
        if line.startswith("### "):
            heading = line[4:].strip()
            current_section = heading if heading in sections else None
        elif current_section is not None:
            match = FINDING_HEADING_RE.match(line)
            if match:
                identifier = match.group(1)
                sections[current_section].append(identifier)
                if builder_choice_handoff or current_section != "Must Fix":
                    ordered.append({"id": identifier, "section": current_section})
    if builder_choice_handoff:
        if not ordered or len({finding["id"] for finding in ordered}) != len(ordered):
            raise ContractError(
                "A builder choice handoff needs unique numbered findings."
            )
        return ordered
    if sections["Must Fix"] or not sections["Should Fix"]:
        return None
    return ordered


def advisory_cli(argv: list[str] | None = None) -> int:
    """Print the compact handoff from the exact report given to the poster."""
    parser = argparse.ArgumentParser(description="Inspect an advisory review report.")
    parser.add_argument("advisory", choices=["advisory"])
    parser.add_argument("--report-file", required=True)
    parser.add_argument("--score", type=int, required=True)
    parser.add_argument("--status", choices=STATUSES, required=True)
    parser.add_argument("--run-id")
    parser.add_argument("--invocation", type=int)
    parser.add_argument("--builder-choice-handoff", action="store_true")
    args = parser.parse_args(argv)
    try:
        report_text = Path(args.report_file).read_text(encoding="utf-8")
        findings = advisory_open_findings(
            report_text,
            score=args.score,
            status=args.status,
            run_id=args.run_id,
            invocation=args.invocation,
            builder_choice_handoff=args.builder_choice_handoff,
        )
    except (OSError, ContractError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(json.dumps(findings, separators=(",", ":")))
    return 0


def _require_int(value: object, *, key: str, minimum: int, maximum: int | None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ContractError(f"Metadata '{key}' must be an integer, got {value!r}.")
    if value < minimum:
        raise ContractError(f"Metadata '{key}' must be >= {minimum}, got {value}.")
    if maximum is not None and value > maximum:
        raise ContractError(f"Metadata '{key}' must be <= {maximum}, got {value}.")
    return value


def _require_sha(value: object, *, key: str) -> str:
    if not isinstance(value, str) or not SHA_RE.match(value):
        raise ContractError(
            f"Metadata '{key}' must be 7-40 lowercase hex characters, got {value!r}."
        )
    return value


def _validate_source(value: object, *, key: str) -> str:
    """Validate a published provenance source.

    The value is published twice, in the Run Provenance line and in the metadata
    block, and read by people with no checkout of the machine that produced it.
    A path that resolves only there is refused for the same reason findings may
    not cite one.
    """
    if not isinstance(value, str) or not value:
        raise ContractError(f"Metadata '{key}' must be a non-empty string.")
    if value == NO_PLAN_SOURCE:
        return value
    if (
        value.startswith(SUPPLIED_PLAN_PREFIX)
        and value[len(SUPPLIED_PLAN_PREFIX) :].strip()
    ):
        suffix = value[len(SUPPLIED_PLAN_PREFIX) :].strip()
        if suffix.startswith(("/", "~")) or _WINDOWS_DRIVE_RE.match(suffix):
            raise ContractError(
                f"Metadata '{key}' must not publish an absolute or "
                f"home-directory path, got {suffix!r}. Cite the source by its "
                "repository-relative path or by a short description."
            )
        return value
    raise ContractError(
        f"Metadata '{key}' must be 'none' or "
        f"'{SUPPLIED_PLAN_PREFIX}<path or short description>', got {value!r}."
    )


def validate_plan_source(value: object) -> str:
    """Validate the plan source in the published comment."""
    return _validate_source(value, key="plan_source")


def validate_deferred_source(value: object) -> str:
    """Validate the deferred source with the plan-source rule."""
    return _validate_source(value, key="deferred_source")


def validate_scope_basis(value: object) -> str:
    """Validate a scope basis of ``full-diff`` or ``delta-since:<sha>``."""
    if not isinstance(value, str):
        raise ContractError(f"Metadata 'scope_basis' must be a string, got {value!r}.")
    if value == FULL_DIFF:
        return value
    if value.startswith(DELTA_SINCE_PREFIX):
        _require_sha(value[len(DELTA_SINCE_PREFIX) :], key="scope_basis")
        return value
    raise ContractError(
        f"Metadata 'scope_basis' must be '{FULL_DIFF}' or "
        f"'{DELTA_SINCE_PREFIX}<sha>', got {value!r}."
    )


def validate_metadata(payload: object) -> dict[str, Any]:
    """Return the payload when it is a valid schema-v2 or schema-v3 review block.

    Raises ``ContractError`` otherwise. Callers that recover history treat any
    error as "ignore this comment"; callers that publish treat it as a failure.
    """
    if not isinstance(payload, dict):
        raise ContractError("Metadata must be a JSON object.")
    version = payload.get("schema_version")
    if version not in (2, SCHEMA_VERSION):
        raise ContractError(
            f"Metadata 'schema_version' must be 2 or {SCHEMA_VERSION}, got {version!r}."
        )
    keys = set(payload)
    expected = METADATA_KEYS if version == SCHEMA_VERSION else SCHEMA_2_KEYS
    missing = sorted(expected - keys)
    unexpected = sorted(keys - expected - INVOCATION_KEYS)
    if missing or unexpected:
        raise ContractError(
            "Metadata key set mismatch"
            + (f"; missing: {', '.join(missing)}" if missing else "")
            + (f"; unexpected: {', '.join(unexpected)}" if unexpected else "")
            + "."
        )
    invocation_fields = keys & INVOCATION_KEYS
    if invocation_fields:
        if invocation_fields != INVOCATION_KEYS:
            raise ContractError(
                "Metadata 'run_id' and 'invocation' must appear together."
            )
        if not isinstance(payload["run_id"], str):
            raise ContractError("Metadata 'run_id' must be a string.")
        _require_int(payload["invocation"], key="invocation", minimum=1, maximum=None)
    if payload["type"] != COMMENT_TYPE:
        raise ContractError(
            f"Metadata 'type' must be '{COMMENT_TYPE}', got {payload['type']!r}."
        )
    _require_int(payload["cycle"], key="cycle", minimum=1, maximum=None)
    _require_int(payload["score"], key="score", minimum=SCORE_FLOOR, maximum=SCORE_MAX)
    if payload["status"] not in STATUSES:
        raise ContractError(
            f"Metadata 'status' must be one of {', '.join(STATUSES)}, got "
            f"{payload['status']!r}."
        )
    if payload["delegation_mode"] not in DELEGATION_MODES:
        raise ContractError(
            "Metadata 'delegation_mode' must be one of "
            f"{', '.join(DELEGATION_MODES)}, got {payload['delegation_mode']!r}."
        )
    validate_status_band(payload["status"], payload["score"])
    validate_plan_source(payload["plan_source"])
    if version == SCHEMA_VERSION:
        validate_deferred_source(payload["deferred_source"])
    _require_sha(payload["reviewed_sha"], key="reviewed_sha")
    validate_scope_basis(payload["scope_basis"])
    for key in COUNT_KEYS:
        _require_int(payload[key], key=key, minimum=0, maximum=None)
    return payload


def validate_status_band(status: str, score: int) -> None:
    """Reject a status the score cannot support.

    ``review_status`` also consults the finding set, which metadata does not
    carry, so only the score bands are checkable here: below the passing
    threshold the status is always ``failing``, at or above it never is, and
    ``clean`` additionally needs the clean threshold. Without this, a caller can
    publish ``clean`` over a report headed 60/100 — the comment would show one
    verdict, the metadata another, and recovery would route on the metadata.
    """
    if score < PASSING_MIN_SCORE and status != STATUS_FAILING:
        raise ContractError(
            f"A score below {PASSING_MIN_SCORE} is '{STATUS_FAILING}', got "
            f"status {status!r} with score {score}."
        )
    if score >= PASSING_MIN_SCORE and status == STATUS_FAILING:
        raise ContractError(
            f"Status '{STATUS_FAILING}' contradicts a score of {score}."
        )
    if status == STATUS_CLEAN and score < CLEAN_MIN_SCORE:
        raise ContractError(
            f"Status '{STATUS_CLEAN}' needs a score of at least "
            f"{CLEAN_MIN_SCORE}, got {score}."
        )


def build_metadata(
    *,
    cycle: int,
    status: str,
    score: int,
    delegation_mode: str,
    plan_source: str,
    reviewed_sha: str,
    scope_basis: str,
    files_touched: int,
    findings_opened: int,
    findings_closed: int,
    deferred_source: str = "none",
    run_id: str | None = None,
    invocation: int | None = None,
) -> dict[str, Any]:
    """Build and validate the schema-v3 metadata payload for a review comment."""
    payload: dict[str, Any] = {
        "cycle": cycle,
        "delegation_mode": delegation_mode,
        "files_touched": files_touched,
        "findings_closed": findings_closed,
        "findings_opened": findings_opened,
        "plan_source": plan_source,
        "deferred_source": deferred_source,
        "reviewed_sha": reviewed_sha,
        "schema_version": SCHEMA_VERSION,
        "scope_basis": scope_basis,
        "score": score,
        "status": status,
        "type": COMMENT_TYPE,
    }
    if run_id is not None or invocation is not None:
        payload.update(run_id=run_id, invocation=invocation)
    return validate_metadata(payload)


def render_metadata_block(payload: dict[str, Any]) -> str:
    """Render the hidden metadata block that opens every review comment."""
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return f"<!-- {COMMENT_MARKER}\n{encoded}\n-->"


def parse_metadata_block(body: str) -> dict[str, Any] | None:
    """Return the decoded metadata object from a comment body, if it has one.

    Returns the raw object without schema checks so callers can tell a legacy
    v1 comment from a malformed one.
    """
    match = METADATA_BLOCK_RE.search(body)
    if not match:
        return None
    try:
        payload = json.loads(match.group(1))
    except json.JSONDecodeError:
        return None
    return payload if isinstance(payload, dict) else None


def is_legacy_review(payload: dict[str, Any]) -> bool:
    """Return True for a schema-v1 review comment kept as legacy history."""
    return payload.get("schema_version") == 1 and payload.get("type") == COMMENT_TYPE


def strip_metadata_block(body: str) -> str:
    """Remove the hidden metadata block from a comment body."""
    return METADATA_BLOCK_RE.sub("", body, count=1).strip()


if __name__ == "__main__":
    raise SystemExit(advisory_cli())
