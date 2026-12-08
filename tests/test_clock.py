import pytest

from academy import cli, clock, frontmatter, store
from academy.errors import AcademyError


def T(h, m):
    return f"2026-12-08T{h:02d}:{m:02d}"


def test_tick_silent_when_nothing_running(repo):
    assert clock.tick(repo, T(10, 0)) == ""


def test_timer_remaining_and_expiry(repo):
    clock.timer_start(repo, 35, "two-sum", T(10, 0))
    assert clock.timer_status(repo, T(10, 12))["remaining_min"] == 23.0
    assert "23 of 35 min left" in clock.tick(repo, T(10, 12))
    assert "EXPIRED 5 min ago" in clock.tick(repo, T(10, 40))
    r = clock.timer_stop(repo, T(10, 40))
    assert r["expired"] is True and r["elapsed_min"] == 40.0


def test_paused_time_is_excluded(repo):
    clock.timer_start(repo, 60, "assess", T(10, 0))
    clock.timer_pause(repo, T(10, 20))
    assert "PAUSED at 20 min" in clock.tick(repo, T(10, 50))
    clock.timer_resume(repo, T(11, 0))                      # 40 min of break
    assert clock.timer_status(repo, T(11, 10))["elapsed_min"] == 30.0
    r = clock.timer_stop(repo, T(11, 10))
    assert r["elapsed_min"] == 30.0 and r["expired"] is False


def test_timer_without_limit(repo):
    clock.timer_start(repo, None, "free", T(10, 0))
    assert "15 min elapsed" in clock.tick(repo, T(10, 15))


def test_timer_errors(repo):
    with pytest.raises(AcademyError):
        clock.timer_stop(repo, T(10, 0))
    clock.timer_start(repo, 10, None, T(10, 0))
    with pytest.raises(AcademyError):
        clock.timer_start(repo, 10, None, T(10, 1))
    with pytest.raises(AcademyError):
        clock.timer_resume(repo, T(10, 1))
    clock.timer_pause(repo, T(10, 2))
    with pytest.raises(AcademyError):
        clock.timer_pause(repo, T(10, 3))


def test_session_budget_and_wrap_up_prompt(repo):
    clock.session_start(repo, 120, T(18, 0))
    assert "session 47/120 min" in clock.tick(repo, T(18, 47))
    assert "budget reached" in clock.tick(repo, T(20, 5))
    r = clock.session_end(repo, T(20, 5))
    assert r["minutes"] == 125.0 and clock.tick(repo, T(20, 6)) == ""


def test_session_budget_defaults_from_config(repo):
    s = clock.session_start(repo, None, T(9, 0))
    assert s["budget_min"] == 120


def test_tick_combines_timer_and_session(repo):
    clock.session_start(repo, 90, T(9, 0))
    clock.timer_start(repo, 30, "x", T(9, 30))
    line = clock.tick(repo, T(9, 40))
    assert "timer 'x' 20 of 30 min left" in line and "session 40/90 min" in line and "\n" not in line


def test_timer_commands_never_touch_checkpoint(repo):
    cp = repo / "progress" / "checkpoint.md"
    frontmatter.write(cp, {"schema": 1, "state": "idle"})
    before = cp.read_bytes()
    clock.timer_start(repo, 10, None, T(10, 0))
    clock.timer_pause(repo, T(10, 2))
    clock.timer_resume(repo, T(10, 3))
    clock.timer_stop(repo, T(10, 5))
    clock.session_start(repo, 60, T(10, 0))
    clock.session_end(repo, T(10, 30))
    assert cp.read_bytes() == before
    assert (repo / "progress" / "clock.yaml").exists()


def test_clock_state_persists_in_clock_yaml(repo):
    clock.timer_start(repo, 25, "persist", T(10, 0))
    assert store.load_clock(repo)["timer"]["label"] == "persist"


def test_cli_roundtrip(repo, capsys):
    base = ["--repo", str(repo)]
    assert cli.main(base + ["tick", "--now", T(9, 0)]) == 0 and capsys.readouterr().out == ""
    cli.main(base + ["timer", "start", "--minutes", "20", "--label", "t", "--now", T(9, 0)])
    cli.main(base + ["tick", "--now", T(9, 5)])
    out = capsys.readouterr().out
    assert "timer 't' 15 of 20 min left" in out
    cli.main(base + ["timer", "stop", "--now", T(9, 25)])
    assert "expired: yes" in capsys.readouterr().out
