"""What the dataset's discovered_at timestamps show about how the search ran. (run log, 2026-12-22)

    uv run python src/discovery_trace.py fetch      # four columns of every artifacts part, into data/private/
    uv run python src/discovery_trace.py explore    # rows first found by each run, by size; dataset side only
    uv run python src/discovery_trace.py sample     # sampled files: share missing by how many walks covered their size
    uv run python src/discovery_trace.py crosstab   # share missing by rows at the size and copies of the content
    uv run python src/discovery_trace.py within     # copied against unique content within one byte size
    uv run python src/discovery_trace.py engine     # predictions from the search engine's published design
    uv run python src/discovery_trace.py repos      # share missing by how much of a repository is copied content
    uv run python src/discovery_trace.py verify     # checks of the account: growth, confounders, unlisted repositories
    uv run python src/discovery_trace.py robust     # the two-factor table on other populations and thresholds
    uv run python src/discovery_trace.py rank       # repository rank, repository-averaged rates, every boundary
    uv run python src/discovery_trace.py extras     # attribution, the size histogram, run 7's stamps, stamps in twice-walked ranges
"""
import json
import os
import sys
import urllib.request

import duckdb
import numpy as np
import pandas as pd

REVISION = "8eea51573fbc6064ac48164417a262017ce68d0c"  # v1.1; the v1.0 revision is no longer served
BASE = "https://huggingface.co/datasets/mvaccargiu/gitskills"
OUT = "data/private/discovered"
SHA_SIZE = "data/interim/sha_size/*.parquet"


def fetch() -> None:
    os.makedirs(OUT, exist_ok=True)
    parts = sorted(f["path"] for f in json.load(urllib.request.urlopen(f"{BASE.replace('/datasets/', '/api/datasets/')}/tree/{REVISION}/data/artifacts")))
    con = duckdb.connect()
    con.execute("INSTALL httpfs; LOAD httpfs;")
    for p in parts:
        dest = f"{OUT}/{os.path.basename(p)}"
        if os.path.exists(dest):
            continue
        n = con.execute(f"""COPY (SELECT repo_full_name AS repo, path, file_sha AS sha, discovered_at
                                  FROM read_parquet('{BASE}/resolve/{REVISION}/{p}')) TO '{dest}.tmp' (FORMAT parquet)""").fetchone()[0]
        os.replace(f"{dest}.tmp", dest)
        print(f"{os.path.basename(p)}: {n:,} rows", flush=True)




RUN_STARTS = ["2026-07-09 18:07:00+00", "2026-07-12 06:59:00+00", "2026-07-13 12:52:00+00", "2026-07-14 18:04:00+00",
              "2026-07-20 05:28:00+00", "2026-07-20 07:38:00+00"]  # a row belongs to run k+1 from RUN_STARTS[k] on
REQUERIED = (3366, 3913, 4201, 4440, 7068, 18676)  # run 7, second stamp
ZONES = [("one walk    151 to 3,054", 151, 3054), ("two walks 3,055 to 3,509", 3055, 3509), ("one walk  3,510 to 5,167", 3510, 5167),
         ("two walks 5,168 to 5,801", 5168, 5801), ("two walks 5,802 to 6,994", 5802, 6994), ("two walks 6,995 to 7,133", 6995, 7133),
         ("one walk  7,134 and above", 7134, 10**9)]
CONTRASTS = [((2600, 3054), (3055, 3509)), ((3510, 3964), (3055, 3509)), ((4713, 5167), (5168, 5622)), ((7134, 7588), (6679, 7133))]


def trace(con) -> None:
    con.execute("SET TimeZone = 'UTC'")
    case = " ".join(f"WHEN t < TIMESTAMPTZ '{s}' THEN {k + 1}" for k, s in enumerate(RUN_STARTS))
    con.execute(f"""CREATE OR REPLACE TABLE r AS
        SELECT a.repo, a.path, a.sha, s.size, CASE {case} ELSE 7 END AS run
        FROM (SELECT repo, path, sha, CAST(discovered_at AS TIMESTAMPTZ) AS t FROM read_parquet('{OUT}/*.parquet')) a
        LEFT JOIN (SELECT file_sha, any_value(size) AS size FROM read_parquet('{SHA_SIZE}') GROUP BY 1) s ON s.file_sha = a.sha""")


def explore() -> None:
    con = duckdb.connect()
    trace(con)
    print(con.execute("SELECT run, count(*) AS n, min(size) AS smallest, max(size) AS largest FROM r GROUP BY 1 ORDER BY 1").fetchdf().to_string(index=False))
    rows = []
    for name, a, b in [("3 to 150", 3, 150)] + ZONES:
        d = dict(con.execute(f"SELECT run, count(*) FROM r WHERE size BETWEEN {a} AND {b} GROUP BY 1").fetchall())
        rows.append({"zone": name, **{f"run {k}": d.get(k, 0) for k in range(1, 8)}})
    print(pd.DataFrame(rows).to_string(index=False))
    print(con.execute("""SELECT run, max(n) AS most_rows_at_one_size, count(*) FILTER (WHERE n > 1000) AS sizes_over_1000
                         FROM (SELECT run, size, count(*) AS n FROM r GROUP BY 1, 2) GROUP BY 1 ORDER BY 1""").fetchdf().to_string(index=False))


