"""Command-line entry point: `academy <command>`."""
from __future__ import annotations

import argparse
from datetime import date
import sys

from . import clock as clock_mod, rank, records, views, state as state_mod, timeutil, validate as validate_mod
from . import scoring
from .errors import AcademyError


def add_clock_args(p):
    p.add_argument("--now", help="inject the current time (YYYY-MM-DDTHH:MM), for tests")
    p.add_argument("--today", help="inject today's date (YYYY-MM-DD), for tests")


def cmd_validate(a):
    res = validate_mod.validate(a.repo)
    for w in res.warnings:
        print(f"warning: {w}")
    for e in res.errors:
        print(f"error: {e}")
    if res.ok:
        print(f"validate: OK ({len(res.warnings)} warning(s))")
        return 0
    print(f"validate: FAILED ({len(res.errors)} error(s))")
    return 1


def cmd_final(a):
    from . import gates
    st = state_mod.build(a.repo, _today(a))
    if a.final_command == "start":
        p = gates.start_final(a.repo, st, now=a.now)
        print(p.relative_to(a.repo_path).as_posix())
    elif a.final_command == "close":
        p = gates.close_final(a.repo, st, abandon=a.abandon)
        print(f"{p.relative_to(a.repo_path).as_posix()}: closed ({'abandoned' if a.abandon else 'passed'}); run `academy save` to stamp it")
    else:
        print(gates.render_final(gates.final_status(st)))
    return 0


def cmd_record_new(a):
    if a.final_loop:
        from . import gates
        gates.check_can_start_mock(state_mod.build(a.repo, _today(a)), a.final_loop, a.format, a.difficulty)
    p = records.new_record(a.repo, a.type, skill=a.skill, subtype=a.subtype, fmt=a.format,
                           model=a.model, now=a.now, final_loop=a.final_loop, difficulty=a.difficulty)
    print(p.relative_to(a.repo_path).as_posix())
    return 0


def _today(a):
    return timeutil.today(getattr(a, "today", None))


def cmd_scores(a):
    st = state_mod.build(a.repo, _today(a))
    cids = [a.competency] if a.competency else sorted(st.scores)
    if a.competency and a.competency not in st.scores:
        raise AcademyError(f"unknown competency '{a.competency}'")
    shown = 0
    for cid in cids:
        ind, ass = st.scores[cid]["independent"], st.scores[cid]["assisted"]
        if not a.competency and ind.score == 0 and ass.score == 0:
            continue
        shown += 1
        flag = " STALE" if st.stale.get(cid) else ""
        print(f"{cid}: independent {ind.score}, assisted {ass.score}{flag}")
        if a.competency:
            for name, sc in (("independent", ind), ("assisted", ass)):
                print(f"  {name}: score {sc.score}")
                print(f"    supporting: {', '.join(sc.supporting) or '-'}")
                print(f"    window:     {', '.join(sc.window) or '-'}")
                if sc.cap_item:
                    print(f"    cap:        {sc.cap_limit} from {sc.cap_item}")
                for lim in sc.limiting:
                    print(f"    limit:      {lim}")
            rev = st.reviews.get(cid)
            if rev:
                print(f"  review: due {rev.due.isoformat()} (last {rev.last_review.isoformat()}, "
                      f"{rev.interval(st.cfg['scheduling']['sr_ladder_days'])}-day interval)")
    if not a.competency:
        unassessed = sum(1 for c in st.scores if st.scores[c]["independent"].score == 0 and st.scores[c]["assisted"].score == 0)
        print(f"{shown} assessed, {unassessed} not assessed")
        for track, t in scoring.track_summary(st.scores, st.cat).items():
            print(f"  {track}: core min {t['min']}, mean {t['mean']}, unassessed {t['unassessed']}/{t['core']} ({t['family']})")
    return 0


