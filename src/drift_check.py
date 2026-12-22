"""Drift check: how much of the divergence between mirrored skill copies is formatting, and how much is substantive?

Implements docs/runlog.md, "Drift check: design" (2026-11-30). Run from the repository root, in this order:

    export GITHUB_TOKEN=$(gh auth token)
    uv run python src/drift_check.py fetch       one REST call per distinct blob (about 1,600); resumable
    uv run python src/drift_check.py classify    automatic classes for every diverged name, weighted shares
    uv run python src/drift_check.py sample      draws 60 names whose bodies differ; writes material and blank sheet
    uv run python src/drift_check.py practice    draws 5 further names for calibration (material/practice/)
    export DEEPL_AUTH_KEY=...
    uv run --with deepl python src/drift_check.py translate
                                                 DeepL translation of the changed lines where they are not mostly
                                                 Latin script (run once, after sample and practice)
    uv run python src/drift_check.py agreement   after both coders have labelled (coder-a.csv, coder-b.csv)

Inputs: data/private/rq1/per_repo.csv and data/private/rq1/trees/ (src/rq1_estimate.py, src/rq1_tree_sample.py).
Outputs, none committed except the blank sheet:
  data/private/drift/blobs/<sha>          raw bytes of each blob
  data/private/drift/classes.csv          one row per diverged name: repository row, name, automatic class
  data/private/drift/sample.csv           the 60 sampled names with their repository weights (names repositories)
  labelling/drift-60/material/<sid>.md    a unified diff per sampled name (quotes skill text)
  labelling/drift-60/sheet.csv            blank sheet: sid, label, notes
"""
import base64
import difflib
import glob
import json
import os
import re
import sys
import warnings
from collections import defaultdict

import numpy as np
import pandas as pd

RQ1 = "data/private/rq1"
OUT = "data/private/drift"
BLOBS = f"{OUT}/blobs"
LAB = "labelling/drift-60"
MAT = f"{LAB}/material"
N_LABEL = 60
N_PRACTICE = 5
PRACTICE_SEED = 20261009
NONLATIN_SHARE = 0.05   # translate a pair when more than this share of letters in changed lines is not Latin
SEED = 20261008
REPS = 2000
LABELS = ("substantive", "adapted", "cosmetic")
CLASSES = {1: "line endings or trailing whitespace", 2: "whitespace or wrapping", 3: "front matter only",
           4: "body differs"}
ROOT_SKILL = re.compile(r"^(\.[A-Za-z0-9_\-]+)/skills/([^/]+)/SKILL\.md$")
MAX_DIFF_LINES = 400


def _src() -> None:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


# ---------------------------------------------------------------------------------------------------------------
# The population: diverged mirrored names, tree version, P2 fallback (as in src/rq1_estimate.py)
# ---------------------------------------------------------------------------------------------------------------

def diverged_names() -> tuple[pd.DataFrame, list[dict]]:
    per = pd.read_csv(f"{RQ1}/per_repo.csv").reset_index(drop=True)
    rows = []
    for row in per.itertuples():
        if not row.p2_fallback:
            continue
        rec = json.load(open(f"{RQ1}/trees/{row.repo.replace('/', '__')}.json"))
        copies = defaultdict(list)  # name -> [(agent directory, sha)]
        for path, sha in (rec.get("blobs") or {}).items():
            m = ROOT_SKILL.match(path)
            if m:
                copies[m.group(2).lower()].append((m.group(1), sha))
        for name, c in sorted(copies.items()):
            if len({d for d, _ in c}) >= 2 and len({s for _, s in c}) >= 2:
                rows.append({"i": row.Index, "repo": row.repo, "name": name, "copies": sorted(c)})
    return per, rows


# ---------------------------------------------------------------------------------------------------------------
# Stage 1: fetch
# ---------------------------------------------------------------------------------------------------------------

