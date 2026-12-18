"""Compile every prompt, skill and agent against the templates and hooks.

Each fenced `atm task assign|open|close` command must name a .j2 template that
`sc-compose validate --check-render --strict` accepts with the command's --vars. A
close whose template a hook reads must pass that hook's check. Free-text
messages (`--stdin`, an unfenced command with arguments) fail.
"""

import json
from hexide_test_support import load
from functools import lru_cache
import tempfile
import tomllib
import zipfile
import re
import shlex
import subprocess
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


@lru_cache(maxsize=None)
def command_source(path):
    text = path.read_text()
    if not path.name.endswith("-assignment.xml.j2"):
        return text
    data = yaml.safe_load(text.split("---", 2)[1])
    with tempfile.TemporaryDirectory() as directory:
        variables = Path(directory) / "vars.json"
        variables.write_text(json.dumps(data["metadata"]["examples"]["default"]))
        return subprocess.run(
            [
                "sc-compose",
                "render",
                "--strict",
                "--file",
                str(path),
                "--var-file",
                str(variables),
            ],
            capture_output=True,
            text=True,
            check=True,
        ).stdout


def commands():
    for path in SOURCES:
        for block in FENCE.findall(command_source(path)):
            for match in COMMAND.finditer(block):
                start = block.rfind("\n", 0, match.start()) + 1
                prefix = block[start : match.start()].strip()
                yield pytest.param(
                    path,
                    (prefix + " " if prefix else "") + match.group(0),
                    id=f"{path.name}:{match.group(1)}",
                )


def compose(template, values, tmp_path):
    var_file = tmp_path / "vars.json"
    var_file.write_text(json.dumps(values))
    cmd = [
        "sc-compose",
        "validate",
        "--file",
        str(template),
        "--var-file",
        str(var_file),
    ]
    out = subprocess.run(
        cmd + ["--check-render", "--strict", "--json"], capture_output=True, text=True
    )
    return json.loads(out.stdout)


def parse(command):
    args = shlex.split(JINJA.sub("x", command))
    name = args[args.index("--template") + 1]
    template = ROOT / "references" / Path(name).name
    value = args[args.index("--vars") + 1]
    return template, json.loads(args[2] if value == "-" else value)


def envelope(values):
    return {"request": {"message_source": {"Template": {"explicit_values": values}}}}


def runner(cmd, **_):
    if tuple(cmd[:2]) == ("bd", "show"):
        beads = [
            {
                "id": ident,
                "labels": ["stage:finding"],
                "dependencies": [{"type": "parent-child", "depends_on_id": "T"}],
            }
            for ident in cmd[2:-1]
        ]
        return SimpleNamespace(returncode=0, stdout=json.dumps(beads), stderr="")
    return SimpleNamespace(returncode=0, stdout="", stderr="")


def dev(values):
    return close.dev.verify_dev_evidence(
        load("hexide_models").DevClose.model_validate({"phase": "bo", **values}),
        ROOT,
        runner,
    )


HOOK_READS = {
    "dev-fixed.md.j2": dev,
    "dev-not-reproducible.md.j2": dev,
    "qa-close.md.j2": lambda v: close.qa.verify_qa_findings(
        SimpleNamespace(task_id="T"),
        load("hexide_models").QaClose.model_validate({"phase": "bo", **v}),
        {
            i: SimpleNamespace(id=i, labels=["stage:finding"], parent="T")
            for i in load("hexide_models")
            .QaClose.model_validate({"phase": "bo", **v})
            .ids()
        },
        "T",
    ),
}


def test_every_source_is_scanned():
    assert any(p.name == "dev-assignment.xml.j2" for p in SOURCES)
    assert len(list(commands())) >= 8


def test_assignment_closes_pass_vars_on_stdin():
    closes = [
        (path, line)
        for path in ROOT.glob("references/*-assignment.xml.j2")
        for line in command_source(path).splitlines()
        if "atm task close " in line and "--vars" in line
    ]
    assert closes
    for path, line in closes:
        assert "--vars -" in line, f"{path.name}: {line}"
        assert "printf " in line and " | atm task close " in line
        producer = line.split(" | atm task close ", 1)[0]
        output = subprocess.run(
            ["sh", "-c", producer], capture_output=True, text=True, check=True
        ).stdout
        assert json.loads(output) == parse(line)[1]


@pytest.mark.parametrize("path,command", commands())
def test_fenced_command_compiles(path, command, tmp_path):
    template, values = parse(command)
    result = compose(template, values, tmp_path)
    codes = [d["code"] for d in result["diagnostics"] if d["severity"] == "error"]
    assert result["payload"].get("valid"), f"{path.name}: {template.name} {codes}"
    check = HOOK_READS.get(template.name)
    if check:
        assert check(values) is None, f"{path.name}: hook refuses {values}"


def test_each_hook_template_is_used():
    used = {parse(p.values[1])[0].name for p in commands()}
    assert set(HOOK_READS) <= used


@pytest.mark.parametrize("path", SOURCES, ids=lambda p: p.name)
def test_no_free_text_message(path):
    text = path.read_text()
    assert "--stdin" not in text
    outside = FENCE.sub("", text)
    assert not INLINE.findall(outside), f"{path.name}: unfenced atm task command"


def test_installed_roles_toml_names_existing_files(staged_source, build_wheel):
    wheel = build_wheel(staged_source)
    names = set(zipfile.ZipFile(wheel).namelist())
    for package in ("hexide_bd", "hexide_bd_swarm"):
        roles = tomllib.loads(
            zipfile.Path(wheel, f"{package}/assets/roles.toml").read_text()
        )
        assert set(roles) == {"languages", "roles"} and roles["roles"]
        for role, path in roles["roles"].items():
            assert f"{package}/assets/{path}" in names, (package, role, path)


def test_registry_lists_every_agent_with_its_version():
    agents = yaml.safe_load((ROOT / "agents/registry.yaml").read_text())["agents"]
    listed = {entry["path"]: entry["version"] for entry in agents.values()}
    for path in sorted(ROOT.glob("agents/*.md")):
        version = re.search(r"^version: (\S+)$", path.read_text(), re.M).group(1)
        assert listed.get(f"agents/{path.name}") == version, path.name
    assert len(listed) == len(list(ROOT.glob("agents/*.md")))


def test_profile_version_matches_package_version():
    package = tomllib.loads((ROOT.parents[1] / "pyproject.toml").read_text())["project"]
    profile = tomllib.loads(
        (ROOT.parent / "hexide-bd-lite/assets/profile.toml").read_text()
    )
    assert profile["version"] == package["version"]


@pytest.mark.parametrize(
    "script",
    [
        ROOT / "skills/hexide-bd-lite/scripts" / name
        for name in ("cron.py", "bootstrap.py")
    ],
    ids=str,
)
def test_hook_script_declares_one_timeout(script):
    text = script.read_text()
    assert len(re.findall(r"^TIMEOUT_MS = \d+$", text, re.M)) == 1, script.name
