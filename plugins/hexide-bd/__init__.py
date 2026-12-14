"""Hexide phase profile."""

from atm_bd.profile import CoreProfile
from atm_bd.bd import Bd
from atm_bd.cron_collect import assign_actions
from pathlib import Path


class PhaseProfile(CoreProfile):
    """Use the framework defaults for install and phase lifecycle."""

    def queue_warnings(self, ctx):
        assert ctx.config is not None
        repo, phase = ctx.beads_repo, ctx.config.phase
        envelope = {"team": ctx.team, "caller": {"identity": ctx.identity}}
        templates = Path(__file__).parent / "assets"
        _, skips = assign_actions(
            envelope,
            Bd(repo).ready(phase),
            templates,
            "hexide-bd-lite.cron",
            extra_values=lambda _bead: {"templates": str(templates / "references")},
        )
        return [skip["body"] for skip in skips]
