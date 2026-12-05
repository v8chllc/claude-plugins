from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
SCRIPT = ROOT / "plugins/v8ch/memory/scripts/memory_sync.py"
SUBJECT = "chore(memory): sync memory updates"
URL = "https://github.com/example/project/pull/42"
GL_URL = "https://gitlab.example.com/example/project/-/merge_requests/42"
STUB = r"""
import json, os, pathlib, subprocess, sys
args = sys.argv[1:]
with open(os.environ['HOST_LOG'], 'a') as stream:
    stream.write(json.dumps([pathlib.Path(sys.argv[0]).name, *args]) + '\n')
if args[:2] in (['pr', 'create'], ['mr', 'create']):
    if os.environ.get('CREATE_FAIL'):
        print('host create failed', file=sys.stderr)
        sys.exit(1)
    print(os.environ['REQUEST_URL'])
elif args[:2] == ['repo', 'view']:
    print(os.environ.get('MERGE_SETTINGS', json.dumps({
        'rebaseMergeAllowed': True, 'squashMergeAllowed': True,
        'mergeCommitAllowed': True})))
elif args[:2] in (['pr', 'merge'], ['mr', 'merge']):
    if os.environ.get('MERGE_FAIL'):
        print('host merge failed', file=sys.stderr)
        sys.exit(1)
    origin = os.environ['TEST_ORIGIN']
    def git(*argv):
        return subprocess.check_output(['git', '-C', origin, *argv], text=True).strip()
    sha = args[args.index('--match-head-commit' if args[0]=='pr' else '--sha')+1]
    base = git('rev-parse', 'refs/heads/main')
    tree = git('rev-parse', (base if os.environ.get('BAD_CONFIRM') else sha)+'^{tree}')
    merged = git('commit-tree', tree, '-p', base, '-m', 'host landed memory')
    git('update-ref', 'refs/heads/main', merged)
    if os.environ.get('HOST_DELETE'):
        branch = subprocess.check_output(
            ['git', 'branch', '--show-current'], text=True).strip()
        git('update-ref', '-d', 'refs/heads/'+branch)
else:
    print('unexpected host command', file=sys.stderr)
    sys.exit(99)
"""


def run(
    root: Path, *args: str, env: dict[str, str]
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, cwd=root, env=env, capture_output=True, text=True)


@dataclass
class Repo:
    root: Path
    origin: Path
    env: dict[str, str]
    log: Path

    def git(self, *args: str, root: Path | None = None) -> str:
        result = run(root or self.root, "git", *args, env=self.env)
        assert result.returncode == 0, result.stderr
        return result.stdout.strip()

    def sync(
        self, *args: str, root: Path | None = None
    ) -> subprocess.CompletedProcess[str]:
        return run(
            self.root,
            sys.executable,
            str(SCRIPT),
            "--root",
            str(root or self.root),
            *args,
            env=self.env,
        )

    def pending(self) -> None:
        (self.root / "AGENTS.md").write_text("# Updated steering\n")
        (self.root / ".remember/MEMORY.md").write_text("# Updated memory\n")

    def calls(self) -> list[list[str]]:
        return [json.loads(line) for line in self.log.read_text().splitlines()]

    def snapshot(self) -> tuple[object, ...]:
        files = {
            str(p.relative_to(self.root)): p.read_bytes()
            for p in self.root.rglob("*")
            if p.is_file() and ".git" not in p.relative_to(self.root).parts
        }
        return (
            self.git("rev-parse", "HEAD"),
            self.git("for-each-ref", "--format=%(refname) %(objectname)", "refs/heads"),
            (self.root / ".git/index").read_bytes(),
            files,
            self.git("show-ref", root=self.origin),
        )

    def refuse(self, message: str) -> None:
        before = self.snapshot()
        result = self.sync()
        assert result.returncode == 1
        assert result.stderr == message + "\n"
        assert result.stdout == ""
        assert self.snapshot() == before
        assert self.calls() == []

    def before_git(self, command: list[str], action: str) -> None:
        """Run Python code just before the sync script's matching git command."""
        real = shutil.which("git")
        wrapper = self.root.parent / "bin/git"
        wrapper.write_text(
            f"#!{sys.executable}\n"
            "import os, pathlib, subprocess, sys\n"
            f"args, real = sys.argv[1:], {real!r}\n"
            f"root, origin = pathlib.Path({str(self.root)!r}), {str(self.origin)!r}\n"
            f"if args[:{len(command)}] == {command!r}:\n"
            f"    {action}\n"
            "os.execv(real, [real, *args])\n"
        )
        wrapper.chmod(0o755)

    def upstream(self, path: str = "AGENTS.md") -> None:
        clone = self.root.parent / "upstream"
        self.git("clone", str(self.origin), str(clone))
        (clone / path).write_text("# Upstream update\n")
        self.git("add", path, root=clone)
        self.git("commit", "-m", "upstream change", root=clone)
        self.git("push", "origin", "main", root=clone)


