"""Drift classes and a supplementary labelling sample for the sampled repositories outside P2, so that the drift
results can be stated for P1 (run log, 2026-12-22, night: "Drift classes and labels on P1").

    export GITHUB_TOKEN=$(gh auth token)
    uv run python src/drift_p1.py fetch       one REST call per missing blob (about 250); resumable
    uv run python src/drift_p1.py classify    classes for every diverged name in P1; shares for P1, P2 and outside P2
    uv run python src/drift_p1.py sample      draws up to 30 names outside P2 whose bodies differ; material and sheet
    export DEEPL_AUTH_KEY=...
    uv run --with deepl python src/drift_p1.py translate   translation of changed lines that are not mostly Latin script
    uv run python src/drift_p1.py final       P1 classes with the symlink candidates removed
    uv run python src/drift_p1.py estimate    after labelling: agreement and P1 label shares (post-stratified)
    uv run python src/drift_p1.py pack        zip of guide, blank sheet and material for the second coder (private)

Rules and blob cache are those of src/drift_check.py; nothing that script wrote is changed. Outputs (private unless
marked): data/private/drift/classes_p1.csv, data/private/drift/sample_p1.csv, labelling/drift-60/material/p1/,
labelling/drift-60/sheet-p1.csv (blank sheet, may be committed).
"""
import base64
import json
import os
import sys
import warnings
from collections import defaultdict

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import drift_check as dc  # noqa: E402
from rq1_estimate import ROOT_SKILL, replicate_indices  # noqa: E402

SEED_P1 = 20261222
N_EXTRA = 30


def diverged_all() -> tuple[pd.DataFrame, list[dict]]:
    """Every diverged mirrored name of every sampled repository (drift_check.diverged_names keeps P2 only)."""
    per = pd.read_csv(f"{dc.RQ1}/per_repo.csv").reset_index(drop=True)
    rows = []
    for row in per.itertuples():
        rec = json.load(open(f"{dc.RQ1}/trees/{row.repo.replace('/', '__')}.json"))
        copies = defaultdict(list)
        for path, sha in (rec.get("blobs") or {}).items():
            m = ROOT_SKILL.match(path)
            if m:
                copies[m.group(2).lower()].append((m.group(1), sha))
        for name, c in sorted(copies.items()):
            if len({d for d, _ in c}) >= 2 and len({s for _, s in c}) >= 2:
                rows.append({"i": row.Index, "repo": row.repo, "name": name, "copies": sorted(c), "p2": bool(row.p2_fallback)})
    return per, rows


def fetch() -> None:
    from rq1_tree_sample import API, get
    token = os.environ.get("GITHUB_TOKEN") or sys.exit("set GITHUB_TOKEN first: export GITHUB_TOKEN=$(gh auth token)")
    _, rows = diverged_all()
    want = {}
    for r in rows:
        for _, sha in r["copies"]:
            want.setdefault(sha, r["repo"])
    os.makedirs(dc.BLOBS, exist_ok=True)
    todo = [(s, rp) for s, rp in sorted(want.items()) if not os.path.exists(f"{dc.BLOBS}/{s}")]
    print(f"{len(rows)} diverged names in P1, {len(want)} distinct blobs, {len(todo)} still to fetch", flush=True)
    failed = 0
    for sha, repo in todo:
        body, status = get(f"{API}/repos/{repo}/git/blobs/{sha}", token)
        if body is None or body.get("encoding") != "base64":
            failed += 1
            print(f"  {sha[:8]}: not fetched (status {status})", flush=True)
            continue
        with open(f"{dc.BLOBS}/{sha}", "wb") as fh:
            fh.write(base64.b64decode(body["content"]))
    print(f"done; {failed} not fetched" + ("; run again to retry them" if failed else ""))


