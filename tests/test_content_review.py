"""Content review's wire identity and declared capability integration."""

import json
import subprocess
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/v8ch"
SKILL = PLUGIN / "skills/content-review"
POSTER = SKILL / "scripts/post_review_comment.py"
SHA = "a" * 40
REVIEW_URL = "https://github.com/example/repo/pull/7#issuecomment-42"


def poster_module() -> ModuleType:
    module = ModuleType("content_review_poster")
    exec(compile(POSTER.read_text(), str(POSTER), "exec"), module.__dict__)
    return module


def test_review_poster_typechecks_in_isolation() -> None:
    # The required script filename collides with the other review posters.
    # Use the same pinned mypy interpreter and repository configuration.
    subprocess.run(
        [sys.executable, "-m", "mypy", str(POSTER)],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


@pytest.mark.parametrize("workflow", ["change-set", "feature", "chore"])
def test_resolve_and_dispatch_content_review(workflow: str) -> None:
    skill = (PLUGIN / f"skills/{workflow}-orchestrate/SKILL.md").read_text()
    agent = (PLUGIN / f"agents/{workflow}-review-agent.md").read_text()
    assert "`agent-tooling-review` or `content-review`" in skill
    assert "severity-review-loop.md" in skill
    assert "`v8ch:content-review`" in agent
    assert "severity-review-loop.md" in agent
    assert "orchestrated mode" in agent


def test_written_content_contract() -> None:
    contract = (SKILL / "references/review-contract.md").read_text()
    assert "Disclosure".lower() in contract.lower()
    assert "failed criterion, Regression Guard or plan item" in contract
    assert "failed stated repository rule" in contract
    assert "are never findings" in contract
    assert "style guide states the rule" in contract
    assert "`quality_commands`" in contract
    assert "Missing proof remains a coverage gap" in contract
    assert contract.index("## Findings") < contract.index("## Noted")
    assert contract.index("## Noted") < contract.index("## Checks performed")
    assert contract.index("## Checks performed") < contract.index(
        "## Coverage limitations"
    )


@pytest.mark.parametrize("orchestrated", [True, False])
@pytest.mark.parametrize("match", [True, False])
def test_post_and_read_back_exact_report(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    orchestrated: bool,
    match: bool,
) -> None:
    poster = poster_module()
    body = tmp_path / "report.md"
    body.write_text("## Findings\nNone\n")
    monkeypatch.setattr(poster.shutil, "which", lambda _: "/tools/gh")
    calls: list[list[str]] = []
    posted = ""

    def gh(command: list[str], **_: object) -> SimpleNamespace:
        nonlocal posted
        calls.append(command)
        if "--method" in command:
            posted = Path(
                command[command.index("-F") + 1].removeprefix("body=@")
            ).read_text()
            return SimpleNamespace(returncode=0, stdout="42\n", stderr="")
        assert command[-1] == "repos/example/repo/issues/comments/42"
        result = dict(body=posted if match else "different", html_url=REVIEW_URL)
        return SimpleNamespace(returncode=0, stdout=json.dumps(result))

    monkeypatch.setattr(poster.subprocess, "run", gh)
    args = [
        "poster",
        "--repo",
        "example/repo",
        "--pr",
        "7",
        "--body-file",
        str(body),
        "--cycle",
        "1",
        "--reviewed-sha",
        SHA,
        "--status",
        "clean",
    ]
    if orchestrated:
        args.extend(["--run-id", "feature-run", "--invocation", "2"])
    monkeypatch.setattr(sys, "argv", args)
    assert poster.main() == (0 if match else 1)
    assert len(calls) == 2
    marker = json.loads(poster.MARKER.search(posted).group(1))
    expected = dict(schema_version=1, cycle=1, reviewed_sha=SHA, status="clean")
    if orchestrated:
        expected.update(run_id="feature-run", invocation=2)
    assert marker == expected
    assert body.read_text() == "## Findings\nNone\n"


@pytest.mark.parametrize(
    "invalid",
    [
        {"extra": "field"},
        {"schema_version": True},
        {"cycle": 0},
        {"reviewed_sha": "HEAD"},
        {"status": "unknown"},
        {"run_id": "run"},
        {"invocation": 2},
        {"run_id": "", "invocation": 1},
    ],
)
def test_reject_wrong_marker_keys_or_values(invalid: dict[str, object]) -> None:
    marker = dict(schema_version=1, cycle=1, reviewed_sha=SHA, status="clean")
    assert not poster_module().valid_marker(marker | invalid)


def test_recovery_cli_uses_only_valid_authenticated_reports(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    poster = poster_module()
    monkeypatch.setattr(poster.shutil, "which", lambda _: "/tools/gh")
    prior = dict(
        body=poster.render_report("prior", 3, SHA, "clean"),
        author={"login": "reviewer"},
    )
    forged = dict(
        body=poster.render_report("forged", 99, SHA, "clean"), author={"login": "other"}
    )
    malformed = dict(
        body='<!-- content-review\n{"cycle":900}\n-->', author={"login": "reviewer"}
    )

    def run(command: list[str], **_: object) -> SimpleNamespace:
        if command[1:3] == ["pr", "view"]:
            return SimpleNamespace(
                returncode=0,
                stdout=json.dumps(
                    dict(
                        headRefOid=SHA,
                        comments=[prior, forged, malformed],
                    )
                ),
            )
        if command[:2] == ["git", "rev-parse"]:
            return SimpleNamespace(stdout=SHA, returncode=0)
        if command[:2] == ["git", "merge-base"]:
            return SimpleNamespace(returncode=0)
        assert command[1:3] == ["api", "user"]
        return SimpleNamespace(returncode=0, stdout="reviewer\n")

    monkeypatch.setattr(poster.subprocess, "run", run)
    monkeypatch.setattr(
        sys, "argv", ["poster", "--repo", "example/repo", "--pr", "7", "--recover"]
    )
    assert poster.main() == 0
    context = json.loads(capsys.readouterr().out)
    assert context == dict(next_cycle=4, scope_basis=f"{SHA}..{SHA}", prior=[prior])


def test_reject_embedded_marker_even_if_malformed() -> None:
    with pytest.raises(ValueError, match="duplicate"):
        poster_module().render_report("<!-- content-review malformed", 1, SHA, "clean")


def test_stated_rule_findings_require_dispositions() -> None:
    policy = (PLUGIN / "workflows/contracts/finding-policy.md").read_text()
    assert "every finding outside Noted needs a disposition" in policy
    assert "minor violation of a stated repository rule" in policy
    for path in (
        "skills/feature-orchestrate/references/review.md",
        "skills/chore-orchestrate/SKILL.md",
    ):
        assert (
            "For `content-review`, apply its written-content review contract"
            in (PLUGIN / path).read_text()
        )
