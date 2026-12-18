"""A branch's worktree, found in `git worktree list --porcelain` (Rand 17:50 PT)."""

import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "assets"


class NoWorktree(LookupError):
    """No worktree has the branch checked out: hold the assign, never a stale path."""

    def __init__(self, branch):
        super().__init__(
            f"no worktree for branch {branch}; create it with the sc-git-worktree skill"
        )


def worktree_paths(repo=".", runner=subprocess.run, *, deadline=None):
    # Workaround: https://github.com/randlee/atm-bd/issues/503
    # Delete once a released atm-bd ships cron_collect.worktrees_by_branch (#502).
    args = ["git", "-C", str(repo), "worktree", "list", "--porcelain"]
    options = {}
    if deadline is not None:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise subprocess.TimeoutExpired(args, 0)
        options["timeout"] = remaining
    listing = runner(args, capture_output=True, text=True, check=True, **options).stdout
    paths = {}
    for block in listing.split("\n\n"):
        fields = dict(line.split(" ", 1) for line in block.splitlines() if " " in line)
        if fields.get("branch", "").startswith("refs/heads/"):
            paths[fields["branch"].removeprefix("refs/heads/")] = fields["worktree"]
    return paths


def worktree_for(branch, repo=".", runner=subprocess.run, *, deadline=None):
    paths = worktree_paths(repo, runner, deadline=deadline)
    if branch in paths:
        return paths[branch]
    raise NoWorktree(branch)
