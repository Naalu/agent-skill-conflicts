"""Is the cached snapshot commit the head of the default branch's first-parent history at the window end?

Implements docs/runlog.md, "Advisor review: snapshot commit, first-parent check: design" (2026-12-15).
src/rq1_tree_sample.py took the newest commit dated before the window end among the ancestors of today's head. This
script walks first parents from today's head instead and compares. Resumable; one small JSON per repository in
data/private/rq1/first_parent/ (names repositories; not committed).

    export GITHUB_TOKEN=$(gh auth token)
    uv run python src/snapshot_commit_check.py fetch      about 2 REST calls per repository, more for busy ones
    uv run python src/snapshot_commit_check.py report
    uv run python src/snapshot_commit_check.py refetch    trees at the first-parent commits, for the repositories whose
                                                          root skill files differ; written to data/private/rq1/
                                                          trees_first_parent/ in the format of trees/
"""
import json
import os
import re
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rq1_tree_sample import API, get  # noqa: E402

RQ1 = "data/private/rq1"
OUT = f"{RQ1}/first_parent"
SNAPSHOT_END = "2026-07-20T22:26:00Z"
MAX_PAGES = 20
WINDOW_START = "2026-07-09T17:26:00Z"
ROOT_SKILL = re.compile(r"^(\.[A-Za-z0-9_\-]+)/skills/([^/]+)/SKILL\.md$")


def first_parent_snapshot(repo: str, token: str, fetch=get, cutoff: str = SNAPSHOT_END) -> dict | None:
    """The first commit on the first-parent chain from today's head that is dated at or before the cutoff."""
    after, page = {}, 1
    head = None
    while page <= MAX_PAGES:
        batch, st = fetch(f"{API}/repos/{repo}/commits?since={cutoff}&per_page=100&page={page}", token)
        if st == 0:
            return None
        if batch is None:
            return {"status": st}
        if page == 1 and batch:
            head = batch[0]["sha"]
        for c in batch:
            if c["commit"]["committer"]["date"] > cutoff:  # since= is inclusive; keep strictly later commits
                after[c["sha"]] = [p["sha"] for p in c["parents"]]
        if len(batch) < 100:
            break
        page += 1
    else:
        return {"status": 200, "undetermined": f"more than {MAX_PAGES * 100} commits since the window end"}
    if head is None:  # nothing since the window end: the head itself is the snapshot
        batch, st = fetch(f"{API}/repos/{repo}/commits?per_page=1", token)
        if st == 0:
            return None
        return {"status": st, "first_parent": batch[0]["sha"] if batch else None, "commits_since": 0}
    c, steps = head, 0
    while c in after:
        if not after[c]:
            return {"status": 200, "first_parent": None, "commits_since": len(after), "note": "root commit is after the window end"}
        c, steps = after[c][0], steps + 1
    return {"status": 200, "first_parent": c, "commits_since": len(after), "steps": steps}


def root_files(repo: str, sha: str, token: str, fetch=get) -> dict | None:
    tree, st = fetch(f"{API}/repos/{repo}/git/trees/{sha}?recursive=1", token)
    if st == 0 or tree is None:
        return None
    return {t["path"]: t["sha"] for t in tree.get("tree", []) if t.get("type") == "blob" and ROOT_SKILL.match(t["path"])}


def fetch_all() -> None:
    token = os.environ.get("GITHUB_TOKEN") or sys.exit("set GITHUB_TOKEN first: export GITHUB_TOKEN=$(gh auth token)")
    os.makedirs(OUT, exist_ok=True)
    per = pd.read_csv(f"{RQ1}/per_repo.csv", usecols=["repo"])
    for i, repo in enumerate(per.repo, 1):
        out = f"{OUT}/{repo.replace('/', '__')}.json"
        if os.path.exists(out):
            continue
        cached = json.load(open(f"{RQ1}/trees/{repo.replace('/', '__')}.json"))
        rec = first_parent_snapshot(repo, token)
        if rec is None:
            print(f"{i:5d} {repo}: request failed, will retry on the next run", flush=True)
            continue
        rec["cached"] = cached["commit"]
        fp = rec.get("first_parent")
        if fp and fp != cached["commit"]:
            files = root_files(repo, fp, token)
            if files is None:
                print(f"{i:5d} {repo}: tree request failed, will retry on the next run", flush=True)
                continue
            mine = {p: s for p, s in (cached.get("blobs") or {}).items() if ROOT_SKILL.match(p)}
            rec["files_differ"] = files != mine
            rec["paths_differ"] = set(files) != set(mine)
        json.dump(rec, open(out, "w"))
        if i % 100 == 0:
            print(f"{i:5d} of {len(per)}", flush=True)
    print("fetch finished")


