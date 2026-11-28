#!/usr/bin/env python3
"""
fit_models.py

Data for the model-fit figure (models.pdf, added in revision 1 at a reviewer's request). Refits the
prespecified log-linear Poisson model and the spline Poisson model to q1a_us/hours.csv.gz with the
specification of q1a_crosswind.py (model_block and flexible_block), then writes

  models_us_curves.csv  modeled activity on a 0.1 kt crosswind grid, headwind and gust spread at
                        their medians (the curves that define each model's revealed limit)
  models_us_bins.csv    observed and fitted activity in the 2 kt crosswind bins, each model
                        evaluated at the headwind and gust spread of every hour in the bin

    python3 paper/figures/fit_models.py q1a_us/hours.csv.gz paper/figures/data/models_us
"""
import math, sys
import numpy as np, pandas as pd

src = sys.argv[1] if len(sys.argv) > 1 else "q1a_us/hours.csv.gz"
out = sys.argv[2] if len(sys.argv) > 2 else "paper/figures/data/models_us"
h = pd.read_csv(src)
h = h[h["base_piston"] > 0].reset_index(drop=True)
y = h["piston"].to_numpy(float)
off = np.log(h["base_piston"].to_numpy(float))

def poisson_fit(X, y, offset):
    beta = np.zeros(X.shape[1])
    beta[0] = math.log(max(y.mean(), 1e-6) / max(np.exp(offset).mean(), 1e-6))
    for _ in range(50):
        eta = np.clip(X @ beta + offset, -30, 30)
        mu = np.exp(eta)
        z = eta - offset + (y - mu) / mu
        XtWX = X.T @ (X * mu[:, None])
        new = np.linalg.solve(XtWX, X.T @ (mu * z))
        if np.max(np.abs(new - beta)) < 1e-8:
            beta = new; break
        beta = new
    return beta

KN = (5.0, 10.0, 15.0)
def spl(x):
    x = np.asarray(x, float)
    return np.column_stack([x] + [np.maximum(0, x - k) for k in KN])

xw, hw, gs = h["xw"].to_numpy(), h["hw"].to_numpy(), h["gust_spread"].to_numpy()
hw_med, gs_med = float(np.median(hw)), float(np.median(gs))
# log-linear
XL = np.column_stack([np.ones(len(h)), xw, hw, gs])
bL = poisson_fit(XL, y, off)
# spline
XS = np.column_stack([np.ones(len(h)), spl(xw), spl(hw), spl(gs)])
keep = np.array([True] + [(XS[:, j] > 0).sum() >= 20 for j in range(1, XS.shape[1])])
xmax = float(np.sort(xw)[-20])
XS = XS[:, keep]
bS = poisson_fit(XS, y, off)
grid = np.arange(0, 24.01, 0.1)
GL = np.column_stack([np.ones(len(grid)), grid, np.full(len(grid), hw_med), np.full(len(grid), gs_med)])
GS = np.column_stack([np.ones(len(grid)), spl(grid), spl(np.full(len(grid), hw_med)), spl(np.full(len(grid), gs_med))])[:, keep]
cL, cS = np.exp(GL @ bL), np.exp(GS @ bS)
first = lambda c, p: float(grid[np.nonzero(c <= p)[0][0]]) if (c <= p).any() else float("inf")
print(f"hours {len(h):,} hw_med {hw_med:.1f} gs_med {gs_med:.1f} xmax {xmax:.1f}")
print(f"log-linear 50% {first(cL,0.5):.1f}  rate ratio per 5 kt xw {math.exp(5*bL[1]):.3f}")
print(f"spline 50% {first(cS,0.5):.1f} (grid limited to xmax {xmax:.1f}: {first(cS[grid<=xmax+0.05],0.5):.1f})")
# per-bin fitted (ratio of sums over the hours in each 2 kt bin, as the observed points)
muL, muS, base = np.exp(XL @ bL + off), np.exp(XS @ bS + off), np.exp(off)
rows = []
for lo in range(0, 24, 2):
    m = (xw >= lo) & (xw < lo + 2)
    if m.sum() < 20: continue
    rows.append(dict(bin_lo=lo, bin_mid=lo + 1, hours=int(m.sum()), observed=y[m].sum() / base[m].sum(),
                     loglinear_fitted=muL[m].sum() / base[m].sum(), spline_fitted=muS[m].sum() / base[m].sum()))
b = pd.DataFrame(rows); print(b.round(3).to_string(index=False))
pd.DataFrame(dict(xw=grid, loglinear_at_medians=cL, spline_at_medians=np.where(grid <= xmax + 0.05, cS, np.nan))).to_csv(out + "_curves.csv", index=False)
b.to_csv(out + "_bins.csv", index=False)
