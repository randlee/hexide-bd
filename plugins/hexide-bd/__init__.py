"""Hexide phase profile."""

from atm_bd.profile import CoreProfile
import time


class PhaseProfile(CoreProfile):
    """Use the framework defaults for install and phase lifecycle."""

    def queue_warnings(self, ctx):
        from .simple_cron import BUDGET_S, plan_assignments

        assert ctx.config is not None
        repo, phase = ctx.beads_repo, ctx.config.phase
        envelope = {"team": ctx.team, "caller": {"identity": ctx.identity}}
        profile = getattr(
            getattr(ctx.config, "plugin", None), "profile", "hexide-bd-lite"
        )
        _, skips = plan_assignments(
            envelope, repo, phase, time.monotonic() + BUDGET_S, profile
        )
        return [skip["body"] for skip in skips]