def report() -> None:
    per = pd.read_csv(f"{RQ1}/per_repo.csv", usecols=["repo", "stratum", "stratum_n", "p2_fallback"])
    per["weight"] = per.stratum_n / per.stratum.map(per.groupby("stratum").size())
    kinds = []
    for repo in per.repo:
        f = f"{OUT}/{repo.replace('/', '__')}.json"
        if not os.path.exists(f):
            kinds.append("not fetched")
            continue
        r = json.load(open(f))
        if r.get("status") != 200:
            kinds.append("gone since our run")
        elif "undetermined" in r or r.get("first_parent") is None:
            kinds.append("undetermined")
        elif r["first_parent"] == r["cached"]:
            kinds.append("same commit")
        else:
            kinds.append("different commit, different root skill files" if r["files_differ"] else "different commit, same root skill files")
    per["kind"] = kinds
    for name, s in (("all sampled", per), ("project repositories (P2)", per[per.p2_fallback])):
        ok = s[~s.kind.isin(["not fetched", "gone since our run"])]
        print(f"\n{name}: {len(s):,} repositories")
        for k, n in s.kind.value_counts().items():
            share = f"  weighted share of those checked {ok.weight[ok.kind == k].sum() / ok.weight.sum():.2%}" if k in set(ok.kind) else ""
            print(f"  {k:48s} {n:5d}{share}")


def skill_tree(repo: str, sha: str, token: str) -> dict | None:
    """Commit date and every SKILL.md blob at a commit, in the format src/rq1_tree_sample.py caches."""
    commit, st = get(f"{API}/repos/{repo}/commits/{sha}", token)
    tree, st2 = get(f"{API}/repos/{repo}/git/trees/{sha}?recursive=1", token)
    if commit is None or tree is None:
        return None
    return {"status": 200, "commit": sha, "date": commit["commit"]["committer"]["date"], "truncated": tree.get("truncated", False),
            "blobs": {t["path"]: t["sha"] for t in tree.get("tree", []) if t.get("type") == "blob"
                      and t["path"].rsplit("/", 1)[-1].lower() == "skill.md"}}


def refetch() -> None:
    token = os.environ.get("GITHUB_TOKEN") or sys.exit("set GITHUB_TOKEN first: export GITHUB_TOKEN=$(gh auth token)")
    dest = f"{RQ1}/trees_first_parent"
    os.makedirs(dest, exist_ok=True)
    done = failed = 0
    for repo in pd.read_csv(f"{RQ1}/per_repo.csv", usecols=["repo"]).repo:
        name = repo.replace("/", "__")
        rec = json.load(open(f"{OUT}/{name}.json")) if os.path.exists(f"{OUT}/{name}.json") else {}
        if not rec.get("files_differ") or os.path.exists(f"{dest}/{name}.json"):
            continue
        end = skill_tree(repo, rec["first_parent"], token)
        if end is None:
            failed += 1
            print(f"{repo}: request failed, run again to retry", flush=True)
            continue
        out = {"repo": repo, **end, "start": None}
        if end["date"] >= WINDOW_START:  # changed during the mining window: first-parent tree at its start too
            fp = first_parent_snapshot(repo, token, cutoff=WINDOW_START)
            if fp is None or fp.get("status") != 200 or "undetermined" in fp:
                failed += 1
                print(f"{repo}: start of window not determined, left out", flush=True)
                continue
            start = skill_tree(repo, fp["first_parent"], token) if fp.get("first_parent") else None
            out["start"] = start or {"status": 200, "commit": None, "date": None, "truncated": None, "blobs": {}}
        json.dump(out, open(f"{dest}/{name}.json", "w"))
        done += 1
    print(f"refetched {done}; failed {failed}; in {dest}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    {"fetch": fetch_all, "report": report, "refetch": refetch}.get(cmd, lambda: sys.exit(__doc__))()
