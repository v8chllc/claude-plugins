#!/usr/bin/env python3
"""Publish pending memory changes as a pull or merge request."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

SUBJECT = "chore(memory): sync memory updates"


class SyncError(Exception):
    """An error already suitable for the command's stderr."""


def command(
    root: Path, *args: str, check: bool = True
) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        args,
        cwd=root,
        env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
        capture_output=True,
        text=True,
    )
    if check and result.returncode:
        raise SyncError(result.stderr.rstrip() or result.stdout.rstrip())
    return result


def git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return command(root, "git", *args, check=check)


def changed_paths(root: Path) -> list[str]:
    entries = iter(
        git(root, "status", "--porcelain=v1", "--untracked-files=all", "-z")
        .stdout.rstrip("\0")
        .split("\0")
    )
    paths: list[str] = []
    for entry in entries:
        if not entry:
            continue
        path = entry[3:]
        if "R" in entry[:2] or "C" in entry[:2]:
            paths.append(next(entries))
        paths.append(path)
    return list(dict.fromkeys(paths))


def allowed(path: str) -> bool:
    return path in {"AGENTS.md", "CLAUDE.md", ".remember/MEMORY.md"} or (
        "/" not in path and path.endswith("_STANDARDS.md")
    )


def prepare(root: Path) -> tuple[Path, list[str], str, str, str]:
    if not root.is_dir():
        raise SyncError("Not a Git repository.")
    inside = git(root, "rev-parse", "--is-inside-work-tree", check=False)
    if inside.returncode or inside.stdout.strip() != "true":
        raise SyncError("Not a Git repository.")
    root = Path(git(root, "rev-parse", "--show-toplevel").stdout.strip())
    paths = changed_paths(root)
    if not paths:
        raise SyncError("Nothing to sync.")
    for path in paths:
        if not allowed(path):
            raise SyncError(f"Refusing to sync: {path} is not a memory file.")
    default = git(root, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    default_branch = default.stdout.strip().removeprefix("origin/")
    branch = git(root, "symbolic-ref", "--short", "HEAD", check=False).stdout.strip()
    if branch != default_branch:
        raise SyncError(f"Refusing to sync: check out {default_branch} first.")
    origin = git(root, "remote", "get-url", "origin").stdout.strip()
    host = (
        "github" if "github.com" in origin else "gitlab" if "gitlab" in origin else ""
    )
    if not host:
        raise SyncError("Refusing to sync: origin is not a GitHub or GitLab remote.")
    if git(root, "diff", "--check", "HEAD", check=False).returncode:
        raise SyncError(
            "Refusing to sync: whitespace errors; run git diff --check HEAD."
        )
    git(root, "fetch", "origin")
    remote = f"origin/{default_branch}"
    ahead = git(root, "rev-list", "--count", f"{remote}..HEAD").stdout.strip()
    if ahead != "0" or git(root, "merge", "--ff-only", remote, check=False).returncode:
        raise SyncError(
            f"Refusing to sync: {default_branch} cannot be updated from origin "
            "without conflicts."
        )
    return root, paths, default_branch, host, origin


def open_request(
    root: Path, host: str, origin: str, branch: str, default: str, body: str
) -> str:
    if host == "github":
        result = command(
            root,
            "gh",
            "pr",
            "create",
            "--repo",
            origin,
            "--base",
            default,
            "--head",
            branch,
            "--title",
            SUBJECT,
            "--body",
            body,
        )
    else:
        result = command(
            root,
            "glab",
            "mr",
            "create",
            "--repo",
            origin,
            "--source-branch",
            branch,
            "--target-branch",
            default,
            "--title",
            SUBJECT,
            "--description",
            body,
            "--yes",
        )
    urls: list[str] = re.findall(r"https?://\S+", result.stdout)
    if not urls:
        raise SyncError("Request creation returned no URL.")
    return urls[-1]


def merge_request(root: Path, host: str, origin: str, url: str, sha: str) -> None:
    if host == "github":
        settings = json.loads(
            command(
                root,
                "gh",
                "repo",
                "view",
                origin,
                "--json",
                "rebaseMergeAllowed,squashMergeAllowed,mergeCommitAllowed",
            ).stdout
        )
        methods = (
            ("rebaseMergeAllowed", "--rebase"),
            ("squashMergeAllowed", "--squash"),
            ("mergeCommitAllowed", "--merge"),
        )
        method = next((flag for key, flag in methods if settings[key]), None)
        if method is None:
            raise SyncError(f"Merge failed; the request stays open: {url}")
        result = command(
            root,
            "gh",
            "pr",
            "merge",
            "--repo",
            origin,
            url,
            "--match-head-commit",
            sha,
            method,
            check=False,
        )
    else:
        iid = url.rstrip("/").rsplit("/", 1)[-1]
        result = command(
            root,
            "glab",
            "mr",
            "merge",
            "--repo",
            origin,
            iid,
            "--yes",
            "--auto-merge=false",
            "--sha",
            sha,
            check=False,
        )
    if result.returncode:
        raise SyncError(f"Merge failed; the request stays open: {url}")


def sync(root: Path, merge: bool) -> None:
    root, paths, default, host, origin = prepare(root)
    branch = f"chore/memory-sync-{datetime.now(UTC):%Y%m%dT%H%M%SZ}"
    git(root, "switch", "-c", branch)
    # Stage only the checked paths: another session may have written files since.
    git(root, "reset", "--quiet")
    git(root, "update-index", "--add", "--remove", "--", *paths)
    body = "\n".join(f"- {path}" for path in paths)
    git(root, "commit", "-m", SUBJECT, "-m", body)
    sha = git(root, "rev-parse", "HEAD").stdout.strip()
    git(root, "push", "--set-upstream", "origin", branch)
    url = open_request(root, host, origin, branch, default, body)
    if not merge:
        print(f"Opened {url}")
        return
    merge_request(root, host, origin, url, sha)
    git(root, "fetch", "origin")
    remote = f"origin/{default}"
    if git(root, "diff", "--quiet", sha, remote, "--", *paths, check=False).returncode:
        raise SyncError(f"Merged {url}, but {remote} does not match the synced files.")
    git(root, "switch", default)
    git(root, "merge", "--ff-only", remote)
    git(root, "branch", "-D", branch)
    # The host may delete the branch itself at any point after the merge.
    deleted = git(root, "push", "origin", "--delete", branch, check=False)
    if (
        deleted.returncode
        and git(root, "ls-remote", "--heads", "origin", f"refs/heads/{branch}").stdout
    ):
        raise SyncError(deleted.stderr.rstrip())
    print(f"Merged {url}; {remote} has the memory changes.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, add_help=False, allow_abbrev=False
    )
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--merge", action="store_true")
    args = parser.parse_args(argv)
    try:
        sync(args.root.resolve(), args.merge)
    except (SyncError, OSError) as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
