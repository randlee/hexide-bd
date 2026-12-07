"""Compile every prompt, skill and agent against the templates and hooks.

Each fenced `atm task assign|open|close` command must name an existing .j2
template and give --vars JSON holding the template's required_variables. A
close whose template a hook reads must pass that hook's check. Free-text
messages (`--stdin`, an unfenced command with arguments) fail.
"""

import json
import re
import shlex
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from test_hexide_close_dispatch import close

ROOT = Path(__file__).parents[1]
SOURCES = sorted(
    path
    for pattern in (
        "agents/*.md",
        "roles/*.md",
        "session/*",
        "references/*",
        "skills/**/*.md",
    )
    for path in ROOT.glob(pattern)
    if path.is_file() and path.suffix in (".md", ".j2", ".txt")
)
FENCE = re.compile(r"```[a-z]*\n(.*?)```", re.S)
COMMAND = re.compile(r"atm task (assign|open|close)\b[^\n`]*")
INLINE = re.compile(r"`atm task (?:assign|open|close) [^`]*(?:\{\{|<)[^`]*`")
JINJA = re.compile(r"\{\{.*?\}\}")


def commands():
    for path in SOURCES:
        for block in FENCE.findall(path.read_text()):
            for match in COMMAND.finditer(block):
                yield pytest.param(
                    path, match.group(0), id=f"{path.name}:{match.group(1)}"
                )


def frontmatter(path):
    return yaml.safe_load(path.read_text().split("---")[1])


def parse(command):
    args = shlex.split(JINJA.sub("x", command))
    template = ROOT / args[args.index("--template") + 1].removeprefix(
        "plugins/hexide-bd/"
    )
    return template, json.loads(args[args.index("--vars") + 1])


def envelope(values):
    return {"request": {"message_source": {"Template": {"explicit_values": values}}}}


def runner(cmd, **_):
    if tuple(cmd[:2]) == ("bd", "show"):
        bead = {
            "labels": ["stage:finding"],
            "dependencies": [{"type": "parent-child", "depends_on_id": "T"}],
        }
        return SimpleNamespace(returncode=0, stdout=json.dumps([bead]), stderr="")
    return SimpleNamespace(returncode=0, stdout="", stderr="")


HOOK_READS = {
    "dev-close": lambda v: close.dev.verify_dev_evidence(
        SimpleNamespace(task_id="T"), envelope(v), ROOT, runner
    ),
    "qa-close": lambda v: close.qa.verify_qa_findings(
        SimpleNamespace(task_id="T"), envelope(v), ROOT, runner
    ),
}


def test_every_source_is_scanned():
    assert any(p.name == "dev-assignment.xml.j2" for p in SOURCES)
    assert len(list(commands())) >= 8


@pytest.mark.parametrize("path,command", commands())
def test_fenced_command_compiles(path, command):
    template, values = parse(command)
    assert template.is_file(), f"{path.name}: no template {template}"
    meta = frontmatter(template)
    missing = set(meta.get("required_variables", [])) - set(values)
    assert not missing, f"{path.name}: vars miss {missing}"
    check = HOOK_READS.get((meta.get("metadata") or {}).get("type"))
    if check:
        assert check(values) is None, f"{path.name}: hook refuses {values}"


def test_each_hook_template_is_used():
    used = {
        frontmatter(parse(c)[0]).get("metadata", {}).get("type")
        for _, c in (p.values for p in commands())
    }
    assert set(HOOK_READS) <= used


@pytest.mark.parametrize("path", SOURCES, ids=lambda p: p.name)
def test_no_free_text_message(path):
    text = path.read_text()
    assert "--stdin" not in text
    outside = FENCE.sub("", text)
    assert not INLINE.findall(outside), f"{path.name}: unfenced atm task command"
