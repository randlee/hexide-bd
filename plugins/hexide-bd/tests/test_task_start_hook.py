"""task.start module and the request envelope shared by hook tests."""

from types import SimpleNamespace


# Native launcher handles doctor and routing; the helper exercises that boundary.
def routed(*args):
    from test_hexide_close_dispatch import routed as invoke

    return invoke(*args)


hook = SimpleNamespace(run=routed)


def request():
    return {
        "schema_version": "1.0.0",
        "hook": "task.start",
        "team": "t",
        "phase": "bo",
        "caller": {"identity": "dev", "team": "t", "host": None},
        "custom": {},
        "request": {
            "home_dir": "/h",
            "current_dir": "/r",
            "caller_identity": "dev",
            "caller_team": "t",
            "to": None,
            "message_source": {"Inline": ""},
            "requires_ack": False,
            "task_id": "bo-root.task",
            "task_op": None,
            "dry_run": False,
        },
    }
