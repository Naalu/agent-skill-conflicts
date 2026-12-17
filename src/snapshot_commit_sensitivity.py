"""Sensitivity of the coverage and RQ1 estimates to the snapshot commit (run log, 2026-12-17).

Recomputes the estimates without the repositories whose first-parent snapshot has different root skill files, and
also without those the check could not determine. Prints a table; writes nothing.

    uv run python src/snapshot_commit_sensitivity.py
"""
import json, os, sys, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rq1_estimate import estimate
per = pd.read_csv("data/private/rq1/per_repo.csv")
def kind(repo):
    r = json.load(open(f"data/private/rq1/first_parent/{repo.replace('/','__')}.json"))
    if r.get("status") != 200: return "gone"
    if "undetermined" in r or r.get("first_parent") is None: return "undet"
    if r["first_parent"] == r["cached"]: return "same"
    return "diff" if r["files_differ"] else "samefiles"
per["kind"] = per.repo.map(kind)
keep = ["file coverage","share of repositories complete","share of repositories with a mirrored name","share of mirrored names that are diverged","share of repositories with two or more agent directories","share of repositories with a mirrored name that have a diverged name"]
out = {}
for label, drop in (("published", []), ("a: without 26", ["diff"]), ("b: also without 41", ["diff","undet"])):
    p = per[~per.kind.isin(drop)].copy()
    p["weight"] = p.stratum_n / p.stratum.map(p.groupby("stratum").size())
    e = estimate(p.drop(columns="kind"), reps=1000)
    e = e[(e.domain=="P2 fallback") & e.measure.isin(keep)]
    out[label] = e.set_index(["measure","version"]).apply(lambda r: f"{r.estimate*100:.1f} ({r.ci_low*100:.1f} to {r.ci_high*100:.1f})", axis=1)
pd.set_option("display.width",250,"display.max_colwidth",70)
print(pd.DataFrame(out).to_string())
