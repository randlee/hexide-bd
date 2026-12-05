"""Asset root exposed to the atm-bd plugin installer."""

from pathlib import Path

ROOT = Path(__file__).parent


class PhaseProfile:
    """Hexide has no extra phase state; atm-bd registers phase hooks and cron."""

    def validate(self, ctx):
        from atm_bd_types import Finding

        findings = []
        if (
            not isinstance(ctx.plugin.get("root"), str)
            or not ctx.plugin["root"].strip()
        ):
            findings.append(Finding("missing-root", True))
        if (
            not isinstance(ctx.config.phase_lead, str)
            or not ctx.config.phase_lead.strip()
        ):
            findings.append(Finding("missing-phase-lead", True))
        return findings

    def start(self, ctx):
        pass

    def stop(self, ctx):
        pass
