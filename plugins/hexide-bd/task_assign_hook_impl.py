"""Use the same ownership check for task.assign."""

from atm_bd_types import Hook

if __package__:
    from .task_start_hook_impl import run
else:
    from task_start_hook_impl import run

TIMEOUT_MS = 2500

if __name__ == "__main__":
    print(run(hook=Hook.TASK_ASSIGN))