def sample() -> None:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from held_vs_missing import RQ1, files_table
    from rq1_estimate import REPLICATES, SEED, replicate_indices
    per = pd.read_csv(f"{RQ1}/per_repo.csv").reset_index(drop=True)
    w, idx, n = per.weight.to_numpy(float), replicate_indices(per, REPLICATES, SEED), len(per)
    f = files_table(per)
    f = f[~f["size"].isin(REQUERIED)].reset_index(drop=True)
    p2 = per.p2_fallback.to_numpy(bool)[f.i.to_numpy()]

    def rate(sel):
        num = np.bincount(f.i[sel & f.missing], minlength=n).astype(float)
        den = np.bincount(f.i[sel], minlength=n).astype(float)
        return (w * num).sum() / (w * den).sum(), (w * num)[idx].sum(axis=1) / (w * den)[idx].sum(axis=1), int(sel.sum())

    def show(label, sel):
        e, b, k = rate(sel)
        return f"{label:26s} {e:.3f} ({np.nanpercentile(b, 2.5):.3f} to {np.nanpercentile(b, 97.5):.3f}) n={k:,}"

    for dom, m in (("P1", np.ones(len(f), bool)), ("published P2", p2)):
        print(f"\n{dom}: share missing by zone")
        for name, a, b in ZONES:
            print("  " + show(name, m & f["size"].between(a, b).to_numpy()))
        print(f"{dom}: contrasts, one walk minus two walks")
        one_all, two_all = np.zeros(len(f), bool), np.zeros(len(f), bool)
        for (a1, b1), (a2, b2) in CONTRASTS:
            s1, s2 = m & f["size"].between(a1, b1).to_numpy(), m & f["size"].between(a2, b2).to_numpy()
            (e1, bb1, k1), (e2, bb2, k2) = rate(s1), rate(s2)
            d = bb1 - bb2
            print(f"  {a1:,}-{b1:,} {e1:.3f} (n={k1:,}) against {a2:,}-{b2:,} {e2:.3f} (n={k2:,}): {e1 - e2:+.3f} ({np.nanpercentile(d, 2.5):+.3f} to {np.nanpercentile(d, 97.5):+.3f})")
            one_all |= s1
            two_all |= s2
        (e1, bb1, k1), (e2, bb2, k2) = rate(one_all), rate(two_all)
        d = bb1 - bb2
        print(f"  pooled: one walk {e1:.3f} (n={k1:,}), two walks {e2:.3f} (n={k2:,}): {e1 - e2:+.3f} ({np.nanpercentile(d, 2.5):+.3f} to {np.nanpercentile(d, 97.5):+.3f})")

    con = duckdb.connect()
    trace(con)
    con.execute("CREATE TABLE k AS SELECT sha, count(DISTINCT repo) AS repos FROM r GROUP BY 1")
    print("\ndataset side: share of rows whose content is held under another repository, first walk against the second walk's additions")
    for name, a, b, first, second in (("3,055 to 3,509", 3055, 3509, "(2)", "(3)"), ("5,168 to 5,801", 5168, 5801, "(3)", "(7)"),
                                      ("5,802 to 6,994", 5802, 6994, "(4)", "(7)"), ("6,995 to 7,133", 6995, 7133, "(5)", "(7)")):
        q = con.execute(f"""SELECT avg((k.repos > 1)::INT) FILTER (WHERE r.run IN {first}), count(*) FILTER (WHERE r.run IN {first}),
                                   avg((k.repos > 1)::INT) FILTER (WHERE r.run IN {second}), count(*) FILTER (WHERE r.run IN {second})
                            FROM r JOIN k USING (sha) WHERE r.size BETWEEN {a} AND {b} AND r.size NOT IN {REQUERIED}""").fetchone()
        print(f"  {name}: first walk {q[0]:.3f} of {q[1]:,} rows; second walk's additions {q[2]:.3f} of {q[3]:,} rows")


def crosstab() -> None:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from held_vs_missing import RQ1, SLIM, files_table
    from rq1_estimate import REPLICATES, SEED, replicate_indices
    per = pd.read_csv(f"{RQ1}/per_repo.csv").reset_index(drop=True)
    w, n = per.weight.to_numpy(float), len(per)
    f = files_table(per)
    con = duckdb.connect()
    con.register("want", f[["sha"]].drop_duplicates())
    occ = con.execute(f"""SELECT file_sha AS sha, repo_full_name AS repo FROM read_parquet('{SLIM}')
                          WHERE file_sha IN (SELECT sha FROM want) GROUP BY 1, 2""").fetchdf()
    repos = occ.groupby("sha").repo.agg(set).to_dict()
    f["others"] = [len(repos.get(s, set()) - {r}) for s, r in zip(f.sha, f.repo)]
    f["at_size"] = f["size"].map(pd.read_csv("data/interim/size_profile.csv").set_index("size").occurrences).fillna(0)
    f["crowd"] = pd.cut(f.at_size, [-1, 99, 299, 499, 899, 10**9], labels=["under 100", "100-299", "300-499", "500-899", "900+"])
    f["copies"] = pd.cut(f.others, [-1, 0, 9, 99, 10**9], labels=["0", "1-9", "10-99", "100+"])
    p2 = per.p2_fallback.to_numpy(bool)[f.i.to_numpy()]
    for dom, m in (("P1", np.ones(len(f), bool)), ("published P2", p2)):
        print(f"\n{dom}: weighted share missing (files); rows: dataset rows at the file's size; columns: other repositories holding the content")
        g = f[m]
        out = {}
        for (cr, cp), sub in g.groupby(["crowd", "copies"], observed=False):
            if len(sub) < 30:
                out[(cr, cp)] = f"   -    ({len(sub)})"
                continue
            num = np.bincount(sub.i[sub.missing], minlength=n).astype(float)
            den = np.bincount(sub.i, minlength=n).astype(float)
            out[(cr, cp)] = f"{(w * num).sum() / (w * den).sum():.3f} ({len(sub):,})"
        print(pd.Series(out).unstack().to_string())


