"""The wheel stamps the profile version without changing the skill source."""

import tomllib
import zipfile

import pytest
import yaml


@pytest.mark.parametrize("old_version", [None, "9.9.9"])
def test_wheel_stamps_skill_frontmatter(staged_source, build_wheel, old_version):
    source = staged_source
    skill = source / "plugins/hexide-bd/skills/hexide-bd-lite/SKILL.md"
    if old_version:
        skill.write_text(
            skill.read_text().replace(
                "name: hexide-bd-lite\n",
                f"name: hexide-bd-lite\nversion: {old_version}\n",
            )
        )
    before = skill.read_bytes()
    with zipfile.ZipFile(build_wheel(source)) as archive:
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
