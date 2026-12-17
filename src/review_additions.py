"""Additions asked for in the advisor's review, from outputs already on disk.

Implements docs/runlog.md, "Advisor review: additions from existing outputs, and the symlink exclusion: design"
(2026-12-16). Prints four blocks; nothing is written.

    uv run python src/review_additions.py

Inputs: data/private/rq1/per_repo.csv and trees/ and sizes/, data/interim/slim, size_profile.csv, skills.parquet,
working_set.parquet, data/private/drift/blobs and classes.csv.
"""
import json
import os
import sys
import warnings

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import drift_check as dc  # noqa: E402
import size_test as st  # noqa: E402
from rq1_estimate import PRODUCTS, REPLICATES, SEED, catalog, load_dataset_rows, replicate_indices, root_files  # noqa: E402

RQ1 = "data/private/rq1"
warnings.filterwarnings("ignore", category=RuntimeWarning)


def ratio(w, num, den, idx):
    point = (w * num).sum() / (w * den).sum()
    b = (w * num)[idx].sum(axis=1) / (w * den)[idx].sum(axis=1)
    return point, b


def show(label, point, b):
    lo, hi = np.nanpercentile(b, [2.5, 97.5])
    print(f"  {label:66s} {point:.3f} ({lo:.3f} to {hi:.3f})")


def symlink_candidate(raw: bytes) -> bool:
    """One line of at most 255 bytes, no spaces, that looks like a path (run log, 2026-12-15)."""
    if len(raw) > 255 or raw.count(b"\n") > (1 if raw.endswith(b"\n") else 0):
        return False
    s = raw.strip()
    return bool(s) and b" " not in s and (b"/" in s or s.endswith(b".md"))


def cap_ratio(per, w, idx, mask):
    prof = pd.read_csv(st.PROFILE).set_index("size").occurrences
    ds = load_dataset_rows(per.repo.tolist())
    by_repo = {r: set(g.path) for r, g in ds.groupby("repo")}
    rows = []
    for row in per.itertuples():
        name = row.repo.replace("/", "__")
        if not os.path.exists(f"{st.SIZES}/{name}.json"):
            continue
        rec = json.load(open(f"{RQ1}/trees/{name}.json"))
        end, start = root_files(rec["blobs"]), rec.get("start")
        thr = {p: s for p, s in end.items() if p in root_files(start.get("blobs"))} if start else end
        sizes = json.load(open(f"{st.SIZES}/{name}.json"))["files"]
        have = by_repo.get(row.repo, set())
        for p, sha in thr.items():
            e = sizes.get(p)
            if e and e[0] == sha and e[1] is not None:
                rows.append((row.Index, int(e[1]), p not in have))
    f = pd.DataFrame(rows, columns=["i", "size", "missing"])
    f["n_ds"] = f["size"].map(prof).fillna(0)
    n = len(per)
    out = {}
    for cls, sel in (("at", f.n_ds >= st.AT_CAP), ("below", f.n_ds < st.BELOW_CAP)):
        sub = f[sel]
        out[cls] = ratio(w, np.bincount(sub.i, weights=sub.missing.astype(float), minlength=n) * mask,
                         np.bincount(sub.i, minlength=n).astype(float) * mask, idx)
    print("1. Cap criterion as a ratio (share missing below the cap / share missing at the cap)")
    show("ratio, project repositories", out["below"][0] / out["at"][0], out["below"][1] / out["at"][1])
    print(f"  replicates with a ratio under one half: {np.mean(out['below'][1] / out['at'][1] < 0.5):.3f}")


def per_product(per, w, idx, mask):
    print("\n2. Mirroring inside one product's own directories (tree version, project repositories)")
    for name, dirs in PRODUCTS.items():
        if len(dirs) < 2:
            continue
        mir = per[f"prod_{name}_mirrored"].to_numpy(float) * mask
        div = per[f"prod_{name}_diverged"].to_numpy(float) * mask
        show(f"{name} ({', '.join(dirs)}): a mirrored name", *ratio(w, mir, mask.astype(float), idx))
        show(f"{name}: of those, a diverged name", *ratio(w, div, mir, idx))