def classify() -> None:
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    per, rows = diverged_all()
    d = pd.DataFrame([{"i": r["i"], "repo": r["repo"], "name": r["name"], "p2": r["p2"],
                       "copies": len({s for _, s in r["copies"]}), "cls": dc.name_class(r["copies"])} for r in rows])
    d.to_csv(f"{dc.OUT}/classes_p1.csv", index=False)
    n, w, idx = len(per), per.weight.to_numpy(float), replicate_indices(per, dc.REPS, dc.SEED)
    p2 = per.p2_fallback.to_numpy(bool)
    known = d[d.cls.notna()]
    print(f"{len(d)} diverged names in P1 ({int(d.p2.sum())} in P2, {int((~d.p2).sum())} outside); "
          f"{int(d.cls.isna().sum())} with a copy that could not be fetched, left out")
    for lab, mask in (("P1", np.ones(n, bool)), ("P2", p2), ("outside P2", ~p2)):
        den = np.bincount(known.i, minlength=n) * mask
        mirrored = per.tree_mirrored.to_numpy(float) * mask
        print(f"\n{lab}: {int(den.sum())} classed names in {int((den > 0).sum())} repositories")

        def show(label, num, dd):
            p = (w * num).sum() / (w * dd).sum()
            b = (w * num)[idx].sum(axis=1) / (w * dd)[idx].sum(axis=1)
            print(f"  {label:58s} {100 * p:5.1f} ({100 * np.nanpercentile(b, 2.5):.1f} to {100 * np.nanpercentile(b, 97.5):.1f})")

        for k, label in dc.CLASSES.items():
            show(f"of diverged names: {k} {label}", np.bincount(known[known.cls == k].i, minlength=n) * mask, den)
        show("of mirrored names: diverged", per.tree_diverged.to_numpy(float) * mask, mirrored)
        show("of mirrored names: body differs", np.bincount(known[known.cls == 4].i, minlength=n) * mask, mirrored)
        show("weighted share of P1's body-differing names", np.bincount(known[known.cls == 4].i, minlength=n) * mask,
             np.bincount(known[known.cls == 4].i, minlength=n))


def sample() -> None:
    per, rows = diverged_all()
    copies = {(r["repo"], r["name"]): r["copies"] for r in rows}
    d = pd.read_csv(f"{dc.OUT}/classes_p1.csv")
    c4 = d[(d.cls == 4) & ~d.p2].reset_index(drop=True)
    rng = np.random.default_rng(SEED_P1)
    pick = c4.loc[np.sort(rng.choice(len(c4), size=min(N_EXTRA, len(c4)), replace=False))]
    pick = pick.sample(frac=1, random_state=SEED_P1).reset_index(drop=True)
    pick.insert(0, "sid", range(101, 101 + len(pick)))          # 101 onward, so no clash with the first 60
    pick["weight"] = per.weight.to_numpy(float)[pick.i]
    pick.to_csv(f"{dc.OUT}/sample_p1.csv", index=False)
    mat = f"{dc.MAT}/p1"
    os.makedirs(mat, exist_ok=True)
    for r in pick.itertuples():
        dc.write_material(f"{mat}/{r.sid}.md", f"Pair {r.sid}", r.name, copies[(r.repo, r.name)])
    sheet = f"{dc.LAB}/sheet-p1.csv"
    if not os.path.exists(sheet):
        pd.DataFrame({"sid": pick.sid, "label": "", "notes": ""}).sort_values("sid").to_csv(sheet, index=False)
    print(f"{len(pick)} names drawn from {len(c4)} outside P2 whose bodies differ ({pick.repo.nunique()} repositories); "
          f"material in {mat}/, blank sheet {sheet}")


