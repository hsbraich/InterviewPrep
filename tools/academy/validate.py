"""Schema and integrity validation for all academy state (design D3, D5, D6, D12)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import config as config_mod
from . import consts, frontmatter, store, verdict
from .errors import ParseError
from .repo import root as repo_root


@dataclass
class Result:
    errors: list = field(default_factory=list)
    warnings: list = field(default_factory=list)

    @property
    def ok(self):
        return not self.errors

    def err(self, where, msg):
        self.errors.append(f"{where}: {msg}")

    def warn(self, where, msg):
        self.warnings.append(f"{where}: {msg}")


def ts(v):
    """Normalize a timestamp value (YAML may parse seconds-precision values to datetime)."""
    if v is None:
        return None
    if hasattr(v, "isoformat"):
        return v.isoformat(timespec="minutes") if hasattr(v, "hour") else v.isoformat()
    return str(v)


def rel(repo, p):
    try:
        return Path(p).relative_to(repo).as_posix()
    except ValueError:
        return str(p)


# ---------------------------------------------------------------- catalog

def check_catalog(cat, cfg, res, repo):
    comps = cat.competencies
    limits = cfg["catalog"]["core_limits"]
    tier_a = set(cfg["catalog"]["tier_a"])
    tier_b = set(cfg["catalog"]["tier_b"])
    for track in consts.TRACKS:
        if track not in cat.tracks:
            res.err("curriculum", f"missing catalog file for track '{track}'")
    for track, data in cat.tracks.items():
        where = rel(repo, cat.paths[track])
        if data.get("schema") not in consts.KNOWN_SCHEMAS:
            res.err(where, f"unknown or missing schema version: {data.get('schema')!r}")
        if track not in consts.TRACK_PREFIX:
            res.err(where, f"unknown track '{track}'")
            continue
        if data.get("tier") not in ("A", "B"):
            res.err(where, "tier must be 'A' or 'B'")
        expected = "A" if track in tier_a else "B" if track in tier_b else None
        if expected and data.get("tier") != expected:
            res.err(where, f"tier should be {expected} per academy.yaml")
        core = 0
        if not (data.get("competencies") or []):
            res.err(where, "track has no competencies")
        for e in data.get("competencies") or []:
            cid = e.get("id", "<missing id>")
            for f in ("id", "title", "phase"):
                if f not in e:
                    res.err(where, f"competency {cid}: missing field '{f}'")
            if not consts.RE_COMPETENCY.match(str(cid)) or not str(cid).startswith(consts.TRACK_PREFIX[track] + "."):
                res.err(where, f"competency id '{cid}' must look like '{consts.TRACK_PREFIX[track]}.<slug>'")
            if not isinstance(e.get("phase"), int) or e.get("phase", 0) < 1:
                res.err(where, f"competency {cid}: phase must be an integer >= 1")
            if e.get("retired"):
                if e.get("core"):
                    res.err(where, f"competency {cid}: a retired competency is never core")
            elif e.get("core"):
                core += 1
        if core == 0 and (data.get("competencies") or []):
            res.err(where, f"track '{track}' has no core competency")
        limit = limits["tier_a"] if data.get("tier") == "A" else limits["tier_b"]
        if core > limit:
            res.err(where, f"{core} core competencies exceeds the limit of {limit} for tier {data.get('tier')}")
    # references
    for cid, e in comps.items():
        where = rel(repo, cat.paths[e["track"]])
        for p in e.get("prereqs") or []:
            if p not in comps:
                res.err(where, f"competency {cid}: prerequisite '{p}' does not exist")
            elif isinstance(e.get("phase"), int) and isinstance(comps[p].get("phase"), int) and comps[p]["phase"] > e["phase"]:
                res.err(where, f"competency {cid} (phase {e['phase']}): prerequisite '{p}' is in a later phase ({comps[p]['phase']})")
        if e.get("retired") and e.get("replaced_by") is not None:
            if e["replaced_by"] not in comps:
                res.err(where, f"competency {cid}: replaced_by '{e['replaced_by']}' does not exist")
    # prerequisite cycles
    state = {}

    def visit(n, stack):
        if state.get(n) == 2:
            return
        if state.get(n) == 1:
            res.err("curriculum", "prerequisite cycle: " + " -> ".join(stack[stack.index(n):] + [n]))
            return
        state[n] = 1
        for p in comps[n].get("prereqs") or []:
            if p in comps:
                visit(p, stack + [n])
        state[n] = 2

    for n in comps:
        visit(n, [])
    # replaced_by chains
    for cid, e in comps.items():
        if not e.get("retired"):
            continue
        seen, cur = {cid}, e.get("replaced_by")
        while cur is not None and cur in comps and comps[cur].get("retired"):
            if cur in seen:
                res.err("curriculum", f"replaced_by cycle involving '{cid}'")
                break
            seen.add(cur)
            cur = comps[cur].get("replaced_by")
        else:
            if cur is not None and cur in comps and comps[cur].get("retired"):
                res.err("curriculum", f"replaced_by chain from '{cid}' ends at a retired id")
        if cur is None and e.get("replaced_by") is not None and e["replaced_by"] in comps and comps[e["replaced_by"]].get("retired"):
            res.err("curriculum", f"replaced_by chain from '{cid}' ends at a retired id")
    # a core competency in every phase
    phases = {e["phase"] for e in comps.values() if isinstance(e.get("phase"), int)}
    for ph in range(1, (max(phases) if phases else 0) + 1):
        if not any(e.get("core") and not e.get("retired") and e.get("phase") == ph for e in comps.values()):
            res.err("curriculum", f"roadmap phase {ph} has no core competency")


# ---------------------------------------------------------------- resources

RESOURCE_TYPES = ["official-docs", "spec", "paper", "book", "article", "talk", "course"]


def check_resources(repo, res):
    d = repo / "resources"
    for f in sorted(d.glob("*.md")) if d.exists() else []:
        if f.name == "index.md":
            continue
        where = rel(repo, f)
        try:
            data, _ = frontmatter.load(f)
        except ParseError as e:
            res.err(where, str(e))
            continue
        if data.get("schema") not in consts.KNOWN_SCHEMAS:
            res.err(where, f"unknown or missing schema version: {data.get('schema')!r}")
        if data.get("track") != f.stem:
            res.err(where, f"'track' must be '{f.stem}'")
        for i, ent in enumerate(data.get("entries") or []):
            for fld in ("title", "url", "type", "verified"):
                if not ent.get(fld):
                    res.err(where, f"entry {i + 1}: missing '{fld}'")
            if ent.get("url") and not re.match(r"^https?://", str(ent["url"])):
                res.err(where, f"entry {i + 1}: url must start with http:// or https://")
            if ent.get("type") and ent["type"] not in RESOURCE_TYPES:
                res.err(where, f"entry {i + 1}: type '{ent['type']}' not in {RESOURCE_TYPES}")
            if ent.get("verified") and not re.match(r"^\d{4}-\d{2}-\d{2}$", ts(ent["verified"]) or ""):
                res.err(where, f"entry {i + 1}: 'verified' must be a date YYYY-MM-DD")


# ---------------------------------------------------------------- profile and checkpoint

DERIVED_PROFILE_KEYS = ["start_date", "mode", "readiness_status"]


def check_profile(repo, res):
    try:
        doc = store.load_profile(repo)
    except ParseError as e:
        res.err("progress/profile.md", str(e))
        return
    if doc is None:
        return
    where = "progress/profile.md"
    if doc.data.get("schema") not in consts.KNOWN_SCHEMAS:
        res.err(where, f"unknown or missing schema version: {doc.data.get('schema')!r}")
    for k in DERIVED_PROFILE_KEYS:
        if k in doc.data:
            res.err(where, f"'{k}' is derived from records and must not be stored in the profile")


CHECKPOINT_STATES = ["idle", "active"]


def check_checkpoint(repo, res, record_ids):
    try:
        doc = store.load_checkpoint(repo)
    except ParseError as e:
        res.err("progress/checkpoint.md", str(e))
        return
    if doc is None:
        return
    where = "progress/checkpoint.md"
    d = doc.data
    if d.get("schema") not in consts.KNOWN_SCHEMAS:
        res.err(where, f"unknown or missing schema version: {d.get('schema')!r}")
    if d.get("state") not in CHECKPOINT_STATES:
        res.err(where, f"state must be one of {CHECKPOINT_STATES}")
    if d.get("state") == "active":
        for f in ("session", "skill", "resume"):
            if not d.get(f):
                res.err(where, f"active checkpoint is missing '{f}'")
        if d.get("session") and d["session"] not in record_ids:
            res.err(where, f"session '{d['session']}' is not an existing record")
    for lst in ("completed", "pending"):
        if lst in d and not isinstance(d[lst], list):
            res.err(where, f"'{lst}' must be a list")


# ---------------------------------------------------------------- records

TOP_REQUIRED = ["schema", "id", "type", "skill", "status", "started", "objectives"]


def exercise_dir(repo, ref):
    """`<track>/<id>` -> exercises/<track>/<id>."""
    return repo / "exercises" / ref


def check_records(repo, cfg, cat, res, exercises, sealed_check=True):
    docs = []
    for f in store.record_files(repo):
        try:
            data, body = frontmatter.load(f)
        except ParseError as e:
            res.err(rel(repo, f), str(e))
            continue
        docs.append(store.Doc(f, data, body, "record"))

    rec_ids = {}
    ev_ids, wk_ids = {}, {}
    all_evidence = []          # (record doc, index, evidence)
    superseded = {}            # evidence id -> correcting record id
    weakness_events = {}       # weakness id -> list of (action, evidence ids, record id)

    # pass 1: structure and ids
    for doc in docs:
        d, where = doc.data, rel(repo, doc.path)
        if d.get("schema") not in consts.KNOWN_SCHEMAS:
            res.err(where, f"unknown or missing schema version: {d.get('schema')!r}")
            continue
        for f in TOP_REQUIRED:
            if f not in d:
                res.err(where, f"missing required field '{f}'")
        rid = d.get("id")
        if rid is not None:
            if not consts.RE_RECORD_ID.match(str(rid)):
                res.err(where, f"record id '{rid}' must look like YYYY-MM-DD-NN")
            if rid in rec_ids:
                res.err(where, f"duplicate record id '{rid}' (also in {rel(repo, rec_ids[rid].path)})")
            rec_ids[rid] = doc
        if d.get("type") not in consts.RECORD_TYPES:
            res.err(where, f"type must be one of {consts.RECORD_TYPES}")
        if d.get("status") not in consts.STATUSES:
            res.err(where, f"status must be one of {consts.STATUSES}")
        for f in ("started", "ended"):
            v = ts(d.get(f))
            if v is not None and not consts.RE_TIMESTAMP.match(v):
                res.err(where, f"'{f}' must look like YYYY-MM-DDTHH:MM, got {v!r}")
        if d.get("status") in consts.CLOSED_STATUSES and not d.get("ended"):
            res.err(where, "closed record has no 'ended' timestamp")
        if not isinstance(d.get("objectives", []), list):
            res.err(where, "'objectives' must be a list")
        for i, ev in enumerate(d.get("evidence") or []):
            if not isinstance(ev, dict):
                res.err(where, f"evidence entry {i + 1} must be a mapping")
                continue
            all_evidence.append((doc, i, ev))
            eid = ev.get("id")
            if not eid:
                res.err(where, f"evidence entry {i + 1} has no id")
                continue
            m = consts.RE_EVIDENCE_ID.match(str(eid))
            if not m:
                res.err(where, f"evidence id '{eid}' must look like <record-id>.e<N>")
            elif m.group(1) != rid:
                res.err(where, f"evidence id '{eid}' does not belong to record '{rid}'")
            if eid in ev_ids:
                res.err(where, f"duplicate evidence id '{eid}' (also in {ev_ids[eid]})")
            ev_ids[eid] = where
        for c in d.get("corrections") or []:
            if not isinstance(c, dict) or not c.get("supersedes") or not c.get("reason"):
                res.err(where, "each correction needs 'supersedes' and 'reason'")
            else:
                superseded[c["supersedes"]] = rid
        for w in d.get("weaknesses") or []:
            wid = w.get("id")
            if w.get("action") not in consts.WEAKNESS_ACTIONS:
                res.err(where, f"weakness {wid}: action must be one of {consts.WEAKNESS_ACTIONS}")
            if not consts.RE_WEAKNESS_ID.match(str(wid)):
                res.err(where, f"weakness id '{wid}' must look like <record-id>.w<N>")
            if w.get("action") == "opened":
                if wid in wk_ids:
                    res.err(where, f"duplicate weakness id '{wid}' (also in {wk_ids[wid]})")
                wk_ids[wid] = where
            weakness_events.setdefault(wid, []).append((w.get("action"), w.get("evidence") or [], rid, w))
        for p in d.get("pending") or []:
            if not isinstance(p, dict) or not p.get("competency") or not p.get("kind"):
                res.err(where, "each pending item needs 'competency' and 'kind' (and optionally 'exercise', 'note')")
        for a in d.get("abandoned") or []:
            if not isinstance(a, dict) or not a.get("exercise") or not a.get("reason"):
                res.err(where, "each abandoned item needs 'exercise' and 'reason'")

    ev_by_id = {ev["id"]: (doc, ev) for doc, _, ev in all_evidence if ev.get("id")}
    for sid in superseded:
        if sid not in ev_by_id:
            res.err("corrections", f"supersedes unknown evidence '{sid}'")

    for doc in docs:
        check_record_content(repo, cfg, cat, res, exercises, doc, ev_by_id, superseded, rec_ids)
    check_weaknesses(res, weakness_events, ev_by_id, wk_ids, repo, rec_ids)
    check_evidence_integrity(repo, res, all_evidence, superseded, exercises)
    check_final_loops(repo, cfg, res, docs)
    return docs, set(rec_ids)


def known_competency(cat, cid, doc_status, ev, res, where):
    if cid not in cat.competencies:
        res.err(where, f"evidence {ev.get('id')}: unknown competency '{cid}' (if it was removed from the catalog, "
                       f"restore it and retire it instead: retired: true, replaced_by: <id>)")
        return
    if cat.competencies[cid].get("retired"):
        new = doc_status == "in-progress" or not ev.get("at")
        if new:
            res.err(where, f"evidence {ev.get('id')}: competency '{cid}' is retired; use "
                           f"'{cat.competencies[cid].get('replaced_by')}' for new evidence")


def check_record_content(repo, cfg, cat, res, exercises, doc, ev_by_id, superseded, rec_ids):
    d, where = doc.data, rel(repo, doc.path)
    status = d.get("status")
    rtype = d.get("type")
    if d.get("schema") not in consts.KNOWN_SCHEMAS:
        return
    for ev in d.get("evidence") or []:
        if isinstance(ev, dict) and ev.get("id"):
            check_evidence_fields(repo, cfg, cat, res, exercises, where, status, ev)
    for p in d.get("pending") or []:
        if isinstance(p, dict) and p.get("competency") and p["competency"] not in cat.competencies:
            res.err(where, f"pending item: unknown competency '{p['competency']}'")
    for w in d.get("weaknesses") or []:
        if w.get("competency") and w["competency"] not in cat.competencies:
            res.err(where, f"weakness {w.get('id')}: unknown competency '{w['competency']}'")
        for e in w.get("evidence") or []:
            if e not in ev_by_id:
                res.err(where, f"weakness {w.get('id')}: unknown evidence '{e}'")
    if rtype == "assessment":
        sub = d.get("subtype")
        if sub not in consts.ASSESSMENT_SUBTYPES:
            res.err(where, f"assessment subtype must be one of {consts.ASSESSMENT_SUBTYPES}")
        if sub == "final" and status == "completed" and d.get("result") not in ("passed", "abandoned"):
            res.err(where, "a completed final assessment needs result: passed|abandoned")
    if rtype == "mock-interview":
        check_mock(repo, cfg, res, exercises, doc, rec_ids)


def check_evidence_fields(repo, cfg, cat, res, exercises, where, status, ev):
    eid = ev.get("id")
    for f in ("competency", "activity", "mode", "novelty", "difficulty", "outcome", "level"):
        if ev.get(f) is None and f != "difficulty":
            res.err(where, f"evidence {eid}: missing '{f}'")
    for f, enum in (("activity", consts.ACTIVITIES), ("mode", consts.MODES), ("novelty", consts.NOVELTIES),
                    ("difficulty", consts.DIFFICULTIES), ("outcome", consts.OUTCOMES)):
        if ev.get(f) is not None and ev[f] not in enum:
            res.err(where, f"evidence {eid}: {f} '{ev[f]}' must be one of {enum}")
    lvl = ev.get("level")
    if lvl is not None and (not isinstance(lvl, int) or isinstance(lvl, bool) or not 1 <= lvl <= 5):
        res.err(where, f"evidence {eid}: level must be an integer 1-5")
    hints = ev.get("hints", 0)
    if not isinstance(hints, int) or isinstance(hints, bool) or hints < 0:
        res.err(where, f"evidence {eid}: hints must be a non-negative integer")
    if "timed" in ev and not isinstance(ev["timed"], bool):
        res.err(where, f"evidence {eid}: timed must be true or false")
    at = ts(ev.get("at"))
    if at is None:
        if status != "in-progress":
            res.err(where, f"evidence {eid}: no 'at' timestamp (save stamps it)")
    elif not consts.RE_TIMESTAMP.match(at):
        res.err(where, f"evidence {eid}: 'at' must look like YYYY-MM-DDTHH:MM, got {at!r}")
    dims = ev.get("dimensions")
    if dims is not None:
        if not isinstance(dims, dict):
            res.err(where, f"evidence {eid}: dimensions must be a mapping")
        else:
            for k, v in dims.items():
                if k not in consts.DIMENSIONS:
                    res.err(where, f"evidence {eid}: unknown dimension '{k}'")
                elif v is not None and (not isinstance(v, int) or not 1 <= v <= 5):
                    res.err(where, f"evidence {eid}: dimension '{k}' must be 1-5 or null")
    if ev.get("competency") is not None:
        known_competency(cat, ev["competency"], status, ev, res, where)
    ref = ev.get("exercise")
    if ref:
        if ev.get("attempt") is None:
            res.err(where, f"evidence {eid}: 'attempt' is required with 'exercise'")
        elif not isinstance(ev["attempt"], int) or isinstance(ev["attempt"], bool) or ev["attempt"] < 1:
            res.err(where, f"evidence {eid}: attempt must be an integer >= 1")
        if ref not in exercises:
            res.err(where, f"evidence {eid}: unknown exercise '{ref}'")
    check_caps(res, where, ev)


def check_caps(res, where, ev):
    """D6 level caps."""
    eid, lvl = ev.get("id"), ev.get("level")
    if not isinstance(lvl, int) or isinstance(lvl, bool):
        return
    mode, outcome, act = ev.get("mode"), ev.get("outcome"), ev.get("activity")
    hints = ev.get("hints", 0) if isinstance(ev.get("hints", 0), int) else 0
    if mode == "independent" and hints != 0:
        res.err(where, f"evidence {eid}: independent evidence must have hints == 0 (a hint makes it guided)")
    if mode == "guided" and lvl > 3:
        res.err(where, f"evidence {eid}: guided evidence is capped at level 3, got {lvl}")
    if mode == "ai-assisted" and hints > 0 and lvl > 3:
        res.err(where, f"evidence {eid}: ai-assisted evidence with hints is capped at level 3, got {lvl}")
    if outcome == "fail" and lvl > 2:
        res.err(where, f"evidence {eid}: a failed outcome is capped at level 2, got {lvl}")
    if outcome == "partial" and lvl > 3:
        res.err(where, f"evidence {eid}: a partial outcome is capped at level 3, got {lvl}")
    if ev.get("novelty") == "repeat" and lvl > 3:
        res.err(where, f"evidence {eid}: repeat (already seen) evidence is capped at level 3, got {lvl}")
    if act == "lesson-check" and lvl > 2:
        res.err(where, f"evidence {eid}: lesson-check evidence is capped at level 2, got {lvl}")


def check_mock(repo, cfg, res, exercises, doc, rec_ids):
    d, where = doc.data, rel(repo, doc.path)
    fmt = d.get("format")
    if fmt not in consts.MOCK_FORMATS:
        res.err(where, f"mock format must be one of {consts.MOCK_FORMATS}")
        return
    diff = d.get("difficulty")
    if fmt == "coding" and diff not in ("medium", "hard"):
        res.err(where, "a coding mock needs difficulty: medium or hard")
    if fmt != "coding" and diff not in (None, "n/a"):
        res.err(where, "difficulty applies to coding mocks only (leave it null)")
    ratings = d.get("ratings")
    if d.get("status") in consts.CLOSED_STATUSES or ratings is not None:
        if not isinstance(ratings, dict):
            res.err(where, "mock record needs 'ratings'")
            return
        want = set(consts.MOCK_DIMENSIONS[fmt])
        if set(ratings) != want:
            missing, extra = sorted(want - set(ratings)), sorted(set(ratings) - want)
            res.err(where, f"ratings must hold exactly the {fmt} dimensions"
                           + (f"; missing {missing}" if missing else "") + (f"; unexpected {extra}" if extra else ""))
            return
        if any(not isinstance(v, int) or isinstance(v, bool) or not 1 <= v <= 5 for v in ratings.values()):
            res.err(where, "every rating must be an integer 1-5")
            return
        if d.get("verdict") not in consts.VERDICTS:
            res.err(where, f"verdict must be one of {consts.VERDICTS}")
        else:
            want_v = verdict.derive(fmt, ratings, cfg)
            if d["verdict"] != want_v:
                res.err(where, f"verdict '{d['verdict']}' does not match ratings (derived: '{want_v}')")
        if fmt == "agentic":
            capped = [k for k in consts.AGENTIC_TRANSCRIPT_DIMENSIONS if ratings[k] > 2]
            ref = d.get("exercise")
            has_t = bool(ref) and (exercise_dir(repo, ref) / "transcript.md").exists()
            if capped and not has_t:
                res.err(where, f"agentic ratings {capped} are capped at 2 without transcript.md in the exercise folder")
    fl = d.get("final_loop")
    if fl is not None and fl not in rec_ids:
        res.err(where, f"final_loop '{fl}' is not an existing record")


def check_weaknesses(res, events, ev_by_id, wk_ids, repo, rec_ids):
    for wid, evs in events.items():
        acts = [e[0] for e in evs]
        where = rel(repo, rec_ids[evs[0][2]].path) if evs[0][2] in rec_ids else "weaknesses"
        if wid not in wk_ids:
            res.err(where, f"weakness '{wid}' is reinforced or resolved but was never opened")
            continue
        last_support = None
        for action, eids, rid, w in evs:
            ats = [ts(ev_by_id[e][1].get("at")) for e in eids if e in ev_by_id and ev_by_id[e][1].get("at")]
            if action in ("opened", "reinforced"):
                if ats:
                    last_support = max([a for a in ats] + ([last_support] if last_support else []))
            elif action == "resolved":
                good = [e for e in eids if e in ev_by_id
                        and ev_by_id[e][1].get("outcome") == "pass" and ev_by_id[e][1].get("mode") == "independent"
                        and (last_support is None or not ev_by_id[e][1].get("at") or ts(ev_by_id[e][1]["at"]) > last_support)]
                if not good:
                    res.err(where, f"weakness '{wid}' resolved without later independent passing evidence")


def check_evidence_integrity(repo, res, all_evidence, superseded, exercises):
    live = [(d, i, ev) for d, i, ev in all_evidence if ev.get("id") not in superseded]
    live.sort(key=lambda t: (ts(t[2].get("at")) or "9999", str(t[0].data.get("id")), t[1]))
    seen_triples = {}
    for doc, _, ev in live:
        ref = ev.get("exercise")
        if not ref:
            continue
        where = rel(repo, doc.path)
        eid, att = ev.get("id"), ev.get("attempt")
        key = (ref, att, ev.get("competency"))
        if key in seen_triples:
            res.err(where, f"evidence {eid} duplicates {seen_triples[key]} (same exercise, attempt and competency)")
        else:
            seen_triples[key] = eid
        if ev.get("novelty") == "unseen" and att != 1:
            res.err(where, f"evidence {eid}: 'unseen' is allowed only on attempt 1, this is attempt {att}")
        ex = exercises.get(ref)
        if ex is None:
            continue
        if not ex.data.get("verified_at"):
            res.err(where, f"evidence {eid}: exercise '{ref}' has no 'verified_at' (run academy exercise verify)")
        ca = ts(ex.data.get("compromised_at"))
        at = ts(ev.get("at"))
        if ex.data.get("compromised") and ca and at and at > ca and ev.get("novelty") != "repeat":
            res.err(where, f"evidence {eid}: exercise '{ref}' was compromised at {ca}; evidence after that must be 'repeat'")
        if (ex.data.get("kind") == "agentic" and ev.get("mode") == "ai-assisted"
                and isinstance(ev.get("level"), int) and ev["level"] > 1
                and not (ex.path.parent / "transcript.md").exists()):
            res.err(where, f"evidence {eid}: ai-assisted evidence on agentic exercise '{ref}' is capped at level 1 "
                           f"without transcript.md")


def check_final_loops(repo, cfg, res, docs):
    mocks = [d for d in docs if d.data.get("type") == "mock-interview"]
    for doc in docs:
        d = doc.data
        if d.get("type") == "assessment" and d.get("subtype") == "final" and d.get("result") == "passed":
            linked = [m.data for m in mocks if m.data.get("final_loop") == d.get("id")]
            probs = verdict.loop_problems(d.get("id"), ts(d.get("started")), linked, cfg)
            if probs:
                res.err(rel(repo, doc.path), "result 'passed' is not supported by its mocks: " + "; ".join(probs))


# ---------------------------------------------------------------- exercises (basic; extended with the exercise format)

def check_exercises(repo, cfg, res, exercises, cat):
    try:
        from . import exercises as exmod
    except ImportError:
        exmod = None
    for ref, doc in exercises.items():
        where = rel(repo, doc.path)
        d = doc.data
        if d.get("schema") not in consts.KNOWN_SCHEMAS:
            res.err(where, f"unknown or missing schema version: {d.get('schema')!r}")
        if exmod:
            exmod.check_readme(repo, cfg, cat, res, ref, doc)
        sealed = repo / ".sealed" / str(d.get("id", doc.path.parent.name))
        if not sealed.exists():
            res.warn(where, f"exercise is unusable: .sealed/{d.get('id', doc.path.parent.name)}/ is missing")


# ---------------------------------------------------------------- entry points

def validate(repo=None, cfg=None) -> Result:
    repo = repo_root(repo)
    res = Result()
    try:
        cfg = cfg or config_mod.load(repo)
    except ParseError as e:
        res.err("academy.yaml", str(e))
        return res
    try:
        cat = store.load_catalog(repo)
    except ParseError as e:
        res.err("curriculum", str(e))
        return res
    check_catalog(cat, cfg, res, repo)
    try:
        exercises = store.load_exercises(repo)
    except ParseError as e:
        res.err("exercises", str(e))
        exercises = {}
    check_exercises(repo, cfg, res, exercises, cat)
    check_resources(repo, res)
    check_profile(repo, res)
    docs, rec_ids = check_records(repo, cfg, cat, res, exercises)
    check_checkpoint(repo, res, rec_ids)
    from . import history
    history.check(repo, res)
    return res