def within() -> None:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from held_vs_missing import RQ1, SLIM, files_table
    from rq1_estimate import REPLICATES, SEED, replicate_indices
    per = pd.read_csv(f"{RQ1}/per_repo.csv").reset_index(drop=True)
    w, idx, n = per.weight.to_numpy(float), replicate_indices(per, REPLICATES, SEED), len(per)
    f = files_table(per)
    con = duckdb.connect()
    con.register("want", f[["sha"]].drop_duplicates())
    occ = con.execute(f"""SELECT file_sha AS sha, repo_full_name AS repo FROM read_parquet('{SLIM}')
                          WHERE file_sha IN (SELECT sha FROM want) GROUP BY 1, 2""").fetchdf()
    repos = occ.groupby("sha").repo.agg(set).to_dict()
    f["others"] = [len(repos.get(s, set()) - {r}) for s, r in zip(f.sha, f.repo)]
    p2 = per.p2_fallback.to_numpy(bool)[f.i.to_numpy()]
    mult = np.stack([np.bincount(r, minlength=n) for r in idx]).astype(float) * w  # replicate weights, one row each

    for dom, m in (("P1", np.ones(len(f), bool)), ("published P2", p2)):
        g = f[m & ((f.others == 0) | (f.others >= 10))].copy()
        g["copied"] = g.others >= 10
        both = g.groupby("size").copied.agg(["min", "max"])
        g = g[g["size"].isin(both.index[(both["min"] == 0) & (both["max"] == 1)])]
        sizes = {s: k for k, s in enumerate(sorted(g["size"].unique()))}
        col = g["size"].map(sizes).to_numpy()

        def mat(sel):  # repositories by sizes: file counts
            a = np.zeros((n, len(sizes)))
            np.add.at(a, (g.i.to_numpy()[sel], col[sel]), 1.0)
            return a
        a1, n1 = mat((g.copied & g.missing).to_numpy()), mat(g.copied.to_numpy())
        a0, n0 = mat((~g.copied & g.missing).to_numpy()), mat((~g.copied).to_numpy())

        def mh(wt):  # wt: replicates by repositories
            A1, N1, A0, N0 = wt @ a1, wt @ n1, wt @ a0, wt @ n0
            T = N1 + N0
            ok = (N1 > 0) & (N0 > 0)
            num = np.where(ok, (A1 * N0 - A0 * N1) / np.where(T > 0, T, 1), 0).sum(axis=1)
            den = np.where(ok, N1 * N0 / np.where(T > 0, T, 1), 0).sum(axis=1)
            return num / den, (A1.sum(axis=1) / N1.sum(axis=1)), (A0.sum(axis=1) / N0.sum(axis=1))
        e, r1, r0 = mh(w[None, :])
        b, _, _ = mh(mult)
        print(f"\n{dom}: {len(sizes):,} byte sizes with sampled files of both kinds ({int(g.copied.sum()):,} files with content in 10 or more "
              f"other repositories, {int((~g.copied).sum()):,} with content in none)")
        print(f"  share missing at those sizes: copied {r1[0]:.3f}, unique {r0[0]:.3f}")
        print(f"  difference within a byte size (Mantel-Haenszel): {e[0]:+.3f} ({np.nanpercentile(b, 2.5):+.3f} to {np.nanpercentile(b, 97.5):+.3f})")

        u = f[m & (f.others == 0)]
        print(f"{dom}: content held in no other repository, share missing by size")
        for lo, hi in ((0, 1499), (1500, 3054), (3055, 5167), (5168, 7133), (7134, 9999), (10000, 19999), (20000, 10**9)):
            sub = u[u["size"].between(lo, hi)]
            num = np.bincount(sub.i[sub.missing], minlength=n).astype(float)
            den = np.bincount(sub.i, minlength=n).astype(float)
            bb = (w * num)[idx].sum(axis=1) / (w * den)[idx].sum(axis=1)
            print(f"  {lo:>6,} to {hi if hi < 10**9 else 'up':<7} {(w * num).sum() / (w * den).sum():.3f} ({np.nanpercentile(bb, 2.5):.3f} to {np.nanpercentile(bb, 97.5):.3f}) n={len(sub):,}")


