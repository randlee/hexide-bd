"""Asset root exposed to the atm-bd plugin installer."""

from pathlib import Path

ROOT = Path(__file__).parent


class PhaseProfile:
    """Hexide has no extra phase state; atm-bd registers phase hooks and cron."""

    def validate(self, ctx):
        return []

    def start(self, ctx):
        pass

    def stop(self, ctx):
        pass
