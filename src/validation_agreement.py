"""Agreement between the two coders on the 200-repository validation sample, and how well the P2 rule matches them.

Implements the run-log entries "Amendment to the validation design" (2026-11-02), "Validation-200, amendment 2"
(2026-11-17) and "Validation agreement script" (2026-11-28). Written and tested on synthetic labels before the
real labels were compared.

Inputs (none committed):
  labelling/validation-200/coder-a.csv, coder-b.csv   sid, label (project / collection / other), notes; private.
                                                      Without them, labels-a.csv and labels-b.csv (sid, label only,
                                                      committed) are read instead and give the same results
  labelling/validation-200/resolved.csv               optional: sid, label for every sid the coders disagree on,
                                                      settled together after both files exist
  labelling/validation-200/sample_flags.csv           sid, pred, band, weight and the rule flags of the drawn sample
                                                      (committed; from data/private/validation/sample.parquet, which
                                                      names repositories)
  labelling/validation-200/material_languages.csv     which material files carry a translation (committed copy of
                                                      data/private/validation/material_languages.csv)

What it reports:
  1. Cohen's kappa over the three labels, with a 95% bootstrap interval (2,000 resamples of repositories, seed
     20261008): all 200; repositories whose material was translated and those whose material was not; sids 51 to
     200 (coder B saw 1 to 50 in the pilot).
  2. The P2 rule against the labels. The rule excludes a repository as a collection when its predicted class is
     "collection" or "undetermined" (rules a-Gao, a-extension, b, c); the fallback rule excludes it on the Gao
     keywords and the fence only (kw_gao or over_fence; the predicted class "collection" also holds the skills
     affix, which belongs to the extension; run log, 2026-11-30). For each rule: precision and recall for the collection and project classes,
     weighted by the sampling weights, plus the share labelled collection within each predicted class and band,
     unweighted. "other" labels are left out and counted.
     Reference labels: where the coders agree, their label; where they disagree, resolved.csv if present. Without
     resolved.csv the rule is compared with the agreed subset only, and with each coder separately as bounds.
  3. The decision the run log fixed in advance: if the full rule's collection precision is below 0.80, the
     headline P2 falls back to the Gao keyword and fence rules.

Usage: uv run python src/validation_agreement.py
"""
import os
import sys

import numpy as np
import pandas as pd

SEED = 20261008
REPS = 2000
DIR = "labelling/validation-200"
LABELS = ["project", "collection", "other"]


def read_coder(path: str) -> pd.Series:
    # Excel on Windows saves CSV as Windows-1252 ("don\x92t", "\x85"); only the notes column is affected.
    try:
        d = pd.read_csv(path, dtype={"sid": int}, encoding="utf-8")
    except UnicodeDecodeError:
        d = pd.read_csv(path, dtype={"sid": int}, encoding="cp1252")
        print(f"{path}: read as Windows-1252, not UTF-8", file=sys.stderr)
    d["label"] = d["label"].astype(str).str.strip().str.lower()
    bad = d.loc[~d.label.isin(LABELS), "sid"].tolist()
    if bad:
        sys.exit(f"{path}: labels other than {LABELS} at sids {bad[:10]}")
    if d.sid.duplicated().any():
        sys.exit(f"{path}: duplicated sids {d.loc[d.sid.duplicated(), 'sid'].tolist()[:10]}")
    return d.set_index("sid").label


def kappa(a: np.ndarray, b: np.ndarray) -> float:
    """Cohen's kappa for two label vectors."""
    if len(a) == 0:
        return float("nan")
    po = float(np.mean(a == b))
    pe = sum(float(np.mean(a == k)) * float(np.mean(b == k)) for k in LABELS)
    return float("nan") if pe == 1 else (po - pe) / (1 - pe)


def kappa_ci(a: np.ndarray, b: np.ndarray, rng: np.random.Generator) -> tuple[float, float, float]:
    k = kappa(a, b)
    idx = rng.integers(0, len(a), size=(REPS, len(a)))
    boot = np.array([kappa(a[i], b[i]) for i in idx])
    lo, hi = np.nanpercentile(boot, [2.5, 97.5])
    return k, float(lo), float(hi)


def rule_metrics(df: pd.DataFrame, predicted_collection: pd.Series, ref: pd.Series) -> dict:
    """Weighted precision and recall of one rule against one set of reference labels (other left out)."""
    keep = ref.isin(["project", "collection"])
    p, r, w = predicted_collection[keep], ref[keep] == "collection", df.weight[keep]
    out = {"n": int(keep.sum()), "other_left_out": int((~keep).sum())}
    for cls, pred_mask, true_mask in (("collection", p, r), ("project", ~p, ~r)):
        tp = float(w[pred_mask & true_mask].sum())
        out[f"{cls}_precision"] = tp / float(w[pred_mask].sum()) if pred_mask.any() else float("nan")
        out[f"{cls}_recall"] = tp / float(w[true_mask].sum()) if true_mask.any() else float("nan")
    return out


