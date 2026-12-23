"""Spread, validity and size tabulations behind the coverage headline (run log, 2026-12-22, night: S1 to S8).

All figures are for P1 (every sampled repository that was available), weighted, with 95% percentile intervals
from the bootstrap replicates of rq1_estimate.py. Prints tables; writes data/private/rq1/spread.json for the figure.

    uv run python src/spread_checks.py        S1 to S8
    uv run python src/spread_checks.py lag    S9
    uv run python src/spread_checks.py more   S10 to S13
    uv run python src/spread_checks.py fix    S14, S15
    uv run python src/spread_checks.py example   S17 to S19
"""
import json
import os
import sys
import warnings

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from held_vs_missing import files_table  # noqa: E402
from rq1_estimate import REPLICATES, SEED, SLIM, replicate_indices  # noqa: E402

RQ1 = "data/private/rq1"
warnings.filterwarnings("ignore", category=RuntimeWarning)


def wquantile(x, w, q):
    o = np.argsort(x)
    x, w = np.asarray(x, float)[o], np.asarray(w, float)[o]
    c = np.cumsum(w) / w.sum()
    return float(x[np.searchsorted(c, q)])


def main() -> None:
    per = pd.read_csv(f"{RQ1}/per_repo.csv").reset_index(drop=True)
    n, w, idx = len(per), per.weight.to_numpy(float), replicate_indices(per, REPLICATES, SEED)
    thr, held = per.throughout.to_numpy(float), per.in_dataset.to_numpy(float)
    lacking = (held < thr).astype(float)
    ones = np.ones(n)
    out = {}

    def ratio(num, den, label, pct=True):
        num, den = np.asarray(num, float), np.asarray(den, float)
        p = (w * num).sum() / (w * den).sum()
        b = (w * num)[idx].sum(axis=1) / (w * den)[idx].sum(axis=1)
        lo, hi = np.nanpercentile(b, [2.5, 97.5])
        k = 100 if pct else 1
        print(f"  {label:66s} {k * p:7.2f} ({k * lo:.2f} to {k * hi:.2f})")
        return p, lo, hi, b

    print(f"P1: {n:,} repositories, {int(thr.sum()):,} root skill files present throughout (unweighted)")
    ratio(lacking, ones, "repositories lacking a file (all repositories)")
    ratio(lacking, thr > 0, "repositories lacking a file (those with a file present throughout)")
    ratio(held, thr, "coverage")

    print("\nS1. by stratum: repositories lacking a file")
    for s, g in per.groupby("stratum", sort=True):
        m = (per.stratum == s).to_numpy(float)
        ratio(lacking * m, m, f"{s} (n={len(g)}, stratum {int(g.stratum_n.iloc[0]):,})")

    print("\nS2. coverage per repository")
    ok = thr > 0
    cov = held[ok] / thr[ok]
    for q in (0.10, 0.25, 0.50, 0.75):
        b = [wquantile(cov[np.isin(np.flatnonzero(ok), r, assume_unique=False)], w[ok][np.isin(np.flatnonzero(ok), r)], q) for r in idx[:1]]
        print(f"  quantile {q:.2f}: {100 * wquantile(cov, w[ok], q):.1f}%")
    covall = np.where(ok, held / np.where(ok, thr, 1), np.nan)
    med = np.array([wquantile(covall[r][~np.isnan(covall[r])], w[r][~np.isnan(covall[r])], 0.5) for r in idx])
    print(f"  median interval: {100 * np.percentile(med, 2.5):.1f} to {100 * np.percentile(med, 97.5):.1f}")
    bins = [("0 to <25%", 0, .25), ("25 to <50%", .25, .5), ("50 to <75%", .5, .75), ("75 to <100%", .75, 1.0), ("100%", 1.0, 1.01)]
    out["coverage_bins"] = []
    for lab, a, z in bins:
        m = (ok & (covall >= a) & (covall < z)).astype(float)
        p, lo, hi, _ = ratio(m, ok, f"repositories with coverage {lab}")
        out["coverage_bins"].append([lab, p, lo, hi])

    print("\nS3. by root skill files present throughout in the tree")
    for lab, a, z in (("1", 1, 1), ("2 to 5", 2, 5), ("6 to 20", 6, 20), ("21 or more", 21, 10**9), ("2 or more", 2, 10**9)):
        m = ((thr >= a) & (thr <= z)).astype(float)
        print(f" {lab}: {int(m.sum())} sampled repositories")
        ratio(m, ok, "   share of repositories")
        ratio(thr * m, thr, "   share of files")
        ratio(lacking * m, m, "   repositories lacking a file")
        ratio(held * m, thr * m, "   coverage")

    print("\nS4. per-repository counts a user would compute, tree against dataset")
    for what, tcol, dcol in (("root skill files", "tree_files", "ds_files"), ("skill names", "tree_names", "ds_names")):
        t, d = per[tcol].to_numpy(float), per[dcol].to_numpy(float)
        print(f" {what}")
        pt, _, _, bt = ratio(t, ones, "   mean, tree", pct=False)
        pd_, _, _, bd = ratio(d, ones, "   mean, dataset", pct=False)
        lo, hi = np.percentile(bt - bd, [2.5, 97.5])
        print(f"   {'mean, tree minus dataset':64s} {pt - pd_:7.2f} ({lo:.2f} to {hi:.2f}); ratio dataset/tree {pd_ / pt:.3f}")
        print(f"   median, tree {wquantile(t, w, .5):.0f}; dataset {wquantile(d, w, .5):.0f}; 90th percentile, tree {wquantile(t, w, .9):.0f}; dataset {wquantile(d, w, .9):.0f}")
        for k in (2, 6):
            pt, _, _, bt = ratio(t >= k, ones, f"   share with {k} or more, tree")
            pd_, _, _, bd = ratio(d >= k, ones, f"   share with {k} or more, dataset")
            lo, hi = np.percentile(bt - bd, [2.5, 97.5])
            print(f"   {'difference':64s} {100 * (pt - pd_):7.2f} ({100 * lo:.2f} to {100 * hi:.2f})")

    print("\nS5. validity of held and missing files")
    import duckdb
    f = files_table(per)
    con = duckdb.connect()
    con.register("want", f[["sha"]].drop_duplicates())
    v = con.execute(f"""SELECT file_sha AS sha, max(content_fetched) AS fetched, max(frontmatter_valid) AS fm,
                               max(CASE WHEN trim(coalesce(name, '')) <> '' THEN 1 ELSE 0 END) AS nm,
                               max(CASE WHEN trim(coalesce(description, '')) <> '' THEN 1 ELSE 0 END) AS ds
                        FROM read_parquet('{SLIM}') WHERE file_sha IN (SELECT sha FROM want) GROUP BY 1""").fetchdf().set_index("sha")
    f["known"] = f.sha.map(v.fetched).fillna(0).astype(int) == 1
    f["valid"] = f.known & (f.sha.map(v.fm).fillna(0) == 1) & (f.sha.map(v.nm).fillna(0) == 1) & (f.sha.map(v.ds).fillna(0) == 1)
    print(f"  files with a recorded size: {len(f):,}; missing {int(f.missing.sum()):,}; held {int((~f.missing).sum()):,}")

    def cnt(sel):
        return np.bincount(f.i[sel], minlength=n).astype(float)

    for lab, grp in (("held", ~f.missing), ("missing", f.missing)):
        ratio(cnt(grp & f.known), cnt(grp), f"{lab}: validity known (content in the dataset)")
        ratio(cnt(grp & f.valid), cnt(grp & f.known), f"{lab}: valid, of those known")
        ratio(cnt(grp & (f["size"] < 200)), cnt(grp), f"{lab}: under 200 bytes")
        fw = w[f.i[grp]]
        print(f"  {lab}: weighted median size {wquantile(f['size'][grp].to_numpy(), fw, .5):,.0f} bytes")
    ratio(cnt(~f.missing & f.valid), cnt(f.valid), "(a) coverage, files known valid")
    a_or_u = f.valid | ~f.known
    ratio(cnt(~f.missing & a_or_u), cnt(a_or_u), "(b) coverage, files valid or of unknown validity")
    ratio(cnt(~f.missing), cnt(f.missing | ~f.missing), "    coverage, all files with a recorded size")
    ratio((cnt(f.missing & f.valid) > 0), ones, "(a) repositories lacking a file known valid")
    ratio((cnt(f.missing & a_or_u) > 0), ones, "(b) repositories lacking a valid or unknown file")
    ratio((cnt(f.missing) > 0), ones, "    repositories lacking any file with a recorded size")

    print("\nS6. share missing by dataset files at the same byte size")
    prof = pd.read_csv("data/interim/size_profile.csv").set_index("size").occurrences
    nds = f["size"].map(prof).fillna(0).to_numpy()
    out["by_count"] = []
    for lab, a, z in (("0", 0, 0), ("1 to 99", 1, 99), ("100 to 299", 100, 299), ("300 to 499", 300, 499), ("500 to 699", 500, 699),
                      ("700 to 899", 700, 899), ("900 or more", 900, 10**9)):
        m = pd.Series((nds >= a) & (nds <= z), index=f.index)
        if m.sum() == 0:
            continue
        p, lo, hi, _ = ratio(cnt(m & f.missing), cnt(m), f"{lab} (files {int(m.sum()):,}, repositories {f.i[m].nunique():,})")
        ratio(cnt(m & f.missing), cnt(f.missing), "     share of all missing files")
        out["by_count"].append([lab, p, lo, hi])

    print("\nS7. share missing by file size")
    sz = f["size"].to_numpy()
    out["by_size"] = []
    for a in list(range(0, 10000, 1000)) + [10000]:
        z = a + 999 if a < 10000 else 10**9
        m = pd.Series((sz >= a) & (sz <= z), index=f.index)
        p, lo, hi, _ = ratio(cnt(m & f.missing), cnt(m), f"{a:,} to {z:,} bytes (files {int(m.sum()):,})" if a < 10000 else f"10,000 bytes or more (files {int(m.sum()):,})")
        out["by_size"].append([a, p, lo, hi])
    print("  placebo: share missing in the 1,000 bytes below a cut minus the 1,000 bytes above")
    for cut in (5168, 2000, 3000, 4000, 6000, 7000, 8000, 9000):
        lo_m = pd.Series((sz >= cut - 1000) & (sz < cut), index=f.index)
        hi_m = pd.Series((sz >= cut) & (sz < cut + 1000), index=f.index)
        nb, db, na, da = cnt(lo_m & f.missing), cnt(lo_m), cnt(hi_m & f.missing), cnt(hi_m)
        p = (w * nb).sum() / (w * db).sum() - (w * na).sum() / (w * da).sum()
        b = (w * nb)[idx].sum(1) / (w * db)[idx].sum(1) - (w * na)[idx].sum(1) / (w * da)[idx].sum(1)
        print(f"   cut {cut:5,d}: {100 * p:+6.1f} ({100 * np.percentile(b, 2.5):+.1f} to {100 * np.percentile(b, 97.5):+.1f})")

    print("\nS8. bounds for unavailable repositories")
    smp = pd.read_csv(f"{RQ1}/sample.csv")
    drawn = smp.groupby("stratum").size()
    avail = per.groupby("stratum").size()
    lack = per.assign(l=lacking).groupby("stratum").l.sum()
    size = per.groupby("stratum").stratum_n.first()
    tot = size.sum()
    lo_b = (size / drawn * lack).sum() / tot
    hi_b = (size / drawn * (lack + (drawn - avail))).sum() / tot
    print(f"  drawn {int(drawn.sum())}, available {int(avail.sum())}; repositories lacking a file: {100 * lo_b:.1f}% if no unavailable one did, {100 * hi_b:.1f}% if all did")

    json.dump(out, open(f"{RQ1}/spread.json", "w"), indent=1)




