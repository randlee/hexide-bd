from pathlib import Path
import runpy

TIMEOUT_MS = 2500
runpy.run_path(str(Path(__file__).with_name("bootstrap.py")))["launch"](
    "hexide_bd.task_start_hook_impl",
    Path(__file__).resolve().parents[1].name,
    "hook",
    ("task.assign",),
)