def final() -> None:
    """S16: P1 drift classes with the symlink candidates of src/review_additions.py removed."""
    from review_additions import symlink_candidate
    from rq1_estimate import catalog, root_files
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    per, rows = diverged_all()
    blobs = {f for f in os.listdir(dc.BLOBS) if symlink_candidate(open(f"{dc.BLOBS}/{f}", "rb").read())}
    hit = {(r["i"], r["name"]) for r in rows if any(s in blobs for _, s in r["copies"])}
    d = pd.read_csv(f"{dc.OUT}/classes_p1.csv")
    d = d[~d.apply(lambda r: (r.i, r["name"]) in hit, axis=1) & d.cls.notna()]
    n, w, idx = len(per), per.weight.to_numpy(float), replicate_indices(per, dc.REPS, dc.SEED)
    nmir, ndiv = np.zeros(n), np.zeros(n)
    for row in per.itertuples():
        rec = json.load(open(f"{dc.RQ1}/trees/{row.repo.replace('/', '__')}.json"))
        c = catalog({p: s for p, s in root_files(rec["blobs"]).items() if s not in blobs})
        nmir[row.Index], ndiv[row.Index] = c["mirrored"], c["diverged"]
    den = np.bincount(d.i, minlength=n).astype(float)
    print(f"{len(blobs)} symlink candidates; {len(hit)} names with a candidate copy removed; {len(d)} classed names in {int((den > 0).sum())} repositories")

    def show(label, num, dd):
        p = (w * num).sum() / (w * dd).sum()
        b = (w * num)[idx].sum(axis=1) / (w * dd)[idx].sum(axis=1)
        print(f"  {label:50s} {100 * p:5.1f} ({100 * np.nanpercentile(b, 2.5):.1f} to {100 * np.nanpercentile(b, 97.5):.1f})")

    for k, label in dc.CLASSES.items():
        show(f"of diverged names: {k} {label}", np.bincount(d[d.cls == k].i, minlength=n), den)
    show("of diverged names: formatting only (1 or 2)", np.bincount(d[d.cls <= 2].i, minlength=n), den)
    show("of mirrored names: diverged", ndiv, nmir)
    show("of mirrored names: body differs", np.bincount(d[d.cls == 4].i, minlength=n), nmir)


