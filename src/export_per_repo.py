"""Per-repository measurements of the RQ1 sample with hashed repository identifiers, for results/ (committed).

    uv run python src/export_per_repo.py

Writes results/per_repo_hashed.csv: one row per available sampled repository with its stratum, weight and counts,
enough to recompute every P1 estimate in the paper and its bootstrap interval without fetching a tree. The
repository is identified by the SHA-256 of its lower-cased full name, so a holder of GitSkills can join the rows
to the dataset while the file lists no repository name. Design: docs/runlog.md, 2026-12-22 (night).
"""
import hashlib
import json

import pandas as pd

RQ1 = "data/private/rq1"
START = pd.Timestamp("2026-07-09T17:26:00Z")
KEEP = ["stratum", "stratum_n", "weight", "changed_in_window", "truncated", "throughout", "in_dataset", "missing_identical",
        "missing_content", "tree_files", "tree_dirs", "tree_names", "tree_mirrored", "tree_diverged",
        "ds_files", "ds_dirs", "ds_names", "ds_mirrored", "ds_diverged"]


def main() -> None:
    per = pd.read_csv(f"{RQ1}/per_repo.csv")
    out = per[KEEP].copy()
    out.insert(0, "repo_sha256", [hashlib.sha256(r.lower().encode()).hexdigest() for r in per.repo])
    days = []
    for r in per.repo:
        rec = json.load(open(f"{RQ1}/trees/{r.replace('/', '__')}.json"))
        days.append(int((START - pd.Timestamp(rec["date"])).total_seconds() // 86400))
    out["snapshot_commit_days_before_window"] = days
    out = out.sort_values("repo_sha256").reset_index(drop=True)
    out.to_csv("results/per_repo_hashed.csv", index=False)
    print(f"results/per_repo_hashed.csv: {len(out):,} repositories, {out.shape[1]} columns")


if __name__ == "__main__":
    main()
