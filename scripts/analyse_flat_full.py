"""Exploratory (post hoc): heterogeneous platform, all 1,600 jobs. Joins the flat-signal CA-LS+SG runs
(results/hetero_flat_full.csv) with the oracle and model-forecast runs of results/hetero.csv and reports
the saving per regime, the timing gain and the share of it kept under forecasts, with a cluster bootstrap over
region x submission (2,000 resamples, seed 2026). Output: reports/flat_timing_full.txt."""
import os, sys
sys.path.insert(0, ".")
import numpy as np, pandas as pd
from cwf.workflows import SPECS
FL = pd.read_csv("results/hetero_flat_full.csv"); H = pd.read_csv("results/hetero.csv")
if FL.wf.dtype != object: FL["wf"] = FL.wf.map(lambda i: SPECS[int(i)][0])
k = ["region", "f", "T", "t0", "wf"]; h = H[(H.sched == "CA-LS+SG") & (H.seed == 30)]
m = FL.merge(h[h.regime == "oracle"][k + ["saving"]].rename(columns={"saving": "or"}), on=k).merge(
    h[h.regime == "issued"][k + ["saving"]].rename(columns={"saving": "fc"}), on=k)
m.to_csv("results/hetero_flat_full_joined.csv", index=False)
keys = m[["region", "t0"]].drop_duplicates().reset_index(drop=True); keys["c"] = np.arange(len(keys))
m = m.merge(keys, on=["region", "t0"]); n = len(keys)
rng = np.random.default_rng(2026); idx = [rng.integers(0, n, n) for _ in range(2000)]
def ci(sub, fn, cols):
    g = sub.groupby("c")[cols].sum(); kk = sub.groupby("c").size()
    S = np.zeros((n, len(cols))); K = np.zeros(n); S[g.index] = g.to_numpy(); K[kk.index] = kk.to_numpy()
    est = fn(S.sum(0) / K.sum()); bs = np.array([fn(S[i].sum(0) / K[i].sum()) for i in idx])
    return est, np.percentile(bs, 2.5), np.percentile(bs, 97.5)
out = [f"rows {len(m)}, jobs {len(m)//4}, clusters {n}"]
for nm, sub in (("all f", m), ("f >= 1.5", m[m.f >= 1.5])):
    s = {c: ci(sub, lambda v: 100 * v[0], [c]) for c in ("saving_flat", "or", "fc")}
    g = ci(sub, lambda v: 100 * (v[1] - v[0]), ["saving_flat", "or"])
    r = ci(sub, lambda v: (v[2] - v[0]) / (v[1] - v[0]), ["saving_flat", "or", "fc"])
    out.append(f"{nm} (n={len(sub)}): saving flat {s['saving_flat'][0]:.2f} [{s['saving_flat'][1]:.2f}, {s['saving_flat'][2]:.2f}], "
               f"oracle {s['or'][0]:.2f} [{s['or'][1]:.2f}, {s['or'][2]:.2f}], forecast {s['fc'][0]:.2f} [{s['fc'][1]:.2f}, {s['fc'][2]:.2f}] %; "
               f"oracle timing gain {g[0]:.2f} [{g[1]:.2f}, {g[2]:.2f}] pp; timing retention {r[0]:.2f} [{r[1]:.2f}, {r[2]:.2f}]")
for reg, sub in m.groupby("region"):
    v = sub[["saving_flat", "or", "fc"]].mean()
    out.append(f"  {reg}: flat {100*v.saving_flat:.2f}, oracle {100*v['or']:.2f}, forecast {100*v.fc:.2f} %; timing gain {100*(v['or']-v.saving_flat):.2f} pp; retention {(v.fc - v.saving_flat) / (v['or'] - v.saving_flat):.2f}")
open("reports/flat_timing_full.txt", "w").write("\n".join(out) + "\n"); print("\n".join(out))