def engine() -> None:
    """Predictions from the search engine's published design. (run log, 2026-12-22)"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from held_vs_missing import RQ1, SLIM, files_table
    from rq1_estimate import REPLICATES, SEED, replicate_indices
    con = duckdb.connect()
    trace(con)
    print("1. shards: distinct contents by the first two hex digits of the blob SHA")
    for label, cond in (("all sizes", "TRUE"), ("3,055 to 5,167 bytes", "size BETWEEN 3055 AND 5167"), ("7,134 bytes and above", "size >= 7134")):
        d = con.execute(f"SELECT substr(sha, 1, 2) AS p, count(DISTINCT sha) AS n FROM r WHERE {cond} GROUP BY 1").fetchdf()
        exp = d.n.sum() / 256
        chi = float(((d.n - exp) ** 2 / exp).sum())
        print(f"   {label:24s} prefixes {len(d)}, contents {int(d.n.sum()):,}, expected per prefix {exp:,.0f}, smallest {int(d.n.min()):,}, largest {int(d.n.max()):,}, chi-square {chi:,.0f} (255 expected)")
    print("4. location lists: rows per content")
    print("   largest:", con.execute("SELECT count(*) AS n FROM r GROUP BY sha ORDER BY n DESC LIMIT 12").fetchdf().n.tolist())
    print("   largest within one run:", con.execute("SELECT count(*) AS n FROM r GROUP BY sha, run ORDER BY n DESC LIMIT 12").fetchdf().n.tolist())

    per = pd.read_csv(f"{RQ1}/per_repo.csv").reset_index(drop=True)
    w, idx, n = per.weight.to_numpy(float), replicate_indices(per, REPLICATES, SEED), len(per)
    f = files_table(per)
    con.register("want", f[["sha"]].drop_duplicates())
    occ = con.execute(f"""SELECT file_sha AS sha, repo_full_name AS repo FROM read_parquet('{SLIM}')
                          WHERE file_sha IN (SELECT sha FROM want) GROUP BY 1, 2""").fetchdf()
    held_by = occ.groupby("sha").repo.agg(set).to_dict()
    f["others"] = [len(held_by.get(s, set()) - {r}) for s, r in zip(f.sha, f.repo)]
    meta = pd.read_parquet("data/interim/repos.parquet", columns=["full_name", "stars", "created_at"]).rename(columns={"full_name": "repo"})
    f = f.merge(meta, on="repo", how="left")

    def share(sel):
        num = np.bincount(f.i[sel & f.missing], minlength=n).astype(float)
        den = np.bincount(f.i[sel], minlength=n).astype(float)
        b = (w * num)[idx].sum(axis=1) / (w * den)[idx].sum(axis=1)
        return f"{(w * num).sum() / (w * den).sum():.3f} ({np.nanpercentile(b, 2.5):.3f} to {np.nanpercentile(b, 97.5):.3f}) n={int(sel.sum()):,}"

    print("\n1. shards, sample side (P1): share missing by first hex digit of the blob SHA")
    print("   " + "  ".join(f"{h}:{share((f.sha.str[0] == h).to_numpy()).split(' ')[0]}" for h in "0123456789abcdef"))
    copied, unique = (f.others >= 10).to_numpy(), (f.others == 0).to_numpy()
    print("\n2. score order (P1), content held in 10 or more other repositories: share missing")
    for label, sel in (("stars 0", f.stars.fillna(0) == 0), ("stars 1 to 9", f.stars.between(1, 9)), ("stars 10 to 99", f.stars.between(10, 99)), ("stars 100 and over", f.stars >= 100),
                       ("created before 2026", f.created_at < "2026-01-01"), ("created January to March 2026", f.created_at.between("2026-01-01", "2026-03-31T23:59:59Z")),
                       ("created April 2026 on", f.created_at >= "2026-04-01")):
        print(f"   {label:30s} copied {share(copied & sel.to_numpy())} | unique {share(unique & sel.to_numpy())}")

    print("\n3. deltas (P1): copied against unique content inside one repository")
    g = f[copied | unique].copy()
    g["copied"] = g.others >= 10
    both = g.groupby("i").copied.agg(["min", "max"])
    g = g[g.i.isin(both.index[(both["min"] == 0) & (both["max"] == 1)])]
    t = g.groupby("i").apply(lambda x: pd.Series({"a1": (x.copied & x.missing).sum(), "n1": x.copied.sum(), "a0": (~x.copied & x.missing).sum(), "n0": (~x.copied).sum()}))
    v = np.zeros((n, 4))
    v[t.index.to_numpy()] = t[["a1", "n1", "a0", "n0"]].to_numpy(float)
    a1, n1, a0, n0 = v.T
    tot = np.where(n1 + n0 > 0, n1 + n0, 1)
    num, den = w * (a1 * n0 - a0 * n1) / tot, w * n1 * n0 / tot
    b = num[idx].sum(axis=1) / den[idx].sum(axis=1)
    print(f"   {len(t):,} repositories with both kinds ({int(n1.sum()):,} copied files, {int(n0.sum()):,} unique); missing: copied {(w * a1).sum() / (w * n1).sum():.3f}, unique {(w * a0).sum() / (w * n0).sum():.3f}")
    print(f"   difference within a repository (Mantel-Haenszel): {num.sum() / den.sum():+.3f} ({np.nanpercentile(b, 2.5):+.3f} to {np.nanpercentile(b, 97.5):+.3f})")


def repos() -> None:
    """Is the copying pattern a property of repositories? (run log, 2026-12-22, follow-up to prediction 3)"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from held_vs_missing import RQ1, SLIM, files_table
    from rq1_estimate import REPLICATES, SEED, replicate_indices
    per = pd.read_csv(f"{RQ1}/per_repo.csv").reset_index(drop=True)
    w, idx, n = per.weight.to_numpy(float), replicate_indices(per, REPLICATES, SEED), len(per)
    f = files_table(per)
    con = duckdb.connect()
    con.register("want", f[["sha"]].drop_duplicates())
    occ = con.execute(f"""SELECT file_sha AS sha, repo_full_name AS repo FROM read_parquet('{SLIM}')
                          WHERE file_sha IN (SELECT sha FROM want) GROUP BY 1, 2""").fetchdf()
    held_by = occ.groupby("sha").repo.agg(set).to_dict()
    f["others"] = [len(held_by.get(s, set()) - {r}) for s, r in zip(f.sha, f.repo)]
    f["copied"], f["unique"] = f.others >= 10, f.others == 0
    t = f.groupby("i").agg(files=("missing", "size"), miss=("missing", "sum"), copied=("copied", "sum"))
    t["share"] = t.copied / t.files
    t["group"] = np.select([t.share == 0, t.share < 0.5, t.share < 1], ["none copied", "under half copied", "half or more, not all"], "all copied")
    grp = np.full(n, "", dtype=object)
    grp[t.index.to_numpy()] = t.group.to_numpy()
    fg = grp[f.i.to_numpy()]

    def ratio(num, den):
        b = (w * num)[idx].sum(axis=1) / (w * den)[idx].sum(axis=1)
        return f"{(w * num).sum() / (w * den).sum():.3f} ({np.nanpercentile(b, 2.5):.3f} to {np.nanpercentile(b, 97.5):.3f})"

    cnt = lambda sel: np.bincount(f.i[sel], minlength=n).astype(float)  # noqa: E731
    allmiss, allheld = np.zeros(n), np.zeros(n)
    allmiss[t.index.to_numpy()], allheld[t.index.to_numpy()] = (t.miss == t.files).to_numpy(float), (t.miss == 0).to_numpy(float)
    for g in ("none copied", "under half copied", "half or more, not all", "all copied"):
        m = (grp == g).astype(float)
        sel = fg == g
        print(f"{g:24s} repositories {int(m.sum()):5,d} (weighted share {ratio(m, (grp != '').astype(float)).split(' ')[0]}), files {int(sel.sum()):6,d}")
        print(f"{'':24s} files missing {ratio(cnt(sel & f.missing), cnt(sel))}; unique files missing {ratio(cnt(sel & f.unique & f.missing), cnt(sel & f.unique)) if (sel & f.unique).sum() >= 30 else '-'}")
        print(f"{'':24s} repositories complete {ratio(m * allheld, m)}; every file missing {ratio(m * allmiss, m)}")



