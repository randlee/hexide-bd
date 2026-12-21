"""Review mode per wave (Rand 15 and 21 Dec), checked with controlled plan.toml and beads."""

from types import SimpleNamespace

from hexide_test_support import load

modes = load("plan_modes")


def checks(tmp_path, waves, beads=()):
    plan = tmp_path / "docs" / "plans" / "phase-j"
    plan.mkdir(parents=True)
    if waves is not None:
        body = "".join(f'[[waves]]\nn = {n}\nmode = "{m}"\n\n' for n, m in waves)
        (plan / "plan.toml").write_text(body or 'phase = "j"\n')
    return SimpleNamespace(phase="j", repo=tmp_path, beads=list(beads))


def wave_end(n, mode, ident="run-phase-j.9.wave_end-hexide_wave_review_1"):
    return {
        "id": ident,
        "metadata": {
            "wave": str(n),
            "mode": mode,
            "wave_end_role": "hexide-wave-review",
        },
    }


GOOD = [(1, "aggressive"), (2, "aggressive"), (3, "normal"), (4, "conservative")]


def test_planned_modes_pass(tmp_path):
    assert (
        modes.check_review_modes(
            checks(
                tmp_path, GOOD, [wave_end(1, "aggressive"), wave_end(4, "conservative")]
            )
        )
        == []
    )


def test_no_plan_toml_is_not_applicable(tmp_path):
    c = SimpleNamespace(phase="j", repo=tmp_path, beads=[])
    assert modes.check_review_modes(c) == []


def test_plan_without_waves_is_skipped(tmp_path):
    assert modes.check_review_modes(checks(tmp_path, [])) == []


def test_missing_or_unknown_mode_is_refused(tmp_path):
    issues = modes.check_review_modes(
        checks(tmp_path, [(1, "aggressive"), (2, "strict")])
    )
    assert len(issues) == 1 and issues[0].startswith(
        "plan.toml: [[waves]] needs integer n and mode"
    )


def test_duplicate_wave_number_is_refused(tmp_path):
    issues = modes.check_review_modes(
        checks(tmp_path, [(1, "aggressive"), (1, "normal"), (2, "conservative")])
    )
    assert issues == ["plan.toml: wave 1 is listed twice"]


def test_aggressive_after_wave_two_is_refused(tmp_path):
    issues = modes.check_review_modes(
        checks(
            tmp_path,
            [(1, "aggressive"), (2, "normal"), (3, "aggressive"), (4, "conservative")],
        )
    )
    assert issues == [
        "plan.toml: wave 3 is aggressive; aggressive is for wave 1, and wave 2 only when 3+ waves are planned"
    ]


def test_aggressive_wave_two_needs_three_waves(tmp_path):
    issues = modes.check_review_modes(
        checks(tmp_path, [(1, "aggressive"), (2, "aggressive")])
    )
    assert any("wave 2 is aggressive" in i for i in issues)
    assert any("last planned wave 2 is aggressive" in i for i in issues)


def test_last_wave_must_be_conservative(tmp_path):
    issues = modes.check_review_modes(
        checks(tmp_path, [(1, "aggressive"), (2, "normal")])
    )
    assert issues == [
        "plan.toml: last planned wave 2 is normal; it must be conservative"
    ]


def test_wave_end_mode_must_match_plan(tmp_path):
    issues = modes.check_review_modes(
        checks(tmp_path, GOOD, [wave_end(3, "aggressive")])
    )
    assert issues == [
        "run-phase-j.9.wave_end-hexide_wave_review_1: wave-end mode aggressive but wave 3 is planned as normal"
    ]


def test_wave_beyond_plan_is_not_checked(tmp_path):
    assert (
        modes.check_review_modes(checks(tmp_path, GOOD, [wave_end(5, "aggressive")]))
        == []
    )


def test_profile_registers_the_check(tmp_path):
    import importlib

    profile = importlib.import_module("hexide_bd_tests")
    check = profile.PhaseProfile.plan_checks["review-modes"]
    assert list(profile.PhaseProfile.plan_checks) == ["review-modes"]
    assert check(checks(tmp_path, [(1, "normal")])) == modes.check_review_modes(
        checks(tmp_path / "b", [(1, "normal")])
    )
    assert check(checks(tmp_path / "c", [(1, "normal")])) != []