def lag() -> None:
    """S9 (run log, 2026-12-22, night): headline estimates by age of the snapshot commit; S8 on the headline's denominator."""
    per = pd.read_csv(f"{RQ1}/per_repo.csv").reset_index(drop=True)
    n, w, idx = len(per), per.weight.to_numpy(float), replicate_indices(per, REPLICATES, SEED)
    thr, held = per.throughout.to_numpy(float), per.in_dataset.to_numpy(float)
    lacking, ok = (held < thr).astype(float), (thr > 0).astype(float)
    start = pd.Timestamp("2026-07-09T17:26:00Z")
    age, inside = np.zeros(n), np.zeros(n, bool)
    for i, repo in enumerate(per.repo):
        rec = json.load(open(f"{RQ1}/trees/{repo.replace('/', '__')}.json"))
        inside[i] = bool(rec.get("start"))
        age[i] = (start - pd.Timestamp(rec["date"])).total_seconds() / 86400

    def ratio(num, den):
        p = (w * num).sum() / (w * den).sum()
        b = (w * num)[idx].sum(axis=1) / (w * den)[idx].sum(axis=1)
        lo, hi = np.nanpercentile(b, [2.5, 97.5])
        return f"{100 * p:5.1f} ({100 * lo:.1f} to {100 * hi:.1f})"

    groups = [("inside the window", inside), ("0 to 30 days before", ~inside & (age <= 30)), ("31 to 90 days", ~inside & (age > 30) & (age <= 90)),
              ("91 to 180 days", ~inside & (age > 90) & (age <= 180)), ("more than 180 days", ~inside & (age > 180)),
              ("more than 30 days", ~inside & (age > 30)), ("more than 90 days", ~inside & (age > 90))]
    print("S9. by age of the snapshot commit at the start of the window")
    print(f"  {'group':22s} {'n':>5s}  {'share of repositories':24s} {'lacking a file':24s} {'coverage':24s} two or more files: lacking")
    for lab, m in groups:
        m = m.astype(float)
        multi = m * (thr >= 2)
        print(f"  {lab:22s} {int(m.sum()):5d}  {ratio(m, np.ones(n)):24s} {ratio(lacking * m, ok * m):24s} {ratio(held * m, thr * m):24s} {ratio(lacking * multi, multi)}")
    smp = pd.read_csv(f"{RQ1}/sample.csv")
    drawn, avail = smp.groupby("stratum").size(), per.groupby("stratum").size()
    size = per.groupby("stratum").stratum_n.first()
    lk = per.assign(l=lacking, o=ok).groupby("stratum")[["l", "o"]].sum()
    un = drawn - avail
    lo_b = (size / drawn * lk.l).sum() / (size / drawn * (lk.o + un)).sum()
    hi_b = (size / drawn * (lk.l + un)).sum() / (size / drawn * (lk.o + un)).sum()
    print(f"S8 on the headline's denominator: {100 * lo_b:.1f}% if no unavailable repository lacked a file, {100 * hi_b:.1f}% if all did")
    one = (thr == 1) & (held < thr)
    print(f"one-file repositories lacking that file: {int(one.sum())} sampled; their dataset root files: {per.ds_files[one].tolist()}")




