import shutil

import pytest

from academy import consts, frontmatter, records, validate
from academy.repo import ROOT
from helpers import ev

NOW = "2026-12-08T18:02"
TEMPLATES = ROOT / "templates"


def test_every_template_declares_schema_1():
    names = ["session", "maintenance", "assessment", "mock-interview", "profile", "checkpoint"]
    for n in names:
        data, _ = frontmatter.load(TEMPLATES / f"{n}.md")
        assert data["schema"] == 1, n


@pytest.mark.parametrize("name,rtype,extra", [
    ("session", "session", {}),
    ("maintenance", "maintenance", {}),
    ("assessment", "assessment", {"subtype": "weekly"}),
    ("mock-interview", "mock-interview", {"format": "pair"}),
])
def test_filled_template_validates(repo, name, rtype, extra):
    created = records.new_record(repo, rtype, subtype=extra.get("subtype"), fmt=extra.get("format"), now=NOW)
    new, _ = frontmatter.load(created)
    tmpl, body = frontmatter.load(TEMPLATES / f"{name}.md")
    # the generated record and the template must expose the same field set
    assert set(tmpl) - {"result", "mocks"} <= set(new) | {"result", "mocks"}, (set(tmpl) ^ set(new))
    # fill the template with sample values and validate it
    tmpl.update(id=new["id"], started=NOW, skill=new["skill"], **{k: v for k, v in extra.items()})
    tmpl["evidence"] = [ev(new["id"], 1)] if rtype != "mock-interview" else []
    if tmpl["type"] == "mock-interview":
        tmpl.update(status="completed", ratings={k: 4 for k in consts.MOCK_DIMENSIONS["pair"]}, verdict="hire")
    else:
        tmpl["status"] = "completed"
    for e in tmpl["evidence"]:
        del e["at"]
    created.unlink()
    frontmatter.write(created, tmpl, body)
    records.stamp_all(repo, now="2026-12-08T19:30")
    res = validate.validate(repo)
    assert res.ok, res.errors


def test_profile_and_checkpoint_templates_validate(repo):
    shutil.copy(TEMPLATES / "profile.md", repo / "progress" / "profile.md")
    shutil.copy(TEMPLATES / "checkpoint.md", repo / "progress" / "checkpoint.md")
    res = validate.validate(repo)
    assert res.ok, res.errors
