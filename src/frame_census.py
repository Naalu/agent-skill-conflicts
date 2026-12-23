"""Census of P1 through git itself: the SKILL.md paths and blob SHAs of every frame repository at the snapshot.

Design: docs/runlog.md, 2026-12-22 (night), "Frame census". The REST route of src/rq1_tree_sample.py costs two to
four rate-limited calls per repository. A bare clone with --filter=tree:0 fetches commits only (a few hundred KB),
`git rev-list -1 --before` finds the snapshot commit and `git ls-tree -r` lists its files, with no API limit.

    export GITHUB_TOKEN=$(gh auth token)          # optional but advised: authenticated clones are throttled less
    caffeinate -i uv run python src/frame_census.py run [--workers 8]     resumable; stop and start at will
    uv run python src/frame_census.py status

Output: data/private/census/trees_v2.jsonl, one line per repository in the format of data/private/rq1/trees/*.json
(repo, status, commit, date, truncated, blobs, start). Repositories are processed in a fixed random order, so the
lines present at any time are a simple random sample of the frame. A repository whose clone failed for a reason
other than "gone" is not recorded and is tried again on the next run.
"""
import argparse
import datetime as dt
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np
import pandas as pd

WINDOW_START = "2026-07-09T17:26:00Z"
SNAPSHOT_END = "2026-07-20T22:26:00Z"
SEED = 20261223
OUT = "data/private/census"
GONE = ("repository not found", "not found", "access denied", "repository is disabled", "dmca", "unavailable for legal")


TREES = "trees_v2.jsonl"
OUTSIDE = 0  # set by --outside N: a simple random sample of N dataset repositories that are not in the frame


def order() -> list[str]:
    w = pd.read_parquet("data/interim/working_set.parquet", columns=["repo", "p1"])
    if OUTSIDE:
        every = pd.read_parquet("data/interim/repos.parquet", columns=["full_name"]).full_name
        rest = np.array(sorted(set(every) - set(w[w.p1].repo)))
        return list(rest[np.random.default_rng(20261224).permutation(len(rest))[:OUTSIDE]])
    repos = np.array(sorted(w[w.p1].repo))
    return list(repos[np.random.default_rng(SEED).permutation(len(repos))])


def git(args: list[str], env: dict, cwd: str | None = None, timeout: int = 300) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-c", "credential.helper=", "-c", "credential.interactive=false"] + args, cwd=cwd, env=env,
                          capture_output=True, timeout=timeout, stdin=subprocess.DEVNULL)


def utc(iso: str) -> str:
    return dt.datetime.fromisoformat(iso).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def tree_at(d: str, until: str, env: dict) -> dict:
    """SKILL.md blobs at the last commit before `until` on the default branch, as rq1_tree_sample.tree_before."""
    out = {"status": 200, "commit": None, "date": None, "truncated": False, "blobs": None}
    c = git(["rev-list", "-1", f"--before={until}", "HEAD"], env, d)
    sha = c.stdout.decode().strip()
    if c.returncode or not sha:
        return out
    out["commit"] = sha
    out["date"] = utc(git(["show", "-s", "--format=%cI", sha], env, d).stdout.decode().strip())
    ls = git(["ls-tree", "-r", "-z", sha], env, d)
    if ls.returncode:
        raise RuntimeError(ls.stderr.decode(errors="replace")[:200])
    blobs = {}
    for rec in ls.stdout.split(b"\0"):
        if not rec:
            continue
        meta, path = rec.split(b"\t", 1)
        _, kind, blob = meta.split()
        path = path.decode("utf-8", errors="surrogateescape")
        if kind == b"blob" and path.rsplit("/", 1)[-1].lower() == "skill.md":
            blobs[path] = blob.decode()
    out["blobs"] = blobs
    return out


def note(repo: str, why: str) -> None:
    """Record why a repository failed (it is tried again on the next run); the token never appears in git's messages."""
    with open(f"{OUT}/failures.log", "a", encoding="utf-8") as fh:
        fh.write(f"{repo}\t{' '.join(why.split())[:300]}\n")


