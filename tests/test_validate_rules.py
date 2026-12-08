import pytest

import helpers
from helpers import ev, write_record, write_exercise, mock, good_ratings
from academy import frontmatter, validate


def check(repo):
    return validate.validate(repo)


def has(res, *needles):
    return any(all(n in e for n in needles) for e in res.errors)


def test_baseline_repo_is_valid(repo):
    write_record(repo)
    r = check(repo)
    assert r.ok, r.errors


# ---- record structure
def test_missing_required_field(repo):
    write_record(repo, started="__drop__")
    assert has(check(repo), "missing required field 'started'")


@pytest.mark.parametrize("field,value", [("type", "bogus"), ("status", "weird")])
def test_enum_record(repo, field, value):
    write_record(repo, **{field: value})
    assert has(check(repo), field)


@pytest.mark.parametrize("field,value", [("activity", "x"), ("mode", "x"), ("novelty", "x"), ("outcome", "x"), ("difficulty", "x")])
def test_enum_evidence(repo, field, value):
    write_record(repo, evidence=[ev("2026-12-08-01", 1, **{field: value})])
    assert has(check(repo), field)


def test_bad_record_id(repo):
    write_record(repo, "2026-12-8-1", id="2026-12-8-1")
    assert has(check(repo), "must look like YYYY-MM-DD-NN")


def test_bad_evidence_id_format(repo):
    write_record(repo, evidence=[ev("2026-12-08-01", 1, id="oops")])
    assert has(check(repo), "must look like <record-id>.e<N>")


def test_evidence_id_must_belong_to_record(repo):
    write_record(repo, evidence=[ev("2026-12-09-01", 1)])
    assert has(check(repo), "does not belong to record")


def test_duplicate_evidence_ids_across_records(repo):
    write_record(repo, "2026-12-08-01")
    write_record(repo, "2026-12-09-01", evidence=[ev("2026-12-09-01", 1, id="2026-12-08-01.e1")])
    r = check(repo)
    assert has(r, "duplicate evidence id '2026-12-08-01.e1'")


def test_duplicate_record_id(repo):
    write_record(repo, "2026-12-08-01")
    write_record(repo, "2026-12-08-01", path=repo / "sessions" / "2026" / "copy.md")
    assert has(check(repo), "duplicate record id")


def test_duplicate_weakness_ids(repo):
    w = {"id": "2026-12-08-01.w1", "action": "opened", "competency": "py.basics", "description": "d",
         "evidence": ["2026-12-08-01.e1"]}
    write_record(repo, weaknesses=[w, dict(w)])
    assert has(check(repo), "duplicate weakness id")


def test_unknown_competency(repo):
    write_record(repo, evidence=[ev("2026-12-08-01", 1, competency="py.nope")])
    r = check(repo)
    assert has(r, "unknown competency 'py.nope'", "records" if False else "sessions/2026/2026-12-08-01.md")


def test_unknown_exercise(repo):
    write_record(repo, evidence=[ev("2026-12-08-01", 1, exercise="python/ex-2026-01-01-01", attempt=1)])
    assert has(check(repo), "unknown exercise")


def test_bad_level(repo):
    write_record(repo, evidence=[ev("2026-12-08-01", 1, level=7)])
    assert has(check(repo), "level must be an integer 1-5")


def test_unknown_dimension(repo):
    write_record(repo, evidence=[ev("2026-12-08-01", 1, dimensions={"vibes": 3})])
    assert has(check(repo), "unknown dimension")


def test_missing_at_on_closed_record(repo):
    e = ev("2026-12-08-01", 1)
    del e["at"]
    write_record(repo, evidence=[e])
    assert has(check(repo), "no 'at' timestamp")


def test_missing_at_ok_while_in_progress(repo):
    e = ev("2026-12-08-01", 1)
    del e["at"]
    write_record(repo, evidence=[e], status="in-progress", ended="__drop__")
    assert check(repo).ok


def test_closed_record_needs_ended(repo):
    write_record(repo, ended="__drop__")
    assert has(check(repo), "no 'ended'")


def test_schema_missing(repo):
    write_record(repo, schema="__drop__")
    assert has(check(repo), "unknown or missing schema version")


def test_schema_unknown_version(repo):
    write_record(repo, schema=99)
    assert has(check(repo), "unknown or missing schema version")


def test_malformed_front_matter_reports_file(repo):
    p = repo / "sessions" / "2026" / "bad.md"
    p.write_text("---\nid: [broken\n---\n")
    assert has(check(repo), "bad.md")


