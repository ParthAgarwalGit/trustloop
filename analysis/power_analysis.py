#!/usr/bin/env python3
"""
Power analysis for the 2x2 between-subjects design.

Every effect in a 2x2 ANOVA (both main effects and the interaction) is a 1-df
contrast, so power comes from the noncentral F distribution with numerator df = 1,
denominator df = N - 4 and noncentrality lambda = f^2 * N (Cohen's convention, the
one G*Power uses).

An earlier version of this script used statsmodels' FTestAnovaPower with
k_groups=4. That is a one-way ANOVA across four groups, which has 3 numerator df,
not 1. It overstated the N needed: the plan's "N = 200 gives 0.85 power for
f = 0.25" is the 3-df figure. With the correct 1 df, N = 200 gives 0.94 power and
N = 128 is enough for 0.80. See the correction note in docs/ANALYSIS_PLAN.md,
section 4.

Usage:
    python analysis/power_analysis.py
"""
from __future__ import annotations

from scipy.stats import f as f_dist
from scipy.stats import ncf

# Cohen's f benchmarks: .10 small, .25 medium, .40 large.
EFFECTS = [0.15, 0.20, 0.25, 0.30, 0.40]
ALPHA = 0.05
TARGET = 0.80
NUM_DF = 1
N_CELLS = 4


def power(f: float, n_total: int) -> float:
    """Power of a 1-df F test in a 2x2 between-subjects design."""
    df2 = n_total - N_CELLS
    critical = f_dist.ppf(1 - ALPHA, NUM_DF, df2)
    return 1 - ncf.cdf(critical, NUM_DF, df2, f**2 * n_total)


def n_needed(f: float) -> int:
    """Smallest total N that reaches the target power."""
    n = N_CELLS + 2
    while power(f, n) < TARGET:
        n += 1
    return n


def main() -> None:
    print("Power analysis for a 1-df effect in a 2x2 between-subjects ANOVA")
    print(f"alpha = {ALPHA}, target power = {TARGET}, numerator df = {NUM_DF}\n")
    print(f"{'Cohen f':>8}  {'eta_p^2':>8}  {'total N':>8}  {'per cell':>9}")
    print("-" * 40)
    for f in EFFECTS:
        n = n_needed(f)
        print(f"{f:>8.2f}  {f**2 / (1 + f**2):>8.3f}  {n:>8d}  {-(-n // N_CELLS):>9d}")

    print()
    for n in (58, 120, 160, 200, 240):
        print(f"  N = {n:>3d} gives {power(0.25, n):.2f} power to detect f = 0.25")

    # The two sensitivity figures the paper reports.
    lo, hi = 0.0, 0.5
    for _ in range(50):  # bisect for the partial eta^2 that gives exactly 80% power
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if power((mid / (1 - mid)) ** 0.5, 58) < TARGET else (lo, mid)
    print(f"\nWith N = 58, 80% power needs partial eta^2 >= {hi:.3f}")
    print(f"Partial eta^2 = .04 needs N = {n_needed((0.04 / 0.96) ** 0.5)} for 80% power")


if __name__ == "__main__":
    main()
