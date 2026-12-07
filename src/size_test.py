"""Size test: are the root skill files GitSkills lacks concentrated at byte sizes where the code-search cap binds?

Implements docs/runlog.md, "Size test: design" (2026-11-30). Three steps, run in this order from the repository root:

    uv run python src/size_test.py profile          dataset side; downloads each artifacts part once (about 6 GB in
                                                    all), keeps two small files, deletes the download; resumable
    export GITHUB_TOKEN=$(gh auth token)
    uv run python src/size_test.py fetch            sample side; one REST call per available RQ1 repository; resumable
    uv run python src/size_test.py analyze          the test; needs data/private/rq1/per_repo.csv (src/rq1_estimate.py)

Outputs:
  data/interim/size_profile.csv           size, occurrences, occurrences_skill_md, contents   (aggregate)
  data/interim/sha_size/part-N.parquet    file_sha, size, sha_ok   (size = UTF-8 length of the content; exact when
                                          sha_ok = 1, because the git blob SHA then verifies the bytes)
  data/private/rq1/sizes/<owner>__<repo>.json
                                          root skill file path -> [blob SHA, size] at the cached snapshot commit
                                          (names repositories; not committed)

The cut-offs AT_CAP and BELOW_CAP are fixed in the run log after the profile is viewed and before analyze is run.
"""
import glob
import json
import os
import subprocess
import sys
import time
import warnings

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

REVISION = "ebab17454a7c236f8f26b183567f1a126f42e3f8"  # as in src/body_scan.py
BASE = f"https://huggingface.co/datasets/mvaccargiu/gitskills/resolve/{REVISION}/data/artifacts"
PARTS = 31
WORK = "data/interim/size_parts"
PROFILE = "data/interim/size_profile.csv"
SHA_SIZE = "data/interim/sha_size"   # a folder of parquet parts, read as one table
RQ1 = "data/private/rq1"
SIZES = f"{RQ1}/sizes"

# Stage 2 of the design: occurrences per byte size in the dataset. None until written in the run log.
AT_CAP = 900       # a size with at least this many dataset occurrences is "at the cap"
BELOW_CAP = 500    # a size with fewer than this many is "below the cap"; sizes in between are reported apart
# Exploratory, fixed with the cut-offs (run log, "Size test: stage 2"): byte-size bands, lower bound inclusive.
BANDS = [(1, 1000), (1000, 3000), (3000, 3300), (3300, 5000), (5000, 10000), (10000, 10**9)]


# ---------------------------------------------------------------------------------------------------------------
# Stage 1: dataset profile
# ---------------------------------------------------------------------------------------------------------------

def download(i: int, tmp: str) -> None:
    for attempt in range(4):  # a truncated download fails to open; fetch it again rather than stop
        if os.path.exists(tmp):
            os.remove(tmp)
        subprocess.run(["curl", "-sS", "-L", "--fail", "--retry", "3", "-o", tmp, f"{BASE}/part-{i:05d}.parquet"],
                       check=True)
        try:
            pq.ParquetFile(tmp)
            return
        except Exception:
            print(f"  part {i}: unreadable download, fetching again", flush=True)
    sys.exit(f"part {i}: gave up after 4 downloads")


def profile_part(i: int) -> None:
    occ_out, size_out = f"{WORK}/occ-{i:05d}.parquet", f"{WORK}/size-{i:05d}.parquet"
    if os.path.exists(occ_out) and os.path.exists(size_out):
        return
    t0, tmp = time.time(), f"dl-size-{i:05d}.parquet"
    download(i, tmp)
    occ, sizes = [], []
    for batch in pq.ParquetFile(tmp).iter_batches(columns=["file_sha", "filename", "content", "content_sha_ok"],
                                                    batch_size=20_000):
        t = pa.Table.from_batches([batch])
        occ.append(pa.table({"file_sha": t["file_sha"],
                             "skill_md": pc.cast(pc.equal(t["filename"], "SKILL.md"), pa.int64())}))
        c = t.filter(pc.is_valid(t["content"]))
        content = c["content"]
        binary = pa.large_binary() if pa.types.is_large_string(content.type) else pa.binary()
        sizes.append(pa.table({"file_sha": c["file_sha"], "size": pc.binary_length(pc.cast(content, binary)),
                               "sha_ok": c["content_sha_ok"]}))
    occ_t = pa.concat_tables(occ).group_by("file_sha").aggregate([("file_sha", "count"), ("skill_md", "sum")])
    pq.write_table(occ_t.rename_columns(["file_sha", "occurrences", "occurrences_skill_md"]), occ_out)
    pq.write_table(pa.concat_tables(sizes), size_out)
    os.remove(tmp)
    print(f"part {i}: {occ_t.num_rows:,} contents, {time.time() - t0:.0f} s", flush=True)


