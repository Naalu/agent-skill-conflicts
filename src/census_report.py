"""Read the frame census (data/private/census/trees_v2.jsonl).

  uv run python src/census_report.py validate   census against the first sample's cached REST trees
  uv run python src/census_report.py estimate   headline figures over every repository done, and the rebuilt rows

The rules are those of docs/runlog.md ("Frame census"): validation is read before any estimate.
"""
import collections
import glob
import hashlib
import json
import os
import sys

CENSUS, RQ1_TREES = "data/private/census/trees_v2.jsonl", "data/private/rq1/trees"


def census() -> dict:
    """Last record per repository (a rerun appends, so later lines replace earlier ones)."""
    out = {}
    with open(CENSUS) as fh:
        for line in fh:
            rec = json.loads(line)
            out[rec["repo"].lower()] = rec
    return out


def skill_blobs(blobs: dict | None) -> dict:
    return {p: s for p, s in (blobs or {}).items() if p.endswith("SKILL.md")}


def validate() -> None:
    cen = census()
    print(f"census: {len(cen):,} repositories; status {dict(collections.Counter(r['status'] for r in cen.values()))}")
    both = same_status = same_commit = same_blobs = same_start = n200 = 0
    examples = []
    for path in glob.glob(f"{RQ1_TREES}/*.json"):
        rest = json.load(open(path))
        c = cen.get(rest["repo"].lower())
        if c is None:
            continue
        both += 1
        same_status += (rest["status"] == 200) == (c["status"] == 200)
        if rest["status"] != 200 or c["status"] != 200:
            continue
        n200 += 1
        ok_commit = rest["commit"] == c["commit"]
        ok_blobs = skill_blobs(rest["blobs"]) == skill_blobs(c["blobs"])
        ok_start = (rest.get("start") is None) == (c.get("start") is None) and (
            rest.get("start") is None or skill_blobs(rest["start"].get("blobs")) == skill_blobs(c["start"].get("blobs")))
        same_commit += ok_commit; same_blobs += ok_blobs; same_start += ok_start
        if not (ok_commit and ok_blobs and ok_start) and len(examples) < 8:
            examples.append((hashlib.sha256(rest["repo"].lower().encode()).hexdigest()[:10], ok_commit, ok_blobs, ok_start,
                             rest.get("truncated"), len(skill_blobs(rest["blobs"])), len(skill_blobs(c["blobs"]))))
    print(f"in both: {both:,}; available or not agrees in {same_status:,} ({100 * same_status / both:.1f}%)")
    print(f"available in both: {n200:,}; same commit {100 * same_commit / n200:.1f}%; same SKILL.md paths and SHAs "
          f"{100 * same_blobs / n200:.1f}%; same start-of-window tree {100 * same_start / n200:.1f}%")
    for e in examples:
        print("  differs (hash, commit ok, blobs ok, start ok, REST truncated, REST files, census files):", e)


