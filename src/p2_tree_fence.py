"""Is the fallback P2 selected on the outcome? Rebuild its fence flag from the trees. (run log, 2026-12-22)

    uv run python src/p2_tree_fence.py          # coverage under a tree-based fence; prints; writes nothing
    uv run python src/p2_tree_fence.py follow   # other findings on P1 and the tree-based domain
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rq1_estimate import REPLICATES, SEED, WORKING_SET, replicate_indices  # noqa: E402

RQ1 = "data/private/rq1"
FENCE = json.load(open("data/interim/thresholds.json"))["tukey_fence"]


def tree_names(repo: str) -> int:
    """Distinct folder names holding a file named exactly SKILL.md in the snapshot tree."""
    rec = json.load(open(f"{RQ1}/trees/{repo.replace('/', '__')}.json"))
    return len({os.path.basename(os.path.dirname(p)).lower() for p in (rec.get("blobs") or {}) if os.path.basename(p) == "SKILL.md"})


def wquantile(x: np.ndarray, w: np.ndarray, q: float) -> float:
    o = np.argsort(x)
    return float(x[o][np.searchsorted(np.cumsum(w[o]) / w.sum(), q)])


if __name__ == "__main__" and len(sys.argv) == 1:
    per = pd.read_csv(f"{RQ1}/per_repo.csv").reset_index(drop=True)
    ws = pd.read_parquet(WORKING_SET, columns=["repo", "kw_gao", "over_fence", "n_names"])
    per = per.merge(ws, on="repo", how="left", validate="one_to_one")
    assert ((~(per.kw_gao | per.over_fence)) == per.p2_fallback).all(), "fallback P2 is not Gao keywords or fence"
    per["tree_n"] = [tree_names(r) for r in per.repo]
    w, idx = per.weight.to_numpy(float), replicate_indices(per, REPLICATES, SEED)
    q1, q3 = wquantile(per.tree_n.to_numpy(float), w, 0.25), wquantile(per.tree_n.to_numpy(float), w, 0.75)
    fence_b = q3 + 1.5 * (q3 - q1)
    print(f"dataset name count: fence {FENCE:g}; tree name count over P1 (weighted): Q1 {q1:g}, Q3 {q3:g}, fence {fence_b:g}")
    print(f"sampled repositories where the tree count exceeds the dataset count: {(per.tree_n > per.n_names).sum():,} of {len(per):,}\n")
    domains = {"published P2 (dataset fence)": per.p2_fallback.to_numpy(bool),
               f"(a) tree count, fence {FENCE:g}": (~per.kw_gao & (per.tree_n <= FENCE)).to_numpy(bool),
               f"(b) tree count, fence {fence_b:g}": (~per.kw_gao & (per.tree_n <= fence_b)).to_numpy(bool)}
    pub = domains["published P2 (dataset fence)"]
    for name, m in domains.items():
        mf = m.astype(float)
        out = []
        for num, den in ((per.in_dataset, per.throughout), ((per.in_dataset == per.throughout) & (per.throughout > 0), per.throughout > 0)):
            n_, d_ = (w * mf * num.to_numpy(float)), (w * mf * den.to_numpy(float))
            b = n_[idx].sum(axis=1) / d_[idx].sum(axis=1)
            out.append(f"{n_.sum() / d_.sum():.3f} ({np.percentile(b, 2.5):.3f} to {np.percentile(b, 97.5):.3f})")
        print(f"{name:34s} sampled {int(m.sum()):5,d}  weighted {int((w * mf).sum()):7,d}  left P2 {int((pub & ~m).sum()):4d}  joined {int((~pub & m).sum()):4d}")
        print(f"{'':34s} file coverage {out[0]}; repositories complete {out[1]}")


def follow() -> None:
    """Which other findings depend on the domain? (run log, 2026-12-22, follow-up)"""
    from held_vs_missing import elsewhere, files_table
    per = pd.read_csv(f"{RQ1}/per_repo.csv").reset_index(drop=True)
    ws = pd.read_parquet(WORKING_SET, columns=["repo", "kw_gao"])
    per = per.merge(ws, on="repo", how="left", validate="one_to_one")
    per["tree_n"] = [tree_names(r) for r in per.repo]
    w, idx, n = per.weight.to_numpy(float), replicate_indices(per, REPLICATES, SEED), len(per)
    q1, q3 = wquantile(per.tree_n.to_numpy(float), w, 0.25), wquantile(per.tree_n.to_numpy(float), w, 0.75)
    domains = {"published P2": per.p2_fallback.to_numpy(bool), "P1": np.ones(n, bool),
               "(b) tree fence": (~per.kw_gao & (per.tree_n <= q3 + 1.5 * (q3 - q1))).to_numpy(bool)}
    f = files_table(per)
    f["else"] = elsewhere(f).to_numpy()
    nds = f["size"].map(pd.read_csv("data/interim/size_profile.csv").set_index("size").occurrences).fillna(0)

    def est(num, den):
        num, den = np.asarray(num, float), np.asarray(den, float)
        b = (w * num)[idx].sum(axis=1) / (w * den)[idx].sum(axis=1)
        return f"{(w * num).sum() / (w * den).sum():.3f} ({np.nanpercentile(b, 2.5):.3f} to {np.nanpercentile(b, 97.5):.3f})"

    def fshare(sel_num, sel_den):
        return est(np.bincount(f.i[sel_num], minlength=n).astype(float), np.bincount(f.i[sel_den], minlength=n).astype(float))

    for name, m in domains.items():
        d = pd.Series(m[f.i.to_numpy()], index=f.index)
        mf = m.astype(float)
        print(f"\n{name}: {int(d.sum()):,} files")
        print("  missing, content held elsewhere      ", fshare(d & f.missing & f["else"], d & f["else"]))
        print("  missing, content not held elsewhere  ", fshare(d & f.missing & ~f["else"], d & ~f["else"]))
        print("  of missing: content held elsewhere   ", fshare(d & f.missing & f["else"], d & f.missing))
        print("  of missing: at sizes with 900 or more", fshare(d & f.missing & (nds >= 900), d & f.missing))
        print("  of missing: at sizes with 500 or more", fshare(d & f.missing & (nds >= 500), d & f.missing))
        for v in ("tree", "ds"):
            print(f"  repositories with a mirrored name, {v:4s}", est(mf * (per[f'{v}_mirrored'] > 0), mf),
                  "| mirrored names diverged", est(mf * per[f"{v}_diverged"], mf * per[f"{v}_mirrored"]))


if len(sys.argv) > 1 and sys.argv[1] == "follow":
    follow()


def verify() -> None:
    """Independent checks of the selection result. (run log, 2026-12-22, verification)"""
    per = pd.read_csv(f"{RQ1}/per_repo.csv").reset_index(drop=True)
    ws = pd.read_parquet(WORKING_SET, columns=["repo", "kw_gao", "over_fence", "n_names"])
    per = per.merge(ws, on="repo", how="left", validate="one_to_one")
    per["tree_n"] = [tree_names(r) for r in per.repo]
    w, idx, n = per.weight.to_numpy(float), replicate_indices(per, REPLICATES, SEED), len(per)
    thr, held = per.throughout.to_numpy(float), per.in_dataset.to_numpy(float)

    def cov(m):
        m = np.asarray(m, float)
        if (m * thr).sum() == 0:
            return "      -"
        b = (w * m * held)[idx].sum(axis=1) / (w * m * thr)[idx].sum(axis=1)
        return f"{(w * m * held).sum() / (w * m * thr).sum():.3f} ({np.nanpercentile(b, 2.5):.3f} to {np.nanpercentile(b, 97.5):.3f}) [{int(m.sum())} repos, {int((m * thr).sum())} files]"

    print(f"truncated trees: {int(per.truncated.sum())} of {n}")
    nokw, p2 = ~per.kw_gao.to_numpy(bool), per.p2_fallback.to_numpy(bool)
    for label, size in (("tree name count (all SKILL.md)", per.tree_n), ("root skill names in the tree", per.tree_names)):
        print(f"\ncoverage by {label}; repositories without a Gao keyword")
        for lo, hi in ((0, 1), (2, 5), (6, 11), (12, 23), (24, 50), (51, 10**9)):
            b = nokw & (size >= lo).to_numpy() & (size <= hi).to_numpy()
            print(f"  {lo:>3}-{hi if hi < 10**9 else 'up':<4} all {cov(b)}\n            in P2 {cov(b & p2)}\n            out   {cov(b & ~p2)}")

    q1, q3 = wquantile(per.tree_n.to_numpy(float), w, 0.25), wquantile(per.tree_n.to_numpy(float), w, 0.75)
    dom_b = nokw & (per.tree_n <= q3 + 1.5 * (q3 - q1)).to_numpy()
    tot = (w * p2 * thr).sum()
    print("\ndecomposition under variant (b)")
    for label, m in (("stay in P2", p2 & dom_b), ("leave P2", p2 & ~dom_b), ("join", ~p2 & dom_b)):
        print(f"  {label:10s} {cov(m)}; weighted files as a share of published P2's: {(w * m * thr).sum() / tot:.3f}")

    print("\nP1 and the largest repositories")
    wf = w * thr
    top = np.argsort(-wf)[:5]
    m = np.ones(n, bool)
    print("  P1                         ", cov(m))
    print("  five largest weighted files:", [(int(thr[i]), int(held[i]), round(float(w[i]), 1), bool(p2[i])) for i in top], "(files, held, weight, in P2)")
    m[top] = False
    print("  P1 without those five      ", cov(m))
    print("  P1 without a Gao keyword   ", cov(nokw))
    print("  outside P2 (keyword or fence)", cov(~p2))

    v = pd.read_csv("data/private/validation/window_coverage.csv")
    fl = pd.read_csv("labelling/validation-200/sample_flags.csv")
    la, lb, res = (pd.read_csv(f"labelling/validation-200/{x}.csv").set_index("sid").label.astype(str).str.strip().str.lower()
                   for x in ("labels-a", "labels-b", "resolved"))
    lab = la.where(la == lb, res.reindex(la.index)).rename("label").reset_index()  # agreed label, else the resolved one
    if lab.label.notna().all():
        v = v.merge(lab, on="sid").merge(fl[["sid", "kw_gao", "over_fence"]], on="sid")
        rng = np.random.default_rng(SEED)
        print("\n200-repository validation sample: coverage by the coders' resolved label")
        for name, sub in [(k, g) for k, g in v.groupby("label")] + [("project, inside published P2", v[(v.label == "project") & ~(v.kw_gao | v.over_fence)]),
                                                                   ("project, outside published P2", v[(v.label == "project") & (v.kw_gao | v.over_fence)])]:
            ww, t, h = sub.weight.to_numpy(float), sub.throughout.to_numpy(float), sub.in_dataset.to_numpy(float)
            if (ww * t).sum() == 0:
                continue
            bi = rng.integers(0, len(sub), size=(2000, len(sub)))
            bb = (ww * h)[bi].sum(axis=1) / (ww * t)[bi].sum(axis=1)
            print(f"  {name:32s} {(ww * h).sum() / (ww * t).sum():.3f} ({np.nanpercentile(bb, 2.5):.3f} to {np.nanpercentile(bb, 97.5):.3f}) [{len(sub)} repos, {int(t.sum())} files]")


if len(sys.argv) > 1 and sys.argv[1] == "verify":
    verify()
