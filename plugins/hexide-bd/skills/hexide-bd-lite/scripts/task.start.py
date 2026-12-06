import os

TIMEOUT_MS = 2500
python = open(".atm-bd/python").read().strip()
os.execv(python, [python, "-m", "hexide_bd.task_start_hook"])