def more() -> None:
    """S10 to S13 (run log, 2026-12-22, night)."""
    import duckdb
    from rq1_estimate import ROOT_SKILL, catalog, load_dataset_rows, root_files
    per = pd.read_csv(f"{RQ1}/per_repo.csv").reset_index(drop=True)
    n, w, idx = len(per), per.weight.to_numpy(float), replicate_indices(per, REPLICATES, SEED)
    thr, held = per.throughout.to_numpy(float), per.in_dataset.to_numpy(float)
    lacking, ones = (held < thr).astype(float), np.ones(n)

    def est(num, den):
        num, den = np.asarray(num, float), np.asarray(den, float)
        b = (w * num)[idx].sum(axis=1) / (w * den)[idx].sum(axis=1)
        return (w * num).sum() / (w * den).sum(), b

    def show(label, num, den, k=100):
        p, b = est(num, den)
        print(f"  {label:60s} {k * p:7.2f} ({k * np.nanpercentile(b, 2.5):.2f} to {k * np.nanpercentile(b, 97.5):.2f})")

    print("S10. joint table: small x crowded x widely copied")
    f = files_table(per)
    con = duckdb.connect()
    con.register("want", f[["sha"]].drop_duplicates())
    occ = con.execute(f"""SELECT file_sha AS sha, repo_full_name AS repo FROM read_parquet('{SLIM}')
                          WHERE file_sha IN (SELECT sha FROM want) GROUP BY 1, 2""").fetchdf()
    nrep, own = occ.groupby("sha").repo.nunique(), set(zip(occ.sha, occ.repo))
    others = np.array([nrep.get(s, 0) - ((s, r) in own) for s, r in zip(f.sha, f.repo)])
    prof = pd.read_csv("data/interim/size_profile.csv").set_index("size").occurrences
    f["small"], f["crowded"], f["copied"] = f["size"] < 5168, f["size"].map(prof).fillna(0) >= 500, others >= 10
    cnt = lambda sel: np.bincount(f.i[sel], minlength=n).astype(float)  # noqa: E731
    allmiss = cnt(f.missing)
    for sm in (True, False):
        for cr in (True, False):
            for cp in (True, False):
                m = (f.small == sm) & (f.crowded == cr) & (f.copied == cp)
                p, _ = est(cnt(m & f.missing), cnt(m))
                q, _ = est(cnt(m & f.missing), allmiss)
                print(f"  {'small' if sm else 'large':5s} {'crowded' if cr else 'sparse ':7s} {'copied' if cp else 'other ':6s}  files {int(m.sum()):6,d}  "
                      f"share of missing {100 * q:5.1f}%  missing {100 * p:5.1f}%")
    for fac, a, b_ in (("small", "crowded", "copied"), ("crowded", "small", "copied"), ("copied", "small", "crowded")):
        cells = [(x, y) for x in (True, False) for y in (True, False)]
        tot = np.zeros(len(idx) + 1)
        wsum = 0.0
        for x, y in cells:
            m = (f[a] == x) & (f[b_] == y)
            hi_, lo_ = m & f[fac], m & ~f[fac]
            if hi_.sum() == 0 or lo_.sum() == 0:
                continue
            p1, b1 = est(cnt(hi_ & f.missing), cnt(hi_))
            p0, b0 = est(cnt(lo_ & f.missing), cnt(lo_))
            wt = (w * cnt(m)).sum()
            tot += wt * np.concatenate([[p1 - p0], np.nan_to_num(b1 - b0)])
            wsum += wt
        d = tot / wsum
        raw1, _ = est(cnt(f[fac] & f.missing), cnt(f[fac]))
        raw0, _ = est(cnt(~f[fac] & f.missing), cnt(~f[fac]))
        print(f"  {fac:8s} raw {100 * raw1:.1f}% against {100 * raw0:.1f}%; standardized difference {100 * d[0]:+.1f} "
              f"({100 * np.percentile(d[1:], 2.5):+.1f} to {100 * np.percentile(d[1:], 97.5):+.1f})")

    print("\nS11. by the number of root skill names the dataset shows")
    dn, tn = per.ds_names.to_numpy(float), per.tree_names.to_numpy(float)
    for lab, a, z in (("1", 1, 1), ("2 to 5", 2, 5), ("6 to 20", 6, 20), ("21 or more", 21, 10**9), ("0", 0, 0)):
        m = ((dn >= a) & (dn <= z)).astype(float)
        if m.sum() == 0:
            continue
        print(f" dataset shows {lab}: {int(m.sum())} sampled")
        show("   share of repositories", m, ones)
        show("   lacking a file", lacking * m, m * (thr > 0))
        show("   tree names / dataset names", tn * m, np.maximum(dn, 0) * m if a > 0 else m, k=1)
        show("   tree shows more names than the dataset", (tn > dn) * m, m)

    print("\nS12. SKILL.md files that are not root skill files")
    ds = load_dataset_rows(per.repo.tolist())
    by_repo = {r: set(g.path) for r, g in ds.groupby("repo")}
    nr_thr, nr_held, tnames, tmirr, t6 = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    for i, repo in enumerate(per.repo):
        rec = json.load(open(f"{RQ1}/trees/{repo.replace('/', '__')}.json"))
        end, start = rec["blobs"] or {}, rec.get("start")
        sb = (start.get("blobs") or {}) if start else None
        keep = {p for p in end if not ROOT_SKILL.match(p) and (sb is None or p in sb)}
        have = by_repo.get(repo, set())
        nr_thr[i], nr_held[i] = len(keep), len(keep & have)
        rt = root_files(end)
        if sb is not None:
            rt = {p: s for p, s in rt.items() if p in root_files(sb)}
        c = catalog(rt)
        tnames[i], tmirr[i] = c["names"], c["mirrored"] > 0
    print(f"  non-root SKILL.md files present throughout: {int(nr_thr.sum()):,} in {int((nr_thr > 0).sum()):,} sampled repositories; held {int(nr_held.sum()):,}")
    show("repositories with a non-root SKILL.md", nr_thr > 0, ones)
    show("coverage of non-root files", nr_held, nr_thr)
    show("repositories lacking a non-root file (of those with one)", nr_held < nr_thr, nr_thr > 0)
    show("coverage, all SKILL.md files", nr_held + held, nr_thr + thr)
    big = np.argsort(-(w * nr_thr))[:5]
    keep5 = np.ones(n)
    keep5[big] = 0
    show("coverage of non-root files without the five largest", nr_held * keep5, nr_thr * keep5)

    print("\nS13. RQ2 with the tree side restricted to files present throughout")
    for lab, t, d in (("mean skill names", tnames, dn), ("six or more names", tnames >= 6, dn >= 6),
                      ("a mirrored name", tmirr, per.ds_mirrored.to_numpy(float) > 0)):
        k = 1 if lab.startswith("mean") else 100
        pt, bt = est(t, ones)
        pd_, bd = est(d, ones)
        print(f"  {lab:20s} tree {k * pt:6.2f}  dataset {k * pd_:6.2f}  difference {k * (pt - pd_):+.2f} ({k * np.percentile(bt - bd, 2.5):+.2f} to {k * np.percentile(bt - bd, 97.5):+.2f})"
              f"  dataset/tree {pd_ / pt:.3f} ({np.percentile(bd / bt, 2.5):.3f} to {np.percentile(bd / bt, 97.5):.3f})")




