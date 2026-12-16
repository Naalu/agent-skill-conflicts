"""Repair: rebuild the SKILL.md rows GitSkills lacks for a repository from its git tree at the snapshot commit.

Implements docs/runlog.md, "Repair: validation on the cached trees: design" (2026-12-15).

    uv run python src/repair.py validate              offline, on the cached trees of the RQ1 sample
    export GITHUB_TOKEN=$(gh auth token)
    uv run python src/repair.py rows OWNER/REPO       live: two REST calls; prints the rows the dataset lacks

A row is (repository, path, file_sha) for every path whose file name is SKILL.md in any letter case; file_sha is the
git blob SHA, as in GitSkills. A missing row whose SHA the dataset already holds needs no download, because the
dataset stores one content per SHA; a new SHA is one blob download (git/blobs/<sha>). The repair cannot rebuild a
row's commit history (that needs the commits API per path) and does not expand trees the API truncates.

Inputs: data/private/rq1/per_repo.csv, data/private/rq1/trees/ (src/rq1_estimate.py, src/rq1_tree_sample.py),
data/interim/slim/*.parquet (every dataset row), data/interim/sha_size/ (every dataset SHA; src/size_test.py).
"""
import glob
import json
import os
import sys

import pandas as pd

RQ1 = "data/private/rq1"
SNAPSHOT_END = "2026-07-20T22:26:00Z"


def tree_rows(blobs: dict | None) -> set:
    """(path, sha) for every SKILL.md in a cached tree."""
    return {(p, s) for p, s in (blobs or {}).items()}


def dataset_rows(repos: set) -> pd.DataFrame:
    parts = [pd.read_parquet(f, columns=["repo_full_name", "path", "file_sha"]) for f in sorted(glob.glob("data/interim/slim/*.parquet"))]
    d = pd.concat(parts)
    return d[d.repo_full_name.isin(repos)]


def validate() -> None:
    per = pd.read_csv(f"{RQ1}/per_repo.csv", usecols=["repo", "stratum", "stratum_n", "p2_fallback"])
    per["weight"] = per.stratum_n / per.stratum.map(per.groupby("stratum").size())
    ds = dataset_rows(set(per.repo))
    by_repo = {r: set(zip(g.path, g.file_sha)) for r, g in ds.groupby("repo_full_name")}
    known = set(pd.concat(pd.read_parquet(f, columns=["file_sha"]) for f in sorted(glob.glob("data/interim/sha_size/*.parquet"))).file_sha)
    rows = []
    for r in per.itertuples():
        t = json.load(open(f"{RQ1}/trees/{r.repo.replace('/', '__')}.json"))
        tree = tree_rows(t.get("blobs"))
        have = by_repo.get(r.repo, set())
        tree_paths, have_paths = {p for p, _ in tree}, {p for p, _ in have}
        added = {(p, s) for p, s in tree if p not in have_paths}
        new = {s for _, s in added if s not in known}
        rows.append({"repo": r.repo, "weight": r.weight, "p2": r.p2_fallback, "truncated": bool(t.get("truncated")),
                     "ds_rows": len(have), "by_path": len(have_paths & tree_paths), "by_path_sha": len(have & tree),
                     "added": len(added), "added_known_sha": sum(s in known for _, s in added), "new_shas": len(new)})
    d = pd.DataFrame(rows)
    print(f"repositories: {len(d):,}; trees truncated by the API: {int(d.truncated.sum())}")
    for name, s in (("all sampled", d), ("project repositories (P2)", d[d.p2])):
        print(f"\n{name} ({len(s):,} repositories)")
        print(f"  dataset rows: {s.ds_rows.sum():,}; reproduced by path {s.by_path.sum():,} ({s.by_path.sum() / s.ds_rows.sum():.1%}); "
              f"by path and SHA {s.by_path_sha.sum():,} ({s.by_path_sha.sum() / s.ds_rows.sum():.1%})")
        print(f"  rows added: {s.added.sum():,}; SHA already in the dataset {s.added_known_sha.sum():,} "
              f"({s.added_known_sha.sum() / max(1, s.added.sum()):.1%}); blob downloads (new SHAs, summed per repository) {s.new_shas.sum():,}")
        w = s.weight
        print(f"  weighted, per repository: rows added {(w * s.added).sum() / w.sum():.2f}; blob downloads {(w * s.new_shas).sum() / w.sum():.2f}; "
              f"calls (2 + downloads) {2 + (w * s.new_shas).sum() / w.sum():.2f}; repositories needing no download {(w * (s.new_shas == 0)).sum() / w.sum():.1%}")


def rows(repo: str) -> None:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from rq1_tree_sample import tree_before
    token = os.environ.get("GITHUB_TOKEN") or sys.exit("set GITHUB_TOKEN first: export GITHUB_TOKEN=$(gh auth token)")
    t = tree_before(repo, SNAPSHOT_END, token)
    if not t or t["blobs"] is None:
        sys.exit(f"{repo}: no tree at the snapshot (deleted, private, or no commit before {SNAPSHOT_END})")
    have = {p for p in dataset_rows({repo}).path}
    print(f"# {repo} at {t['commit']} ({t['date']}); truncated: {t['truncated']}; dataset rows: {len(have)}")
    for p, s in sorted(tree_rows(t["blobs"])):
        if p not in have:
            print(f"{repo}\t{p}\t{s}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "validate":
        validate()
    elif cmd == "rows" and len(sys.argv) == 3:
        rows(sys.argv[2])
    else:
        sys.exit(__doc__)
