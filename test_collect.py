"""Offline tests for the scoring logic. Run: python -m pytest tools/adlc_agent"""
import os
import sys

import yaml

sys.path.insert(0, os.path.dirname(__file__))
import collect  # noqa: E402

CFG_PATH = os.path.join(os.path.dirname(__file__), "..", "..", ".github", "adlc-scorecard.yml")


def cfg():
    with open(CFG_PATH) as f:
        c = yaml.safe_load(f)
    c["early_career_logins"] = ["junior-dev"]
    return c


def pr(n, agent, merged=True, title="Change", hours=10, lines=100, human_commits=0,
       commits=2, high_risk=False, hotfix=False, reviews=None, approve_after_min=60):
    created = "2026-12-01T10:00:00Z"
    reviews = reviews if reviews is not None else [
        {"user": "senior-dev", "state": "APPROVED", "at": f"2026-12-01T{10 + approve_after_min // 60:02d}:{approve_after_min % 60:02d}:00Z"}]
    return {
        "repo": "acme/app", "number": n, "title": title, "author": "claude[bot]" if agent else "human",
        "is_agent": agent, "created_at": created, "first_commit_at": "2026-12-01T00:00:00Z",
        "merged_at": f"2026-12-01T{hours:02d}:00:00Z" if merged else None,
        "closed_at": "2026-12-01T20:00:00Z", "lines_changed": lines, "commit_count": commits,
        "human_commit_count": human_commits, "high_risk": high_risk, "hotfix": hotfix, "reviews": reviews,
    }


def test_levels_match_sheet_formula():
    assert collect.level(20, "lower", [168, 72, 24, 4]) == 4
    assert collect.level(2, "higher", [0.25, 1, 5, 15]) == 3
    assert collect.level(15, "lower", [30, 20, 10, 5]) == 3
    assert collect.level(None, "lower", [1, 2, 3, 4]) is None


def test_compute_and_score():
    c = cfg()
    records = [
        pr(1, agent=True, title="Add login", lines=600, approve_after_min=5),          # rubber-stamped
        pr(2, agent=True, human_commits=1, reviews=[
            {"user": "senior-dev", "state": "CHANGES_REQUESTED", "at": "2026-12-01T11:00:00Z"},
            {"user": "junior-dev", "state": "APPROVED", "at": "2026-12-01T12:00:00Z"}]),
        pr(3, agent=True, merged=False, reviews=[]),                                   # rejected
        pr(4, agent=False, high_risk=True),                                            # approved high-risk
        pr(5, agent=False, high_risk=True, reviews=[]),                                # unapproved high-risk
        pr(6, agent=False, title='Revert "Add login"'),                                # reverts agent PR 1
        pr(7, agent=False, hotfix=True),
    ]
    values, ctx = collect.compute(records, deploys=8, days=28, cfg=c)
    assert ctx["agent_prs"] == 3 and ctx["prs_merged"] == 6
    assert values["lead_time"] == 10.0
    assert values["deploy_frequency"] == 2.0
    assert values["change_failure_rate"] == 25.0          # (1 revert + 1 hotfix) / 8 deploys
    assert values["rework_rate"] == round(100 / 6, 1)
    assert values["agent_acceptance"] == round(100 / 3, 1)  # only PR 1 passed first time
    assert values["human_edits"] == round(100 / 6, 1)       # 1 human commit of 6
    assert values["agent_revert_rate"] == 50.0             # PR 1 of 2 merged agent PRs
    assert values["checkpoint_coverage"] == 50.0
    assert values["override_rate"] == round(200 / 3, 1)    # PR 2 changes requested, PR 3 closed
    assert values["rubber_stamp_rate"] == 100.0
    assert values["early_career_pairing"] == 50.0

    rows, overall, by_dim = collect.score(values, c)
    assert len(rows) == 21
    assert overall is not None and 1 <= overall <= 5
    assert by_dim["Human steering"]["scored"] == 3
    flags = collect.checks(rows)
    assert any("High override rate" in f for f in flags)
    md = collect.render_markdown(["acme/app"], collect.ts("2026-11-03T00:00:00Z"),
                                 collect.ts("2026-12-01T00:00:00Z"), rows, overall, by_dim, ctx, flags, None)
    assert "ADLC Scorecard" in md and "Measures!C2:C22" in md


def test_empty_window_does_not_crash():
    c = cfg()
    values, ctx = collect.compute([], deploys=0, days=28, cfg=c)
    rows, overall, by_dim = collect.score(values, c)
    assert overall is None
    assert collect.checks(rows) == []
