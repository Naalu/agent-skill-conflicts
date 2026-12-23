"""Are the missing files absent from GitHub's code-search index, or in it and not returned to a size query?

Design: docs/runlog.md, 2026-12-22 (night), "Locating the loss". Tests the index on the day it is run, so it uses
only first-sample repositories whose head is still the snapshot commit (every file unchanged since July).

    export GITHUB_TOKEN=$(gh auth token)
    caffeinate -i uv run python src/locate_loss.py run       step A, then step B; about 4 hours at 10 queries a minute; resumable
    uv run python src/locate_loss.py report

Output in data/private/locate/ (names repositories; not committed): a/<owner>__<repo>.json and b/<size>.json.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import warnings

import numpy as np
import http.client

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rq1_estimate import ROOT_SKILL, load_dataset_rows, root_files  # noqa: E402

RQ1, OUT = "data/private/rq1", "data/private/locate"
SEED, PAUSE = 20261223, 6.5
N_REPOS, N_MISSING, N_HELD = 400, 150, 100


def search(query: str, page: int, token: str) -> dict:
    """One page of one code-search query. Waits out rate limits; a refused query stops the run."""
    q = urllib.parse.urlencode({"q": query, "per_page": 100, "page": page})
    req = urllib.request.Request(f"https://api.github.com/search/code?{q}", headers={
        "Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
    for attempt in range(8):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            limited = e.code == 429 or (e.code == 403 and (e.headers.get("Retry-After") or e.headers.get("x-ratelimit-remaining") == "0"))
            if limited:
                wait = int(e.headers.get("Retry-After") or 0) or int(e.headers.get("x-ratelimit-reset") or 0) - int(time.time())
                time.sleep(min(max(wait + 2, 60), 600))
            elif e.code >= 500:
                time.sleep(30 * (attempt + 1))
            elif e.code == 422:  # e.g. a repository the search cannot see: recorded, not fatal
                return {"total_count": None, "incomplete_results": None, "items": [], "refused": e.read()[:200].decode(errors="replace")}
            else:
                sys.exit(f"query {query!r} page {page} refused with HTTP {e.code}: {e.read()[:300]!r}")
        except (urllib.error.URLError, TimeoutError, http.client.HTTPException, ConnectionError):  # includes a response cut off mid-read
            time.sleep(30 * (attempt + 1))
    sys.exit(f"query {query!r} page {page}: no answer after 8 tries")


def all_pages(query: str, token: str) -> dict:
    out = {"query": query, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "total_counts": [], "incomplete": [], "items": []}
    for page in range(1, 11):
        r = search(query, page, token)
        time.sleep(PAUSE)
        out["total_counts"].append(r.get("total_count"))
        out["incomplete"].append(r.get("incomplete_results"))
        if r.get("refused"):
            out["refused"] = r["refused"]
        out["items"] += [{"repo": i["repository"]["full_name"], "path": i["path"], "sha": i["sha"]} for i in r.get("items", [])]
        if not r.get("items"):
            break
    return out


def save(path: str, obj: dict) -> None:
    with open(path + ".tmp", "w") as fh:
        json.dump(obj, fh)
    os.replace(path + ".tmp", path)


def files() -> pd.DataFrame:
    """Root skill files present throughout, for first-sample repositories whose head is still the snapshot commit."""
    per = pd.read_csv(f"{RQ1}/per_repo.csv").reset_index(drop=True)
    keep = []
    for row in per.itertuples():
        fp = f"{RQ1}/first_parent/{row.repo.replace('/', '__')}.json"
        if row.throughout >= 2 and os.path.exists(fp) and str(json.load(open(fp)).get("commits_since")) == "0":
            keep.append(row.Index)
    rng = np.random.default_rng(SEED)
    keep = [keep[i] for i in rng.permutation(len(keep))][:N_REPOS]
    sub = per.loc[keep]
    ds = load_dataset_rows(sub.repo.tolist())
    have = {r: set(g.path) for r, g in ds.groupby("repo")}
    rows = []
    for order, row in enumerate(sub.itertuples()):
        name = row.repo.replace("/", "__")
        rec = json.load(open(f"{RQ1}/trees/{name}.json"))
        end, start = root_files(rec["blobs"]), rec.get("start")
        thr = {p: s for p, s in end.items() if p in root_files(start.get("blobs"))} if start else end
        sizes = json.load(open(f"{RQ1}/sizes/{name}.json"))["files"] if os.path.exists(f"{RQ1}/sizes/{name}.json") else {}
        for p, sha in thr.items():
            e = sizes.get(p)
            rows.append({"order": order, "i": row.Index, "repo": row.repo, "path": p, "sha": sha, "weight": row.weight,
                         "missing": p not in have.get(row.repo, set()), "size": int(e[1]) if e and e[0] == sha and e[1] is not None else -1})
    return pd.DataFrame(rows)


def run() -> None:
    token = os.environ.get("GITHUB_TOKEN") or sys.exit("set GITHUB_TOKEN first: export GITHUB_TOKEN=$(gh auth token)")
    os.makedirs(f"{OUT}/a", exist_ok=True)
    os.makedirs(f"{OUT}/b", exist_ok=True)
    f = files()
    f.to_csv(f"{OUT}/files.csv", index=False)
    repos = list(dict.fromkeys(f.sort_values("order").repo))
    print(f"step A: {len(repos)} repositories, {len(f):,} files ({int(f.missing.sum()):,} missing from the dataset)", flush=True)
    for k, repo in enumerate(repos, 1):
        path = f"{OUT}/a/{repo.replace('/', '__')}.json"
        if not os.path.exists(path):
            save(path, all_pages(f"filename:SKILL.md repo:{repo}", token))
            print(f"  A {k}/{len(repos)} {repo}", flush=True)
    found = set()
    for repo in repos:
        r = json.load(open(f"{OUT}/a/{repo.replace('/', '__')}.json"))
        found |= {(i["repo"].lower(), i["path"]) for i in r["items"]}
    f["in_index"] = [(r.lower(), p) in found for r, p in zip(f.repo, f.path)]
    cand = f[f.in_index & (f["size"] > 0)]
    rng = np.random.default_rng(SEED + 1)
    pick = pd.concat([g.iloc[rng.permutation(len(g))[:n]] for g, n in ((cand[cand.missing], N_MISSING), (cand[~cand.missing], N_HELD))])
    pick.to_csv(f"{OUT}/step_b_files.csv", index=False)
    sizes = list(dict.fromkeys(pick["size"]))
    print(f"step B: {len(pick)} files at {len(sizes)} byte sizes", flush=True)
    for k, s in enumerate(sizes, 1):
        path = f"{OUT}/b/{s}.json"
        if not os.path.exists(path):
            save(path, all_pages(f"filename:SKILL.md size:{s}..{s}", token))
            print(f"  B {k}/{len(sizes)} size {s}", flush=True)
    print("done; uv run python src/locate_loss.py report")


def report() -> None:
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    import duckdb
    from rq1_estimate import SLIM
    f = pd.read_csv(f"{OUT}/files.csv")
    done = [r for r in dict.fromkeys(f.repo) if os.path.exists(f"{OUT}/a/{r.replace('/', '__')}.json")]
    f = f[f.repo.isin(done)].copy()
    found, refused, capped = set(), 0, 0
    for repo in done:
        r = json.load(open(f"{OUT}/a/{repo.replace('/', '__')}.json"))
        refused += "refused" in r
        capped += len(r["items"]) >= 1000
        found |= {(i["repo"].lower(), i["path"]) for i in r["items"]}
    f["in_index"] = [(r.lower(), p) in found for r, p in zip(f.repo, f.path)]
    con = duckdb.connect()
    con.register("want", f[["sha"]].drop_duplicates())
    occ = con.execute(f"SELECT file_sha AS sha, repo_full_name AS repo FROM read_parquet('{SLIM}') WHERE file_sha IN (SELECT sha FROM want) GROUP BY 1, 2").fetchdf()
    nrep, own = occ.groupby("sha").repo.nunique(), set(zip(occ.sha, occ.repo))
    f["copied"] = np.array([nrep.get(s, 0) - ((s, r) in own) for s, r in zip(f.sha, f.repo)]) >= 10
    rng = np.random.default_rng(SEED)
    repos = np.array(done)

    def line(label, sel, flag):
        d = f[sel]
        if not len(d):
            return
        p = (d.weight * d[flag]).sum() / d.weight.sum()
        by = {r: g for r, g in d.groupby("repo")}
        boot = []
        for _ in range(2000):
            g = pd.concat([by[r] for r in rng.choice(repos, len(repos)) if r in by])
            boot.append((g.weight * g[flag]).sum() / g.weight.sum())
        print(f"  {label:52s} {100 * p:5.1f} ({100 * np.percentile(boot, 2.5):.1f} to {100 * np.percentile(boot, 97.5):.1f})  files {len(d):,}  repositories {d.repo.nunique()}")

    print(f"Step A: {len(done)} repositories queried; {refused} refused by the search; {capped} with 1,000 or more results")
    print("share of files that the repository-scoped query returns (weighted by repository weight; interval over repositories)")
    line("held by the dataset", ~f.missing, "in_index")
    line("missing from the dataset", f.missing, "in_index")
    line("missing, widely copied", f.missing & f.copied, "in_index")
    line("missing, other content", f.missing & ~f.copied, "in_index")
    line("held, widely copied", ~f.missing & f.copied, "in_index")
    line("held, other content", ~f.missing & ~f.copied, "in_index")
    if not os.path.exists(f"{OUT}/step_b_files.csv"):
        return
    b = pd.read_csv(f"{OUT}/step_b_files.csv")
    b = b[[os.path.exists(f"{OUT}/b/{s}.json") for s in b["size"]]].copy()
    b = b.merge(f[["repo", "path", "copied"]], on=["repo", "path"], how="left")
    info = {}
    for s in b["size"].unique():
        r = json.load(open(f"{OUT}/b/{s}.json"))
        tc = [t for t in r["total_counts"] if t is not None]
        items = {(i["repo"].lower(), i["path"]) for i in r["items"]}
        info[s] = {"max_total": max(tc) if tc else None, "min_total": min(tc) if tc else None, "returned": len(r["items"]), "distinct": len(items), "items": items,
                   "flag": any(x for x in r["incomplete"] if x)}
    b["max_total"] = b["size"].map(lambda s: info[s]["max_total"])
    b["in_size_query"] = [(r.lower(), p) in info[s]["items"] for r, p, s in zip(b.repo, b.path, b["size"])]
    under = b[b.max_total.notna() & (b.max_total < 1000)]
    print(f"\nStep B: {len(b)} files at {b['size'].nunique()} sizes queried; {len(under)} files at sizes whose total_count stayed under 1,000")
    q = pd.DataFrame([{"size": s, **{k: v for k, v in d.items() if k != 'items'}} for s, d in info.items()])
    print(f"  size queries: {len(q)}; total_count differed between pages in {int((q.max_total != q.min_total).sum())}; "
          f"returned fewer distinct results than total_count (under 1,000) in {int(((q.distinct < q.max_total) & (q.max_total < 1000)).sum())}; incomplete_results flagged in {int(q.flag.sum())}")
    print("  share of files, all found by the repository query, that the size query also returns (sizes under 1,000 only; unweighted)")
    for label, sel in (("missing from the dataset", under.missing), ("held by the dataset", ~under.missing),
                       ("missing, widely copied", under.missing & under.copied), ("missing, other", under.missing & ~under.copied),
                       ("held, widely copied", ~under.missing & under.copied), ("held, other", ~under.missing & ~under.copied)):
        d = under[sel]
        if len(d):
            print(f"    {label:28s} {100 * d.in_size_query.mean():5.1f}%  ({int(d.in_size_query.sum())} of {len(d)})")
    over = b[b.max_total.notna() & (b.max_total >= 1000)]
    if len(over):
        print(f"  at sizes with total_count of 1,000 or more: {100 * over.in_size_query.mean():.1f}% returned ({len(over)} files)")


def mechanism() -> None:
    """Follow-up on step B: intervals, what the 1,000 cut excluded, and whether unreturned files have a returned twin."""
    b = pd.read_csv(f"{OUT}/step_b_files.csv")
    f = pd.read_csv(f"{OUT}/files.csv")
    import duckdb
    from rq1_estimate import SLIM
    con = duckdb.connect()
    con.register("want", b[["sha"]].drop_duplicates())
    occ = con.execute(f"SELECT file_sha AS sha, count(DISTINCT repo_full_name) AS n FROM read_parquet('{SLIM}') WHERE file_sha IN (SELECT sha FROM want) GROUP BY 1").fetchdf()
    ds_n = dict(zip(occ.sha, occ.n))
    b["ds_repos"] = b.sha.map(lambda x: ds_n.get(x, 0))
    b["copied"] = (b.ds_repos - (~b.missing).astype(int)) >= 10
    rows = []
    for r in b.itertuples():
        q = json.load(open(f"{OUT}/b/{r.size}.json"))
        tc = [t for t in q["total_counts"] if t is not None]
        items = {(i["repo"].lower(), i["path"]): i["sha"] for i in q["items"]}
        same = [k for k, v in items.items() if v == r.sha]
        rows.append({"returned": (r.repo.lower(), r.path) in items, "twins": len([k for k in same if k != (r.repo.lower(), r.path)]),
                     "max_total": max(tc), "distinct": len(items), "short": len(items) < max(tc)})
    b = pd.concat([b.reset_index(drop=True), pd.DataFrame(rows)], axis=1)
    under = b[b.max_total < 1000]

    def wilson(k, n, z=1.96):
        p = k / n; d = 1 + z * z / n
        c, h = (p + z * z / (2 * n)) / d, z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
        return f"{100 * p:.1f}% ({100 * (c - h):.1f} to {100 * (c + h):.1f}; {k} of {n})"
    print("(1) sizes under 1,000 results")
    for label, d in (("missing", under[under.missing]), ("held", under[~under.missing])):
        print(f"  {label}: returned {wilson(int(d.returned.sum()), len(d))}; repositories {d.repo.nunique()}")
    rng, repos = np.random.default_rng(SEED + 2), under.repo.unique()
    by = {r: g for r, g in under.groupby("repo")}
    boot = []
    for _ in range(4000):
        g = pd.concat([by[r] for r in rng.choice(repos, len(repos))])
        m, h = g[g.missing], g[~g.missing]
        if len(m) and len(h):
            boot.append(h.returned.mean() - m.returned.mean())
    print(f"  held minus missing: {100 * (under[~under.missing].returned.mean() - under[under.missing].returned.mean()):.1f} points "
          f"({100 * np.percentile(boot, 2.5):.1f} to {100 * np.percentile(boot, 97.5):.1f}, bootstrap over repositories)")
    print("(2) all sizes, by group: files, at sizes of 1,000 or more, returned there")
    for (miss, cop), d in b.groupby(["missing", "copied"]):
        o = d[d.max_total >= 1000]
        print(f"  {'missing' if miss else 'held':8s} {'widely copied' if cop else 'other':14s} files {len(d):3d}; at 1,000 or more {len(o):3d}; returned there {int(o.returned.sum())}")
    print("(3) files the size query did not return (sizes under 1,000): is the same content returned from another repository?")
    for label, d in (("missing, not returned", under[under.missing & ~under.returned]), ("held, not returned", under[~under.missing & ~under.returned]),
                     ("missing, returned", under[under.missing & under.returned]), ("held, returned", under[~under.missing & under.returned])):
        if len(d):
            print(f"  {label:24s} n {len(d):3d}; with a returned twin {int((d.twins > 0).sum()):3d}; median twins {d.twins.median():.0f}; "
                  f"median repositories with this content in the dataset {d.ds_repos.median():.0f}; query short of total_count {int(d.short.sum())}")
    nt = under[~under.returned & (under.twins == 0)]
    print(f"(4) not returned and no twin: {len(nt)}; of these the query was short of its total_count in {int(nt.short.sum())}; "
          f"missing {int(nt.missing.sum())}, widely copied {int(nt.copied.sum())}")
    d = under[under.copied]
    print(f"(5) widely copied content, sizes under 1,000: copies returned per query (twins + self), median {(d.twins + d.returned).median():.0f}, "
          f"max {(d.twins + d.returned).max()}; repositories with it in the dataset, median {d.ds_repos.median():.0f}")


if __name__ == "__main__":
    {"run": run, "report": report, "mechanism": mechanism}.get((sys.argv[1:] or [""])[0], lambda: sys.exit(__doc__))()
