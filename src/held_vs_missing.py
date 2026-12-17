"""Do the root skill files GitSkills lacks differ from the ones it holds? (run log, 2026-12-17)

Weighted share missing, project repositories, by agent directory, mirroring, whether the content is in the dataset
under another repository, and the date of the repository's snapshot commit. Prints a table; writes nothing.

    uv run python src/held_vs_missing.py
"""
import json
import os
import sys
import warnings
from collections import defaultdict

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rq1_estimate import REPLICATES, ROOT_SKILL, SEED, SLIM, load_dataset_rows, replicate_indices, root_files  # noqa: E402

RQ1 = "data/private/rq1"
WINDOW_START = pd.Timestamp("2026-07-09T17:26:00Z")
TOP_DIRS = [".claude", ".agents", ".github", ".cursor", ".codex"]
warnings.filterwarnings("ignore", category=RuntimeWarning)


def files_table(per: pd.DataFrame) -> pd.DataFrame:
    ds = load_dataset_rows(per.repo.tolist())
    by_repo = {r: set(g.path) for r, g in ds.groupby("repo")}
    rows = []
    for row in per.itertuples():
        name = row.repo.replace("/", "__")
        if not os.path.exists(f"{RQ1}/sizes/{name}.json"):
            continue
        rec = json.load(open(f"{RQ1}/trees/{name}.json"))
        end, start = root_files(rec["blobs"]), rec.get("start")
        thr = {p: s for p, s in end.items() if p in root_files(start.get("blobs"))} if start else end
        sizes = json.load(open(f"{RQ1}/sizes/{name}.json"))["files"]
        dirs_of = defaultdict(set)
        for p in end:
            agent, folder = ROOT_SKILL.match(p).groups()
            dirs_of[folder.lower()].add(agent)
        age = (WINDOW_START - pd.Timestamp(rec["date"])).days
        when = "inside the window" if start else ("up to 30 days before" if age <= 30 else "31 to 90 days before" if age <= 90 else "more than 90 days before")
        have = by_repo.get(row.repo, set())
        for p, sha in thr.items():
            e = sizes.get(p)
            if not e or e[0] != sha or e[1] is None:
                continue
            agent, folder = ROOT_SKILL.match(p).groups()
            rows.append({"i": row.Index, "repo": row.repo, "sha": sha, "missing": p not in have,
                         "agent directory": agent if agent in TOP_DIRS else "other",
                         "name mirrored": "yes" if len(dirs_of[folder.lower()]) >= 2 else "no", "snapshot commit": when,
                         "size": int(e[1])})
    return pd.DataFrame(rows)


def elsewhere(f: pd.DataFrame) -> pd.Series:
    """True when the dataset holds the file's SHA under a repository other than the file's own."""
    import duckdb
    con = duckdb.connect()
    con.register("want", f[["sha"]].drop_duplicates())
    occ = con.execute(f"""SELECT file_sha AS sha, repo_full_name AS repo FROM read_parquet('{SLIM}')
                          WHERE file_sha IN (SELECT sha FROM want) GROUP BY 1, 2""").fetchdf()
    repos = occ.groupby("sha").repo.agg(set).to_dict()
    return pd.Series([bool(repos.get(s, set()) - {r}) for s, r in zip(f.sha, f.repo)], index=f.index)


if __name__ == "__main__":
    per = pd.read_csv(f"{RQ1}/per_repo.csv").reset_index(drop=True)
    w, idx, n = per.weight.to_numpy(float), replicate_indices(per, REPLICATES, SEED), len(per)
    mask = per.p2_fallback.to_numpy(bool)
    f = files_table(per)
    f["content in another dataset repository"] = np.where(elsewhere(f), "yes", "no")
    f = f[mask[f.i]]
    print(f"{len(f):,} root skill files present throughout, project repositories; share missing (95% interval)\n")
    for prop in ("agent directory", "name mirrored", "content in another dataset repository", "snapshot commit"):
        print(prop)
        for val, sub in sorted(f.groupby(prop), key=lambda kv: -len(kv[1])):
            num = np.bincount(sub.i, weights=sub.missing.astype(float), minlength=n)
            den = np.bincount(sub.i, minlength=n).astype(float)
            b = (w * num)[idx].sum(axis=1) / (w * den)[idx].sum(axis=1)
            lo, hi = np.nanpercentile(b, [2.5, 97.5])
            print(f"  {val:26s} files {len(sub):6,d}  repositories {sub.i.nunique():5,d}  missing {(w * num).sum() / (w * den).sum():.3f} ({lo:.3f} to {hi:.3f})")

    # follow-up (run log, 2026-12-17): the content split among missing files, and below the cap
    prof = pd.read_csv("data/interim/size_profile.csv").set_index("size").occurrences
    f["below"] = f["size"].map(prof).fillna(0) < 500
    yes = f["content in another dataset repository"] == "yes"

    def share(sel_num, sel_den, label):
        num = np.bincount(f.i[sel_num], minlength=n).astype(float)
        den = np.bincount(f.i[sel_den], minlength=n).astype(float)
        b = (w * num)[idx].sum(axis=1) / (w * den)[idx].sum(axis=1)
        lo, hi = np.nanpercentile(b, [2.5, 97.5])
        print(f"  {label:70s} {(w * num).sum() / (w * den).sum():.3f} ({lo:.3f} to {hi:.3f})  n={int(sel_den.sum()):,}")

    print("follow-up")
    share(f.missing & yes, f.missing, "of missing files: content in another dataset repository")
    share(~f.missing & yes, ~f.missing, "of held files: content in another dataset repository")
    share(f.missing & yes & f.below, yes & f.below, "below the cap, content elsewhere: missing")
    share(f.missing & ~yes & f.below, ~yes & f.below, "below the cap, content nowhere else: missing")
    nds = f["size"].map(prof).fillna(0)
    share(f.missing & (nds >= 900), f.missing, "of missing files: at sizes with 900 or more dataset files")
    share(f.missing & (nds >= 500), f.missing, "of missing files: at sizes with 500 or more dataset files")
