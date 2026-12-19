import importlib.util
import json
from pathlib import Path
import pytest

REFERENCES = Path(__file__).resolve().parents[1] / "plugins/hexide-bd/references"


@pytest.fixture
def renderer(monkeypatch):
    monkeypatch.syspath_prepend(str(REFERENCES))
    spec = importlib.util.spec_from_file_location(
        "renderer", REFERENCES / "hexide-report-render.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    pages = []

    def run(args, **kwargs):
        data = json.loads(Path(args[args.index("--var-file") + 1]).read_text())
        if "rows" in data:
            pages.append(data)
        Path(args[args.index("--output") + 1]).write_text("controlled render")

    monkeypatch.setattr(module.subprocess, "run", run)
    return module, pages


def test_phase_summary_follows_output_directory(renderer, tmp_path, monkeypatch):
    module, pages = renderer
    ambient = tmp_path / "ambient"
    ambient.mkdir()
    output = tmp_path / "report"
    output.mkdir()
    (ambient / "phase.json").write_text('{"source":"wrong"}')
    (output / "phase.json").write_text('{"source":"right"}')
    monkeypatch.chdir(ambient)
    module.main([str(output / "index.html"), "title"])
    assert pages[0]["phase"] == {"source": "right"}


def test_missing_phase_summary_is_an_error(renderer, tmp_path, monkeypatch):
    module, _ = renderer
    monkeypatch.chdir(tmp_path)
    with pytest.raises(FileNotFoundError):
        module.main([str(tmp_path / "index.html"), "title"])


@pytest.mark.parametrize(
    "value,expected",
    [
        ("", "open"),
        (None, "open"),
        ("fixed::\tsha", "fixed"),
        (" declined reason", "declined"),
    ],
)
def test_outcome_matches_collector(renderer, tmp_path, value, expected):
    module, pages = renderer
    report = {
        "reviewer": "qa",
        "findings": [{"outcome": value}],
        "crates": [],
        "net_line_delta": 0,
    }
    source = tmp_path / "qa.json"
    source.write_text(json.dumps(report))
    module.main([str(tmp_path / "wave.html"), "title", str(source)])
    assert pages[0]["rows"][0]["outcome"] == {expected: 1}


def test_render_timeout_names_command(renderer, tmp_path, monkeypatch):
    import subprocess

    module, _ = renderer

    def timeout(args, **kwargs):
        assert kwargs["timeout"] == 1800
        raise subprocess.TimeoutExpired(args, kwargs["timeout"])

    monkeypatch.setattr(module.subprocess, "run", timeout)
    with pytest.raises(subprocess.TimeoutExpired, match="sc-compose"):
        module.main([str(tmp_path / "wave.html"), "title"])


def test_diagram_commands_are_bounded(tmp_path, monkeypatch):
    source = REFERENCES.parents[2] / "scripts/render_diagrams.py"
    spec = importlib.util.spec_from_file_location("render_diagrams", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(
        module, "__file__", str(tmp_path / "scripts/render_diagrams.py")
    )
    diagrams = tmp_path / "plugins/hexide-bd/diagrams"
    diagrams.mkdir(parents=True)
    (diagrams / "controlled.yaml").write_text("hook: controlled\n")
    calls = []

    def run(args, **kwargs):
        assert kwargs["timeout"] == 1800
        assert kwargs["cwd"] == diagrams
        calls.append(args)

    monkeypatch.setattr(module.subprocess, "run", run)
    assert module.main([]) == 0
    assert len(calls) == 4
    assert [args[0] for args in calls[:2]] == ["sc-compose", "sc-compose"]
    assert calls[2][1].endswith("sync-diagram-adrs.py")
    assert calls[3][1].endswith("sync-design-pages.py")


def test_wheel_excludes_diagram_tool_and_yaml_dependency(staged_source, build_wheel):
    import zipfile

    with zipfile.ZipFile(build_wheel(staged_source)) as wheel:
        assert not any(
            name.endswith("assets/diagrams/render.py") for name in wheel.namelist()
        )
        metadata = next(
            name for name in wheel.namelist() if name.endswith(".dist-info/METADATA")
        )
        assert "requires-dist: pyyaml" not in wheel.read(metadata).decode().lower()