def profile(start: int = 0, end: int = PARTS) -> None:
    os.makedirs(WORK, exist_ok=True)
    for i in range(start, end):
        profile_part(i)
    if len(glob.glob(f"{WORK}/occ-*.parquet")) < PARTS:
        print("not every part is done; run again to finish")
        return
    occ = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"{WORK}/occ-*.parquet"))])
    occ = occ.groupby("file_sha", as_index=False)[["occurrences", "occurrences_skill_md"]].sum()
    sz = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"{WORK}/size-*.parquet"))])
    conflicts = sz.groupby("file_sha")["size"].nunique()
    sz = sz.assign(v=sz.sha_ok.eq(1)).sort_values("v", ascending=False).drop_duplicates("file_sha").drop(columns="v")
    os.makedirs(SHA_SIZE, exist_ok=True)
    sz = sz.sort_values("file_sha").reset_index(drop=True)
    for k, rows in enumerate(np.array_split(np.arange(len(sz)), 8)):  # parts small enough to move around
        sz.iloc[rows].to_parquet(f"{SHA_SIZE}/part-{k}.parquet", index=False)
    m = occ.merge(sz, on="file_sha", how="left")
    known = m[m["size"].notna()]
    prof = (known.groupby("size").agg(occurrences=("occurrences", "sum"),
                                      occurrences_skill_md=("occurrences_skill_md", "sum"),
                                      contents=("file_sha", "size")).reset_index())
    prof["size"] = prof["size"].astype(int)
    prof.to_csv(PROFILE, index=False)
    print(f"\n{int(occ.occurrences.sum()):,} occurrences, {len(occ):,} distinct contents")
    print(f"size known for {int(known.occurrences.sum()):,} occurrences; verified (sha_ok = 1) for "
          f"{int(known.loc[known.sha_ok == 1, 'occurrences'].sum()):,}; contents with conflicting sizes: "
          f"{int((conflicts > 1).sum())}")
    top = prof.sort_values("occurrences", ascending=False).head(15)
    print("\nbusiest byte sizes:\n" + top.to_string(index=False))
    for k in (500, 800, 900, 950, 1000, 1050, 1100, 1500, 2000):
        print(f"  sizes with >= {k:>5,} occurrences: {int((prof.occurrences >= k).sum()):>5,}")
    print(f"\nwritten: {PROFILE}, {SHA_SIZE}")


# ---------------------------------------------------------------------------------------------------------------
# Stage 3: sizes in the sample
# ---------------------------------------------------------------------------------------------------------------

def fetch() -> None:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from rq1_estimate import ROOT_SKILL
    from rq1_tree_sample import API, get
    token = os.environ.get("GITHUB_TOKEN") or sys.exit("set GITHUB_TOKEN first: export GITHUB_TOKEN=$(gh auth token)")
    os.makedirs(SIZES, exist_ok=True)
    trees = sorted(glob.glob(f"{RQ1}/trees/*.json"))
    done = failed = 0
    for n, path in enumerate(trees, 1):
        out = f"{SIZES}/{os.path.basename(path)}"
        if os.path.exists(out):
            done += 1
            continue
        rec = json.load(open(path))
        if rec.get("commit") is None or rec.get("blobs") is None:
            continue
        body, status = get(f"{API}/repos/{rec['repo']}/git/trees/{rec['commit']}?recursive=1", token)
        if body is None:
            failed += 1
            print(f"  {rec['repo']}: no tree (status {status})", flush=True)
            continue
        files = {e["path"]: [e["sha"], e.get("size")] for e in body.get("tree", [])
                 if e.get("type") == "blob" and ROOT_SKILL.match(e["path"])}
        with open(out, "w") as fh:
            json.dump({"repo": rec["repo"], "commit": rec["commit"], "truncated": bool(body.get("truncated")),
                       "files": files}, fh)
        done += 1
        if n % 100 == 0:
            print(f"{n:,} of {len(trees):,} trees read", flush=True)
    print(f"{done:,} repositories with sizes; {failed} failed" + ("; run again to retry them" if failed else ""))


# ---------------------------------------------------------------------------------------------------------------
# Stage 4: the test
# ---------------------------------------------------------------------------------------------------------------

