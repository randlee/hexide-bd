"""Assignment preparation copied from atm-bd-lite 94f7aa4."""

import subprocess
import sys
from pathlib import Path

from atm_bd_types import Refusal, Stage

LITE_STAGES = frozenset({Stage.DEV, Stage.FIX, Stage.QA, Stage.LAND})


def run_command(args, root):
    return subprocess.run(
        args, check=False, capture_output=True, text=True, cwd=root, timeout=2.5
    )


def record_phase(root: Path, bead_id: str, phase_root: str) -> None:
    try:
        result = run_command(
            ["bd", "update", bead_id, "--set-metadata", f"phase_bead={phase_root}"],
            root,
        )
        if result.returncode:
            raise ValueError(result.stderr.strip())
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        print(
            f"warning: unable to record phase for {bead_id}: {error}", file=sys.stderr
        )


def prepare_assignment(
    beads, owner, task_id, agent, caller, *, stages: frozenset[Stage] = LITE_STAGES
):
    """Apply the shared task.assign checks and guarded bead writes."""
    from atm_bd_types import AssignTransition as Transition
    from atm_bd_types import BeadPatch, ErrorId

    phase = owner.phase
    if isinstance(bead := beads.show(task_id), Refusal):
        if bead.id == ErrorId.BEAD_NOT_FOUND:
            return False
        return bead
    if bead.stage not in stages:
        return False
    if agent is None:
        return Refusal(ErrorId.REQUEST_INVALID, field="assignee")
    if caller != phase.phase_lead:
        return Refusal(ErrorId.ASSIGN_NOT_LEAD, lead=phase.phase_lead)
    if bead.open_blockers:
        return Refusal(ErrorId.BEAD_NOT_READY, bead=bead.id, ids=bead.open_blockers)

    match Transition.select(bead.status, bead.assignee, agent):
        case Transition.ASSIGN_SAME:  # T-ASSIGN-01
            patch = None
        case Transition.ASSIGN:  # T-ASSIGN-02
            patch = BeadPatch.assign(bead, agent)
        case Transition.ASSIGN_CLOSED:  # T-ASSIGN-03
            return Refusal(ErrorId.BEAD_CLOSED, bead=bead.id)
        case Transition.ASSIGN_NOT_READY:  # T-ASSIGN-04
            return Refusal(
                ErrorId.BEAD_NOT_READY, bead=bead.id, status=bead.status.name
            )

    if patch and (failed := beads.update(patch, actor=caller)) is not None:
        return failed
    if bead.phase is None:
        record_phase(owner.repo_root, bead.id, phase.key("root"))
    return True