def one(repo: str, env: dict, tmp: str) -> dict | None:
    d = tempfile.mkdtemp(dir=tmp)
    try:
        user = "x-access-token@" if env.get("GITHUB_TOKEN") else ""
        c = git(["clone", "--quiet", "--bare", "--filter=tree:0", "--single-branch", "--no-tags",
                 f"https://{user}github.com/{repo}.git", d], env)
        if c.returncode:
            err = c.stderr.decode(errors="replace").lower()
            # A public repository is cloned without credentials. Being asked for them, or having them refused, means
            # the repository is no longer public: deleted, renamed away or made private.
            if any(g in err for g in GONE) or "could not read username" in err or "could not read password" in err \
                    or "unable to get password" in err or "authentication failed" in err:
                return {"repo": repo, "status": 404, "commit": None, "date": None, "truncated": None, "blobs": None, "start": None}
            note(repo, err)
            return None
        end = tree_at(d, SNAPSHOT_END, env)
        rec = {"repo": repo, **end, "start": None}
        if end["date"] and end["date"] >= WINDOW_START:
            rec["start"] = tree_at(d, WINDOW_START, env)
        return rec
    except (subprocess.TimeoutExpired, RuntimeError, ValueError, OSError) as e:
        note(repo, repr(e))
        return None
    finally:
        shutil.rmtree(d, ignore_errors=True)


def done_repos() -> set:
    path = f"{OUT}/{TREES}"
    if not os.path.exists(path):
        return set()
    out = set()
    with open(path, encoding="utf-8", errors="surrogateescape") as fh:
        for line in fh:
            try:
                out.add(json.loads(line)["repo"])
            except (json.JSONDecodeError, KeyError):  # a line cut off by a stop; the repository is done again
                pass
    return out


def run(workers: int) -> None:
    os.makedirs(OUT, exist_ok=True)
    # No credential helper may run: a keychain or Git Credential Manager helper opens a login window per clone.
    # Ignoring the system and global git config removes them; the token, if any, comes from GIT_ASKPASS below.
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
           "GCM_INTERACTIVE": "never", "GIT_ASKPASS": "true", "SSH_ASKPASS": "true"}
    tmp = tempfile.mkdtemp(prefix="census-")
    if env.get("GITHUB_TOKEN"):  # the token stays in the environment; git asks this helper for it
        helper = os.path.join(tmp, "askpass.sh")
        with open(helper, "w") as fh:
            fh.write('#!/bin/sh\nprintf "%s" "$GITHUB_TOKEN"\n')
        os.chmod(helper, stat.S_IRWXU)
        env["GIT_ASKPASS"] = helper
    repos, have = order(), done_repos()
    todo = [r for r in repos if r not in have]
    print(f"frame {len(repos):,}; done {len(have):,}; to do {len(todo):,}; {workers} workers; authenticated: {bool(env.get('GITHUB_TOKEN'))}", flush=True)
    lock, t0, n, failed, gone = threading.Lock(), time.time(), 0, 0, 0
    with open(f"{OUT}/{TREES}", "a", encoding="utf-8", errors="surrogateescape") as fh, ThreadPoolExecutor(workers) as pool:
        try:
            for fut in as_completed(pool.submit(one, r, env, tmp) for r in todo):
                rec = fut.result()
                with lock:
                    n += 1
                    if rec is None:
                        failed += 1
                    else:
                        gone += rec["blobs"] is None
                        fh.write(json.dumps(rec) + "\n")
                    if n % 500 == 0:
                        fh.flush()
                        rate = n / (time.time() - t0)
                        print(f"{len(have) + n - failed:,} done ({gone:,} unavailable this run, {failed:,} failed); {rate:.1f} per second; "
                              f"about {(len(todo) - n) / rate / 3600:.1f} hours left", flush=True)
        except KeyboardInterrupt:
            print("stopping; run the same command to continue", flush=True)
            pool.shutdown(wait=False, cancel_futures=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"this run: {n - failed:,} recorded, {failed:,} failed (they are tried again on the next run)")


def status() -> None:
    have, total = done_repos(), len(order())
    print(f"{len(have):,} of {total:,} frame repositories recorded ({len(have) / total:.1%})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["run", "status"])
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--outside", type=int, default=0, help="sample N dataset repositories outside the frame instead")
    a = ap.parse_args()
    if a.outside:
        OUTSIDE, TREES = a.outside, "outside_v1.jsonl"
    run(a.workers) if a.cmd == "run" else status()