def estimate() -> None:
    import csv
    import gzip
    import re
    import statistics

    import duckdb

    root = re.compile(r"^(\.[A-Za-z0-9_\-]+)/skills/([^/]+)/SKILL\.md$")
    cen = census()
    ok = {k: r for k, r in cen.items() if r["status"] == 200}
    con = duckdb.connect()
    held = collections.defaultdict(set)
    names = [r["repo"] for r in ok.values()]
    con.execute("CREATE TABLE want(repo VARCHAR)")
    con.executemany("INSERT INTO want VALUES (?)", [(n,) for n in names]) if len(names) < 1000 else con.execute(
        "INSERT INTO want SELECT unnest(?)", [names])
    for repo, path in con.execute("""SELECT repo_full_name, path FROM read_parquet('data/interim/slim/*.parquet')
                                     WHERE repo_full_name IN (SELECT repo FROM want)""").fetchall():
        held[repo.lower()].add(path)
    per, other_thr, other_held, rows = [], 0, 0, 0
    os.makedirs("results", exist_ok=True)
    with gzip.open("results/rebuilt_rows.csv.gz", "wt", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["repo_sha256", "path", "blob_sha", "root_skill_file", "present_throughout", "held_by_dataset"])
        for key in sorted(ok, key=lambda k: hashlib.sha256(k.encode()).hexdigest()):
            rec, h = ok[key], hashlib.sha256(key.encode()).hexdigest()
            end = skill_blobs(rec["blobs"])
            start = None if rec.get("start") is None else skill_blobs(rec["start"].get("blobs"))
            thr = inds = 0
            for path, sha in sorted(end.items()):
                through = start is None or path in start
                is_root, is_held = bool(root.match(path)), path in held[key]
                w.writerow([h, path, sha, int(is_root), int(through), int(is_held)])
                rows += 1
                if through and is_root:
                    thr += 1; inds += is_held
                elif through:
                    other_thr += 1; other_held += is_held
            per.append((thr, inds))
    have = [(t, d) for t, d in per if t > 0]
    n, gone = len(have), len(cen) - len(ok)
    inc = sum(d < t for t, d in have)
    two = [(t, d) for t, d in have if t >= 2]
    files, got = sum(t for t, _ in have), sum(d for _, d in have)
    top = sorted(have, reverse=True)[:5]
    res = {"recorded": len(cen), "available": len(ok), "unavailable": gone, "with_a_file_present_throughout": n,
           "available_without_such_a_file": len(ok) - n, "incomplete_pct": 100 * inc / n,
           "bound_if_unavailable_complete_pct": 100 * inc / (n + gone), "bound_if_unavailable_incomplete_pct": 100 * (inc + gone) / (n + gone),
           "two_or_more": len(two), "two_or_more_share_pct": 100 * len(two) / n, "incomplete_two_or_more_pct": 100 * sum(d < t for t, d in two) / len(two),
           "files": files, "files_held_pct": 100 * got / files, "five_largest_files": [t for t, _ in top],
           "five_largest_share_of_files_pct": 100 * sum(t for t, _ in top) / files,
           "files_held_without_five_pct": 100 * (got - sum(d for _, d in top)) / (files - sum(t for t, _ in top)),
           "median_share_held_pct": 100 * statistics.median(d / t for t, d in have),
           "non_root_files": other_thr, "non_root_held_pct": 100 * other_held / max(other_thr, 1),
           "rebuilt_rows": rows, "rebuilt_rows_root_absent_from_dataset": files - got}
    json.dump(res, open("data/private/census/estimates.json", "w"), indent=1)
    for k, v in res.items():
        print(f"{k}: {v:,.1f}" if isinstance(v, float) else f"{k}: {v}")
    print(f"results/rebuilt_rows.csv.gz: {os.path.getsize('results/rebuilt_rows.csv.gz') / 1e6:.1f} MB")


def outside() -> None:
    """Sample of dataset repositories outside the frame (run log, 2026-12-23, "Outside the frame, design")."""
    import random

    import duckdb

    recs = {}
    with open("data/private/census/outside_v1.jsonl") as fh:
        for line in fh:
            r = json.loads(line)
            recs[r["repo"]] = r
    ok = {k: r for k, r in recs.items() if r["status"] == 200 and r["blobs"] is not None}
    con = duckdb.connect()
    con.execute("CREATE TABLE want(repo VARCHAR)")
    con.execute("INSERT INTO want SELECT unnest(?)", [list(ok)])
    held = collections.defaultdict(set)
    for repo, path in con.execute("""SELECT repo_full_name, path FROM read_parquet('data/interim/slim/*.parquet')
                                     WHERE repo_full_name IN (SELECT repo FROM want)""").fetchall():
        held[repo].add(path)
    per = []
    for k, rec in ok.items():
        end = skill_blobs_any_case(rec["blobs"])
        start = None if rec.get("start") is None else skill_blobs_any_case(rec["start"].get("blobs"))
        thr = [p for p in end if start is None or p in start]
        per.append((len(thr), sum(p in held[k] for p in thr)))
    have = [(t, d) for t, d in per if t > 0]
    n, gone = len(have), len(recs) - len(ok)

    def stats(rows):
        inc = sum(d < t for t, d in rows) / len(rows)
        cov = sum(d for _, d in rows) / sum(t for t, _ in rows)
        return inc, cov
    inc, cov = stats(have)
    rng = random.Random(20261224)
    boot = [stats([have[rng.randrange(n)] for _ in range(n)]) for _ in range(2000)]
    q = lambda xs, a: sorted(xs)[int(a * len(xs))]
    top = sorted(have, reverse=True)[:5]
    rest = sorted(have, reverse=True)[5:]
    print(f"drawn {len(recs):,}; unavailable {gone:,} ({100 * gone / len(recs):.1f}%); available {len(ok):,}; "
          f"with no SKILL.md present throughout {len(ok) - n:,}; measured {n:,}")
    print(f"incomplete: {100 * inc:.1f}% ({100 * q([b[0] for b in boot], .025):.1f} to {100 * q([b[0] for b in boot], .975):.1f}); "
          f"bounds {100 * inc * n / (n + gone):.1f}% to {100 * (inc * n + gone) / (n + gone):.1f}%")
    print(f"files present throughout: {sum(t for t, _ in have):,}; held {100 * cov:.1f}% "
          f"({100 * q([b[1] for b in boot], .025):.1f} to {100 * q([b[1] for b in boot], .975):.1f})")
    print(f"five repositories with most files: {[t for t, _ in top]}; without them incomplete {100 * stats(rest)[0]:.1f}%, held {100 * stats(rest)[1]:.1f}%")
    two = [(t, d) for t, d in have if t >= 2]
    print(f"with two or more files: {100 * len(two) / n:.1f}% of repositories; incomplete {100 * stats(two)[0]:.1f}%; median files per repository {sorted(t for t, _ in have)[n // 2]}")


