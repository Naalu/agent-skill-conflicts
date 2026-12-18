"""Are the root skill files GitSkills lacks recorded in its artifact_siblings table? (run log, 2026-12-17)

    uv run python src/siblings_check.py fetch     # sibling rows of the sampled repositories, into data/private/
    uv run python src/siblings_check.py report    # prints the shares; writes nothing
"""
import os
import sys
import warnings

import duckdb
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from held_vs_missing import RQ1, elsewhere, files_table  # noqa: E402
from rq1_estimate import REPLICATES, SEED, SLIM, replicate_indices  # noqa: E402

REVISION = "ebab17454a7c236f8f26b183567f1a126f42e3f8"
PART = "https://huggingface.co/datasets/mvaccargiu/gitskills/resolve/" + REVISION + "/data/artifact_siblings/part-{:05d}.parquet"
PARTS = 45
OUT = f"{RQ1}/siblings"
warnings.filterwarnings("ignore", category=RuntimeWarning)


def fetch() -> None:
    """One small Parquet file per part; parts already written are skipped, so the command can be rerun."""
    os.makedirs(OUT, exist_ok=True)
    con = duckdb.connect()
    con.execute("INSTALL httpfs; LOAD httpfs;")
    con.register("want", pd.read_csv(f"{RQ1}/per_repo.csv")[["repo"]])
    for k in range(PARTS):
        dest = f"{OUT}/part-{k:05d}.parquet"
        if os.path.exists(dest):
            continue
        n = con.execute(f"""COPY (SELECT repo_full_name AS repo, artifact_path, entry_name, entry_type, entry_size, entry_sha
                                  FROM read_parquet('{PART.format(k)}') WHERE repo_full_name IN (SELECT repo FROM want))
                            TO '{dest}.tmp' (FORMAT parquet)""").fetchone()[0]
        os.replace(f"{dest}.tmp", dest)
        print(f"part {k:2d}: {n:,} rows kept", flush=True)


def report() -> None:
    per = pd.read_csv(f"{RQ1}/per_repo.csv").reset_index(drop=True)
    w, idx, n = per.weight.to_numpy(float), replicate_indices(per, REPLICATES, SEED), len(per)
    f = files_table(per)
    f["path"] = files_paths(per, f)
    f["elsewhere"] = elsewhere(f)
    f = f[per.p2_fallback.to_numpy(bool)[f.i]].reset_index(drop=True)

    con = duckdb.connect()
    sib = con.execute(f"SELECT * FROM read_parquet('{OUT}/*.parquet')").fetchdf()
    assert len(os.listdir(OUT)) == PARTS, "run fetch until all parts are written"
    folder = sib.artifact_path.map(os.path.dirname)
    sib["full"] = np.where(folder == "", sib.entry_name, folder + "/" + sib.entry_name)
    files, dirs = sib[sib.entry_type == "file"], sib[sib.entry_type == "dir"]
    same_path = set(zip(files.repo, files.full))
    same_sha = set(zip(sib.repo, sib.entry_sha))
    dirs_of = dirs.groupby("repo").full.agg(set).to_dict()
    f["same path"] = [(r, p) in same_path for r, p in zip(f.repo, f.path)]
    f["same content"] = [(r, s) in same_sha for r, s in zip(f.repo, f.sha)]
    f["inside a listed folder"] = [any(p.startswith(d + "/") for d in dirs_of.get(r, ())) for r, p in zip(f.repo, f.path)]
    f["any of the three"] = f["same path"] | f["same content"] | f["inside a listed folder"]

    print(f"sibling rows of sampled repositories: {len(sib):,} ({len(files):,} files, {len(dirs):,} folders) in "
          f"{sib.repo.nunique():,} of {n:,} repositories")
    print(f"{len(f):,} root skill files present throughout, project repositories: {int(f.missing.sum()):,} missing, "
          f"{int((~f.missing).sum()):,} held\n")

    def share(sel_num, sel_den, label):
        num = np.bincount(f.i[sel_num], minlength=n).astype(float)
        den = np.bincount(f.i[sel_den], minlength=n).astype(float)
        b = (w * num)[idx].sum(axis=1) / (w * den)[idx].sum(axis=1)
        lo, hi = np.nanpercentile(b, [2.5, 97.5])
        print(f"  {label:58s} {(w * num).sum() / (w * den).sum():.4f} ({lo:.4f} to {hi:.4f})  files {int(sel_num.sum()):,} of {int(sel_den.sum()):,}")

    for group, sel in (("missing files", f.missing), ("missing files, content in another dataset repository", f.missing & f.elsewhere),
                       ("held files", ~f.missing)):
        print(f"{group}: recorded in artifact_siblings of their own repository")
        for col in ("same path", "same content", "inside a listed folder", "any of the three"):
            share(sel & f[col], sel, col)

    print("\ndeduplication in the artifacts table")
    rows, shas, non_primary = con.execute(f"""SELECT count(*), count(DISTINCT file_sha), count(*) FILTER (WHERE dedup_primary = 0)
                                              FROM read_parquet('{SLIM}')""").fetchone()
    print(f"  rows {rows:,}; distinct file_sha {shas:,}; rows with dedup_primary = 0: {non_primary:,} ({non_primary / rows:.1%})")
    con.register("held", f.loc[~f.missing, ["repo", "path"]])
    prim = con.execute(f"""SELECT h.repo, h.path, min(s.dedup_primary) AS primary_flag FROM held h
                           JOIN read_parquet('{SLIM}') s ON s.repo_full_name = h.repo AND s.path = h.path GROUP BY 1, 2""").fetchdf()
    f = f.merge(prim, on=["repo", "path"], how="left")
    held_else = ~f.missing & f.elsewhere
    share(held_else & (f.primary_flag == 0), held_else, "held files with content elsewhere: dedup_primary = 0")


def files_paths(per: pd.DataFrame, f: pd.DataFrame) -> list:
    """Paths in the row order of files_table, which does not keep them."""
    import json
    from rq1_estimate import root_files
    out = []
    for row in per.itertuples():
        name = row.repo.replace("/", "__")
        if not os.path.exists(f"{RQ1}/sizes/{name}.json"):
            continue
        rec = json.load(open(f"{RQ1}/trees/{name}.json"))
        end, start = root_files(rec["blobs"]), rec.get("start")
        thr = {p: s for p, s in end.items() if p in root_files(start.get("blobs"))} if start else end
        sizes = json.load(open(f"{RQ1}/sizes/{name}.json"))["files"]
        for p, sha in thr.items():
            e = sizes.get(p)
            if e and e[0] == sha and e[1] is not None:
                out.append(p)
    assert len(out) == len(f)
    return out


if __name__ == "__main__":
    {"fetch": fetch, "report": report}[sys.argv[1]]()
