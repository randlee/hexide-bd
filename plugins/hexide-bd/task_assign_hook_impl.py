"""Routed task ownership decision."""

from atm_bd_types import same_agent

from .hexide_hook_io import owned


def run(req, variables, beads):
    bead = beads[req.task_id]
    return owned(
        req,
        bead,
        same_agent(bead.assignee, req.assignee or "", req.assignee_team, req.team),
    )
