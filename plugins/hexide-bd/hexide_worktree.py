"""A branch's worktree, found in `git worktree list --porcelain` (Rand 17:50 PT)."""

from pathlib import Path

from atm_bd import cron_collect

ROOT = Path(__file__).resolve().parent / "assets"


class NoWorktree(LookupError):
    """No worktree has the branch checked out: hold the assign, never a stale path."""

    def __init__(self, branch):
        super().__init__(
            f"no worktree for branch {branch}; create it with the sc-git-worktree skill"
        )


def worktree_for(branch, repo=".", *, deadline=None, worktrees=None):
    paths = (
        worktrees
        if worktrees is not None
        else cron_collect.worktrees_by_branch(Path(repo), deadline)
    )
    try:
        return paths[branch]
    except KeyError:
        raise NoWorktree(branch) from None