# ---- lists
def test_pending_format(repo):
    write_record(repo, status="interrupted", pending=[{"kind": "exercise"}])
    assert has(check(repo), "pending item needs")


def test_pending_unknown_competency(repo):
    write_record(repo, status="interrupted", pending=[{"competency": "py.nope", "kind": "exercise"}])
    assert has(check(repo), "pending item: unknown competency")


def test_abandoned_format(repo):
    write_record(repo, abandoned=[{"exercise": "python/x"}])
    assert has(check(repo), "abandoned item needs")


def test_correction_format_and_target(repo):
    write_record(repo, corrections=[{"supersedes": "2026-12-08-01.e99", "reason": "x"}])
    assert has(check(repo), "supersedes unknown evidence")
    write_record(repo, corrections=[{"supersedes": "2026-12-08-01.e1"}])
    assert has(check(repo), "each correction needs")


# ---- weaknesses
def test_weakness_resolved_needs_later_independent_pass(repo):
    rid = "2026-12-08-01"
    e1 = ev(rid, 1, outcome="fail", level=2)
    e2 = ev(rid, 2, at="2026-12-08T19:00", mode="guided", hints=1)
    ws = [{"id": f"{rid}.w1", "action": "opened", "competency": "py.basics", "description": "d", "evidence": [e1["id"]]},
          {"id": f"{rid}.w1", "action": "resolved", "competency": "py.basics", "description": "d", "evidence": [e2["id"]]}]
    write_record(repo, evidence=[e1, e2], weaknesses=ws)
    assert has(check(repo), "resolved without later independent passing evidence")


def test_weakness_resolved_ok(repo):
    rid = "2026-12-08-01"
    e1 = ev(rid, 1, outcome="fail", level=2)
    e2 = ev(rid, 2, at="2026-12-08T19:00")
    ws = [{"id": f"{rid}.w1", "action": "opened", "competency": "py.basics", "description": "d", "evidence": [e1["id"]]},
          {"id": f"{rid}.w1", "action": "resolved", "competency": "py.basics", "description": "d", "evidence": [e2["id"]]}]
    write_record(repo, evidence=[e1, e2], weaknesses=ws)
    assert check(repo).ok


def test_weakness_never_opened(repo):
    rid = "2026-12-08-01"
    ws = [{"id": f"{rid}.w9", "action": "reinforced", "competency": "py.basics", "description": "d", "evidence": [f"{rid}.e1"]}]
    write_record(repo, weaknesses=ws)
    assert has(check(repo), "never opened")


# ---- profile / checkpoint / resources
def test_profile_derived_values_rejected(repo):
    frontmatter.write(repo / "progress" / "profile.md", {"schema": 1, "availability": {}, "targets": {}, "start_date": "2026-01-01"})
    assert has(check(repo), "derived")


def test_profile_schema(repo):
    frontmatter.write(repo / "progress" / "profile.md", {"availability": {}})
    assert has(check(repo), "profile.md", "schema")


def test_checkpoint_active_needs_fields(repo):
    frontmatter.write(repo / "progress" / "checkpoint.md", {"schema": 1, "state": "active"})
    assert has(check(repo), "active checkpoint is missing")


def test_checkpoint_session_must_exist(repo):
    frontmatter.write(repo / "progress" / "checkpoint.md", {"schema": 1, "state": "active", "session": "2026-01-01-01", "skill": "practice", "resume": "r"})
    assert has(check(repo), "not an existing record")


def test_resource_entry_fields(repo):
    frontmatter.write(repo / "resources" / "python.md", {"schema": 1, "track": "python",
                      "entries": [{"title": "Docs", "url": "ftp://x", "type": "official-docs"}]})
    r = check(repo)
    assert has(r, "missing 'verified'") and has(r, "url must start with")


def test_resource_entry_ok(repo):
    frontmatter.write(repo / "resources" / "python.md", {"schema": 1, "track": "python",
                      "entries": [{"title": "Docs", "url": "https://example.org", "type": "official-docs", "verified": "2026-12-01"}]})
    assert check(repo).ok


# ---- catalog
def test_catalog_missing_track(repo):
    (repo / "curriculum" / "fintech.md").unlink()
    assert has(check(repo), "missing catalog file for track 'fintech'")


def test_catalog_prereq_missing(repo):
    c = helpers.read_catalog(repo, "python")["competencies"]
    c[1]["prereqs"] = ["py.ghost"]
    helpers.write_catalog(repo, "python", c)
    assert has(check(repo), "prerequisite 'py.ghost' does not exist")


