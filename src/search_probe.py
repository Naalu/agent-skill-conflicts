"""Live probe of GitHub code search: do identical queries return the same, complete results? (run log, 2026-12-22)

    export GITHUB_TOKEN=$(gh auth token)
    uv run python src/search_probe.py run       # about 40 minutes at the code-search rate limit; resumable
    uv run python src/search_probe.py report

Describes code search on the day it is run, not in July 2026. Output in data/private/probe/ (names repositories).
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import duckdb
import numpy as np
import pandas as pd

SLIM = "data/interim/slim/*.parquet"
SHA_SIZE = "data/interim/sha_size/*.parquet"
OUT = "data/private/probe"
SEED, REPEATS, PAUSE = 20261008, 3, 7.0


def size_table() -> pd.DataFrame:
    """One row per byte size: dataset rows, and the rows of its most copied content."""
    return duckdb.connect().execute(f"""
        WITH s AS (SELECT file_sha, any_value(size) AS size FROM read_parquet('{SHA_SIZE}') GROUP BY 1),
             c AS (SELECT a.file_sha, s.size, count(*) AS copies FROM read_parquet('{SLIM}') a JOIN s USING (file_sha) GROUP BY 1, 2)
        SELECT size::BIGINT AS size, sum(copies)::BIGINT AS n, max(copies)::BIGINT AS top FROM c WHERE size IS NOT NULL GROUP BY 1 ORDER BY 1""").fetchdf()


def pick_sizes(d: pd.DataFrame) -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    copied = d[(d.n.between(300, 800)) & (d.top >= 200)]
    plain = d[(d.n.between(300, 500)) & (d.top <= 25)]
    return pd.concat([copied.iloc[rng.choice(len(copied), 4, replace=False)].assign(kind="one content with 200+ copies"),
                      plain.iloc[rng.choice(len(plain), 4, replace=False)].assign(kind="no content over 25 copies")]).reset_index(drop=True)


def pick_ranges(d: pd.DataFrame) -> pd.DataFrame:
    """Two ranges of three consecutive sizes: one that should pass 1,000 results, one that should not."""
    rng = np.random.default_rng(SEED + 1)
    full = d.set_index("size").n.reindex(range(int(d["size"].min()), int(d["size"].max()) + 1)).fillna(0)
    three = (full + full.shift(-1) + full.shift(-2)).dropna()
    over, under = three[three.between(1200, 2400)], three[three.between(300, 600)]
    a, b = int(over.index[rng.integers(len(over))]), int(under.index[rng.integers(len(under))])
    return pd.DataFrame([{"low": a, "high": a + 2, "rows": int(three[a]), "kind": "should pass 1,000 results"},
                         {"low": b, "high": b + 2, "rows": int(three[b]), "kind": "should stay under 1,000"}])


def search(size: str, page: int, token: str) -> dict:
    """One page of one query. Waits out rate limits; any other failure stops the run without saving the query."""
    if ".." not in size:  # the endpoint rejects a bare number ("unable to parse query"); a one-byte range is accepted
        size = f"{size}..{size}"
    q = urllib.parse.urlencode({"q": f"filename:SKILL.md size:{size}", "per_page": 100, "page": page})
    req = urllib.request.Request(f"https://api.github.com/search/code?{q}", headers={
        "Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            limited = e.code == 429 or (e.code == 403 and (e.headers.get("Retry-After") or e.headers.get("x-ratelimit-remaining") == "0"))
            if limited:  # wait as long as GitHub says, at least a minute, at most ten
                wait = int(e.headers.get("Retry-After") or 0) or int(e.headers.get("x-ratelimit-reset") or 0) - int(time.time())
                time.sleep(min(max(wait + 2, 60), 600))
            elif e.code >= 500:
                time.sleep(30 * (attempt + 1))
            else:  # 401, a 403 that is not a rate limit, 422: a refused query is not an empty result
                sys.exit(f"query size:{size} page {page} refused with HTTP {e.code}: {e.read()[:300]!r}")
        except (urllib.error.URLError, TimeoutError):
            time.sleep(30 * (attempt + 1))
    sys.exit(f"query size:{size} page {page} failed six times; rerun later (finished queries are kept)")


def fetch_all(size: str, dest: str, token: str) -> None:
    """Page one query until an empty page or the tenth page, then save it whole; skipped if already saved."""
    if os.path.exists(dest):
        return
    pages = []
    for page in range(1, 11):
        res = search(size, page, token)
        time.sleep(PAUSE)
        pages.append({"page": page, "total_count": res.get("total_count"), "incomplete_results": res.get("incomplete_results"),
                      "items": [{"repo": i["repository"]["full_name"], "path": i["path"], "sha": i["sha"]} for i in res.get("items", [])]})
        if not res.get("items"):  # a short page is not taken as the end: total_count is known to be unreliable
            break
    with open(dest + ".tmp", "w") as out:
        json.dump({"size": size, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "pages": pages}, out)
    os.replace(dest + ".tmp", dest)
    print(f"size {size}: total_count {pages[0]['total_count']}, returned {sum(len(p['items']) for p in pages)}", flush=True)


def run() -> None:
    token = os.environ.get("GITHUB_TOKEN") or sys.exit("GITHUB_TOKEN is not set")
    os.makedirs(OUT, exist_ok=True)
    d = size_table()
    sizes, ranges = pick_sizes(d), pick_ranges(d)
    sizes.to_csv(f"{OUT}/sizes.csv", index=False)
    ranges.to_csv(f"{OUT}/ranges.csv", index=False)
    for r in ranges.itertuples():  # the range check first: it is the shorter part
        fetch_all(f"{r.low}..{r.high}", f"{OUT}/range{r.low}_{r.high}.json", token)
        for s in range(r.low, r.high + 1):
            fetch_all(str(s), f"{OUT}/single{s}.json", token)
    for rep in range(1, REPEATS + 1):
        for size in sizes["size"]:
            fetch_all(str(int(size)), f"{OUT}/size{int(size)}_rep{rep}.json", token)


def items_of(path: str) -> list:
    return [i for pg in json.load(open(path))["pages"] for i in pg["items"]]


def report() -> None:
    sizes = pd.read_csv(f"{OUT}/sizes.csv")
    for row in sizes.itertuples():
        sets, line = [], []
        for rep in range(1, REPEATS + 1):
            p = f"{OUT}/size{row.size}_rep{rep}.json"
            if not os.path.exists(p):
                continue
            d = json.load(open(p))
            items = [i for pg in d["pages"] for i in pg["items"]]
            sets.append({(i["repo"], i["path"]) for i in items})
            top = pd.Series([i["sha"] for i in items]).value_counts().iloc[0] if items else 0
            line.append(f"total_count {d['pages'][0]['total_count']}, returned {len(items)}{' (at the 1,000 limit)' if len(items) >= 1000 else ''}, distinct {len(sets[-1])}, incomplete on {sum(bool(pg['incomplete_results']) for pg in d['pages'])} "
                        f"of {len(d['pages'])} pages, most results for one blob {top}")
        print(f"\nsize {row.size} ({row.kind}; dataset rows {row.n}, largest content {row.top} copies)")
        for k, text in enumerate(line, 1):
            print(f"  repeat {k}: {text}")
        if len(sets) >= 2:
            print(f"  across repeats: {len(set.union(*sets))} distinct results, {len(set.intersection(*sets))} returned every time")

    stars = pd.read_parquet("data/interim/repos.parquet", columns=["full_name", "stars"]).set_index("full_name").stars
    for r in pd.read_csv(f"{OUT}/ranges.csv").itertuples():
        paths = [f"{OUT}/range{r.low}_{r.high}.json"] + [f"{OUT}/single{s}.json" for s in range(r.low, r.high + 1)]
        if not all(os.path.exists(p) for p in paths):
            continue
        ranged = {(i["repo"], i["path"]) for i in items_of(paths[0])}
        singles = set().union(*[{(i["repo"], i["path"]) for i in items_of(p)} for p in paths[1:]])
        first = json.load(open(paths[0]))["pages"][0]
        kept, dropped = singles & ranged, singles - ranged

        def med(group):
            v = stars.reindex([repo for repo, _ in group]).dropna()
            return f"median stars {v.median():.0f} ({len(v)} listed)" if len(v) else "none listed"
        print(f"\nrange {r.low}..{r.high} ({r.kind}; dataset rows {r.rows})")
        capped = [s for s, p in zip(range(r.low, r.high + 1), paths[1:]) if len(items_of(p)) >= 1000]
        print(f"  range query: total_count {first['total_count']}, returned {len(items_of(paths[0]))} results of which {len(ranged)} distinct; the three sizes together returned {len(singles)} distinct"
              + (f"; single sizes at the 1,000 limit: {capped}" if capped else ""))
        print(f"  of the sizes' results, the range kept {len(kept)} ({med(kept)}) and lacks {len(dropped)} ({med(dropped)}); "
              f"range results the sizes lack: {len(ranged - singles)}")


if __name__ == "__main__":
    {"run": run, "report": report}[sys.argv[1]]()
