"""Select wave QA reviewers from repository configuration and finding filers."""

from pathlib import Path

import yaml


def select_reviewers(wave, mode, reviewers_round1, filing_reviewers):
    """Match the full first-wave/aggressive panel or fix-verification filers."""
    if int(wave) < 1 or mode not in {"aggressive", "normal", "conservative"}:
        raise ValueError("wave and review mode are invalid")
    if int(wave) == 1 or mode == "aggressive":
        return list(reviewers_round1)
    return sorted(set(filing_reviewers))


def repo_reviewers(repo: Path):
    path = repo / ".claude/project/atm-bd-orchestration.yaml"
    config = yaml.safe_load(path.read_text())
    reviewers = config["reviewers_round1"]
    if (
        not isinstance(reviewers, list)
        or not reviewers
        or any(not isinstance(x, str) or not x for x in reviewers)
    ):
        raise ValueError(f"{path}: reviewers_round1 must be a list of names")
    return reviewers


def quality_installed(repo: Path):
    root = repo / ".claude/skills/atm-bd-orchestration"
    return (
        (root / "roles/quality-mgr.md").is_file()
        and (root / "templates/finding-bead.json.j2").is_file()
        and (repo / ".claude/project/atm-bd-orchestration.yaml").is_file()
    )


def parent_id(bead):
    return next(
        (
            edge["depends_on_id"]
            for edge in bead.get("dependencies", [])
            if edge.get("type") == "parent-child"
        ),
        None,
    )


def ancestors(bid, by_id):
    seen = set()
    while bid in by_id:
        bid = parent_id(by_id[bid])
        if not bid or bid in seen:
            break
        seen.add(bid)
    return seen


def filing_reviewers(by_id, wave, inherited_metadata, qa_id=None):
    arm = parent_id(by_id[qa_id]) if qa_id in by_id else None
    wave_id = parent_id(by_id[arm]) if arm in by_id else None
    reviewers = []
    for bid, bead in by_id.items():
        if "stage:fix" not in (bead.get("labels") or []):
            continue
        if wave_id:
            if wave_id not in ancestors(bid, by_id):
                continue
        elif str(inherited_metadata(bid, by_id).get("wave")) != str(wave):
            continue
        refs = [
            edge.get("depends_on_id")
            for edge in bead.get("dependencies", [])
            if edge.get("type") == "related"
        ]
        findings = [by_id[ref] for ref in refs if ref in by_id]
        if not findings:
            raise ValueError(f"fix {bid} has no resolvable related finding")
        for finding in findings:
            reviewer = (finding.get("metadata") or {}).get("reviewer")
            if not isinstance(reviewer, str) or not reviewer.strip():
                raise ValueError(f"related finding for fix {bid} has no reviewer")
            reviewers.append(reviewer)
    return reviewers
