"""Close gate for report-bearing beads (review, triage, wave report, post-mortem).

Metadata `report` (this step's JSON), `report_files` (must exist) and `report_pr` (must
be in the PR at `pr_url`) name files under <repo>-worktrees/hexide-report/phase-<x>/
<report_dir>/phase-<x>/ (report_dir: .hexide/config.toml, default site/hexide). Every
JSON must match the schema. Other beads fall through to the owned close flow.
"""

import json
import subprocess
import tomllib
from pathlib import Path

from atm_bd_types import ErrorId as E, Refusal

if __package__:
    from . import task_close_hook_impl as close
    from .hexide_hook_io import BeadNotFound, read
else:
    import task_close_hook_impl as close
    from hexide_hook_io import BeadNotFound, read

SCHEMA = Path(__file__).parent / "references" / "hexide-report.schema.json"
TYPES = {"object": dict, "array": list, "string": str, "integer": int}
TYPES["number"] = (int, float)


def invalid(value, schema, at="$"):
    """First violation of the JSON Schema subset the report schema uses, else None."""
    if not isinstance(value, TYPES.get(schema.get("type"), object)):
        return f"{at} is not {schema['type']}"
    if "enum" in schema and value not in schema["enum"]:
        return f"{at} is not one of {schema['enum']}"
    sized = value.strip() if isinstance(value, str) else value
    limit = schema.get("minLength", schema.get("minItems", 0))
    if isinstance(sized, (str, list)) and len(sized) < limit:
        return f"{at} is too short"
    pairs = []
    if isinstance(value, dict):
        missing = [key for key in schema.get("required", []) if key not in value]
        if missing:
            return f"{at} lacks {', '.join(missing)}"
        fields = schema.get("properties", {})
        pairs = [
            (value[key], fields[key], f"{at}.{key}") for key in fields if key in value
        ]
    if isinstance(value, list):
        pairs = [
            (item, schema.get("items", {}), f"{at}[{i}]")
            for i, item in enumerate(value)
        ]
    return next(filter(None, (invalid(*pair) for pair in pairs)), None)


def checked(path, requires, cwd, io):
    """Refusal unless path exists; JSON must match the schema and hold `requires`."""
    if path.suffix != ".json":
        return None if path.is_file() else Refusal(E.REQUEST_INVALID, field=str(path))
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError) as error:
        return Refusal(E.REQUEST_INVALID, field=str(path), cause=str(error))
    problem = invalid(data, json.loads(SCHEMA.read_text()))
    missing = [key for key in requires if key not in data]
    if problem or missing:
        return Refusal(E.REQUEST_INVALID, field=str(path), cause=problem or missing)
    for group in (data.get("post_mortem") or {}).get("beads", []):
        repo, ids = cwd / group["repo"], group["ids"]
        try:
            found = read("bd", "show", *ids, "--json", cwd=repo, runner=io)
        except BeadNotFound:
            found = []
        lost = sorted(set(ids) - {bead["id"] for bead in found})
        if lost:
            return Refusal(E.REQUEST_INVALID, field=f"beads in {repo}", cause=lost)


def verify(meta, cwd, phase, io):
    config = cwd / ".hexide" / "config.toml"
    settings = tomllib.loads(config.read_text()) if config.is_file() else {}
    rel = Path(settings.get("report_dir", "site/hexide")) / f"phase-{phase}"
    tree = cwd.parent / f"{cwd.name}-worktrees" / "hexide-report" / f"phase-{phase}"
    names = [meta.get("report"), *meta.get("report_files", [])]
    for name in dict.fromkeys(filter(None, [*names, *meta.get("report_pr", [])])):
        requires = meta.get("report_requires", []) if name == names[0] else []
        refusal = checked(tree / rel / name, requires, cwd, io)
        if refusal is not None:
            return refusal
    wanted = [(rel / name).as_posix() for name in meta.get("report_pr", [])]
    url = meta.get("pr_url") or ""
    if wanted and not url:
        return Refusal(E.REQUEST_INVALID, field="pr_url", cause="missing")
    if wanted:
        command = ["gh", "pr", "view", url, "--json", "files,state"]
        result = io(command, cwd=cwd, capture_output=True, text=True, timeout=2)
        if result.returncode:
            return Refusal(E.REQUEST_INVALID, field=url, cause=result.stderr)
        pr = json.loads(result.stdout)
        missing = sorted(set(wanted) - {item["path"] for item in pr["files"]})
        if missing or pr["state"] == "CLOSED":
            return Refusal(E.REQUEST_INVALID, field=url, cause=missing or "closed")


def handle(req, envelope, cwd, io=subprocess.run):
    bead = read("bd", "show", req.task_id, "--json", cwd=cwd, runner=io)[0]
    meta = bead.get("metadata") or {}
    gated = meta.get("report") or meta.get("report_pr") or meta.get("report_files")
    safe = meta.get("phase") == req.phase and Path(req.phase).name == req.phase
    if gated and safe and envelope["request"]["task_op"]["outcome"] == "completed":
        refusal = verify(meta, cwd, req.phase, io)
        if refusal is not None:
            return refusal
    return close.handle(req, envelope, cwd, io, bead)


if __name__ == "__main__":
    print(close.run(handler=handle))
