"""Stateful registration stub adapted from atm-bd abd-ye4 e2e_fixtures.py."""

import sys
from pathlib import Path

MEMBERS = {"lead": "lead", "dev": "dev", "reviewer": "qa"}

_STUB_ATM = """
import json, os, sys
from pathlib import Path

store = Path(__file__).with_name("atm-state.json")
state = json.loads(store.read_text()) if store.exists() else {"hook": [], "cron": []}
args = sys.argv[1:]

def option(name):
    return args[args.index(name) + 1]

team = os.environ.get("ATM_TEAM")
if args[0] == "members":
    members = __MEMBERS__
    print(json.dumps({"members": [{"name": n, "agent_type": t} for n, t in members.items()]}))
elif args[0] in ("hook", "cron") and args[1] == "list":
    print(json.dumps([r for r in state[args[0]] if r["phase"] == option("--phase")]))
elif args[:2] in (["hook", "register"], ["cron", "start"]):
    row = {"team": team, "phase": option("--phase"), "active": True,
           "module_path": option("--module"), "cwd": str(Path(option("--cwd")).resolve())}
    if args[0] == "hook":
        row["hook"] = args[2]
    else:
        row.update(name=args[2], cron_expr=option("--cron"), custom=json.loads(option("--custom")))
    state[args[0]].append(row)
elif args[:2] in (["hook", "disable"], ["cron", "end"]):
    for row in state[args[0]]:
        if row["team"] == team and row["phase"] == option("--phase"):
            row["active"] = False
else:
    sys.exit(f"stub atm: unsupported command {args}")
store.write_text(json.dumps(state))
"""


def install_stub_atm(directory: Path) -> Path:
    """Write an executable `atm` into `directory` and return that directory."""
    directory.mkdir()
    script = directory / "atm"
    body = _STUB_ATM.replace("__MEMBERS__", repr(MEMBERS))
    script.write_text(f"#!{sys.executable}\n{body}", encoding="utf-8")
    script.chmod(0o755)
    return directory