def cmd_next(a):
    st = state_mod.build(a.repo, _today(a))
    cands = rank.recommend(st, a.n)
    if not cands:
        print("no candidates: nothing is due and no open competencies need work")
        return 0
    for n, c in enumerate(cands, 1):
        what = c.competency or "-"
        extra = ""
        if c.difficulty:
            extra = f" [{c.difficulty}, " + (f"{c.time_limit_min} min limit" if c.time_limit_min else "untimed") + "]"
        flag = "" if c.available else " (UNAVAILABLE)"
        print(f"{n}. {c.activity} {what}{extra}{flag} score {c.score:.1f}")
        for r in c.reasons:
            print(f"     - {r}")
        if c.note:
            print(f"     ! {c.note}")
    return 0


def cmd_rebuild(a):
    st = state_mod.build(a.repo, _today(a))
    changed = views.rebuild(st)
    print("rebuild: " + (f"updated {', '.join(changed)}" if changed else "views already up to date"))
    return 0


def cmd_gates(a):
    import json
    from . import gates
    st = state_mod.build(a.repo, _today(a))
    rep = gates.evaluate(st)
    print(json.dumps(gates.to_json(rep), indent=2) if a.json else gates.render(rep, st.today))
    return 0


def cmd_deltas(a):
    from . import gates
    st = state_mod.build(a.repo, _today(a))
    d = gates.track_deltas(st, date.fromisoformat(a.since) if a.since else None)
    if d["since"] is None:
        print("no completed monthly assessment yet: nothing to compare")
        return 0
    print(f"Track mean change since {d['since']}:")
    for t, v in d["tracks"].items():
        print(f"  {t}: {v['mean_before']:.2f} -> {v['mean_now']:.2f} ({v['delta']:+.2f})")
    return 0


def cmd_save(a):
    from . import gitops
    return gitops.save(a.repo_path, a.message, kind=a.kind, record=a.record, now=a.now, today=a.today)


def cmd_check(a):
    from . import checks
    return checks.check(a.repo_path, skip_pytest=a.skip_pytest)


def cmd_timer(a):
    act = a.timer_command
    if act == "start":
        t = clock_mod.timer_start(a.repo_path, a.minutes, a.label, a.now)
        print(f"timer started: '{t['label']}' {t['limit_min']} min" if t["limit_min"] is not None else f"timer started: '{t['label']}'")
    elif act == "status":
        t = clock_mod.timer_status(a.repo_path, a.now)
        if not t:
            print("no timer running")
        else:
            rem = "" if t["remaining_min"] is None else f", {t['remaining_min']} min remaining" if t["remaining_min"] >= 0 else f", EXPIRED {-t['remaining_min']} min ago"
            print(f"timer '{t['label']}': {t['elapsed_min']} min elapsed{rem}{' (paused)' if t['paused'] else ''}")
    elif act == "pause":
        clock_mod.timer_pause(a.repo_path, a.now)
        print("timer paused")
    elif act == "resume":
        clock_mod.timer_resume(a.repo_path, a.now)
        print("timer resumed")
    elif act == "stop":
        r = clock_mod.timer_stop(a.repo_path, a.now)
        print(f"timer stopped: '{r['label']}' {r['elapsed_min']} min of {r['limit_min']}; expired: {'yes' if r['expired'] else 'no'}")
    return 0


def cmd_session(a):
    if a.session_command == "start":
        s = clock_mod.session_start(a.repo_path, a.budget, a.now)
        print(f"session started at {s['started']} (budget {s['budget_min']} min)")
    else:
        r = clock_mod.session_end(a.repo_path, a.now)
        print(f"session ended: {r['minutes']} min of {r['budget_min']}")
    return 0


def cmd_tick(a):
    line = clock_mod.tick(a.repo_path, a.now)
    if line:
        print(line)
    return 0


def cmd_brief(a):
    from . import brief
    print(brief.brief(a.repo, _today(a)))
    return 0


def cmd_doctor(a):
    from . import doctor
    lines, rc = doctor.format_report(doctor.run(a.repo))
    print("\n".join(lines))
    return rc


