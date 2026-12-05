"""Asset root exposed to the atm-bd plugin installer."""

from pathlib import Path

ROOT = Path(__file__).parent


class PhaseProfile:
    """Hexide has no extra phase state; atm-bd registers phase hooks and cron."""

    def validate(self, ctx):
        from atm_bd_types import Finding

        return [
            Finding(f"missing-{name}", True)
            for name in ("root", "lead")
            if not isinstance(ctx.plugin.get(name), str) or not ctx.plugin[name].strip()
        ]

    def start(self, ctx):
        pass

    def stop(self, ctx):
        pass
