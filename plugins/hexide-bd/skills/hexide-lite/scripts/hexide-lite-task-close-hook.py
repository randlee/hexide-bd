#!/usr/bin/env python3
"""Read-only hexide-lite task.close hook; types from atm-bd develop 3620154."""

import json
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol
from atm_bd_types import ErrorId, Hook, HookReply, HookRequest, Refusal


@dataclass(frozen=True)
class Bead:
    id: str
    status: str


@dataclass(frozen=True)
class NotABead:
    pass


@dataclass(frozen=True)
class ReadFailure:
    read: str
    detail: str


@dataclass(frozen=True)
class PhaseFile:
    root: str
    profile: str


@dataclass(frozen=True)
class Inbox:
    unread: int
    pending_ack: int


class Reads(Protocol):
    def bead(self, bead_id: str) -> Bead | NotABead | ReadFailure: ...
    def phase_file(self, phase: str) -> PhaseFile | ReadFailure: ...
    def parent_chain(self, bead_id: str) -> list[str] | ReadFailure: ...
    def inbox(self, agent: str) -> Inbox | ReadFailure: ...


def owning_phase(chain: list[str], phase: PhaseFile) -> bool:
    return phase.root in chain


def decide(req: HookRequest, reads: Reads) -> HookReply:
    bead = reads.bead(req.task_id)
    if isinstance(bead, NotABead):
        return HookReply.not_applicable()
    if isinstance(bead, ReadFailure):
        return failed(bead)
    phase = reads.phase_file(req.phase)
    if isinstance(phase, ReadFailure):
        return failed(phase)
    chain = reads.parent_chain(req.task_id)
    if isinstance(chain, ReadFailure):
        return failed(chain)
    if phase.profile != "hexide-lite" or not owning_phase(chain, phase):
        return HookReply.not_applicable()
    if bead.status != "closed":
        return HookReply.refused(Refusal(ErrorId.BEAD_NOT_CLOSED, bead=bead.id))
    inbox = reads.inbox(req.caller)
    if isinstance(inbox, ReadFailure):
        return failed(inbox)
    if inbox.unread or inbox.pending_ack:
        return HookReply.refused(Refusal(ErrorId.INBOX_NOT_CLEAR))
    return HookReply.pass_through()


def failed(error: ReadFailure) -> HookReply:
    return HookReply.refused(
        Refusal(ErrorId.CACHE_UNAVAILABLE, read=error.read, detail=error.detail)
    )


class CliReads:
    def command(self, name, *args):
        try:
            p = subprocess.run(args, capture_output=True, text=True, timeout=10)
            data = json.loads(p.stdout)
            if p.returncode:
                return ReadFailure(name, str(data.get("error", p.stderr)))
            return data
        except (OSError, subprocess.TimeoutExpired, ValueError, AttributeError) as e:
            return ReadFailure(name, str(e))

    def bead(self, bead_id):
        data = self.command("bead", "bd", "show", bead_id, "--json")
        if isinstance(data, ReadFailure):
            return (
                NotABead()
                if data.detail == "no issues found matching the provided IDs"
                else data
            )
        try:
            return Bead(data[0]["id"], data[0]["status"])
        except (IndexError, KeyError, TypeError) as e:
            return ReadFailure("bead", str(e))

    def phase_file(self, phase):
        try:
            data = tomllib.loads(
                (Path.cwd() / ".atm-bd" / f"phase-{phase}.toml").read_text()
            )
            return PhaseFile(data["root"], data["profile"])
        except (OSError, ValueError, KeyError, TypeError) as e:
            return ReadFailure("phase_file", str(e))

    def parent_chain(self, bead_id):
        chain, current = [bead_id], bead_id
        while True:
            data = self.command(
                "parent_chain", "bd", "dep", "tree", current, "--json", "-d", "2"
            )
            if isinstance(data, ReadFailure):
                return data
            try:
                matches = [
                    r
                    for r in data
                    if r.get("parent_id") == current
                    and r.get("edge_from_parent") == "parent-child"
                ]
                if not matches:
                    return chain
                if len(matches) != 1:
                    raise ValueError("ambiguous parent chain")
                current = matches[0]["id"]
                chain.append(current)
            except (KeyError, TypeError, AttributeError, ValueError) as e:
                return ReadFailure("parent_chain", str(e))

    def inbox(self, agent):
        data = self.command("inbox", "atm", "list", "--as", agent, "--json")
        if isinstance(data, ReadFailure):
            return data
        try:
            counts = data["bucket_counts"]
            return Inbox(counts["unread"], counts["pending_ack"])
        except (KeyError, TypeError) as e:
            return ReadFailure("inbox", str(e))


def main(reads=None):
    req = HookRequest.parse(sys.stdin.read())
    reply = (
        HookReply.refused(req)
        if isinstance(req, Refusal)
        else decide(req, reads or CliReads())
    )
    print(reply.to_json(Hook.TASK_CLOSE))


if __name__ == "__main__":
    main()
