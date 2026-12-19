"""Require changed existing plugins to have a different version at the PR head."""

import json
import os
import subprocess
import sys

MANIFESTS = (".claude-plugin/plugin.json", ".codex-plugin/plugin.json")


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args])


def commit(ref: str) -> str:
    return (
        git("rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}")
        .decode()
        .strip()
    )


def paths(*args: str) -> set[str]:
    return {os.fsdecode(path) for path in git(*args).split(b"\0") if path}


def plugin_names(files: set[str]) -> set[str]:
    return {file.split("/")[1] for file in files if len(file.split("/")) > 2}


def version(ref: str, plugin: str, files: set[str]) -> tuple[str, str]:
    manifests = [
        f"plugins/{plugin}/{manifest}"
        for manifest in MANIFESTS
        if f"plugins/{plugin}/{manifest}" in files
    ]
    if len(manifests) != 1:
        raise ValueError(
            f"{plugin}: expected one manifest ({', '.join(MANIFESTS)}) at {ref}"
        )
    manifest = manifests[0]
    try:
        data = json.loads(git("show", f"{ref}:{manifest}"))
        if not isinstance(data, dict) or not isinstance(data.get("version"), str):
            raise ValueError("missing string version")
        value = data["version"]
        if not value:
            raise ValueError("empty version")
    except (ValueError, UnicodeError, subprocess.CalledProcessError) as error:
        raise ValueError(f"{manifest} at {ref}: {error}") from error
    return manifest, value


def check(target: str, head: str) -> int:
    head = commit(head)
    base = git("merge-base", commit(target), head).decode().strip()
    changed = plugin_names(
        paths("diff", "--name-only", "-z", "--no-renames", base, head, "--", "plugins/")
    )
    before = paths("ls-tree", "-r", "-z", "--name-only", base, "--", "plugins/")
    after = paths("ls-tree", "-r", "-z", "--name-only", head, "--", "plugins/")
    existing = plugin_names(before) & plugin_names(after)
    failed = False
    for plugin in sorted(changed & existing):
        try:
            _, previous = version(base, plugin, before)
            manifest, current = version(head, plugin, after)
            if previous == current:
                raise ValueError(f"{plugin}: bump version in {manifest}")
        except ValueError as error:
            print(error, file=sys.stderr)
            failed = True
    return int(failed)


def main() -> int:
    if len(sys.argv) != 3:
        print("Usage: check_plugin_version.py <target-ref> <head-ref>", file=sys.stderr)
        return 1
    try:
        return check(sys.argv[1], sys.argv[2])
    except (ValueError, subprocess.CalledProcessError) as error:
        print(f"Plugin version check failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
