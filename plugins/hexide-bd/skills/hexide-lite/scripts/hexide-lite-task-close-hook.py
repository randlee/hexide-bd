#!/usr/bin/env python3
"""Read-only hexide-lite task.close hook; types from atm-bd develop 3620154."""

import json
import subprocess
import sys
import tomllib
from collections import namedtuple
from pathlib import Path
from typing import Protocol
from atm_bd_types import ErrorId, Hook, HookReply, HookRequest, Refusal


Bead = namedtuple("Bead", "id status")
NotABead = namedtuple("NotABead", "")
ReadFailure = namedtuple("ReadFailure", "read detail")
PhaseFile = namedtuple("PhaseFile", "root profile")
Inbox = namedtuple("Inbox", "unread pending_ack")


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
    def read(self, name, fetch):
        try:
            return fetch()
        except Exception as e:
            return ReadFailure(name, str(e))

    def command(self, name, args, parse):
        def fetch():
            p = subprocess.run(args, capture_output=True, text=True, timeout=10)
            data = json.loads(p.stdout)
            if p.returncode:
                raise ValueError(data.get("error", p.stderr))
            return parse(data)

        return self.read(name, fetch)

    def bead(self, bead_id):
        data = self.command(
            "bead",
            ["bd", "show", bead_id, "--json"],
            lambda d: Bead(d[0]["id"], d[0]["status"]),
        )
        # bd 1.3.4 reports unknown IDs with "no issues found".
        if isinstance(data, ReadFailure) and "no issues found" in data.detail:
            return NotABead()
        return data

    def phase_file(self, phase):
        def fetch():
            data = tomllib.loads(
                (Path.cwd() / ".atm-bd" / f"phase-{phase}.toml").read_text()
            )
            return PhaseFile(data["root"], data["profile"])

        return self.read("phase_file", fetch)

    def parent_chain(self, bead_id):
        chain, current = [], bead_id
        while current:
            chain.append(current)
            args = ["bd", "show", current, "--json"]
            current = self.command("parent_chain", args, lambda d: d[0].get("parent"))
            if isinstance(current, ReadFailure):
                return current
        return chain

    def inbox(self, agent):
        def parse(data):
            counts = data["bucket_counts"]
            return Inbox(counts["unread"], counts["pending_ack"])

        return self.command("inbox", ["atm", "list", "--as", agent, "--json"], parse)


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