def skill_blobs_any_case(blobs: dict | None) -> dict:
    return {p: s for p, s in (blobs or {}).items() if p.rsplit("/", 1)[-1].lower() == "skill.md"}


def names() -> None:
    """Census means of skill names from both sources (run log, 2026-12-23, "Census means of skill names, design")."""
    import re

    import duckdb

    root = re.compile(r"^(\.[A-Za-z0-9_\-]+)/skills/([^/]+)/SKILL\.md$")

    def cat(paths: dict) -> tuple:
        copies = collections.defaultdict(list)
        for path, sha in paths.items():
            m = root.match(path)
            if m:
                copies[m.group(2).lower()].append((m.group(1), sha))
        mirrored = [c for c in copies.values() if len({d for d, _ in c}) >= 2]
        diverged = [c for c in mirrored if len({s for _, s in c}) >= 2]
        return len(copies), len(mirrored), len(diverged)
    cen = census()
    ok = {k: r for k, r in cen.items() if r["status"] == 200}
    con = duckdb.connect()
    con.execute("CREATE TABLE want(repo VARCHAR)")
    con.execute("INSERT INTO want SELECT unnest(?)", [[r["repo"] for r in ok.values()]])
    ds = collections.defaultdict(dict)
    for repo, path, sha in con.execute("""SELECT repo_full_name, path, file_sha FROM read_parquet('data/interim/slim/*.parquet')
                                          WHERE repo_full_name IN (SELECT repo FROM want)""").fetchall():
        ds[repo.lower()][path] = sha
    t = d = n = t6 = d6 = tm = dm = tdv = ddv = trm = drm = 0
    for key, rec in ok.items():
        end = {p: s for p, s in (rec["blobs"] or {}).items() if root.match(p)}
        start = None if rec.get("start") is None else rec["start"].get("blobs") or {}
        thr = {p: s for p, s in end.items() if start is None or p in start}
        if not thr:
            continue
        a, b = cat(thr), cat(ds[key])
        n += 1; t += a[0]; d += b[0]; t6 += a[0] >= 6; d6 += b[0] >= 6
        tm += a[1]; dm += b[1]; tdv += a[2]; ddv += b[2]; trm += a[1] > 0; drm += b[1] > 0
    print(f"repositories {n:,}")
    print(f"mean names: tree {t / n:.2f}, dataset {d / n:.2f}, dataset over tree {d / t:.3f}, tree over dataset {t / d:.3f}")
    print(f"six or more names: tree {100 * t6 / n:.1f}%, dataset {100 * d6 / n:.1f}%")
    print(f"mirrored names per 100: tree {100 * tm / n:.1f}, dataset {100 * dm / n:.1f}, ratio {dm / tm:.3f}")
    print(f"diverged names per 100: tree {100 * tdv / n:.1f}, dataset {100 * ddv / n:.1f}, ratio {ddv / tdv:.3f}")
    print(f"repositories with a mirrored name: tree {100 * trm / n:.1f}%, dataset {100 * drm / n:.1f}%, ratio {drm / trm:.3f}")
    print(f"mirrored names diverged: tree {100 * tdv / tm:.1f}%, dataset {100 * ddv / dm:.1f}%")


