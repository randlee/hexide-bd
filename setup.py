from pathlib import Path

from setuptools import setup
from setuptools.command.build_py import build_py


class VersionedSkills(build_py):
    def run(self):
        super().run()
        for package, name in (
            ("hexide_bd_lite", "hexide-bd-lite"),
            ("hexide_bd_swarm", "hexide-bd-swarm"),
        ):
            skill = Path(self.build_lib) / package / "assets/skills" / name / "SKILL.md"
            text = skill.read_text(encoding="utf-8")
            front, body = text[4:].split("\n---", 1)
            lines = [
                line for line in front.splitlines() if not line.startswith("version:")
            ]
            lines.append(f"version: {self.distribution.get_version()}")
            skill.write_text(
                "---\n" + "\n".join(lines) + "\n---" + body, encoding="utf-8"
            )


setup(cmdclass={"build_py": VersionedSkills})