@pytest.fixture
def repo(tmp_path: Path) -> Repo:
    root = tmp_path / "work"
    root.mkdir()
    origin = tmp_path / "github.com" / "origin.git"
    origin.parent.mkdir()
    binary = tmp_path / "bin"
    binary.mkdir()
    log = tmp_path / "host.jsonl"
    log.write_text("")
    env = {
        **os.environ,
        "PATH": str(binary) + os.pathsep + os.environ["PATH"],
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.invalid",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.invalid",
        "GIT_OPTIONAL_LOCKS": "0",
        "GIT_TERMINAL_PROMPT": "0",
        "HOST_LOG": str(log),
        "TEST_ORIGIN": str(origin),
        "REQUEST_URL": URL,
    }
    for name in ("gh", "glab"):
        stub = binary / name
        stub.write_text(f"#!{sys.executable}\n" + STUB)
        stub.chmod(0o755)
    r = Repo(root, origin, env, log)
    r.git("init", "--bare", "--initial-branch=main", str(origin))
    r.git("init", "--initial-branch=main")
    (root / ".remember").mkdir()
    (root / "AGENTS.md").write_text("# Steering\n")
    (root / ".remember/MEMORY.md").write_text("# Memory\n")
    (root / "readme.txt").write_text("readme\n")
    r.git("add", ".")
    r.git("commit", "-m", "initial")
    remote = str(origin)
    r.git("remote", "add", "origin", remote)
    r.git("push", "-u", "origin", "main")
    r.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
    return r


def test_refuse_outside_repository(repo: Repo, tmp_path: Path) -> None:
    directory = tmp_path / "plain"
    directory.mkdir()
    (directory / "AGENTS.md").write_text("pending\n")
    before = {p.name: p.read_bytes() for p in directory.iterdir()}
    result = repo.sync(root=directory)
    assert result.returncode == 1
    assert result.stderr == "Not a Git repository.\n"
    assert result.stdout == ""
    assert {p.name: p.read_bytes() for p in directory.iterdir()} == before
    assert repo.calls() == []


def test_refuse_nothing(repo: Repo) -> None:
    repo.refuse("Nothing to sync.")


@pytest.mark.parametrize("path", [".remember/memory/2026-01-01.md", "other.txt"])
def test_refuse_disallowed_path(repo: Repo, path: str) -> None:
    target = repo.root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("pending\n")
    repo.refuse(f"Refusing to sync: {path} is not a memory file.")


def test_refuse_wrong_branch(repo: Repo) -> None:
    repo.git("switch", "-c", "feature/other")
    repo.pending()
    repo.refuse("Refusing to sync: check out main first.")


def test_refuse_unknown_host(repo: Repo) -> None:
    repo.pending()
    remote = repo.root.parent / "unknown.git"
    remote.symlink_to(repo.origin, target_is_directory=True)
    repo.git("remote", "set-url", "origin", str(remote))
    repo.refuse("Refusing to sync: origin is not a GitHub or GitLab remote.")


def test_refuse_whitespace(repo: Repo) -> None:
    (repo.root / "AGENTS.md").write_text("trailing space \n")
    repo.refuse("Refusing to sync: whitespace errors; run git diff --check HEAD.")