def cmd_exercise(a):
    from . import exercises
    if a.exercise_command == "new":
        print(exercises.new_exercise(a.repo_path, a.track, a.variant_of, a.now))
    elif a.exercise_command == "verify":
        from . import verify
        rep = verify.verify(a.repo_path, a.id, a.now)
        print("\n".join(rep.lines()))
        print("verified: stamped verified_at" if rep.ok else "NOT verified: the exercise must not be presented")
        return 0 if rep.ok else 1
    elif a.exercise_command == "compromise":
        at = exercises.compromise(a.repo_path, a.id, a.reason, a.now)
        print(f"exercise {a.id} marked compromised at {at}; evidence after that moment must be 'repeat'")
    return 0


def cmd_test(a):
    from . import runner
    vis = runner.run_exercise_tests(a.repo_path, a.id, hidden=False)
    lines = runner.format_result("visible tests", vis)
    rc = 0 if vis.ok else 1
    if a.hidden:
        both = runner.run_exercise_tests(a.repo_path, a.id, hidden=True)
        lines = runner.format_result("visible + hidden tests", both)
        rc = 0 if both.ok else 1
    print("\n".join(lines))
    return rc


def cmd_unseal(a):
    from . import unseal
    print(unseal.unseal(a.repo_path, a.id, a.forfeit, a.now))
    return 0


def cmd_db(a):
    from . import db
    c = a.db_command
    if c == "up":
        print(db.up(a.repo_path))
    elif c == "down":
        print(db.down(a.repo_path))
    elif c == "status":
        st = db.status()
        print(f"PostgreSQL: {st}" + ("" if st == "up" else " (optional service; SQL-execution exercises are unavailable)"))
        return 0
    elif c == "reset":
        print(db.reset(a.repo_path, a.exercise))
    elif c == "psql":
        return db.psql(a.repo_path, a.exercise)
    return 0