def estimate() -> None:
    """Step 3: label shares for P1 by post-stratification over P2 and the repositories outside it."""
    from review_additions import symlink_candidate
    from rq1_estimate import catalog, root_files
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    per, rows = diverged_all()
    n, w, idx = len(per), per.weight.to_numpy(float), replicate_indices(per, dc.REPS, dc.SEED)
    p2 = per.p2_fallback.to_numpy(bool)
    blobs = {f for f in os.listdir(dc.BLOBS) if symlink_candidate(open(f"{dc.BLOBS}/{f}", "rb").read())}
    hit = {(r["i"], r["name"]) for r in rows if any(s in blobs for _, s in r["copies"])}
    d = pd.read_csv(f"{dc.OUT}/classes_p1.csv")
    d = d[~d.apply(lambda r: (r.i, r["name"]) in hit, axis=1) & d.cls.notna()]
    c4 = np.bincount(d[d.cls == 4].i, minlength=n).astype(float)
    ndiv_known = np.bincount(d.i, minlength=n).astype(float)
    nmir = np.zeros(n)
    for row in per.itertuples():
        rec = json.load(open(f"{dc.RQ1}/trees/{row.repo.replace('/', '__')}.json"))
        nmir[row.Index] = catalog({p: s for p, s in root_files(rec["blobs"]).items() if s not in blobs})["mirrored"]

    parts, allab = {}, []
    for part, sample, fa, fb, fr in (("P2", "sample.csv", "coder-a.csv", "coder-b.csv", "resolved.csv"),
                                     ("outside P2", "sample_p1.csv", "coder-a-p1.csv", "coder-b-p1.csv", "resolved-p1.csv")):
        s = pd.read_csv(f"{dc.OUT}/{sample}").set_index("sid")
        a, b = dc.read_coder(f"{dc.LAB}/{fa}"), dc.read_coder(f"{dc.LAB}/{fb}")
        df = s.join(a.rename("a")).join(b.rename("b"))
        dis = df[df.a != df.b]
        ref, how = df.a.where(df.a == df.b), "agreed labels only"
        if os.path.exists(f"{dc.LAB}/{fr}"):
            res = pd.read_csv(f"{dc.LAB}/{fr}", dtype={"sid": int}).set_index("sid").label.str.strip().str.lower()
            if not res.isin(dc.LABELS).all() or set(dis.index) - set(res.index):
                sys.exit(f"{fr} must give a valid label for every disagreeing sid")
            ref, how = df.a.where(df.a == df.b, res.reindex(df.index)), "disagreements resolved together"
        df["ref"] = ref
        df["delegated"] = (dc.noted(f"{dc.LAB}/{fa}", "delegated") | dc.noted(f"{dc.LAB}/{fb}", "delegated")).reindex(df.index)
        print(f"{part}: {len(df)} labelled pairs in {df.i.nunique()} repositories; kappa {dc.kappa(df.a.to_numpy(), df.b.to_numpy()):.2f}; "
              f"raw agreement {np.mean(df.a == df.b):.2f}; {len(dis)} disagreements; reference: {how}")
        parts[part] = df[df.ref.notna()]
        allab.append(df)
    al = pd.concat(allab)
    rng = np.random.default_rng(dc.SEED)
    av, bv = al.a.to_numpy(), al.b.to_numpy()
    kb = np.array([dc.kappa(av[i], bv[i]) for i in rng.integers(0, len(al), size=(dc.REPS, len(al)))])
    print(f"all {len(al)} pairs: kappa {dc.kappa(av, bv):.2f} ({np.nanpercentile(kb, 2.5):.2f} to {np.nanpercentile(kb, 97.5):.2f}); raw agreement {np.mean(av == bv):.2f}")

    mult = np.stack([np.bincount(r, minlength=n) for r in idx]).astype(float)      # replicates x repositories
    mult = np.vstack([np.ones(n), mult])                                             # row 0 is the sample itself

    def share(df, flag):
        i = df.i.to_numpy()
        ww = mult[:, i] * w[i]
        return (ww * flag).sum(axis=1) / ww.sum(axis=1)

    W = {"P2": (mult * (w * c4 * p2)).sum(axis=1), "outside P2": (mult * (w * c4 * ~p2)).sum(axis=1)}
    print(f"weighted share of body-differing names in P2: {W['P2'][0] / (W['P2'][0] + W['outside P2'][0]):.3f}")
    body_of_mir = (mult * (w * c4)).sum(axis=1) / (mult * (w * nmir)).sum(axis=1)
    body_of_div = (mult * (w * c4)).sum(axis=1) / (mult * (w * ndiv_known)).sum(axis=1)

    def combine(flagger):
        sh = {k: share(df, flagger(df)) for k, df in parts.items()}
        num = sum(W[k] * np.where(W[k] > 0, np.nan_to_num(sh[k], nan=np.nan), 0.0) for k in parts)
        bad = sum(((W[k] > 0) & np.isnan(sh[k])) for k in parts) > 0
        out = num / (W["P2"] + W["outside P2"])
        out[bad] = np.nan
        return out, sh

    def line(label, v):
        print(f"   {label:58s} {100 * v[0]:5.1f} ({100 * np.nanpercentile(v[1:], 2.5):.1f} to {100 * np.nanpercentile(v[1:], 97.5):.1f})")

    print("\nShare of names whose bodies differ, by label")
    for lab in dc.LABELS:
        v, sh = combine(lambda df, lab=lab: (df.ref == lab).to_numpy(float))
        line(f"P1 {lab}", v)
        for k in parts:
            line(f"      {k}: {lab}", sh[k])
        if lab == "substantive":
            sub = v
    undef = int(np.isnan(sub[1:]).sum())
    print(f"   ({undef} of {dc.REPS} replicates had no labelled pair in a part that held names; they are left out)")
    line("P1 substantive, of diverged names", sub * body_of_div)
    line("P1 substantive, of mirrored names", sub * body_of_mir)
    nd, _ = combine(lambda df: ((df.ref == "substantive") & ~df.delegated.fillna(False).astype(bool)).to_numpy(float))
    line("P1 substantive, delegated pairs counted as not", nd)


def translate() -> None:
    """DeepL translation of the changed lines of the supplementary material, by the rule of drift_check.translate."""
    dc.MAT = f"{dc.MAT}/p1"
    dc.translate()


def pack() -> None:
    """Zip the guide, the blank sheet and the supplementary material for the second coder (private; not committed)."""
    import glob
    import zipfile
    out = "data/private/drift-p1-for-coder-b.zip"
    files = [f"{dc.LAB}/README.md", f"{dc.LAB}/sheet-p1.csv"] + sorted(glob.glob(f"{dc.MAT}/p1/*.md"))
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f)
    print(f"{out}: {len(files)} files")


if __name__ == "__main__":
    {"fetch": fetch, "classify": classify, "sample": sample, "final": final, "estimate": estimate, "translate": translate, "pack": pack}.get((sys.argv[1:] or [""])[0], lambda: sys.exit(__doc__))()