def fix() -> None:
    """S14 and S15 (run log, 2026-12-22, night, fifth set of checks)."""
    import duckdb
    from rq1_estimate import catalog, root_files
    per = pd.read_csv(f"{RQ1}/per_repo.csv").reset_index(drop=True)
    n, w, idx = len(per), per.weight.to_numpy(float), replicate_indices(per, REPLICATES, SEED)
    thr, held = per.throughout.to_numpy(float), per.in_dataset.to_numpy(float)
    lacking, dn = (held < thr).astype(float), per.ds_names.to_numpy(float)
    tn = np.zeros(n)
    for i, repo in enumerate(per.repo):
        rec = json.load(open(f"{RQ1}/trees/{repo.replace('/', '__')}.json"))
        rt, start = root_files(rec["blobs"]), rec.get("start")
        if start:
            rt = {p: s for p, s in rt.items() if p in root_files(start.get("blobs"))}
        tn[i] = catalog(rt)["names"]
    keep5 = np.ones(n)
    keep5[np.argsort(-(w * thr))[:5]] = 0

    def est(num, den):
        num, den = np.asarray(num, float), np.asarray(den, float)
        b = (w * num)[idx].sum(axis=1) / (w * den)[idx].sum(axis=1)
        return (w * num).sum() / (w * den).sum(), np.nanpercentile(b, 2.5), np.nanpercentile(b, 97.5)

    print("S14. by root skill names the dataset shows; tree names counted on files present throughout")
    print(f"  all: tree/dataset {est(tn, dn)[0]:.2f}; without the five largest {est(tn * keep5, dn * keep5)[0]:.2f}; "
          f"mean tree {est(tn, np.ones(n))[0]:.2f}, dataset {est(dn, np.ones(n))[0]:.2f}")
    for lab, a, z in (("1", 1, 1), ("2 to 5", 2, 5), ("6 to 20", 6, 20), ("21 or more", 21, 10**9)):
        m = ((dn >= a) & (dn <= z)).astype(float)
        f1, f5, more = est(tn * m, dn * m), est(tn * m * keep5, dn * m * keep5), est((tn > dn) * m, m)
        lk = est(lacking * m, m * (thr > 0))
        print(f"  {lab:10s} n={int(m.sum()):4d} share {100 * est(m, np.ones(n))[0]:.1f}%  lacking {100 * lk[0]:.1f} ({100 * lk[1]:.1f} to {100 * lk[2]:.1f})  "
              f"tree/dataset {f1[0]:.2f} ({f1[1]:.2f} to {f1[2]:.2f})  without five {f5[0]:.2f} ({f5[1]:.2f} to {f5[2]:.2f})  "
              f"tree shows more {100 * more[0]:.1f} ({100 * more[1]:.1f} to {100 * more[2]:.1f})  median tree names {wquantile(tn[m > 0], w[m > 0], .5):.0f}")

    print("\nS15. copied content within repository size")
    f = files_table(per)
    con = duckdb.connect()
    con.register("want", f[["sha"]].drop_duplicates())
    occ = con.execute(f"""SELECT file_sha AS sha, repo_full_name AS repo FROM read_parquet('{SLIM}')
                          WHERE file_sha IN (SELECT sha FROM want) GROUP BY 1, 2""").fetchdf()
    nrep, own = occ.groupby("sha").repo.nunique(), set(zip(occ.sha, occ.repo))
    f["copied"] = np.array([nrep.get(s, 0) - ((s, r) in own) for s, r in zip(f.sha, f.repo)]) >= 10
    f["small"] = f["size"] < 5168
    rs = thr[f.i.to_numpy()]
    f["rsize"] = np.where(rs <= 5, "1 to 5", np.where(rs <= 20, "6 to 20", "21 or more"))
    cnt = lambda sel: np.bincount(f.i[sel], minlength=n).astype(float)  # noqa: E731
    tot, wsum = np.zeros(len(idx) + 1), 0.0
    for g in ("1 to 5", "6 to 20", "21 or more"):
        m = f.rsize == g
        a, b_ = est(cnt(m & f.copied & f.missing), cnt(m & f.copied)), est(cnt(m & ~f.copied & f.missing), cnt(m & ~f.copied))
        print(f"  repositories with {g:10s} files: copied {100 * a[0]:.1f} ({100 * a[1]:.1f} to {100 * a[2]:.1f}), other {100 * b_[0]:.1f} "
              f"({100 * b_[1]:.1f} to {100 * b_[2]:.1f}); files {int((m & f.copied).sum()):,} and {int((m & ~f.copied).sum()):,}")
        for sm in (True, False):
            c = m & (f.small == sm)
            hi_, lo_ = c & f.copied, c & ~f.copied
            num1, den1, num0, den0 = cnt(hi_ & f.missing), cnt(hi_), cnt(lo_ & f.missing), cnt(lo_)
            d = (w * num1).sum() / (w * den1).sum() - (w * num0).sum() / (w * den0).sum()
            bd = (w * num1)[idx].sum(1) / (w * den1)[idx].sum(1) - (w * num0)[idx].sum(1) / (w * den0)[idx].sum(1)
            wt = (w * cnt(c)).sum()
            tot += wt * np.concatenate([[d], np.nan_to_num(bd)])
            wsum += wt
    d = tot / wsum
    print(f"  copied minus other, standardized over repository size and file size: {100 * d[0]:+.1f} ({100 * np.percentile(d[1:], 2.5):+.1f} to {100 * np.percentile(d[1:], 97.5):+.1f})")