def test_catalog_cycle(repo):
    c = helpers.read_catalog(repo, "python")["competencies"]
    c[0]["prereqs"] = ["py.extra"]
    helpers.write_catalog(repo, "python", c)
    assert has(check(repo), "prerequisite cycle")


def test_catalog_prereq_in_later_phase(repo):
    c = helpers.read_catalog(repo, "python")["competencies"]
    c[0]["prereqs"] = ["py.advanced"]
    helpers.write_catalog(repo, "python", c)
    assert has(check(repo), "later phase")


def test_catalog_phase_without_core(repo):
    c = helpers.read_catalog(repo, "python")["competencies"]
    c[2]["core"] = False
    helpers.write_catalog(repo, "python", c)
    assert has(check(repo), "phase 2 has no core competency")


def test_catalog_core_limit_tier_a(repo):
    c = helpers.read_catalog(repo, "backend")["competencies"]
    c += [{"id": f"be.c{i}", "title": "c", "core": True, "phase": 1, "prereqs": []} for i in range(5)]
    helpers.write_catalog(repo, "backend", c)
    assert has(check(repo), "exceeds the limit of 5")


def test_catalog_core_limit_tier_b(repo):
    c = helpers.read_catalog(repo, "leadership")["competencies"]
    c += [{"id": f"lead.c{i}", "title": "c", "core": True, "phase": 1, "prereqs": []} for i in range(3)]
    helpers.write_catalog(repo, "leadership", c)
    assert has(check(repo), "exceeds the limit of 3")


def test_catalog_id_prefix(repo):
    c = helpers.read_catalog(repo, "python")["competencies"]
    c[1]["id"] = "algo.misplaced"
    helpers.write_catalog(repo, "python", c)
    assert has(check(repo), "must look like 'py.<slug>'")


def test_catalog_schema_version(repo):
    d = helpers.read_catalog(repo, "python")
    d["schema"] = 7
    frontmatter.write(repo / "curriculum" / "python.md", d)
    assert has(check(repo), "python.md", "schema")


# ---- retirement (D5)
def test_retired_allowed_in_closed_record(repo):
    write_record(repo, evidence=[ev("2026-12-08-01", 1, competency="py.old")])
    assert check(repo).ok


def test_retired_rejected_in_in_progress_record(repo):
    write_record(repo, status="in-progress", ended="__drop__", evidence=[ev("2026-12-08-01", 1, competency="py.old")])
    assert has(check(repo), "retired")


def test_retired_rejected_in_new_unstamped_evidence(repo):
    e = ev("2026-12-08-01", 1, competency="py.old")
    del e["at"]
    write_record(repo, status="in-progress", ended="__drop__", evidence=[e])
    assert has(check(repo), "retired")


def test_deleted_referenced_id_fails(repo):
    write_record(repo, evidence=[ev("2026-12-08-01", 1, competency="py.extra")])
    c = [x for x in helpers.read_catalog(repo, "python")["competencies"] if x["id"] != "py.extra"]
    helpers.write_catalog(repo, "python", c)
    assert has(check(repo), "unknown competency 'py.extra'")


def test_retired_never_core(repo):
    c = helpers.read_catalog(repo, "python")["competencies"]
    c[3]["core"] = True
    helpers.write_catalog(repo, "python", c)
    assert has(check(repo), "retired competency is never core")


def test_replaced_by_cycle(repo):
    c = helpers.read_catalog(repo, "python")["competencies"]
    c[3]["replaced_by"] = "py.old2"
    c.append({"id": "py.old2", "title": "o2", "core": False, "phase": 1, "prereqs": [], "retired": True, "replaced_by": "py.old"})
    helpers.write_catalog(repo, "python", c)
    assert has(check(repo), "replaced_by cycle")


def test_replaced_by_ends_at_retired(repo):
    c = helpers.read_catalog(repo, "python")["competencies"]
    c.append({"id": "py.dead", "title": "d", "core": False, "phase": 1, "prereqs": [], "retired": True})
    c[3]["replaced_by"] = "py.dead"
    helpers.write_catalog(repo, "python", c)
    assert has(check(repo), "ends at a retired id")


def test_replaced_by_unknown(repo):
    c = helpers.read_catalog(repo, "python")["competencies"]
    c[3]["replaced_by"] = "py.zzz"
    helpers.write_catalog(repo, "python", c)
    assert has(check(repo), "replaced_by 'py.zzz' does not exist")


# ---- mocks (D11)
RID = "2026-12-08-02"


def test_mock_ratings_exact_dimensions(repo):
    r = good_ratings("coding")
    del r["testing"]
    r["extra"] = 3
    mock(repo, RID, "coding", r, "hire", difficulty="medium")
    assert has(check(repo), "exactly the coding dimensions")