def copies() -> None:
    """Loss by how many census repositories carry a content (run log, 2026-12-23, "Copies across repositories")."""
    import csv
    import gzip
    import statistics

    shown = {}  # (repository, content) -> does the dataset hold at least one of the files
    with gzip.open("results/rebuilt_rows.csv.gz", "rt", newline="", encoding="utf-8", errors="surrogateescape") as fh:
        for row in csv.DictReader(fh):
            if row["root_skill_file"] == "1" and row["present_throughout"] == "1":
                key = (row["repo_sha256"], row["blob_sha"])
                shown[key] = shown.get(key, False) or row["held_by_dataset"] == "1"
    n, k = collections.Counter(), collections.Counter()
    for (_, sha), held in shown.items():
        n[sha] += 1
        k[sha] += held
    pairs = sum(n.values())
    print(f"contents {len(n):,}; (repository, content) pairs {pairs:,}; shown by the dataset {100 * sum(k.values()) / pairs:.1f}%")
    for label, lo, hi in (("1", 1, 1), ("2 to 9", 2, 9), ("10 to 99", 10, 99), ("100 or more", 100, 10**9)):
        sel = [s for s, c in n.items() if lo <= c <= hi]
        a, b = sum(n[s] for s in sel), sum(k[s] for s in sel)
        print(f"  carried by {label:12s} repositories: contents {len(sel):9,}; pairs {a:9,} ({100 * a / pairs:4.1f}%); shown {100 * b / a:.1f}%")
    top = sorted(n, key=lambda s: (-n[s], s))[:100]
    print(f"100 most carried contents: {n[top[-1]]:,} to {n[top[0]]:,} repositories each; pooled share shown "
          f"{100 * sum(k[s] for s in top) / sum(n[s] for s in top):.1f}%; median {100 * statistics.median(k[s] / n[s] for s in top):.1f}%")


