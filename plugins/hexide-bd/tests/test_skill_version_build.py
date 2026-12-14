"""The wheel stamps the profile version without changing the skill source."""

import shutil
import subprocess
import tomllib
import zipfile
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.parametrize("old_version", [None, "9.9.9"])
def test_wheel_stamps_skill_frontmatter(tmp_path, old_version):
    source = tmp_path / "source"
    source.mkdir()
    for name in ("pyproject.toml", "setup.py", "LICENSE"):
        shutil.copy2(ROOT / name, source / name)
    shutil.copytree(
        ROOT / "plugins/hexide-bd",
        source / "plugins/hexide-bd",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".sc-compose"),
    )
    skill = source / "plugins/hexide-bd/skills/hexide-bd-lite/SKILL.md"
    if old_version:
        skill.write_text(
            skill.read_text().replace(
                "name: hexide-bd-lite\n",
                f"name: hexide-bd-lite\nversion: {old_version}\n",
            )
        )
    before = skill.read_bytes()
    wheels = tmp_path / "wheels"
    subprocess.run(
        [
            "uv",
            "build",
            "--offline",
            "--no-build-isolation",
            "--wheel",
            "--out-dir",
            str(wheels),
            str(source),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    with zipfile.ZipFile(next(wheels.glob("hexide_bd-*.whl"))) as archive:
        content = archive.read(
            "hexide_bd/assets/skills/hexide-bd-lite/SKILL.md"
        ).decode()
    frontmatter = content.split("---", 2)[1]
    expected = tomllib.loads((source / "pyproject.toml").read_text())["project"][
        "version"
    ]
    assert yaml.safe_load(frontmatter)["version"] == expected
    assert frontmatter.count("version:") == 1
    assert skill.read_bytes() == before