def test_refuse_upstream_conflict(repo: Repo) -> None:
    repo.upstream()
    repo.pending()
    repo.refuse(
        "Refusing to sync: main cannot be updated from origin without conflicts."
    )


def test_refuse_local_commit(repo: Repo) -> None:
    (repo.root / "AGENTS.md").write_text("local commit\n")
    repo.git("commit", "-am", "local only")
    repo.pending()
    repo.refuse(
        "Refusing to sync: main cannot be updated from origin without conflicts."
    )


def assert_opened(
    repo: Repo, base: str, result: subprocess.CompletedProcess[str]
) -> str:
    assert result.returncode == 0, result.stderr
    assert result.stdout == f"Opened {repo.env['REQUEST_URL']}\n"
    assert result.stderr == ""
    branch = repo.git("branch", "--show-current")
    assert re.fullmatch(r"chore/memory-sync-[0-9]{8}T[0-9]{6}Z", branch)
    assert repo.git("rev-list", "--count", f"{base}..HEAD") == "1"
    assert repo.git("log", "-1", "--format=%s") == SUBJECT
    assert set(
        repo.git(
            "diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD"
        ).splitlines()
    ) == {"AGENTS.md", ".remember/MEMORY.md"}
    assert set(repo.git("log", "-1", "--format=%b").splitlines()) == {
        "- AGENTS.md",
        "- .remember/MEMORY.md",
    }
    assert repo.git("rev-parse", "HEAD") == repo.git(
        "rev-parse", f"refs/heads/{branch}", root=repo.origin
    )
    assert repo.git("rev-parse", "--abbrev-ref", "@{upstream}") == f"origin/{branch}"
    assert repo.git("status", "--porcelain") == ""
    return branch


def test_open_request_without_merge(repo: Repo) -> None:
    base = repo.git("rev-parse", "HEAD")
    repo.pending()
    assert_opened(repo, base, repo.sync())
    calls = repo.calls()
    assert len(calls) == 1
    assert calls[0][:3] == ["gh", "pr", "create"]
    assert calls[0][calls[0].index("--title") + 1] == SUBJECT
    assert repo.git("rev-parse", "main") == base


@pytest.mark.parametrize("host_delete", [False, True])
def test_merge_github_with_rewritten_commit(repo: Repo, host_delete: bool) -> None:
    repo.pending()
    if host_delete:
        repo.env["HOST_DELETE"] = "1"
    result = repo.sync("--merge")
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert result.stdout == f"Merged {URL}; origin/main has the memory changes.\n"
    calls = repo.calls()
    assert [call[:3] for call in calls] == [
        ["gh", "pr", "create"],
        ["gh", "repo", "view"],
        ["gh", "pr", "merge"],
    ]
    merge = calls[-1]
    pushed = merge[merge.index("--match-head-commit") + 1]
    assert merge == [
        "gh",
        "pr",
        "merge",
        "--repo",
        repo.git("remote", "get-url", "origin"),
        URL,
        "--match-head-commit",
        pushed,
        "--rebase",
    ]
    assert repo.git("rev-parse", "HEAD") != pushed
    assert repo.git("branch", "--show-current") == "main"
    assert repo.git("rev-parse", "HEAD") == repo.git("rev-parse", "origin/main")
    assert (
        repo.git("for-each-ref", "--format=%(refname)", "refs/heads")
        == "refs/heads/main"
    )
    assert (
        repo.git("for-each-ref", "--format=%(refname)", "refs/heads", root=repo.origin)
        == "refs/heads/main"
    )
    assert (
        repo.git(
            "diff",
            "--quiet",
            pushed,
            "origin/main",
            "--",
            "AGENTS.md",
            ".remember/MEMORY.md",
        )
        == ""
    )


@pytest.mark.parametrize("flag", ["--squash", "--merge"])
def test_github_merge_method_preference(repo: Repo, flag: str) -> None:
    repo.pending()
    repo.env["MERGE_SETTINGS"] = json.dumps(
        {
            "rebaseMergeAllowed": False,
            "squashMergeAllowed": flag == "--squash",
            "mergeCommitAllowed": True,
        }
    )
    assert repo.sync("--merge").returncode == 0
    assert repo.calls()[-1][-1] == flag