def solve_q(h: float, k: int) -> float:
    """Per-file miss rate q with (1 - q) / (1 - q**k) = h: the share held among repositories with at least one file held."""
    lo, hi = 1e-9, 1 - 1e-9  # the left side falls from 1 to 1/k as q rises
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if (1 - mid) / (1 - mid ** k) > h else (lo, mid)
    return (lo + hi) / 2


def verify() -> None:
    """Checks of the three-part account. (run log, 2026-12-22)"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from held_vs_missing import RQ1, SLIM, files_table
    from rq1_estimate import REPLICATES, SEED, replicate_indices
    con = duckdb.connect()
    trace(con)
    con.execute("CREATE TABLE m AS SELECT full_name AS repo, created_at, pushed_at FROM read_parquet('data/interim/repos.parquet')")
    print("V1. rows added by a second walk: were the files already there?")
    for name, a, b, second, t0 in (("3,055 to 3,509", 3055, 3509, 3, "2026-07-09T18:07"), ("5,168 to 5,801", 5168, 5801, 7, "2026-07-12T06:59"),
                                   ("5,802 to 6,994", 5802, 6994, 7, "2026-07-13T12:52"), ("6,995 to 7,133", 6995, 7133, 7, "2026-07-14T18:04")):
        q = con.execute(f"""SELECT count(*), avg((m.pushed_at < '{t0}')::INT), avg((m.created_at >= '{t0}')::INT), avg((m.pushed_at IS NULL)::INT)
                            FROM r LEFT JOIN m USING (repo) WHERE r.size BETWEEN {a} AND {b} AND r.run = {second} AND r.size NOT IN {REQUERIED}""").fetchone()
        print(f"   {name}: {q[0]:,} rows added; last push before the first walk began {q[1]:.3f}; repository created after it began {q[2]:.3f}; no push date {q[3]:.3f}")

    per = pd.read_csv(f"{RQ1}/per_repo.csv").reset_index(drop=True)
    w, idx, n = per.weight.to_numpy(float), replicate_indices(per, REPLICATES, SEED), len(per)
    f = files_table(per)
    f = f[~f["size"].isin(REQUERIED)].reset_index(drop=True)
    con.register("want", f[["sha"]].drop_duplicates())
    occ = con.execute(f"""SELECT file_sha AS sha, repo_full_name AS repo FROM read_parquet('{SLIM}')
                          WHERE file_sha IN (SELECT sha FROM want) GROUP BY 1, 2""").fetchdf()
    held_by = occ.groupby("sha").repo.agg(set).to_dict()
    f["others"] = [len(held_by.get(s, set()) - {r}) for s, r in zip(f.sha, f.repo)]
    t = f.groupby("i").agg(files=("missing", "size"), copied=("others", lambda x: (x >= 10).sum()))
    share = np.full(n, np.nan)
    share[t.index.to_numpy()] = (t.copied / t.files).to_numpy()
    nfiles = np.zeros(n)
    nfiles[t.index.to_numpy()] = t.files.to_numpy()
    meta = pd.read_parquet("data/interim/repos.parquet", columns=["full_name", "created_at"]).rename(columns={"full_name": "repo"})
    created = per[["repo"]].merge(meta, on="repo", how="left").created_at.fillna("")
    period = np.select([created < "2026-01-01", created < "2026-04-01"], [0, 1], 2)
    fi = f.i.to_numpy()
    f["rshare"], f["rsize"], f["period"] = share[fi], np.digitize(nfiles[fi], [6, 12, 24]), period[fi]
    f["zone"] = np.digitize(f["size"], [z[1] for z in ZONES])  # 0 below 151, then the seven zones

    def rate(sel):
        num = np.bincount(f.i[sel & f.missing], minlength=n).astype(float)
        den = np.bincount(f.i[sel], minlength=n).astype(float)
        b = (w * num)[idx].sum(axis=1) / (w * den)[idx].sum(axis=1)
        return f"{(w * num).sum() / (w * den).sum():.3f} ({np.nanpercentile(b, 2.5):.3f} to {np.nanpercentile(b, 97.5):.3f}) n={int(sel.sum()):,}"

    print("\nV2. repositories with no widely copied content: share missing by walk zone")
    none = (f.rshare == 0).to_numpy()
    for k, (name, a, b) in enumerate(ZONES, 1):
        print(f"   {name:26s} {rate(none & (f.zone == k).to_numpy())}")

    mult = np.stack([np.bincount(r, minlength=n) for r in idx]).astype(float) * w

    def mh(g, exposed, label):
        strata = (g.zone * 100 + g.rsize * 10 + g.period).to_numpy()
        ids = {s: k for k, s in enumerate(np.unique(strata))}
        col = np.array([ids[s] for s in strata])

        def mat(sel):
            a = np.zeros((n, len(ids)))
            np.add.at(a, (g.i.to_numpy()[sel], col[sel]), 1.0)
            return a
        e, mi = exposed.to_numpy(), g.missing.to_numpy()
        a1, n1, a0, n0 = mat(e & mi), mat(e), mat(~e & mi), mat(~e)

        def est(wt):
            A1, N1, A0, N0 = wt @ a1, wt @ n1, wt @ a0, wt @ n0
            T = np.where(N1 + N0 > 0, N1 + N0, 1)
            ok = (N1 > 0) & (N0 > 0)
            return np.where(ok, (A1 * N0 - A0 * N1) / T, 0).sum(axis=1) / np.where(ok, N1 * N0 / T, 0).sum(axis=1), A1.sum(axis=1) / N1.sum(axis=1), A0.sum(axis=1) / N0.sum(axis=1)
        (d, r1, r0), (bd, _, _) = est(w[None, :]), est(mult)
        print(f"   {label}: crude {r1[0]:.3f} (n={int(e.sum()):,}) against {r0[0]:.3f} (n={int((~e).sum()):,}); within strata {d[0]:+.3f} ({np.nanpercentile(bd, 2.5):+.3f} to {np.nanpercentile(bd, 97.5):+.3f})")

    print("\nV3. unique files only, stratified by walk zone, repository size and creation period")
    u = f[(f.others == 0) & ((f.rshare == 0) | (f.rshare >= 0.5))]
    mh(u, u.rshare >= 0.5, "repositories half or more copied against none copied")
    v = f[(f.rshare == 0) & (f.period != 1)].copy()
    v["period"] = 0  # the exposure; strata keep zone and size
    mh(v, pd.Series(period[v.i.to_numpy()] == 2, index=v.index), "created April 2026 on against before 2026 (no copied content)")

    print("\nV4. repositories unchanged in the window: files held, and the per-file miss rate implied by zero truncation")
    t2 = f.groupby("i").agg(nf=("missing", "size"), held=("missing", lambda x: (~x).sum()))
    ok = np.zeros(n, bool)
    ok[t2.index.to_numpy()] = True
    unchanged = ~per.changed_in_window.to_numpy(bool)
    for label, cond in (("all repositories", np.ones(n, bool)), ("no widely copied content", np.nan_to_num(share, nan=1) == 0)):
        print(f"   {label}")
        for k in range(1, 7):
            sel = t2.index.to_numpy()[(t2.nf.to_numpy() == k) & unchanged[t2.index.to_numpy()] & cond[t2.index.to_numpy()]]
            if len(sel) < 20:
                continue
            ww = w[sel]
            h = (ww * t2.held.loc[sel].to_numpy()).sum() / (ww * k).sum()
            zero = int((t2.held.loc[sel] == 0).sum())
            q = float("nan") if k == 1 or h >= 1 else solve_q(h, k)
            print(f"     {k} files: {len(sel):4d} repositories, share of files held {h:.3f}, with none held {zero}, implied miss rate {q:.3f}")



def robust() -> None:
    """The two-factor table on other populations and thresholds. (run log, 2026-12-22)"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from held_vs_missing import RQ1, SLIM, files_table
    from p2_tree_fence import tree_names, wquantile
    from rq1_estimate import REPLICATES, SEED, WORKING_SET, replicate_indices
    per = pd.read_csv(f"{RQ1}/per_repo.csv").reset_index(drop=True)
    w, idx, n = per.weight.to_numpy(float), replicate_indices(per, REPLICATES, SEED), len(per)
    f = files_table(per)
    f = f[~f["size"].isin(REQUERIED)].reset_index(drop=True)
    con = duckdb.connect()
    con.register("want", f[["sha"]].drop_duplicates())
    occ = con.execute(f"""SELECT file_sha AS sha, repo_full_name AS repo FROM read_parquet('{SLIM}')
                          WHERE file_sha IN (SELECT sha FROM want) GROUP BY 1, 2""").fetchdf()
    held_by = occ.groupby("sha").repo.agg(set).to_dict()
    f["others"] = [len(held_by.get(s, set()) - {r}) for s, r in zip(f.sha, f.repo)]
    fi, small = f.i.to_numpy(), (f["size"] <= 5167).to_numpy()
    kw = per[["repo"]].merge(pd.read_parquet(WORKING_SET, columns=["repo", "kw_gao"]), on="repo", how="left").kw_gao.to_numpy(bool)
    tn = np.array([tree_names(r) for r in per.repo], float)
    q1, q3 = wquantile(tn, w, 0.25), wquantile(tn, w, 0.75)
    files_w = w * np.bincount(fi, minlength=n)
    no_top = np.ones(n, bool)
    no_top[np.argsort(-files_w)[:5]] = False
    domains = {"P1": np.ones(n, bool), "P1 without the five largest": no_top, "published P2": per.p2_fallback.to_numpy(bool),
               "tree-based project subset": ~kw & (tn <= q3 + 1.5 * (q3 - q1))}

    def table(dom, thr):
        t = f.groupby("i").agg(files=("missing", "size"), copied=("others", lambda x: (x >= thr).sum()))
        share = np.full(n, np.nan)
        share[t.index.to_numpy()] = (t.copied / t.files).to_numpy()
        rs, d = share[fi], dom[fi]

        def rate(sel):
            num = np.bincount(f.i[sel & f.missing], minlength=n).astype(float)
            den = np.bincount(f.i[sel], minlength=n).astype(float)
            return (w * num).sum() / (w * den).sum(), (w * num)[idx].sum(axis=1) / (w * den)[idx].sum(axis=1)
        cell = {(k, z): rate(d & m & s) for k, m in (("none", rs == 0), ("half+", rs >= 0.5)) for z, s in (("small", small), ("large", ~small))}

        def diff(a, b):
            x = cell[a][1] - cell[b][1]
            return f"{cell[a][0] - cell[b][0]:+.3f} ({np.nanpercentile(x, 2.5):+.3f} to {np.nanpercentile(x, 97.5):+.3f})"
        print(f"   none copied: {cell[('none', 'small')][0]:.3f} | {cell[('none', 'large')][0]:.3f}    half or more copied: {cell[('half+', 'small')][0]:.3f} | {cell[('half+', 'large')][0]:.3f}")
        print(f"   size effect: none {diff(('none', 'small'), ('none', 'large'))}; half+ {diff(('half+', 'small'), ('half+', 'large'))}")
        print(f"   repository effect: small {diff(('half+', 'small'), ('none', 'small'))}; large {diff(('half+', 'large'), ('none', 'large'))}")

    for name, dom in domains.items():
        print(f"{name} (widely copied: 10 or more other repositories); share missing, up to 5,167 bytes | 5,168 and above")
        table(dom, 10)
    for thr in (2, 100):
        print(f"P1, widely copied: {thr} or more other repositories")
        table(domains["P1"], thr)