def test_mock_verdict_must_match_ratings(repo):
    mock(repo, RID, "coding", good_ratings("coding", 2), "strong-hire", difficulty="medium")
    assert has(check(repo), "does not match ratings")


def test_mock_verdict_ok(repo):
    mock(repo, RID, "coding", good_ratings("coding", 4), "hire", difficulty="medium")
    assert check(repo).ok


def test_coding_mock_needs_difficulty(repo):
    mock(repo, RID, "coding", good_ratings("coding"), "hire")
    assert has(check(repo), "needs difficulty")


def test_noncoding_mock_difficulty_must_be_null(repo):
    mock(repo, RID, "pair", good_ratings("pair"), "hire", difficulty="hard")
    assert has(check(repo), "coding mocks only")


def test_unknown_mock_format(repo):
    mock(repo, RID, "karaoke", {}, "hire")
    assert has(check(repo), "mock format")


def test_mock_final_loop_must_exist(repo):
    mock(repo, RID, "pair", good_ratings("pair"), "hire", final_loop="2026-01-01-01")
    assert has(check(repo), "final_loop")


def test_agentic_ratings_capped_without_transcript(repo):
    xid = write_exercise(repo, "ai-assisted-coding", kind="agentic")
    mock(repo, RID, "agentic", good_ratings("agentic", 4), "hire", exercise=xid)
    assert has(check(repo), "capped at 2 without transcript.md")


def test_agentic_ratings_ok_with_transcript(repo):
    xid = write_exercise(repo, "ai-assisted-coding", kind="agentic")
    (repo / "exercises" / xid / "transcript.md").write_text("t")
    mock(repo, RID, "agentic", good_ratings("agentic", 4), "hire", exercise=xid)
    assert check(repo).ok


def test_agentic_low_ratings_ok_without_transcript(repo):
    xid = write_exercise(repo, "ai-assisted-coding", kind="agentic")
    mock(repo, RID, "agentic", good_ratings("agentic", 2), "no-hire", exercise=xid)
    assert check(repo).ok


# ---- final loop
def _loop(repo, mocks_specs, result="passed"):
    loop = "2026-12-01-01"
    write_record(repo, loop, type="assessment", subtype="final", result=result, evidence=[], started="2026-12-01T09:00", ended="2026-12-15T09:00")
    for i, (fmt, diff, v, rating) in enumerate(mocks_specs):
        mock(repo, f"2026-12-{2 + i:02d}-01", fmt, good_ratings(fmt, rating), v, difficulty=diff, final_loop=loop,
             started=f"2026-12-{2 + i:02d}T10:00", ended=f"2026-12-{2 + i:02d}T11:00")


FULL = [("coding", "medium", "hire", 4), ("coding", "hard", "lean-hire", 3), ("system-design", None, "hire", 4),
        ("practical", None, "hire", 4), ("pair", None, "hire", 4), ("agentic", None, "hire", 4), ("behavioral", None, "hire", 4)]


def test_final_passed_unsupported_rejected(repo):
    _loop(repo, FULL[:3])
    assert has(check(repo), "not supported by its mocks")


def test_final_passed_supported(repo):
    xid = write_exercise(repo, "ai-assisted-coding", kind="agentic")
    (repo / "exercises" / xid / "transcript.md").write_text("t")
    _loop(repo, FULL)
    for p in (repo / "assessments" / "mock-interviews").glob("*.md"):
        d, b = frontmatter.load(p)
        if d["format"] == "agentic":
            d["exercise"] = xid
            frontmatter.write(p, d, b)
    r = check(repo)
    assert r.ok, r.errors


def test_final_hard_coding_needs_lean_hire(repo):
    specs = [list(x) for x in FULL]
    specs[1] = ["coding", "hard", "no-hire", 2]
    _loop(repo, [tuple(x) for x in specs])
    assert has(check(repo), "coding-hard")


def test_final_completed_needs_result(repo):
    write_record(repo, "2026-12-01-01", type="assessment", subtype="final", evidence=[])
    assert has(check(repo), "result: passed|abandoned")


# ---- sealed
def test_missing_sealed_is_warning_only(repo):
    write_exercise(repo, sealed=False)
    r = check(repo)
    assert r.ok, r.errors
    assert any("unusable" in w for w in r.warnings)


def test_real_repository_resources_and_catalog_validate():
    from academy.repo import ROOT
    r = validate.validate(ROOT)
    assert r.ok, r.errors
    assert len(list((ROOT / "resources").glob("*.md"))) == 13       # index plus one file per track