def reconcile() -> None:
    """Sample against census on counts of names (run log, 2026-12-23, "Sample and census counts of names, reconciliation")."""
    import re

    import duckdb
    import numpy as np
    import pandas as pd

    root = re.compile(r"^(\.[A-Za-z0-9_\-]+)/skills/([^/]+)/SKILL\.md$")

    def cat(paths: dict) -> tuple:
        copies = collections.defaultdict(list)
        for path, sha in paths.items():
            m = root.match(path)
            if m:
                copies[m.group(2).lower()].append((m.group(1), sha))
        mirrored = [c for c in copies.values() if len({d for d, _ in c}) >= 2]
        diverged = [c for c in mirrored if len({s for _, s in c}) >= 2]
        return len(mirrored), len(diverged)
    cen = census()
    ok = {k: r for k, r in cen.items() if r["status"] == 200}
    con = duckdb.connect()
    con.execute("CREATE TABLE want(repo VARCHAR)")
    con.execute("INSERT INTO want SELECT unnest(?)", [[r["repo"] for r in ok.values()]])
    ds = collections.defaultdict(dict)
    for repo, path, sha in con.execute("""SELECT repo_full_name, path, file_sha FROM read_parquet('data/interim/slim/*.parquet')
                                          WHERE repo_full_name IN (SELECT repo FROM want)""").fetchall():
        ds[repo.lower()][path] = sha
    val = {}  # repository -> (tree mirrored, tree diverged, dataset mirrored, dataset diverged), or None without a file throughout
    for key, rec in ok.items():
        end = {p: s for p, s in (rec["blobs"] or {}).items() if root.match(p)}
        start = None if rec.get("start") is None else rec["start"].get("blobs") or {}
        thr = {p: s for p, s in end.items() if start is None or p in start}
        val[key] = cat(thr) + cat(ds[key]) if thr else None
    names4 = ("tree mirrored", "tree diverged", "dataset mirrored", "dataset diverged")

    def per100(num, den):
        return 100 * num / den

    # (a) the same sampled repositories, read twice
    per = pd.read_csv("data/private/rq1/per_repo.csv")
    per = per[per.throughout > 0].copy()
    per["key"] = per.repo.str.lower()
    both = per[[val.get(k) is not None for k in per.key]].copy()
    cv = np.array([val[k] for k in both.key], dtype=float)
    rv = both[["tree_mirrored", "tree_diverged", "ds_mirrored", "ds_diverged"]].to_numpy(float)
    print(f"(a) sampled repositories with a file present throughout: REST read {len(per):,}; also in the census read {len(both):,}")
    for j, nm in enumerate(names4):
        print(f"    {nm}: equal in {100 * (cv[:, j] == rv[:, j]).mean():.1f}% of repositories; totals REST {rv[:, j].sum():.0f}, census {cv[:, j].sum():.0f}")
    w = both.weight.to_numpy(float)
    wa = per.weight.to_numpy(float)
    ra = per[["tree_mirrored", "tree_diverged", "ds_mirrored", "ds_diverged"]].to_numpy(float)
    real = [per100((w * cv[:, j]).sum(), w.sum()) for j in range(4)]  # the real sample, measured from the census reads, as the draws of (c) are
    print("    weighted per 100, REST read, all sampled: " + ", ".join(f"{nm} {per100((wa * ra[:, j]).sum(), wa.sum()):.1f}" for j, nm in enumerate(names4)))
    print("    weighted per 100, REST read, those in both: " + ", ".join(f"{nm} {per100((w * rv[:, j]).sum(), w.sum()):.1f}" for j, nm in enumerate(names4)))
    print("    weighted per 100, census read, those in both: " + ", ".join(f"{nm} {per100((w * cv[:, j]).sum(), w.sum()):.1f}" for j, nm in enumerate(names4)))

    # (b) concentration in the census
    allv = np.array([v for v in val.values() if v is not None], dtype=float)
    print(f"(b) census repositories with a file present throughout: {len(allv):,}")
    for j in (0, 1):
        col = np.sort(allv[:, j])[::-1]
        tot = col.sum()
        print(f"    {names4[j]}: total {tot:,.0f} ({per100(tot, len(col)):.1f} per 100); repositories with any {int((col > 0).sum()):,}; largest {col[0]:,.0f}; "
              + "; ".join(f"top {k:,} hold {100 * col[:k].sum() / tot:.1f}%" for k in (10, 100, 1000)))

    # (c) sampling distribution of the sample's design, drawn from the frame and measured from the census reads
    ws = pd.DataFrame(con.execute("SELECT repo, p1, p2, n_dirs, n_names FROM read_parquet('data/interim/working_set.parquet')").fetchall(),
                      columns=["repo", "p1", "p2", "n_dirs", "n_names"])
    ws = ws[ws.p1.astype(bool)].sort_values("repo").reset_index(drop=True)
    ws["p2"] = ws.p2.astype(bool)
    st = pd.Series("p2_1dir_1name", index=ws.index)
    st[(ws.n_dirs == 1) & (ws.n_names >= 2)] = "p2_1dir_2plus"
    st[ws.n_dirs >= 2] = "p2_2plus_dirs"
    st[~ws.p2] = "not_p2"
    alloc = {"p2_1dir_1name": 400, "p2_1dir_2plus": 800, "p2_2plus_dirs": 800, "not_p2": 300}
    keys = ws.repo.str.lower().to_numpy()
    cells = {}
    for name in alloc:
        ks = keys[(st == name).to_numpy()]
        avail = np.array([k in ok for k in ks])
        has = np.array([val.get(k) is not None for k in ks])
        v = np.array([val[k] if val.get(k) is not None else (0, 0, 0, 0) for k in ks], dtype=float)
        cells[name] = (avail, has, v)
        print(f"(c) stratum {name}: frame {len(ks):,}; available {int(avail.sum()):,}; with a file throughout {int(has.sum()):,}")
    num = sum(len(a) / a.sum() * v.sum(axis=0) for a, h, v in cells.values())
    den = sum(len(a) / a.sum() * h.sum() for a, h, v in cells.values())
    pop = 100 * num / den
    print("    frame value, weighted by stratum for the unavailable: " + ", ".join(f"{nm} {pop[j]:.1f}" for j, nm in enumerate(names4)))
    rng = np.random.default_rng(20261223)
    sims = np.empty((2000, 4))
    for r in range(2000):
        nu, de = np.zeros(4), 0.0
        for name, n in alloc.items():
            avail, has, v = cells[name]
            idx = rng.choice(len(avail), size=n, replace=False)
            wt = len(avail) / avail[idx].sum()
            nu += wt * v[idx].sum(axis=0)
            de += wt * has[idx].sum()
        sims[r] = 100 * nu / de
    stats = {"tree mirrored": (sims[:, 0], real[0]), "dataset mirrored": (sims[:, 2], real[2]),
             "mirrored, tree minus dataset": (sims[:, 0] - sims[:, 2], real[0] - real[2]),
             "mirrored, dataset over tree": (sims[:, 2] / sims[:, 0], real[2] / real[0]),
             "tree diverged": (sims[:, 1], real[1]), "dataset diverged": (sims[:, 3], real[3]),
             "diverged, tree minus dataset": (sims[:, 1] - sims[:, 3], real[1] - real[3]),
             "diverged, dataset over tree": (sims[:, 3] / sims[:, 1], real[3] / real[1])}
    for nm, (x, obs) in stats.items():
        lo, med, hi = np.percentile(x, [2.5, 50, 97.5])
        print(f"    {nm}: 2.5th {lo:.2f}, median {med:.2f}, 97.5th {hi:.2f}, mean {x.mean():.2f}; the sample's estimate {obs:.2f} is at percentile {100 * (x <= obs).mean():.1f}")


if __name__ == "__main__":
    {"validate": validate, "estimate": estimate, "outside": outside, "names": names, "copies": copies, "reconcile": reconcile}.get((sys.argv[1:] or [""])[0], lambda: sys.exit(__doc__))()
