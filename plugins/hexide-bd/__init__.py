"""Hexide phase profile."""

from atm_bd.profile import CoreProfile
from atm_bd.bd import Bd
from atm_bd.cron_collect import assign_actions


class PhaseProfile(CoreProfile):
    """Use the framework defaults for install and phase lifecycle."""

    def queue_warnings(self, ctx):
        if __package__:
            from .simple_cron import AUDIT, TEMPLATES, worktree_values
        else:
            from simple_cron import AUDIT, TEMPLATES, worktree_values

        assert ctx.config is not None
        repo, phase = ctx.beads_repo, ctx.config.phase
        envelope = {"team": ctx.team, "caller": {"identity": ctx.identity}}
        _, skips = assign_actions(
            envelope,
            Bd(repo).ready(phase),
            TEMPLATES,
            AUDIT,
            extra_values=worktree_values,
        )
        return [skip["body"] for skip in skips]
