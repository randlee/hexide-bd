"""Cache adapter copied from atm-bd 4385714; reads the snapshot refreshed by the cron."""

from __future__ import annotations
from dataclasses import dataclass
from importlib import import_module
from pathlib import Path
from typing import Any
from atm_bd_types import ErrorId, Refusal, Stage, Status


def _stage(labels):
    return next(
        (
            Stage.parse(s[6:])
            for s in labels
            if isinstance(s, str) and s.startswith("stage:")
        ),
        Stage.OTHER,
    )


@dataclass(frozen=True)
class CachedBead:
    id: str
    title: str
    status: Status
    priority: int
    stage: Stage
    assignee: str | None
    branch: str | None
    parent_id: str | None
    checked_bead: str | None
    open_blockers: tuple[str, ...]
    base: str | None = None


class Cache:
    """Read a phase's bead graph and journal guarded parent closes."""

    def __init__(self, phase: str, cache: Any) -> None:
        self.phase = phase
        self.cache = cache

    @classmethod
    def for_phase(cls, phase: str) -> Cache | Refusal:
        cwd = Path.cwd().resolve()
        root = next(
            (path for path in (cwd, *cwd.parents) if (path / ".beads").is_dir()), None
        )
        if root is None:
            return Refusal(
                ErrorId.CACHE_UNAVAILABLE,
                phase=phase,
                reason=f"no .beads directory at or above {cwd}",
            )
        try:
            native = import_module("bd_cache_rs")
            return cls(phase, native.Cache(str(root), scopes=[phase]))
        except Exception as error:  # noqa: BLE001 - translate native cache exceptions.
            return cls._refusal(phase, error)

    @staticmethod
    def _refusal(phase: str, error: Exception, bead: str | None = None) -> Refusal:
        code = getattr(error, "code", "")
        error_id = (
            ErrorId.BEAD_RACED
            if code == "BD_CACHE.PRECONDITION"
            else ErrorId.CACHE_UNAVAILABLE
        )
        context = {"phase": phase, "reason": str(error)}
        if bead is not None:
            context["bead"] = bead
        return Refusal(error_id, **context)

    def _resolve_obsolete_start(self, item):
        """Settle only a stale start whose bead is already closed in bd."""
        if (
            item.get("op") != "update"
            or item.get("args") != {"status": "in_progress"}
            or (item.get("precondition") or {}).get("status") != "open"
            or not str(item.get("last_error") or "").startswith(
                "BD_CACHE.PRECONDITION:"
            )
        ):
            return False
        cache_error = import_module("bd_cache_rs").CacheError
        try:
            self.cache.refresh([item["bead"]], 4)
            if self.cache.get(item["bead"])["row"]["bead"]["status"] != "closed":
                return False
            self.cache.resolve(
                item["seq"], "start superseded by closed bead", item["actor"]
            )
            return True
        except (cache_error, KeyError, TypeError, ValueError, OSError, RuntimeError):
            return False

    def journal_tick(self):
        """Drain and refresh before collecting; defer escalation acknowledgement."""
        try:
            self.cache.drain(20, 25)
            escalations = [
                item
                for item in self.cache.unannounced_escalations()
                if item.get("phase") == self.phase
                and not self._resolve_obsolete_start(item)
            ]
            self.cache.sync(self.phase, 4)
            return escalations
        except Exception as error:
            return self._refusal(
                self.phase, RuntimeError(f"journal drain or sync failed: {error}")
            )

    def list(self) -> list[CachedBead] | Refusal:
        try:
            reply = self.cache.list(self.phase)
            rows = reply["rows"]
            if not isinstance(rows, list):
                raise TypeError("cache list rows must be a list")
            beads: dict[str, CachedBead] = {}
            for view in rows:
                row = view["bead"]
                if not isinstance(row, dict) or not isinstance(
                    view.get("blocked"), list
                ):
                    raise TypeError("cache list contains an invalid bead view")
                bead_id = row["id"]
                status = Status.parse(str(row["status"]))
                if status is None:
                    raise ValueError(f"unknown cached status {row['status']!r}")
                priority = row.get("priority")
                if not isinstance(priority, int) or isinstance(priority, bool):
                    raise TypeError(f"cached priority for {bead_id} must be an integer")
                labels = row.get("labels") or []
                if not isinstance(labels, list):
                    raise TypeError(f"cached labels for {bead_id} must be a list")
                stage = _stage(labels)
                parent_ids = [
                    edge["depends_on_id"]
                    for edge in row.get("dependencies", [])
                    if edge.get("type") == "parent-child"
                ]
                if len(parent_ids) > 1:
                    raise ValueError(f"cached bead {bead_id} has multiple parents")
                parent = parent_ids[0] if parent_ids else None
                metadata = row.get("metadata") or {}
                bead = CachedBead(
                    bead_id,
                    str(row.get("title") or ""),
                    status,
                    priority,
                    stage,
                    row.get("assignee") or None,
                    row.get("branch"),
                    parent,
                    metadata.get("checked_bead"),
                    tuple(view["blocked"]),
                    row.get("base") or metadata.get("base"),
                )
                if bead_id in beads:
                    raise ValueError(f"duplicate cached bead {bead_id}")
                beads[bead_id] = bead
            return list(beads.values())
        except Exception as error:  # noqa: BLE001 - malformed cache replies are refused.
            return self._refusal(self.phase, error)

    def close(self, bead: CachedBead) -> Refusal | None:
        try:
            self.cache.write(
                bead.id,
                "close",
                {"reason": "all child beads are closed"},
                {"status": bead.status.as_str(), "assignee": bead.assignee or ""},
                f"hexide-bd-cron:{self.phase}:{bead.id}",
                "hexide-bd-cron",
            )
            return None
        except Exception as error:  # noqa: BLE001 - translate native cache exceptions.
            return self._refusal(self.phase, error, bead.id)

    def close_handle(self) -> None:
        self.cache.close()
