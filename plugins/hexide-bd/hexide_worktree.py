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


def worktree_for(branch, repo=".", runner=subprocess.run, *, deadline=None):
    args = ["git", "-C", str(repo), "worktree", "list", "--porcelain"]
    options = {"timeout": 8}
    if deadline is not None:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise subprocess.TimeoutExpired(args, 0)
        options["timeout"] = remaining
    listing = runner(args, capture_output=True, text=True, check=True, **options).stdout
    for block in listing.split("\n\n"):
        fields = dict(line.split(" ", 1) for line in block.splitlines() if " " in line)
        if fields.get("branch") == f"refs/heads/{branch}":
            return fields["worktree"]
    raise NoWorktree(branch)