def rank() -> None:
    """Repository rank, repository-averaged rates and every boundary. (run log, 2026-12-22, after independent review)"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from held_vs_missing import RQ1, SLIM, files_table
    from rq1_estimate import REPLICATES, SEED, replicate_indices
    per = pd.read_csv(f"{RQ1}/per_repo.csv").reset_index(drop=True)
    w, idx, n = per.weight.to_numpy(float), replicate_indices(per, REPLICATES, SEED), len(per)
    f = files_table(per)
    f = f[~f["size"].isin(REQUERIED)].reset_index(drop=True)
    con = duckdb.connect()
    con.register("want", f[["sha"]].drop_duplicates())
    occ = con.execute(f"""SELECT file_sha AS sha, repo_full_name AS repo FROM read_parquet('{SLIM}')
                          WHERE file_sha IN (SELECT sha FROM want) GROUP BY 1, 2""").fetchdf()
    held_by = occ.groupby("sha").repo.agg(set).to_dict()
    f["others"] = [len(held_by.get(s, set()) - {r}) for s, r in zip(f.sha, f.repo)]
    t = f.groupby("i").agg(files=("missing", "size"), copied=("others", lambda x: (x >= 10).sum()))
    share, nfiles = np.full(n, np.nan), np.zeros(n)
    share[t.index.to_numpy()], nfiles[t.index.to_numpy()] = (t.copied / t.files).to_numpy(), t.files.to_numpy()
    meta = pd.read_parquet("data/interim/repos.parquet", columns=["full_name", "stars"]).rename(columns={"full_name": "repo"})
    stars = per[["repo"]].merge(meta, on="repo", how="left").stars.fillna(0).to_numpy()
    fi = f.i.to_numpy()
    f["rshare"], f["rsize"], f["sband"] = share[fi], np.digitize(nfiles[fi], [6, 12, 24]), np.digitize(stars[fi], [1, 10])
    f["zone"] = np.digitize(f["size"], [z[1] for z in ZONES])
    mult = np.stack([np.bincount(r, minlength=n) for r in idx]).astype(float) * w

    def mh(g, exposed, strata, label):
        ids = {s: k for k, s in enumerate(np.unique(strata))}
        col = np.array([ids[s] for s in strata])

        def mat(sel):
            a = np.zeros((n, len(ids)))
            np.add.at(a, (g.i.to_numpy()[sel], col[sel]), 1.0)
            return a
        e, mi = np.asarray(exposed, bool), g.missing.to_numpy()
        a1, n1, a0, n0 = mat(e & mi), mat(e), mat(~e & mi), mat(~e)

        def est(wt):
            A1, N1, A0, N0 = wt @ a1, wt @ n1, wt @ a0, wt @ n0
            T = np.where(N1 + N0 > 0, N1 + N0, 1)
            ok = (N1 > 0) & (N0 > 0)
            return np.where(ok, (A1 * N0 - A0 * N1) / T, 0).sum(axis=1) / np.where(ok, N1 * N0 / T, 0).sum(axis=1), A1.sum(axis=1) / N1.sum(axis=1), A0.sum(axis=1) / N0.sum(axis=1)
        (d, r1, r0), (bd, _, _) = est(w[None, :]), est(mult)
        print(f"   {label}: crude {r1[0]:.3f} (n={int(e.sum()):,}) against {r0[0]:.3f} (n={int((~e).sum()):,}); within strata {d[0]:+.3f} ({np.nanpercentile(bd, 2.5):+.3f} to {np.nanpercentile(bd, 97.5):+.3f})")

    print("R1. unique files: repositories half or more copied against none")
    u = f[(f.others == 0) & ((f.rshare == 0) | (f.rshare >= 0.5))]
    mh(u, u.rshare >= 0.5, (u.zone * 100 + u.rsize * 10).to_numpy(), "zone and repository size")
    mh(u, u.rshare >= 0.5, (u.zone * 100 + u.rsize * 10 + u.sband).to_numpy(), "zone, repository size and stars")
    print("R2. unique files in repositories with no copied content: 10 or more stars against none")
    v = f[(f.others == 0) & (f.rshare == 0) & (f.sband != 1)]
    mh(v, v.sband == 2, (v.zone * 10 + v.rsize).to_numpy(), "zone and repository size")

    def rate(sel):
        num = np.bincount(f.i[sel & f.missing], minlength=n).astype(float)
        den = np.bincount(f.i[sel], minlength=n).astype(float)
        return num, den

    def filew(sel):
        num, den = rate(sel)
        return (w * num).sum() / (w * den).sum(), (w * num)[idx].sum(axis=1) / (w * den)[idx].sum(axis=1)

    def repow(sel):  # mean over repositories of each repository's own share missing
        num, den = rate(sel)
        has = den > 0
        r = np.where(has, num / np.where(has, den, 1), 0)
        return (w * r).sum() / (w * has).sum(), (w * r)[idx].sum(axis=1) / (w * has)[idx].sum(axis=1)

    small = (f["size"] <= 5167).to_numpy()
    print("R3. share missing, up to 5,167 bytes | 5,168 and above: file-weighted, then averaged over repositories")
    for label, m in (("no copied content", (f.rshare == 0).to_numpy()), ("half or more copied", (f.rshare >= 0.5).to_numpy())):
        out = []
        for fn in (filew, repow):
            (e1, b1), (e2, b2) = fn(m & small), fn(m & ~small)
            d = b1 - b2
            out.append(f"{e1:.3f} | {e2:.3f}, difference {e1 - e2:+.3f} ({np.nanpercentile(d, 2.5):+.3f} to {np.nanpercentile(d, 97.5):+.3f})")
        print(f"   {label:20s} files: {out[0]}\n   {'':20s} repositories: {out[1]}")
    for label, z in (("up to 5,167 bytes", small), ("5,168 and above", ~small)):
        (e1, b1), (e2, b2) = repow((f.rshare >= 0.5).to_numpy() & z), repow((f.rshare == 0).to_numpy() & z)
        d = b1 - b2
        print(f"   repository effect, averaged over repositories, {label}: {e1 - e2:+.3f} ({np.nanpercentile(d, 2.5):+.3f} to {np.nanpercentile(d, 97.5):+.3f})")

    print("R4. repositories with no copied content: each zone against the next")
    none = (f.rshare == 0).to_numpy()
    for k in range(1, len(ZONES)):
        (e1, b1), (e2, b2) = filew(none & (f.zone == k).to_numpy()), filew(none & (f.zone == k + 1).to_numpy())
        d = b1 - b2
        print(f"   {ZONES[k - 1][0].strip():26s} {e1:.3f} -> {ZONES[k][0].strip():26s} {e2:.3f}: {e1 - e2:+.3f} ({np.nanpercentile(d, 2.5):+.3f} to {np.nanpercentile(d, 97.5):+.3f})")



def extras() -> None:
    """Figures in the run log of 2026-12-22 that the other commands do not print."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from held_vs_missing import RQ1, SLIM, files_table
    from rq1_estimate import REPLICATES, SEED, replicate_indices
    con = duckdb.connect()
    trace(con)
    print("run 7 by stamp:")
    print(con.execute(f"""SELECT t, count(*) AS n, count(DISTINCT sha) AS contents FROM
        (SELECT sha, CAST(discovered_at AS TIMESTAMPTZ) AS t FROM read_parquet('{OUT}/*.parquet')) WHERE t >= TIMESTAMPTZ '{RUN_STARTS[-1]}' GROUP BY 1 ORDER BY 1""").fetchdf().to_string(index=False))
    print("\nranges walked twice: rows carrying each run's stamp (a row carries one stamp; the smaller share is a floor on what one walk did not return)")
    for name, a, b, first, second in (("4 to 150", 4, 150, "(1, 2)", "(6)"), ("3,055 to 3,509", 3055, 3509, "(2)", "(3)"), ("5,168 to 5,801", 5168, 5801, "(3)", "(7)"),
                                      ("5,802 to 6,994", 5802, 6994, "(4)", "(7)"), ("6,995 to 7,133", 6995, 7133, "(5)", "(7)")):
        x, y = con.execute(f"""SELECT count(*) FILTER (WHERE run IN {first}), count(*) FILTER (WHERE run IN {second})
                               FROM r WHERE size BETWEEN {a} AND {b} AND size NOT IN {REQUERIED}""").fetchone()
        print(f"   {name:15s} earlier walk {x:8,d}   later walk {y:8,d}   smaller share {min(x, y) / (x + y):.3f}")
    prof = con.execute("SELECT size, count(*) AS n FROM r GROUP BY 1").fetchdf().set_index("size").n
    full = prof.reindex(range(0, 12001)).fillna(0)
    print("\nrows per 250 bytes of size:", {a: int(full.loc[a:a + 249].sum()) for a in range(1000, 6000, 250)})
    x = full.loc[3055:5167]
    low = x[x < 0.25 * x.rolling(51, center=True, min_periods=10).median()].index.to_numpy()
    brk = np.where(np.diff(low) > 1)[0]
    lengths = np.r_[low[brk], low[-1]] - np.r_[low[0], low[brk + 1]] + 1
    print(f"sizes in 3,055 to 5,167 under a quarter of the local median: {len(low)}; runs by length: {pd.Series(lengths).value_counts().sort_index().to_dict()}")

    per = pd.read_csv(f"{RQ1}/per_repo.csv").reset_index(drop=True)
    w, idx, n = per.weight.to_numpy(float), replicate_indices(per, REPLICATES, SEED), len(per)
    f = files_table(per)
    con.register("want", f[["sha"]].drop_duplicates())
    occ = con.execute(f"""SELECT file_sha AS sha, repo_full_name AS repo FROM read_parquet('{SLIM}')
                          WHERE file_sha IN (SELECT sha FROM want) GROUP BY 1, 2""").fetchdf()
    held_by = occ.groupby("sha").repo.agg(set).to_dict()
    f["others"] = [len(held_by.get(s, set()) - {r}) for s, r in zip(f.sha, f.repo)]
    p2 = per.p2_fallback.to_numpy(bool)[f.i.to_numpy()]

    def sh(num_sel, den_sel):
        num, den = np.bincount(f.i[num_sel], minlength=n).astype(float), np.bincount(f.i[den_sel], minlength=n).astype(float)
        b = (w * num)[idx].sum(axis=1) / (w * den)[idx].sum(axis=1)
        return f"{(w * num).sum() / (w * den).sum():.3f} ({np.nanpercentile(b, 2.5):.3f} to {np.nanpercentile(b, 97.5):.3f})"

    zone3, miss = f["size"].between(3055, 5167).to_numpy(), f.missing.to_numpy()
    for dom, m in (("P1", np.ones(len(f), bool)), ("published P2", p2)):
        print(f"\nattribution, {dom}")
        for label, g in (("0", f.others == 0), ("1 to 9", f.others.between(1, 9)), ("10 or more", f.others >= 10)):
            g = m & g.to_numpy()
            print(f"   content in {label:10s} other repositories: share of files {sh(g, m)}; missing {sh(g & miss, g)}; share of missing files {sh(g & miss, m & miss)}")
        u = m & (f.others == 0).to_numpy()
        print(f"   unique content missing: inside 3,055 to 5,167 {sh(u & zone3 & miss, u & zone3)}; outside {sh(u & ~zone3 & miss, u & ~zone3)}")
    keep = ~f["size"].isin(REQUERIED).to_numpy()
    small = (f["size"] <= 5167).to_numpy()
    print(f"\nall files (re-searched sizes left out): missing up to 5,167 bytes {sh(keep & small & miss, keep & small)}; 5,168 and above {sh(keep & ~small & miss, keep & ~small)}; "
          f"share of files up to 5,167 bytes {sh(keep & small, keep)}")


if __name__ == "__main__":
    {"fetch": fetch, "explore": explore, "sample": sample, "crosstab": crosstab, "within": within, "engine": engine, "repos": repos, "verify": verify, "robust": robust, "rank": rank, "extras": extras}[sys.argv[1]]()
