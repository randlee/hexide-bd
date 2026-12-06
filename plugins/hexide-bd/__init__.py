from pathlib import Path

ROOT = Path(__file__).parent


class PhaseProfile:
    def validate(self, ctx):
        from atm_bd_types import Finding

        return [
            Finding(f"missing-{name}", True)
            for name, value in (
                ("root", ctx.plugin.get("root")),
                ("phase-lead", ctx.config.phase_lead),
            )
            if not isinstance(value, str) or not value.strip()
        ]

    def start(self, ctx):
        pass

    stop = start
