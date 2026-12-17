"""Coverage and RQ1 estimates with the first-parent trees in place of the cached ones (run log, 2026-12-17).

Needs data/private/rq1/trees_first_parent/ (src/snapshot_commit_check.py refetch). Prints P2 fallback estimates
beside the published ones; writes nothing under data/private/rq1/.

    uv run python src/snapshot_commit_corrected.py
"""
import os
import shutil
import sys
import tempfile

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rq1_estimate import OUT, SLIM, WORKING_SET, build_per_repo, estimate, load_dataset_rows  # noqa: E402

if __name__ == "__main__":
    sample = pd.read_parquet(f"{OUT}/sample.parquet")
    ws = pd.read_parquet(WORKING_SET, columns=["repo", "p2_gao_only"]).rename(columns={"p2_gao_only": "p2_fallback"})
    sample = sample.merge(ws, on="repo", how="left", validate="one_to_one")
    ds = load_dataset_rows(sample.repo.tolist(), SLIM)
    with tempfile.TemporaryDirectory() as tmp:
        for f in os.listdir(f"{OUT}/trees"):
            shutil.copyfile(f"{OUT}/trees/{f}", f"{tmp}/{f}")
        swapped = os.listdir(f"{OUT}/trees_first_parent")
        for f in swapped:
            shutil.copyfile(f"{OUT}/trees_first_parent/{f}", f"{tmp}/{f}")
        per, _ = build_per_repo(sample, tmp, ds)
    new = estimate(per)
    old = pd.read_csv(f"{OUT}/estimates.csv")
    key = ["measure", "version"]
    fmt = lambda r: f"{r.estimate * 100:.1f} ({r.ci_low * 100:.1f} to {r.ci_high * 100:.1f})"  # noqa: E731
    a = old[old.domain == "P2 fallback"].set_index(key).apply(fmt, axis=1).rename("published")
    b = new[new.domain == "P2 fallback"].set_index(key).apply(fmt, axis=1).rename(f"first-parent trees ({len(swapped)} swapped)")
    pd.set_option("display.width", 250, "display.max_colwidth", 70)
    print(pd.concat([a, b], axis=1).to_string())
    print(f"\nrepositories available: {len(per):,}")