def analyze() -> None:
    if AT_CAP is None or BELOW_CAP is None:
        sys.exit("AT_CAP and BELOW_CAP are not set; fix them in the run log first (stage 2 of the design)")
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from rq1_estimate import REPLICATES, SEED, load_dataset_rows, replicate_indices, root_files
    warnings.filterwarnings("ignore", category=RuntimeWarning)  # empty size classes give NaN, reported as such

    per = pd.read_csv(f"{RQ1}/per_repo.csv").reset_index(drop=True)
    prof = pd.read_csv(PROFILE).set_index("size").occurrences
    sha_size = pd.read_parquet(SHA_SIZE).set_index("file_sha")["size"]
    ds = load_dataset_rows(per.repo.tolist())
    by_repo = {r: g for r, g in ds.groupby("repo")}

    files, no_size, compared, matched, gone, gone_files = [], 0, 0, 0, 0, 0
    for row in per.itertuples():
        name = row.repo.replace("/", "__")
        rec = json.load(open(f"{RQ1}/trees/{name}.json"))
        sz_path = f"{SIZES}/{name}.json"
        end = root_files(rec["blobs"])
        start = rec.get("start")
        throughout = {p: s for p, s in end.items() if p in root_files(start.get("blobs"))} if start else end
        if not os.path.exists(sz_path):  # gone since the trees were cached (run log, size test amendment)
            gone += 1
            gone_files += len(throughout)
            continue
        sizes = json.load(open(sz_path))["files"]
        g = by_repo.get(row.repo)
        ds_paths = dict(zip(g.path, g.file_sha)) if g is not None else {}
        for p, sha in throughout.items():
            entry = sizes.get(p)
            if entry is None or entry[0] != sha or entry[1] is None:
                no_size += 1
                continue
            size = int(entry[1])
            held = p in ds_paths
            if held and ds_paths[p] == sha and sha in sha_size.index:
                compared += 1
                matched += int(sha_size[sha] == size)
            files.append({"i": row.Index, "size": size, "missing": not held})
    f = pd.DataFrame(files)
    f["n_ds"] = f["size"].map(prof).fillna(0)
    f["cls"] = np.where(f.n_ds >= AT_CAP, "at the cap", np.where(f.n_ds < BELOW_CAP, "below the cap", "between"))

    print(f"{len(f):,} root skill files present throughout in {f.i.nunique():,} repositories "
          f"({no_size} without a size from the new tree)")
    print(f"left out: {gone} repositories no longer on GitHub, holding {gone_files} files present throughout")
    print(f"size check: tree size equals dataset size for {matched:,} of {compared:,} held files "
          f"({matched / compared if compared else float('nan'):.3f})\n")

    w = per.weight.to_numpy(float)
    idx = replicate_indices(per, REPLICATES, SEED)
    n = len(per)
    rows = []
    for dom, mask in {"P1": np.ones(n, bool), "P2 fallback": per.p2_fallback.to_numpy(bool)}.items():
        boot = {}
        for cls in ("at the cap", "between", "below the cap"):
            sub = f[f.cls == cls]
            num = np.bincount(sub.i, weights=sub.missing.astype(float), minlength=n) * mask
            den = np.bincount(sub.i, minlength=n).astype(float) * mask
            point = (w * num).sum() / (w * den).sum()
            b = (w * num)[idx].sum(axis=1) / (w * den)[idx].sum(axis=1)
            boot[cls] = (point, b)
            lo, hi = np.nanpercentile(b, [2.5, 97.5])
            rows.append({"domain": dom, "sizes": cls, "files": int(den.sum()), "share missing": point,
                         "ci_low": lo, "ci_high": hi})
        (pa_, ba), (pb, bb) = boot["at the cap"], boot["below the cap"]
        lo, hi = np.nanpercentile(ba - bb, [2.5, 97.5])
        rows.append({"domain": dom, "sizes": "at minus below", "files": np.nan, "share missing": pa_ - pb,
                     "ci_low": lo, "ci_high": hi})
    for dom, mask in {"P1": np.ones(n, bool), "P2 fallback": per.p2_fallback.to_numpy(bool)}.items():
        for lo_b, hi_b in BANDS:
            sub = f[(f["size"] >= lo_b) & (f["size"] < hi_b)]
            num = np.bincount(sub.i, weights=sub.missing.astype(float), minlength=n) * mask
            den = np.bincount(sub.i, minlength=n).astype(float) * mask
            b = (w * num)[idx].sum(axis=1) / (w * den)[idx].sum(axis=1)
            lo, hi = np.nanpercentile(b, [2.5, 97.5])
            label = f"{lo_b:,} to {hi_b - 1:,} bytes" if hi_b < 10**9 else f"{lo_b:,} bytes and over"
            rows.append({"domain": dom, "sizes": label, "files": int(den.sum()),
                         "share missing": (w * num).sum() / (w * den).sum(), "ci_low": lo, "ci_high": hi})
    out = pd.DataFrame(rows)
    pd.set_option("display.width", 160)
    print(out.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    out.to_csv(f"{RQ1}/size_test.csv", index=False)
    print(f"\nwritten: {RQ1}/size_test.csv")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "profile":
        profile(*(int(x) for x in sys.argv[2:4]))
    elif cmd == "fetch":
        fetch()
    elif cmd == "analyze":
        analyze()
    else:
        sys.exit(__doc__)
