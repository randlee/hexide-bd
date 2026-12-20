"""Check the compile, lint and prior-phase reports required for release."""

import argparse
import json
from pathlib import Path

import yaml


def missing_reports(
    version: str, profiles: list[str], root: Path, phases: list[str]
) -> list[str]:
    missing = []
    reports = root / "site" / "reports" / f"v{version.removeprefix('v')}"
    for profile in profiles:
        directory = reports / profile
        compiler = directory / "compiler.json"
        try:
            model = json.loads(compiler.read_text(encoding="utf-8"))
        except FileNotFoundError:
            missing.append(f"{compiler}: compile report missing")
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            missing.append(f"{compiler}: invalid compile report: {error}")
        else:
            issues = model.get("issues") if isinstance(model, dict) else None
            if not isinstance(issues, list):
                missing.append(f"{compiler}: compile issues array missing or invalid")
            elif issues:
                missing.append(f"{compiler}: {len(issues)} compile issue(s)")
        lint = directory / "lint.txt"
        try:
            findings = lint.read_text(encoding="utf-8")
        except FileNotFoundError:
            missing.append(f"{lint}: lint report missing")
        except (OSError, UnicodeError) as error:
            missing.append(f"{lint}: invalid lint report: {error}")
        else:
            if findings.strip():
                missing.append(f"{lint}: lint findings present")
    for phase in phases:
        report = Path("hexide-bd-lite") / f"phase-{phase}" / "index.html"
        if not any(path.is_file() for path in reports.parent.glob(f"v*/{report}")):
            missing.append(f"{reports / report}: phase report missing")
    return missing


def required_phases(root: Path) -> list[str]:
    settings = root / ".sc/plan-anchor/settings.yaml"
    data = yaml.safe_load(settings.read_text(encoding="utf-8"))
    plan = Path(data["plan_dir"])
    name = plan.name
    if not (
        name.startswith("phase-")
        and len(name) == 7
        and name[-1] in "abcdefghijklmnopqrstuvwxyz"
    ):
        raise ValueError(f"{settings}: plan_dir must name the current lettered phase")
    if plan != Path("docs/plans") / name or not (root / plan).is_dir():
        raise ValueError(
            f"{settings}: plan_dir must be an existing phase plan under docs/plans"
        )
    current = name[-1]
    return sorted(
        path.name[-1]
        for path in (root / "docs/plans").glob("phase-?")
        if path.is_dir()
        and path.name[-1] in "bcdefghijklmnopqrstuvwxyz"
        and path.name[-1] < current
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", required=True)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    try:
        phases = required_phases(args.root)
        errors = missing_reports(
            args.version, ["hexide-bd-lite", "hexide-bd-swarm"], args.root, phases
        )
    except (OSError, KeyError, TypeError, ValueError, yaml.YAMLError) as error:
        print(error)
        return 1
    if errors:
        print("\n".join(errors))
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
