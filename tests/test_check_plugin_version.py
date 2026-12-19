"""Exercise the version check against real Git history."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / ".github/scripts/check_plugin_version.py"


def git(repo: Path, *args: str) -> str:
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()


def put(repo: Path, path: str, content: str) -> None:
    file = repo / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(content)


def commit(repo: Path) -> str:
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "test change")
    return git(repo, "rev-parse", "HEAD")


def manifest(repo: Path, name: str, version: str, toolchain: str = "claude") -> None:
    put(
        repo,
        f"plugins/{name}/.{toolchain}-plugin/plugin.json",
        json.dumps({"version": version}),
    )


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-b", "main")
    git(tmp_path, "config", "user.email", "test@example.com")
    git(tmp_path, "config", "user.name", "Test")
    git(tmp_path, "config", "commit.gpgsign", "false")
    manifest(tmp_path, "alpha", "1")
    manifest(tmp_path, "beta", "1", "codex")
    commit(tmp_path)
    git(tmp_path, "switch", "-c", "feature")
    return tmp_path


def check(
    repo: Path, target: str = "main", head: str = "HEAD"
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), target, head],
        cwd=repo,
        capture_output=True,
        text=True,
    )


def test_bumped_change(repo: Path) -> None:
    put(repo, "plugins/alpha/file", "change")
    manifest(repo, "alpha", "2")
    commit(repo)
    assert check(repo).returncode == 0


def test_change_outside_plugins(repo: Path) -> None:
    put(repo, "README.md", "change")
    commit(repo)
    assert check(repo).returncode == 0


def test_parallel_bump_on_target(repo: Path) -> None:
    put(repo, "plugins/alpha/file", "feature change")
    manifest(repo, "alpha", "2")
    head = commit(repo)
    git(repo, "switch", "main")
    manifest(repo, "alpha", "2")
    commit(repo)
    assert check(repo, head=head).returncode == 0


def test_unbumped_plugins(repo: Path) -> None:
    put(repo, "plugins/alpha/file", "change")
    put(repo, "plugins/beta/file", "change")
    commit(repo)
    result = check(repo)
    assert result.returncode != 0
    assert "plugins/alpha/.claude-plugin/plugin.json" in result.stderr
    assert "plugins/beta/.codex-plugin/plugin.json" in result.stderr


def test_added_and_removed_plugins(repo: Path) -> None:
    manifest(repo, "gamma", "1")
    git(repo, "rm", "-r", "plugins/alpha")
    commit(repo)
    assert check(repo).returncode == 0


def test_invalid_manifest(repo: Path) -> None:
    put(repo, "plugins/alpha/.claude-plugin/plugin.json", "invalid")
    commit(repo)
    result = check(repo)
    assert result.returncode != 0
    assert "plugins/alpha/.claude-plugin/plugin.json" in result.stderr


def test_missing_manifest(repo: Path) -> None:
    git(repo, "rm", "plugins/alpha/.claude-plugin/plugin.json")
    put(repo, "plugins/alpha/file", "still present")
    commit(repo)
    result = check(repo)
    assert result.returncode != 0
    assert "alpha" in result.stderr


def test_bad_ref(repo: Path) -> None:
    assert check(repo, target="missing").returncode != 0
    assert check(repo, head="missing").returncode != 0


def test_rename_between_plugins_checks_both(repo: Path) -> None:
    put(repo, "plugins/alpha/file", "file")
    manifest(repo, "alpha", "2")
    commit(repo)
    git(repo, "switch", "main")
    git(repo, "merge", "--ff-only", "feature")
    git(repo, "switch", "feature")
    git(repo, "mv", "plugins/alpha/file", "plugins/beta/file")
    commit(repo)
    result = check(repo)
    assert result.returncode != 0
    assert "plugins/alpha/.claude-plugin/plugin.json" in result.stderr
    assert "plugins/beta/.codex-plugin/plugin.json" in result.stderr