def test_merge_failure_keeps_request_and_branch(repo: Repo) -> None:
    repo.pending()
    repo.env["MERGE_FAIL"] = "1"
    result = repo.sync("--merge")
    assert result.returncode == 1
    assert result.stderr == f"Merge failed; the request stays open: {URL}\n"
    assert result.stdout == ""
    branch = repo.git("branch", "--show-current")
    assert branch.startswith("chore/memory-sync-")
    assert repo.git("rev-parse", "HEAD") == repo.git(
        "rev-parse", f"refs/heads/{branch}", root=repo.origin
    )
    assert [c[:3] for c in repo.calls()] == [
        ["gh", "pr", "create"],
        ["gh", "repo", "view"],
        ["gh", "pr", "merge"],
    ]


def test_confirmation_failure_keeps_branches(repo: Repo) -> None:
    repo.pending()
    repo.env["BAD_CONFIRM"] = "1"
    result = repo.sync("--merge")
    assert result.returncode == 1
    assert result.stdout == ""
    assert (
        result.stderr
        == f"Merged {URL}, but origin/main does not match the synced files.\n"
    )
    branch = repo.git("branch", "--show-current")
    assert branch.startswith("chore/memory-sync-")
    assert repo.git("rev-parse", "HEAD") == repo.git(
        "rev-parse", f"refs/heads/{branch}", root=repo.origin
    )


def test_merge_gitlab(repo: Repo) -> None:
    remote = repo.root.parent / "gitlab.example.com.git"
    remote.symlink_to(repo.origin, target_is_directory=True)
    repo.git("remote", "set-url", "origin", str(remote))
    repo.env["REQUEST_URL"] = GL_URL
    repo.pending()
    result = repo.sync("--merge")
    assert result.returncode == 0, result.stderr
    assert result.stdout == f"Merged {GL_URL}; origin/main has the memory changes.\n"
    calls = repo.calls()
    assert len(calls) == 2
    assert calls[0][:3] == ["glab", "mr", "create"]
    merge = calls[1]
    sha = merge[-1]
    assert merge == [
        "glab",
        "mr",
        "merge",
        "--repo",
        str(remote),
        "42",
        "--yes",
        "--auto-merge=false",
        "--sha",
        sha,
    ]
    assert repo.git("branch", "--show-current") == "main"


def test_other_command_failure_does_not_roll_back(repo: Repo) -> None:
    repo.pending()
    repo.env["CREATE_FAIL"] = "1"
    result = repo.sync()
    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr == "host create failed\n"
    assert repo.git("branch", "--show-current").startswith("chore/memory-sync-")
    assert repo.git("status", "--porcelain") == ""


@pytest.mark.parametrize("argument", ["--help", "--rooted", "--mer", "extra"])
def test_only_declared_arguments(repo: Repo, argument: str) -> None:
    before = repo.snapshot()
    assert repo.sync(argument).returncode == 2
    assert repo.snapshot() == before
    assert repo.calls() == []


def test_allowed_untracked_standards_and_deleted_memory(repo: Repo) -> None:
    (repo.root / "ARCHITECTURE_STANDARDS.md").write_text("standards\n")
    (repo.root / ".remember/MEMORY.md").unlink()
    result = repo.sync()
    assert result.returncode == 0, result.stderr
    assert set(
        repo.git(
            "diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD"
        ).splitlines()
    ) == {"ARCHITECTURE_STANDARDS.md", ".remember/MEMORY.md"}


@pytest.mark.parametrize(
    "source,destination", [("readme.txt", "CLAUDE.md"), ("AGENTS.md", "other.txt")]
)
def test_renames_check_both_paths(repo: Repo, source: str, destination: str) -> None:
    repo.git("mv", source, destination)
    bad = source if source == "readme.txt" else destination
    repo.refuse(f"Refusing to sync: {bad} is not a memory file.")