def label_file(coder: str) -> str:
    """The coder's own file where it exists (private: its notes can name repositories); otherwise the published copy
    with sid and label only, written from it by the run-log entry of 2026-12-06."""
    own = f"{DIR}/coder-{coder}.csv"
    return own if os.path.exists(own) else f"{DIR}/labels-{coder}.csv"


def main(base: str = ".") -> None:
    os.chdir(base)
    a = read_coder(label_file("a"))
    b = read_coder(label_file("b"))
    s = pd.read_csv(f"{DIR}/sample_flags.csv", dtype={"sid": int}).set_index("sid")
    missing = sorted(set(s.index) - set(a.index) | set(s.index) - set(b.index))
    if missing:
        sys.exit(f"labels missing for sids {missing[:20]} ({len(missing)} in all)")
    df = s.join(a.rename("a")).join(b.rename("b"))
    lang = pd.read_csv(f"{DIR}/material_languages.csv").set_index("sid")
    df["translated"] = (lang.translated_description | lang.translated_readme).reindex(df.index).fillna(False)

    rng = np.random.default_rng(SEED)
    print("1. Agreement between coders (Cohen's kappa, 95% bootstrap interval)")
    for name, mask in (("all", df.index == df.index), ("material translated", df.translated.to_numpy()),
                       ("material in English", ~df.translated.to_numpy()), ("sids 51 to 200", df.index >= 51)):
        sub = df[mask]
        k, lo, hi = kappa_ci(sub.a.to_numpy(), sub.b.to_numpy(), rng)
        print(f"   {name:22s} n={len(sub):3d}  agreement {np.mean(sub.a == sub.b):.2f}  kappa {k:.2f} ({lo:.2f} to {hi:.2f})")
    counts = lambda x: {k: int(v) for k, v in x.value_counts().items()}
    print("   labels, coder A:", counts(df.a), " coder B:", counts(df.b))
    dis = df[df.a != df.b]
    print(f"   disagreements: {len(dis)}  ", {f"{x}/{y}": int(n) for (x, y), n in dis.groupby(["a", "b"]).size().items()})

    agree = df.a == df.b
    ref_name = "agreed labels only"
    ref = df.a.where(agree)
    if os.path.exists(f"{DIR}/resolved.csv"):
        res = pd.read_csv(f"{DIR}/resolved.csv", dtype={"sid": int}).set_index("sid").label.str.strip().str.lower()
        if not res.isin(LABELS).all():
            sys.exit(f"resolved.csv: labels other than {LABELS} at sids {res[~res.isin(LABELS)].index.tolist()[:10]}")
        unresolved = sorted(set(dis.index) - set(res.index))
        if unresolved:
            sys.exit(f"resolved.csv lacks disagreeing sids {unresolved[:20]}")
        ref = df.a.where(agree, res.reindex(df.index))
        ref_name = "agreed labels, disagreements resolved together"

    rules = {"full P2 rule": df.pred.isin(["collection", "undetermined"]),
             "fallback (Gao keywords and fence)": df.kw_gao | df.over_fence}
    print(f"\n2. The rule against the labels (weighted by sampling weights; reference: {ref_name})")
    results = {}
    for rname, pc in rules.items():
        for label_set, r in ((ref_name, ref), ("coder A", df.a), ("coder B", df.b)):
            sub = r.notna()
            m = rule_metrics(df[sub], pc[sub], r[sub])
            results[(rname, label_set)] = m
            print(f"   {rname:36s} vs {label_set:48s} n={m['n']:3d} other={m['other_left_out']:2d}  "
                  f"collection P {m['collection_precision']:.2f} R {m['collection_recall']:.2f}  "
                  f"project P {m['project_precision']:.2f} R {m['project_recall']:.2f}")
    cells = df[ref.notna()].assign(ref=ref).groupby(["pred", "band"]).agg(
        n=("ref", "size"), labelled_collection=("ref", lambda x: int((x == "collection").sum())),
        labelled_other=("ref", lambda x: int((x == "other").sum())))
    print("\n   by predicted class and band, unweighted:\n" + cells.to_string())

    p = results[("full P2 rule", ref_name)]["collection_precision"]
    print(f"\n3. Pre-registered decision: full-rule collection precision {p:.2f} "
          + ("< 0.80: headline P2 falls back to Gao keywords and fence." if p < 0.80
             else ">= 0.80: the full P2 rule stands."))
    if ref_name == "agreed labels only":
        print("   (Computed on agreed labels only; rerun after resolved.csv exists for the reported figure.)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