def example() -> None:
    """S17 to S19 (run log, 2026-12-22, night, sixth set of checks)."""
    import duckdb
    from review_additions import symlink_candidate
    from rq1_estimate import PRODUCTS, ROOT_SKILL, catalog, load_dataset_rows, root_files
    BL = "data/private/drift/blobs"
    per = pd.read_csv(f"{RQ1}/per_repo.csv").reset_index(drop=True)
    n, w, idx, ones = len(per), per.weight.to_numpy(float), replicate_indices(per, REPLICATES, SEED), np.ones(len(per))
    sym = {f for f in os.listdir(BL) if symlink_candidate(open(f"{BL}/{f}", "rb").read())}
    ds = load_dataset_rows(per.repo.tolist())
    by_repo = {r: dict(zip(g.path, g.file_sha)) for r, g in ds.groupby("repo")}
    prods = [p for p in PRODUCTS if p != "Gemini CLI"]
    m = {s: {k: np.zeros(n) for k in ["nmir", "ndiv"] + prods + [f"{p} div" for p in prods]} for s in "td"}
    since = np.full(n, -1.0)
    for i, repo in enumerate(per.repo):
        key = repo.replace("/", "__")
        rec = json.load(open(f"{RQ1}/trees/{key}.json"))
        rt, start = root_files(rec["blobs"]), rec.get("start")
        if start:
            rt = {p: s for p, s in rt.items() if p in root_files(start.get("blobs"))}
        for side, files in (("t", rt), ("d", root_files(by_repo.get(repo, {})))):
            files = {p: s for p, s in files.items() if s not in sym}
            c = catalog(files)
            m[side]["nmir"][i], m[side]["ndiv"][i] = c["mirrored"], c["diverged"]
            for p in prods:
                cp = catalog(files, PRODUCTS[p])
                m[side][p][i], m[side][f"{p} div"][i] = cp["mirrored"] > 0, cp["diverged"] > 0
        fp = f"{RQ1}/first_parent/{key}.json"
        if os.path.exists(fp):
            since[i] = float(json.load(open(fp)).get("commits_since", -1))

    def est(num, den):
        num, den = np.asarray(num, float), np.asarray(den, float)
        return (w * num).sum() / (w * den).sum(), (w * num)[idx].sum(axis=1) / (w * den)[idx].sum(axis=1)

    def pair(label, t, d, den_t=ones, den_d=ones, k=100):
        pt, bt = est(t, den_t)
        pd_, bd = est(d, den_d)
        print(f"  {label:44s} tree {k * pt:6.2f}  dataset {k * pd_:6.2f}  difference {k * (pt - pd_):+6.2f} ({k * np.nanpercentile(bt - bd, 2.5):+.2f} to "
              f"{k * np.nanpercentile(bt - bd, 97.5):+.2f})  dataset/tree {pd_ / pt:.2f} ({np.nanpercentile(bd / bt, 2.5):.2f} to {np.nanpercentile(bd / bt, 97.5):.2f})")

    print("S17. mirrored skills from both sources (tree side: files present throughout)")
    pair("mirrored names per 100 repositories", m["t"]["nmir"], m["d"]["nmir"])
    pair("diverged mirrored names per 100 repositories", m["t"]["ndiv"], m["d"]["ndiv"])
    pair("repositories with a mirrored name", m["t"]["nmir"] > 0, m["d"]["nmir"] > 0)
    pair("repositories with a diverged mirrored name", m["t"]["ndiv"] > 0, m["d"]["ndiv"] > 0)
    pair("mirrored names that diverged (share of names)", m["t"]["ndiv"], m["d"]["ndiv"], m["t"]["nmir"], m["d"]["nmir"])
    for p in prods:
        pair(f"{p}: mirrored name in its directories", m["t"][p], m["d"][p])
        pair(f"{p}: of those, copies differ", m["t"][f"{p} div"], m["d"][f"{p} div"], m["t"][p], m["d"][p])

    print("\nS18. two figures of the dataset paper, held files against all files in the trees")
    f = files_table(per)
    con = duckdb.connect()
    con.register("want", f[["sha"]].drop_duplicates())
    rows = con.execute(f"SELECT file_sha AS sha, count(*) AS k FROM read_parquet('{SLIM}') WHERE file_sha IN (SELECT sha FROM want) GROUP BY 1").fetchdf().set_index("sha").k
    k = f.sha.map(rows).fillna(0).to_numpy()
    f["copy"] = np.where(f.missing, k >= 1, k >= 2)
    f["agents"] = f["agent directory"] == ".agents"
    cnt = lambda sel: np.bincount(f.i[sel], minlength=n).astype(float)  # noqa: E731
    everything = pd.Series(np.ones(len(f), bool), index=f.index)
    for lab, col in (("copies of another file in the dataset", "copy"), ("files under .agents", "agents")):
        pair(lab, cnt(f[col]), cnt(f[col] & ~f.missing), cnt(everything), cnt(~f.missing))

    print("\nS19. repositories whose December head is still the snapshot commit")
    thr, held = per.throughout.to_numpy(float), per.in_dataset.to_numpy(float)
    lacking = (held < thr).astype(float)
    for lab, mk in (("head equals snapshot commit", since == 0), ("head moved since", since > 0), ("no first-parent record", since < 0)):
        mk = mk.astype(float)
        if mk.sum() == 0:
            continue
        a, ab = est(lacking * mk, mk * (thr > 0))
        c, cb = est(held * mk, thr * mk)
        s, _ = est(mk, ones)
        print(f"  {lab:28s} n={int(mk.sum()):5d} share {100 * s:5.1f}%  lacking a file {100 * a:5.1f} ({100 * np.nanpercentile(ab, 2.5):.1f} to {100 * np.nanpercentile(ab, 97.5):.1f})  "
              f"coverage {100 * c:5.1f} ({100 * np.nanpercentile(cb, 2.5):.1f} to {100 * np.nanpercentile(cb, 97.5):.1f})")

