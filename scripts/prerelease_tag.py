#!/usr/bin/env python3
"""Select an unpublished version and push its prerelease tag."""

import argparse
import json
import re
import subprocess
import sys
import tomllib
import urllib.error
import urllib.request
from pathlib import Path


def run(*args):
    return subprocess.run(
        args, check=True, text=True, stdout=subprocess.PIPE
    ).stdout.strip()


def registry_has(url):
    request = urllib.request.Request(
        url, headers={"User-Agent": "hexide-bd-prerelease/1.0"}
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.status == 200
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return False
        raise


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    root = Path(run("git", "rev-parse", "--show-toplevel"))
    pyproject = root / "pyproject.toml"
    pyproject_text = pyproject.read_text()
    project = tomllib.loads(pyproject_text)["project"]
    project_name, version = project["name"], project.get("version", "")
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise SystemExit(f"Project version {version!r} is not X.Y.Z")
    if args.dry_run:
        print(
            f"Would select an unpublished version starting at {version}, update version files, and push its prerelease tag"
        )
        return
    branch = run("git", "branch", "--show-current")
    if (
        not branch
        or branch in ("main", "develop")
        or run("git", "status", "--porcelain")
    ):
        raise SystemExit("A clean, attached, non-protected branch is required")
    run("git", "fetch", "origin", "--tags")
    old_version = version
    major, minor, patch = map(int, version.split("."))
    while True:
        version = f"{major}.{minor}.{patch}"
        tags = run(
            "git",
            "ls-remote",
            "--tags",
            "origin",
            f"refs/tags/v{version}",
            f"refs/tags/prerelease/v{version}",
        )
        local_tags = run(
            "git", "tag", "--list", f"v{version}", f"prerelease/v{version}"
        )
        if (
            not tags
            and not local_tags
            and not registry_has(f"https://pypi.org/pypi/{project_name}/{version}/json")
        ):
            break
        patch += 1
    if version != old_version:
        pyproject.write_text(
            re.sub(
                r'(?ms)(^\[project\]\n(?:(?!^\[).)*?^version\s*=\s*)"[^"]+"',
                lambda match: f'{match.group(1)}"{version}"',
                pyproject_text,
                count=1,
            )
        )
        profiles = [
            root / f"plugins/hexide-bd-{name}/assets/profile.toml"
            for name in ("lite", "swarm")
        ]
        for profile in profiles:
            profile.write_text(
                re.sub(
                    r'(?m)^version = ".*"$',
                    f'version = "{version}"',
                    profile.read_text(),
                    count=1,
                )
            )
        plugin = root / "plugins/hexide-bd/.claude-plugin/plugin.json"
        metadata = json.loads(plugin.read_text())
        metadata["version"] = version
        plugin.write_text(json.dumps(metadata, indent=2) + "\n")
        run("git", "add", str(pyproject), *(str(p) for p in profiles), str(plugin))
        run("git", "commit", "-m", f"chore: prepare prerelease {version}")
    run("git", "push", "origin", f"HEAD:refs/heads/{branch}")
    tag = f"prerelease/v{version}"
    run("git", "tag", tag)
    run("git", "push", "origin", f"refs/tags/{tag}")
    print(f"created and pushed {tag} from {run('git', 'rev-parse', 'HEAD')}")


if __name__ == "__main__":
    try:
        main()
    except (subprocess.CalledProcessError, OSError) as error:
        sys.exit(str(error))