def test_upstream_fast_forward_preserves_pending_changes(repo: Repo) -> None:
    repo.upstream("readme.txt")
    base = repo.git("rev-parse", "main", root=repo.origin)
    repo.pending()
    assert_opened(repo, base, repo.sync())
    assert (repo.root / "readme.txt").read_text() == "# Upstream update\n"


@pytest.mark.parametrize("staged", [False, True])
def test_file_written_after_checks_is_not_committed(repo: Repo, staged: bool) -> None:
    base = repo.git("rev-parse", "HEAD")
    repo.pending()
    action = "(root / 'other.txt').write_text('other session')"
    if staged:
        action += "; subprocess.run([real, 'add', 'other.txt'], cwd=root, check=True)"
    repo.before_git(["fetch"], action)
    result = repo.sync()
    assert result.returncode == 0, result.stderr
    assert set(repo.git("diff", "--name-only", f"{base}..HEAD").splitlines()) == {
        "AGENTS.md",
        ".remember/MEMORY.md",
    }
    assert repo.git("status", "--porcelain") == "?? other.txt"


def test_host_deletes_branch_during_cleanup(repo: Repo) -> None:
    repo.pending()
    repo.before_git(
        ["push", "origin", "--delete"],
        "subprocess.run([real, '-C', origin, 'update-ref', '-d', "
        "'refs/heads/' + args[3]], check=True)",
    )
    result = repo.sync("--merge")
    assert result.returncode == 0, result.stderr
    assert result.stdout == f"Merged {URL}; origin/main has the memory changes.\n"
    assert result.stderr == ""


def test_failed_branch_delete_is_reported(repo: Repo) -> None:
    repo.pending()
    repo.git("config", "receive.denyDeletes", "true", root=repo.origin)
    result = repo.sync("--merge")
    assert result.returncode == 1
    assert result.stdout == ""
    assert "chore/memory-sync-" in result.stderr


def test_sync_documentation() -> None:
    skill = (ROOT / "plugins/v8ch/skills/remember/SKILL.md").read_text()
    for line in (
        "**Sync:**",
        "- `/remember sync`",
        "- `/remember sync --merge`",
        "## Workflow S: Sync (`/remember sync`)",
    ):
        assert line in skill.splitlines()
    assert (
        "`--merge` merges without review, so it works only in a repository "
        "that does not require review before merge." in skill
    )
    assert (
        "scripts/memory_sync.py" in (ROOT / "plugins/v8ch/memory/README.md").read_text()
    )


def test_allowed_staged_rename(repo: Repo) -> None:
    repo.git("mv", "AGENTS.md", "CLAUDE.md")
    result = repo.sync()
    assert result.returncode == 0, result.stderr
    assert set(repo.git("log", "-1", "--format=%b").splitlines()) == {
        "- AGENTS.md",
        "- CLAUDE.md",
    }
    assert (repo.root / "CLAUDE.md").exists()
    assert not (repo.root / "AGENTS.md").exists()


@pytest.mark.parametrize("host", ["github", "gitlab"])
def test_merge_with_upstream_uses_origin(repo: Repo, host: str) -> None:
    if host == "gitlab":
        remote = repo.root.parent / "gitlab.example.com.git"
        remote.symlink_to(repo.origin, target_is_directory=True)
        repo.git("remote", "set-url", "origin", str(remote))
        repo.env["REQUEST_URL"] = GL_URL
    repo.git("remote", "add", "upstream", f"https://{host}.com/other/upstream.git")
    origin = repo.git("remote", "get-url", "origin")
    repo.pending()
    result = repo.sync("--merge")
    assert result.returncode == 0, result.stderr
    calls = repo.calls()
    expected = (
        [["gh", "pr", "create"], ["gh", "repo", "view"], ["gh", "pr", "merge"]]
        if host == "github"
        else [["glab", "mr", "create"], ["glab", "mr", "merge"]]
    )
    assert [call[:3] for call in calls] == expected
    for call in calls:
        if call[:3] == ["gh", "repo", "view"]:
            assert call[3] == origin
        else:
            assert call[call.index("--repo") + 1] == origin
