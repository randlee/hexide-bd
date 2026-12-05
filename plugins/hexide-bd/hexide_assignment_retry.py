"""Unconfirmed assignment retry selection copied from atm-bd 94f7aa4."""

import json
import os
from pathlib import Path

from atm_bd_types import Assign, ErrorId, Refusal
from atm_bd.cron_errors import CronFailure


def _assignment_retry_actions(actions, previous_attempts, previous_retries, cursor):
    """Hold unconfirmed attempts for a report tick; rotate one retry at a time."""
    decided = {action.bead_id for action in actions if isinstance(action, Assign)}
    held = decided & previous_attempts
    retries = (previous_retries | held) & decided
    other = [action for action in actions if not isinstance(action, Assign)]
    fresh = [
        action
        for action in actions
        if isinstance(action, Assign) and action.bead_id not in retries
    ]
    ids = sorted(retries)
    selected = None
    if ids and not held:
        selected = next(
            (bead_id for bead_id in ids if cursor is None or bead_id > cursor), ids[0]
        )
    retry = next(
        (
            action
            for action in actions
            if isinstance(action, Assign) and action.bead_id == selected
        ),
        None,
    )
    # Delete when atm-core #2664 and #2665 ship: it must run every action and deliver cron-output.
    return (
        [*other, *fresh, *([retry] if retry is not None else [])],
        retries,
        held,
        selected,
    )


def _read_keys(path: Path) -> set[str]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, list) or any(not isinstance(key, str) for key in raw):
            raise TypeError("reported keys must contain a JSON array of strings")
        return set(raw)
    except FileNotFoundError:
        return set()
    except (OSError, UnicodeError, ValueError, TypeError) as error:
        raise CronFailure(
            Refusal(ErrorId.PHASE_UNREADABLE, path=str(path), reason=str(error)),
            f"repair or delete {path}, then retry.",
        ) from error


def _write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    os.replace(temp, path)