COMMANDS = {}


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="academy", description="Backend Interview Academy helper CLI")
    p.add_argument("--repo", help=argparse.SUPPRESS)
    sub = p.add_subparsers(dest="command")

    v = sub.add_parser("validate", help="check schemas, references, caps and history")
    v.set_defaults(fn=cmd_validate)

    sc = sub.add_parser("scores", help="derived scores with evidence trails")
    sc.add_argument("--competency")
    add_clock_args(sc)
    sc.set_defaults(fn=cmd_scores)

    nx = sub.add_parser("next", help="ranked next activities with reasons")
    nx.add_argument("--n", type=int, default=5)
    add_clock_args(nx)
    nx.set_defaults(fn=cmd_next)

    rb = sub.add_parser("rebuild", help="regenerate the five progress views")
    add_clock_args(rb)
    rb.set_defaults(fn=cmd_rebuild)

    gt = sub.add_parser("gates", help="readiness gate report per track and criterion")
    gt.add_argument("--json", action="store_true")
    add_clock_args(gt)
    gt.set_defaults(fn=cmd_gates)
    fn = sub.add_parser("final", help="final readiness loop: status, start (refuses on unmet criteria), close")
    fn.add_argument("final_command", choices=["status", "start", "close"], nargs="?", default="status")
    fn.add_argument("--abandon", action="store_true", help="close the loop as abandoned")
    add_clock_args(fn)
    fn.set_defaults(fn=cmd_final)
    dl = sub.add_parser("deltas", help="per-track score change since a date (default: the last monthly assessment)")
    dl.add_argument("--since", help="YYYY-MM-DD")
    add_clock_args(dl)
    dl.set_defaults(fn=cmd_deltas)
    sv = sub.add_parser("save", help="stamp, validate, rebuild and commit academy state locally")
    sv.add_argument("message")
    sv.add_argument("--kind", default="checkpoint", help="checkpoint | close | ...")
    sv.add_argument("--record", help="record id for the commit message (default: from the checkpoint)")
    add_clock_args(sv)
    sv.set_defaults(fn=cmd_save)

    ck = sub.add_parser("check", help="pytest (tests/ only), validate, CLAUDE.md budget, skill descriptions")
    ck.add_argument("--skip-pytest", action="store_true")
    ck.set_defaults(fn=cmd_check)

    tm = sub.add_parser("timer", help="wall-clock timer kept in progress/clock.yaml")
    tsub = tm.add_subparsers(dest="timer_command")
    ts_ = tsub.add_parser("start")
    ts_.add_argument("--minutes", type=int, default=None)
    ts_.add_argument("--label")
    for name in ("status", "pause", "resume", "stop"):
        tsub.add_parser(name)
    for sp in tsub.choices.values():
        add_clock_args(sp)
    tm.set_defaults(fn=cmd_timer)

    se = sub.add_parser("session", help="session clock for the time budget")
    ssub = se.add_subparsers(dest="session_command")
    ss = ssub.add_parser("start")
    ss.add_argument("--budget", type=int)
    ssub.add_parser("end")
    for sp in ssub.choices.values():
        add_clock_args(sp)
    se.set_defaults(fn=cmd_session)

    tk = sub.add_parser("tick", help="one line for the per-prompt hook while a timer or session is active")
    add_clock_args(tk)
    tk.set_defaults(fn=cmd_tick)

    br = sub.add_parser("brief", help="compact status for the session-start hook")
    add_clock_args(br)
    br.set_defaults(fn=cmd_brief)

    dr = sub.add_parser("doctor", help="environment and repository health")
    dr.set_defaults(fn=cmd_doctor)

    us = sub.add_parser("unseal", help="copy the reference and notes into review/ when allowed")
    us.add_argument("id")
    us.add_argument("--forfeit", action="store_true", help="unseal early; cancels the pending retry, keeps the variant")
    add_clock_args(us)
    us.set_defaults(fn=cmd_unseal)

    ts = sub.add_parser("test", help="run an exercise's tests; prints only counts and failing test names")
    ts.add_argument("id")
    ts.add_argument("--hidden", action="store_true", help="also run the sealed tests (in a temporary copy)")
    ts.set_defaults(fn=cmd_test)

    dbp = sub.add_parser("db", help="optional PostgreSQL service for SQL exercises")
    dsub = dbp.add_subparsers(dest="db_command")
    for name in ("up", "down", "status"):
        dsub.add_parser(name)
    for name in ("reset", "psql"):
        sp = dsub.add_parser(name)
        sp.add_argument("exercise", nargs="?")
    dbp.set_defaults(fn=cmd_db)

    ex = sub.add_parser("exercise", help="exercise ids, folders, compromise marking")
    esub = ex.add_subparsers(dest="exercise_command")
    en = esub.add_parser("new", help="create an exercise id and its visible and sealed folders")
    en.add_argument("track")
    en.add_argument("--variant-of")
    ev_ = esub.add_parser("verify", help="check an exercise against its sealed material and stamp verified_at")
    ev_.add_argument("id")
    ec = esub.add_parser("compromise", help="mark an exercise as seen by the learner")
    ec.add_argument("id")
    ec.add_argument("--reason", required=True)
    for sp in esub.choices.values():
        add_clock_args(sp)
    ex.set_defaults(fn=cmd_exercise)

    rec = sub.add_parser("record", help="record operations")
    rsub = rec.add_subparsers(dest="record_command")
    rn = rsub.add_parser("new", help="create a record with its ID and start time")
    rn.add_argument("type")
    rn.add_argument("--skill")
    rn.add_argument("--subtype")
    rn.add_argument("--format", help="mock-interview format")
    rn.add_argument("--model")
    rn.add_argument("--difficulty", choices=["medium", "hard"], help="coding mock difficulty")
    rn.add_argument("--final-loop", help="link a mock to the in-progress final loop record")
    add_clock_args(rn)
    rn.set_defaults(fn=cmd_record_new)
    return p


def main(argv=None) -> int:
    from .repo import root
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        parser.print_help()
        return 0
    args.repo_path = root(args.repo)
    if not hasattr(args, "fn"):
        parser.parse_args([args.command, "--help"])
        return 0
    try:
        return args.fn(args)
    except AcademyError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