def pairs() -> None:
    """S20 and S21 (run log, 2026-12-22, night)."""
    import drift_p1 as dp
    from rq1_estimate import catalog, load_dataset_rows, root_files
    dc = dp.dc
    per, rows = dp.diverged_all()
    n, w, idx = len(per), per.weight.to_numpy(float), replicate_indices(per, REPLICATES, SEED)
    ds = load_dataset_rows(per.repo.tolist())
    by_repo = {r: dict(zip(g.path, g.file_sha)) for r, g in ds.groupby("repo")}
    seen = {}
    for r in rows:
        have = by_repo.get(r["repo"], {})
        cp = [(a, have[f"{a}/skills/{p.split('/')[2]}/SKILL.md"]) for a, _ in r["copies"] for p in have
              if p.lower() == f"{a}/skills/{r['name']}/skill.md".lower() and p.startswith(a + "/")]
        seen[(r["i"], r["name"])] = len({a for a, _ in cp}) >= 2 and len({s for _, s in cp}) >= 2
    d = pd.read_csv(f"{dc.OUT}/classes_p1.csv")
    d = d[d.cls.notna()].copy()
    d["seen"] = [seen[(i, nm)] for i, nm in zip(d.i, d["name"])]
    print("S20. diverged names in the snapshot trees, by whether the dataset shows them as diverged")
    for lab, m in (("dataset shows the divergence", d.seen), ("dataset misses it", ~d.seen)):
        g = d[m]
        num, den = np.bincount(g[g.cls == 4].i, minlength=n).astype(float), np.bincount(g.i, minlength=n).astype(float)
        b = (w * num)[idx].sum(axis=1) / (w * den)[idx].sum(axis=1)
        allden = np.bincount(d.i, minlength=n).astype(float)
        print(f"  {lab:30s} names {len(g):4d}  share of diverged names {100 * (w * den).sum() / (w * allden).sum():5.1f}%  "
              f"bodies differ {100 * (w * num).sum() / (w * den).sum():5.1f} ({100 * np.nanpercentile(b, 2.5):.1f} to {100 * np.nanpercentile(b, 97.5):.1f})")
    p2 = per.p2_fallback.to_numpy(bool)
    c4 = np.bincount(d[d.cls == 4].i, minlength=n).astype(float)
    lab_rows = []
    for part, sample, fa, fb, fr, mask in (("P2", "sample.csv", "coder-a.csv", "coder-b.csv", "resolved.csv", p2),
                                           ("out", "sample_p1.csv", "coder-a-p1.csv", "coder-b-p1.csv", "resolved-p1.csv", ~p2)):
        s = pd.read_csv(f"{dc.OUT}/{sample}").set_index("sid")
        a, b_ = dc.read_coder(f"{dc.LAB}/{fa}"), dc.read_coder(f"{dc.LAB}/{fb}")
        res = pd.read_csv(f"{dc.LAB}/{fr}", dtype={"sid": int}).set_index("sid").label.str.strip().str.lower()
        df = s.join(a.rename("a")).join(b_.rename("b"))
        df["ref"] = df.a.where(df.a == df.b, res.reindex(df.index))
        df["lw"] = w[df.i.to_numpy()] * (w * c4 * mask).sum() / w[df.i.to_numpy()].sum()
        df["seen"] = [seen[(i, nm)] for i, nm in zip(df.i, df["name"])]
        lab_rows.append(df)
    L = pd.concat(lab_rows)
    rng = np.random.default_rng(SEED)
    for lab, m in (("dataset shows the divergence", L.seen), ("dataset misses it", ~L.seen)):
        g = L[m]
        x, lw = (g.ref == "substantive").to_numpy(float), g.lw.to_numpy()
        bi = rng.integers(0, len(g), size=(2000, len(g)))
        b = (lw * x)[bi].sum(axis=1) / lw[bi].sum(axis=1)
        print(f"  labelled pairs, {lab:30s} n={len(g):3d}  substantive {100 * (lw * x).sum() / lw.sum():5.1f} ({100 * np.percentile(b, 2.5):.1f} to {100 * np.percentile(b, 97.5):.1f})")

    print("\nS21. without the five repositories with the most weighted files")
    thr, dn = per.throughout.to_numpy(float), per.ds_names.to_numpy(float)
    keep5 = np.ones(n)
    keep5[np.argsort(-(w * thr))[:5]] = 0
    tn, tm, td, dm, dd = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    for i, repo in enumerate(per.repo):
        rec = json.load(open(f"{RQ1}/trees/{repo.replace('/', '__')}.json"))
        rt, start = root_files(rec["blobs"]), rec.get("start")
        if start:
            rt = {p: s for p, s in rt.items() if p in root_files(start.get("blobs"))}
        c, cd = catalog(rt), catalog(root_files(by_repo.get(repo, {})))
        tn[i], tm[i], td[i], dm[i], dd[i] = c["names"], c["mirrored"], c["diverged"], cd["mirrored"], cd["diverged"]
    print(f"  the five: tree names {tn[keep5 == 0].astype(int).tolist()}, dataset names {dn[keep5 == 0].astype(int).tolist()}, strata {per.stratum[keep5 == 0].tolist()}")
    for lab, t, d_, k in (("mean skill names", tn, dn, 1), ("mirrored names per 100 repositories", tm, dm, 100), ("diverged names per 100 repositories", td, dd, 100)):
        for which, kk in (("all", np.ones(n)), ("without five", keep5)):
            pt, pd_ = (w * t * kk).sum() / (w * kk).sum(), (w * d_ * kk).sum() / (w * kk).sum()
            bt, bd = (w * t * kk)[idx].sum(1) / (w * kk)[idx].sum(1), (w * d_ * kk)[idx].sum(1) / (w * kk)[idx].sum(1)
            print(f"  {lab:38s} {which:13s} tree {k * pt:6.2f}  dataset {k * pd_:6.2f}  dataset/tree {pd_ / pt:.2f} ({np.percentile(bd / bt, 2.5):.2f} to {np.percentile(bd / bt, 97.5):.2f})")


if __name__ == "__main__":
    {"lag": lag, "more": more, "fix": fix, "example": example, "pairs": pairs}.get((sys.argv[1:] or [""])[0], main)()