def fetch() -> None:
    _src()
    from rq1_tree_sample import API, get
    token = os.environ.get("GITHUB_TOKEN") or sys.exit("set GITHUB_TOKEN first: export GITHUB_TOKEN=$(gh auth token)")
    _, rows = diverged_names()
    want = {}
    for r in rows:
        for _, sha in r["copies"]:
            want.setdefault(sha, r["repo"])
    os.makedirs(BLOBS, exist_ok=True)
    todo = [(s, rp) for s, rp in sorted(want.items()) if not os.path.exists(f"{BLOBS}/{s}")]
    print(f"{len(rows)} diverged names, {len(want)} distinct blobs, {len(todo)} still to fetch", flush=True)
    failed = 0
    for n, (sha, repo) in enumerate(todo, 1):
        body, status = get(f"{API}/repos/{repo}/git/blobs/{sha}", token)
        if body is None or body.get("encoding") != "base64":
            failed += 1
            print(f"  {sha[:8]}: not fetched (status {status})", flush=True)
            continue
        with open(f"{BLOBS}/{sha}", "wb") as fh:
            fh.write(base64.b64decode(body["content"]))
        if n % 100 == 0:
            print(f"{n:,} of {len(todo):,} blobs fetched", flush=True)
    print(f"done; {failed} not fetched" + ("; run again to retry them" if failed else ""))


# ---------------------------------------------------------------------------------------------------------------
# Stage 2: automatic classes
# ---------------------------------------------------------------------------------------------------------------

def text(sha: str) -> str | None:
    path = f"{BLOBS}/{sha}"
    return open(path, "rb").read().decode("utf-8", errors="replace") if os.path.exists(path) else None


def norm_lines(t: str) -> str:
    """Class 1 normalisation: LF line endings, no byte-order mark, no trailing whitespace, no trailing blank lines."""
    t = t.lstrip("﻿").replace("\r\n", "\n").replace("\r", "\n")
    return "\n".join(line.rstrip() for line in t.split("\n")).rstrip("\n")


def norm_space(t: str) -> str:
    """Class 2 normalisation: every run of whitespace becomes one space."""
    return re.sub(r"\s+", " ", norm_lines(t)).strip()


def body(t: str) -> str:
    """The text after a leading YAML front-matter block, if there is one."""
    t = norm_lines(t)
    if t.startswith("---\n"):
        m = re.search(r"(^|\n)---[ \t]*(\n|$)", t[4:])
        if m:
            return t[4 + m.end():]
    return t


def pair_class(a: str, b: str) -> int:
    if norm_lines(a) == norm_lines(b):
        return 1
    if norm_space(a) == norm_space(b):
        return 2
    if re.sub(r"\s+", " ", body(a)).strip() == re.sub(r"\s+", " ", body(b)).strip():
        return 3
    return 4


def name_class(copies: list) -> int | None:
    """Every distinct copy against the copy in the alphabetically first agent directory; the most severe result."""
    first = copies[0][1]
    texts = {s: text(s) for s in {s for _, s in copies}}
    if any(t is None for t in texts.values()):
        return None
    return max(pair_class(texts[first], texts[s]) for s in texts if s != first)


def class_shares(per: pd.DataFrame, d: pd.DataFrame, seed: int = SEED) -> tuple[list[dict], dict]:
    _src()
    from rq1_estimate import replicate_indices
    n, w = len(per), per.weight.to_numpy(float)
    mask = per.p2_fallback.to_numpy(bool)
    idx = replicate_indices(per, REPS, seed)
    known = d[d.cls.notna()]
    den = np.bincount(known.i, minlength=n) * mask
    mirrored = per.tree_mirrored.to_numpy(float) * mask
    rows, boot = [], {}

    def add(label, num, dd):
        point = (w * num).sum() / (w * dd).sum()
        b = (w * num)[idx].sum(axis=1) / (w * dd)[idx].sum(axis=1)
        lo, hi = np.nanpercentile(b, [2.5, 97.5])
        rows.append({"share": label, "estimate": point, "ci_low": lo, "ci_high": hi})
        boot[label] = b

    for k, label in CLASSES.items():
        add(f"of diverged names: {k} {label}", np.bincount(known[known.cls == k].i, minlength=n) * mask, den)
    add("of mirrored names: front matter or body differs (3 or 4)",
        np.bincount(known[known.cls >= 3].i, minlength=n) * mask, mirrored)
    add("of mirrored names: body differs (4)", np.bincount(known[known.cls == 4].i, minlength=n) * mask, mirrored)
    return rows, boot


