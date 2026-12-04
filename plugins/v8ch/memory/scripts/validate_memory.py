#!/usr/bin/env python3
"""Validate Remember memory files."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from segment_format import valid_segment

MEMORY_TYPES = ("entity", "decision", "error", "preference", "todo")
REQUIRED_FIELDS = {
    "entity": ("Entity", "Type", "Location", "Purpose", "Dependencies"),
    "decision": ("Decision", "Date", "Rationale"),
    "error": ("Symptom", "Root cause", "Fix", "Status"),
    "preference": ("Preference", "Scope"),
    "todo": ("Todo", "Source", "Status", "Next action", "Created"),
}
JOURNAL_NAME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}\.md$")
JOURNAL_BLOCK_RE = re.compile(r"<!--\s*remember-journal(?P<body>.*?)-->", re.DOTALL)
MARKER_RE = re.compile(r"<!--\s*(?P<kind>[a-z][a-z-]*)\s*-->")
HEADING_RE = re.compile(r"^##\s+(?P<section>[A-Za-z][A-Za-z -]*)\s*$", re.MULTILINE)


@dataclass(frozen=True)
class Issue:
    severity: str
    code: str
    path: str
    message: str
    suggested_fix: str | None = None

    def as_dict(self) -> dict[str, str]:
        data = {
            "severity": self.severity,
            "code": self.code,
            "path": self.path,
            "message": self.message,
        }
        if self.suggested_fix:
            data["suggested_fix"] = self.suggested_fix
        return data


def add_issue(
    issues: list[Issue],
    severity: str,
    code: str,
    path: Path | str,
    message: str,
    suggested_fix: str | None = None,
) -> None:
    issues.append(
        Issue(
            severity=severity,
            code=code,
            path=str(path),
            message=message,
            suggested_fix=suggested_fix,
        )
    )


def parse_fields(block: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for line in block.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        fields[key.strip()] = value.strip()
    return fields


def memory_entries(text: str) -> list[tuple[str, str]]:
    matches = list(MARKER_RE.finditer(text))
    entries: list[tuple[str, str]] = []
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        entries.append((match.group("kind"), text[start:end]))
    return entries


def validate_memory_file(root: Path, issues: list[Issue]) -> None:
    memory_path = root / ".remember" / "MEMORY.md"
    journal_dir = root / ".remember" / "memory"
    if not memory_path.exists():
        add_issue(
            issues,
            "error",
            "memory_file_missing",
            memory_path,
            "Memory is not initialized; .remember/MEMORY.md is missing.",
            "Run /remember setup before validating or writing memory.",
        )
        return
    if not journal_dir.exists():
        add_issue(
            issues,
            "error",
            "journal_dir_missing",
            journal_dir,
            "Memory is partially initialized; .remember/memory/ is missing.",
            "Run /remember setup to create the journal lane.",
        )

    text = memory_path.read_text(encoding="utf-8")
    sections = {
        match.group("section").strip().lower() for match in HEADING_RE.finditer(text)
    }
    for memory_type in MEMORY_TYPES:
        if memory_type not in sections:
            add_issue(
                issues,
                "error",
                "memory_section_missing",
                memory_path,
                f"Missing required section ## {memory_type}.",
                f"Add a ## {memory_type} section to .remember/MEMORY.md.",
            )

    for kind, block in memory_entries(text):
        if kind not in MEMORY_TYPES:
            add_issue(
                issues,
                "error",
                "unknown_memory_marker",
                memory_path,
                f"Unknown memory entry marker <!-- {kind} -->.",
                f"Use one of: {', '.join(MEMORY_TYPES)}.",
            )
            continue
        fields = parse_fields(block)
        for required in REQUIRED_FIELDS[kind]:
            if not fields.get(required):
                add_issue(
                    issues,
                    "error",
                    "required_field_missing",
                    memory_path,
                    f"{kind} entry is missing required field {required}.",
                    f"Add {required}: <value> to the {kind} entry.",
                )


def validate_journals(root: Path, issues: list[Issue]) -> None:
    journal_dir = root / ".remember" / "memory"
    if not journal_dir.exists():
        return
    for path in sorted(p for p in journal_dir.iterdir() if p.is_file()):
        if path.suffix != ".md":
            continue
        if not JOURNAL_NAME_RE.match(path.name):
            add_issue(
                issues,
                "error",
                "bad_journal_filename",
                path,
                "Journal filename must use YYYY-MM-DD.md.",
                "Rename the journal file to a local-date name like 2026-07-03.md.",
            )
        text = path.read_text(encoding="utf-8")
        blocks = list(JOURNAL_BLOCK_RE.finditer(text))
        if text.strip() and not blocks:
            add_issue(
                issues,
                "error",
                "journal_metadata_missing",
                path,
                "Journal file has content but no remember-journal metadata block.",
                "Add a <!-- remember-journal ... --> block before each session entry.",
            )
            continue
        for block in blocks:
            fields = parse_fields(block.group("body"))
            for required in (
                "source",
                "kind",
                "session_hash",
                "captured_at",
                "window_start",
                "window_end",
            ):
                if not fields.get(required):
                    add_issue(
                        issues,
                        "error",
                        "journal_metadata_field_missing",
                        path,
                        f"remember-journal block is missing {required}.",
                        f"Add {required}: <value> to the metadata block.",
                    )
            if fields.get("kind") and fields["kind"] != "session":
                add_issue(
                    issues,
                    "error",
                    "journal_kind_invalid",
                    path,
                    "remember-journal kind must be session.",
                    "Set kind: session in the metadata block.",
                )


def validate_lifecycle_segments(root: Path, issues: list[Issue]) -> None:
    turns = root / ".remember" / "turns"
    if not turns.is_dir():
        return
    for path in sorted(turns.glob("*.json")):
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, UnicodeDecodeError):
            record = None
        if not valid_segment(root, path, record):
            add_issue(
                issues,
                "error",
                "lifecycle_segment_invalid",
                path,
                "Lifecycle segment metadata or filename is invalid for this project.",
                "Retain the file for manual review; do not synthesize or clean it.",
            )


def result_payload(issues: list[Issue]) -> dict[str, Any]:
    errors = sum(1 for issue in issues if issue.severity == "error")
    warnings = sum(1 for issue in issues if issue.severity == "warning")
    return {
        "status": "fail" if errors else "pass",
        "counts": {
            "errors": errors,
            "warnings": warnings,
            "issues": len(issues),
        },
        "issues": [issue.as_dict() for issue in issues],
    }


def render_human(payload: dict[str, Any]) -> str:
    counts = payload["counts"]
    lines = [
        f"Remember validation: {payload['status']}",
        (
            f"Errors: {counts['errors']}; warnings: {counts['warnings']}; "
            f"issues: {counts['issues']}"
        ),
    ]
    if payload["issues"]:
        lines.append("")
        lines.append("Issues:")
        for issue in payload["issues"]:
            lines.append(
                f"- [{issue['severity']}] {issue['code']} ({issue['path']}): "
                f"{issue['message']}"
            )
            if "suggested_fix" in issue:
                lines.append(f"  Fix: {issue['suggested_fix']}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Project root")
    parser.add_argument(
        "--json", action="store_true", help="Emit machine-readable JSON"
    )
    parser.add_argument(
        "--toolchain",
        choices=("codex", "claude"),
        default="claude",
        help="Accepted for compatibility with existing callers",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = args.root.resolve()
    issues: list[Issue] = []
    validate_memory_file(root, issues)
    validate_journals(root, issues)
    validate_lifecycle_segments(root, issues)
    payload = result_payload(issues)
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(render_human(payload))
    return 1 if payload["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