def symlinks(per, w, idx, mask):
    blobs = {f for f in os.listdir(dc.BLOBS) if symlink_candidate(open(f"{dc.BLOBS}/{f}", "rb").read())}
    ds = load_dataset_rows(per.repo.tolist())
    by_repo = {r: dict(zip(g.path, g.file_sha)) for r, g in ds.groupby("repo")}
    n = len(per)
    m = {k: np.zeros(n) for k in ("t_dirs", "t_mir", "t_div", "t_nmir", "t_ndiv", "d_dirs", "d_mir", "d_div", "d_nmir", "d_ndiv")}
    for row in per.itertuples():
        rec = json.load(open(f"{RQ1}/trees/{row.repo.replace('/', '__')}.json"))
        for side, files in (("t", root_files(rec["blobs"])), ("d", root_files(by_repo.get(row.repo, {})))):
            c = catalog({p: s for p, s in files.items() if s not in blobs})
            m[f"{side}_dirs"][row.Index] = c["dirs"] >= 2
            m[f"{side}_mir"][row.Index] = c["mirrored"] > 0
            m[f"{side}_div"][row.Index] = c["diverged"] > 0
            m[f"{side}_nmir"][row.Index] = c["mirrored"]
            m[f"{side}_ndiv"][row.Index] = c["diverged"]
    one = mask.astype(float)
    print(f"\n3. RQ1 with the {len(blobs)} symlink candidates removed from trees and dataset rows (tree; dataset; tree minus dataset)")
    for label, num, den in (("two or more agent directories", "dirs", None), ("a mirrored name", "mir", None),
                            ("of those, a diverged name", "div", "mir"), ("mirrored names that diverged", "ndiv", "nmir")):
        pt, bt = ratio(w, m[f"t_{num}"] * mask, one if den is None else m[f"t_{den}"] * mask, idx)
        pd_, bd = ratio(w, m[f"d_{num}"] * mask, one if den is None else m[f"d_{den}"] * mask, idx)
        lo, hi = np.nanpercentile(bt - bd, [2.5, 97.5])
        print(f"  {label:32s} {pt:.3f}; {pd_:.3f}; {pt - pd_:+.3f} ({lo:+.3f} to {hi:+.3f})")
    # drift classes without the names that have a candidate copy
    per2, names = dc.diverged_names()
    hit = {(r["i"], r["name"]) for r in names if any(s in blobs for _, s in r["copies"])}
    cl = pd.read_csv(f"{dc.OUT}/classes.csv")
    cl = cl[~cl.apply(lambda r: (r.i, r["name"]) in hit, axis=1) & cl.cls.notna()]
    den = np.bincount(cl.i, minlength=n) * mask
    print(f"  drift classes over {len(cl)} diverged names ({len(hit)} with a candidate copy removed):")
    for k, label in dc.CLASSES.items():
        show(f"  {k} {label}", *ratio(w, np.bincount(cl[cl.cls == k].i, minlength=n) * mask, den, idx))
    show("  1 or 2: formatting only", *ratio(w, np.bincount(cl[cl.cls <= 2].i, minlength=n) * mask, den, idx))
    show("  of mirrored names: body differs", *ratio(w, np.bincount(cl[cl.cls == 4].i, minlength=n) * mask, m["t_nmir"] * mask, idx))


def frame_dirs():
    ws = pd.read_parquet("data/interim/working_set.parquet", columns=["repo", "p1", "p2_gao_only"])
    sk = pd.read_parquet("data/interim/skills.parquet", columns=["repo", "path"])
    sk["agent"] = sk.path.str.split("/").str[0]
    print("\n4. Repositories with a valid skill under each root agent directory (P1; project repositories)")
    for label, repos in (("P1", set(ws.repo[ws.p1])), ("P2", set(ws.repo[ws.p1 & ws.p2_gao_only]))):
        s = sk[sk.repo.isin(repos)].groupby("agent").repo.nunique().sort_values(ascending=False)
        print(f"  {label}: {len(s)} distinct directories; " + ", ".join(f"{a} {n:,}" for a, n in s.head(10).items()))


if __name__ == "__main__":
    per = pd.read_csv(f"{RQ1}/per_repo.csv").reset_index(drop=True)
    w = per.weight.to_numpy(float)
    idx = replicate_indices(per, REPLICATES, SEED)
    mask = per.p2_fallback.to_numpy(bool)
    cap_ratio(per, w, idx, mask)
    per_product(per, w, idx, mask)
    symlinks(per, w, idx, mask)
    frame_dirs()