def classify() -> None:
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    per, rows = diverged_names()
    d = pd.DataFrame([{"i": r["i"], "repo": r["repo"], "name": r["name"], "copies": len({s for _, s in r["copies"]}),
                       "cls": name_class(r["copies"])} for r in rows])
    d.to_csv(f"{OUT}/classes.csv", index=False)
    check = (per.tree_diverged * per.p2_fallback).sum()
    print(f"{len(d)} diverged names (per_repo.csv counts {int(check)}); "
          f"{int(d.cls.isna().sum())} with a copy that could not be fetched, left out")
    print("unweighted counts by class: " + ", ".join(f"{k}: {int((d.cls == k).sum())}" for k in CLASSES) + "\n")
    out, _ = class_shares(per, d)
    pd.set_option("display.width", 160, "display.max_colwidth", 70)
    print(pd.DataFrame(out).to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    print(f"\nwritten: {OUT}/classes.csv (private)")


# ---------------------------------------------------------------------------------------------------------------
# Stage 3: the labelling sample
# ---------------------------------------------------------------------------------------------------------------

def write_material(path: str, title: str, name: str, c: list) -> None:
    a = c[0]
    b = next(x for x in c[1:] if x[1] != a[1])
    ta, tb = norm_lines(text(a[1])).split("\n"), norm_lines(text(b[1])).split("\n")
    diff = list(difflib.unified_diff(ta, tb, fromfile=f"{a[0]}/skills/{name}/SKILL.md",
                                     tofile=f"{b[0]}/skills/{name}/SKILL.md", lineterm="", n=3))
    cut = len(diff) > MAX_DIFF_LINES
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(f"# {title}\n\nSkill folder: `{name}`\n\n")
        fh.write(f"Compared: `{a[0]}` ({len(ta)} lines) against `{b[0]}` ({len(tb)} lines)")
        others = len({s for _, s in c}) - 2
        fh.write(f"; {others} further distinct cop{'y' if others == 1 else 'ies'} not shown.\n\n" if others else ".\n\n")
        fh.write("Line endings and trailing spaces are normalised; lines starting with - are only in the first "
                 "copy, lines starting with + only in the second.\n\n```diff\n")
        fh.write("\n".join(diff[:MAX_DIFF_LINES]) + "\n```\n")
        if cut:
            fh.write(f"\nDiff cut at {MAX_DIFF_LINES} of {len(diff)} lines.\n")


def sample() -> None:
    per, rows = diverged_names()
    copies = {(r["repo"], r["name"]): r["copies"] for r in rows}
    d = pd.read_csv(f"{OUT}/classes.csv")
    c4 = d[d.cls == 4].reset_index(drop=True)
    rng = np.random.default_rng(SEED)
    pick = c4.loc[np.sort(rng.choice(len(c4), size=min(N_LABEL, len(c4)), replace=False))]
    pick = pick.sample(frac=1, random_state=SEED).reset_index(drop=True)  # coders see no order
    pick.insert(0, "sid", range(1, len(pick) + 1))
    pick["weight"] = per.weight.to_numpy(float)[pick.i]
    pick.to_csv(f"{OUT}/sample.csv", index=False)
    os.makedirs(MAT, exist_ok=True)
    for r in pick.itertuples():
        write_material(f"{MAT}/{r.sid:02d}.md", f"Pair {r.sid:02d}", r.name, copies[(r.repo, r.name)])
    sheet = f"{LAB}/sheet.csv"
    if not os.path.exists(sheet):
        pd.DataFrame({"sid": pick.sid, "label": "", "notes": ""}).sort_values("sid").to_csv(sheet, index=False)
    print(f"{len(pick)} names drawn from {len(c4)} whose bodies differ; material in {MAT}/, blank sheet {sheet}")


def practice() -> None:
    """Calibration pairs: class-4 names outside the labelling sample (run log amendment of 2026-12-01)."""
    _, rows = diverged_names()
    copies = {(r["repo"], r["name"]): r["copies"] for r in rows}
    d = pd.read_csv(f"{OUT}/classes.csv")
    taken = set(map(tuple, pd.read_csv(f"{OUT}/sample.csv")[["repo", "name"]].to_numpy()))
    c4 = d[(d.cls == 4) & ~d.apply(lambda x: (x.repo, x["name"]) in taken, axis=1)].reset_index(drop=True)
    rng = np.random.default_rng(PRACTICE_SEED)
    pick = c4.loc[np.sort(rng.choice(len(c4), size=N_PRACTICE, replace=False))].reset_index(drop=True)
    os.makedirs(f"{MAT}/practice", exist_ok=True)
    for k, r in enumerate(pick.itertuples(), 1):
        write_material(f"{MAT}/practice/p{k}.md", f"Practice pair P{k}", r.name, copies[(r.repo, r.name)])
    print(f"{len(pick)} practice pairs written to {MAT}/practice/ (not used in any estimate)")


def changed_lines(md: str) -> tuple[list, list]:
    d = md.split("```diff", 1)[1].split("```", 1)[0]
    lines = [x for x in d.split("\n") if x[:1] in ("+", "-") and not x.startswith(("+++", "---"))]
    return [x[1:] for x in lines if x[0] == "-"], [x[1:] for x in lines if x[0] == "+"]


def translate() -> None:
    import unicodedata
    key = os.environ.get("DEEPL_AUTH_KEY") or sys.exit("set DEEPL_AUTH_KEY first")
    try:
        import deepl
    except ImportError:
        sys.exit("run with: uv run --with deepl python src/drift_check.py translate")
    tr = deepl.DeepLClient(key)
    done = chars = 0
    for path in sorted(glob.glob(f"{MAT}/*.md") + glob.glob(f"{MAT}/practice/*.md")):
        md = open(path, encoding="utf-8").read()
        if "Machine translation" in md:
            continue
        old, new = changed_lines(md)
        letters = [ch for ch in "".join(old + new) if ch.isalpha()]
        if not letters or sum("LATIN" not in unicodedata.name(ch, "") for ch in letters) / len(letters) <= NONLATIN_SHARE:
            continue
        parts = []
        for label, block in (("only in the first copy", old), ("only in the second copy", new)):
            src = "\n".join(block).strip()
            if src:
                chars += len(src)
                out = tr.translate_text(src, target_lang="EN-US").text
                parts.append(f"Machine translation (DeepL, to English), lines {label}:\n\n```\n{out}\n```\n")
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("\n" + "\n".join(parts))
        done += 1
        print(f"  translated {os.path.basename(path)}", flush=True)
    print(f"{done} material files translated; {chars:,} characters sent to DeepL")


# ---------------------------------------------------------------------------------------------------------------
# Stage 4: agreement and estimates
# ---------------------------------------------------------------------------------------------------------------

def read_coder(path: str) -> pd.Series:
    try:
        d = pd.read_csv(path, dtype={"sid": int}, encoding="utf-8")
    except UnicodeDecodeError:
        d = pd.read_csv(path, dtype={"sid": int}, encoding="cp1252")
        print(f"{path}: read as Windows-1252, not UTF-8")
    d["label"] = d["label"].astype(str).str.strip().str.lower()
    bad = d.loc[~d.label.isin(LABELS), "sid"].tolist()
    if bad:
        sys.exit(f"{path}: labels other than {LABELS} at sids {bad[:10]}")
    return d.set_index("sid").label


def noted(path: str, word: str) -> pd.Series:
    """True per sid where the coder's notes contain the word."""
    try:
        d = pd.read_csv(path, dtype={"sid": int}, encoding="utf-8")
    except UnicodeDecodeError:
        d = pd.read_csv(path, dtype={"sid": int}, encoding="cp1252")
    return d.set_index("sid").notes.fillna("").astype(str).str.lower().str.contains(word)


def kappa(a: np.ndarray, b: np.ndarray) -> float:
    po = float(np.mean(a == b))
    pe = sum(float(np.mean(a == k)) * float(np.mean(b == k)) for k in LABELS)
    return float("nan") if pe == 1 else (po - pe) / (1 - pe)


def agreement() -> None:
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    s = pd.read_csv(f"{OUT}/sample.csv").set_index("sid")
    a, b = read_coder(f"{LAB}/coder-a.csv"), read_coder(f"{LAB}/coder-b.csv")
    missing = sorted(set(s.index) - set(a.index) | set(s.index) - set(b.index))
    if missing:
        sys.exit(f"labels missing for sids {missing}")
    df = s.join(a.rename("a")).join(b.rename("b"))
    rng = np.random.default_rng(SEED)
    av, bv = df.a.to_numpy(), df.b.to_numpy()
    boot_idx = rng.integers(0, len(df), size=(REPS, len(df)))
    kb = np.array([kappa(av[i], bv[i]) for i in boot_idx])
    print(f"Cohen's kappa {kappa(av, bv):.2f} (95% CI {np.nanpercentile(kb, 2.5):.2f} to "
          f"{np.nanpercentile(kb, 97.5):.2f}); raw agreement {np.mean(av == bv):.2f}; n = {len(df)}")
    dis = df[df.a != df.b]
    print(f"disagreements: {len(dis)} " + str({f"{x}/{y}": int(n) for (x, y), n in dis.groupby(['a', 'b']).size().items()}))

    ref, ref_name = df.a.where(df.a == df.b), "agreed labels only"
    if os.path.exists(f"{LAB}/resolved.csv"):
        res = pd.read_csv(f"{LAB}/resolved.csv", dtype={"sid": int}).set_index("sid").label.str.strip().str.lower()
        if not res.isin(LABELS).all() or set(dis.index) - set(res.index):
            sys.exit("resolved.csv must give a valid label for every disagreeing sid")
        ref, ref_name = df.a.where(df.a == df.b, res.reindex(df.index)), "disagreements resolved together"
    keep = ref.notna().to_numpy()
    w, r = df.weight.to_numpy(float)[keep], ref.to_numpy()[keep]
    idx = rng.integers(0, len(r), size=(REPS, len(r)))
    print(f"\nShare of names whose bodies differ, by label (weighted; reference: {ref_name}; n = {len(r)})")
    sub_boot = None
    for lab in LABELS:
        x = (r == lab).astype(float)
        b_ = (w * x)[idx].sum(axis=1) / w[idx].sum(axis=1)
        print(f"   {lab:12s} {(w * x).sum() / w.sum():.3f} ({np.percentile(b_, 2.5):.3f} to {np.percentile(b_, 97.5):.3f})")
        if lab == "substantive":
            sub_point, sub_boot = (w * x).sum() / w.sum(), b_

    # run log, 2026-12-21: pairs either coder noted as "delegated" (steps replaced by a pointer to unseen text)
    deleg = (noted(f"{LAB}/coder-a.csv", "delegated") | noted(f"{LAB}/coder-b.csv", "delegated")).reindex(df.index).to_numpy()[keep]
    sub = (r == "substantive").astype(float)
    print(f"\nSensitivity: {int(deleg.sum())} of {len(r)} pairs noted 'delegated' by either coder")
    for label, num, den in (("substantive, delegated pairs set aside", sub * ~deleg, (~deleg).astype(float)),
                            ("substantive, delegated counted as not substantive", sub * ~deleg, np.ones(len(r)))):
        b_ = (w * num)[idx].sum(axis=1) / (w * den)[idx].sum(axis=1)
        print(f"   {label:52s} {(w * num).sum() / (w * den).sum():.3f} ({np.percentile(b_, 2.5):.3f} to {np.percentile(b_, 97.5):.3f})")

    per = pd.read_csv(f"{RQ1}/per_repo.csv").reset_index(drop=True)
    d = pd.read_csv(f"{OUT}/classes.csv")
    rows, boot = class_shares(per, d)
    c4 = next(x for x in rows if x["share"].startswith("of diverged names: 4"))
    p = c4["estimate"] * sub_point
    pb = boot[c4["share"]] * sub_boot
    print(f"\nShare of diverged names that are substantive: {p:.3f} "
          f"({np.nanpercentile(pb, 2.5):.3f} to {np.nanpercentile(pb, 97.5):.3f})")
    m4 = next(x for x in rows if x["share"] == "of mirrored names: body differs (4)")
    pm = m4["estimate"] * sub_point
    pmb = boot[m4["share"]] * sub_boot
    print(f"Share of mirrored names that are substantively diverged: {pm:.3f} "
          f"({np.nanpercentile(pmb, 2.5):.3f} to {np.nanpercentile(pmb, 97.5):.3f})")
    if ref_name == "agreed labels only":
        print("(Agreed labels only; settle the disagreements in resolved.csv and rerun for the reported figures.)")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    {"fetch": fetch, "classify": classify, "sample": sample, "practice": practice, "translate": translate,
     "agreement": agreement}.get(cmd, lambda: sys.exit(__doc__))()
