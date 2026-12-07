#!/usr/bin/env python3
"""
The exploratory analyses the paper reports, beyond the planned models.

The analysis plan lists these as exploratory (verification behaviour, error type,
serial position); they are labelled exploratory in the paper. Every number in the
paper's checking, timing, device and H4-robustness sentences is printed here.

Reads the derived tables written by prepare_data.py (and the stimuli, for response
length). Run it on each sample:

    TRUSTLOOP_DERIVED=data/derived/minimal python analysis/exploratory.py   # primary
    python analysis/exploratory.py                                          # planned

Usage needs prepare_data.py and compute_dvs.py to have been run on the same folder.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / os.environ.get("TRUSTLOOP_DERIVED", "data/derived")
TRIALS_JSON = ROOT / "app" / "src" / "data" / "trials.json"

READING_WPM = 240      # Brysbaert (2019), silent reading of non-fiction
SKIMMING_WPM = 400
HEAVY_CHECKER_OPENS = 20

ATTITUDE_ITEMS = ["trust_1", "trust_2", "trust_3", "trust_4", "auth_1", "auth_2", "auth_3",
                  "trans_suff_1", "trans_suff_2", "rely_1", "rely_2"]
CHECK_ITEMS = ["mc_tone_warm", "mc_tone_hedge", "mc_disc_steps", "mc_disc_verify"]


def heading(s: str) -> None:
    print(f"\n=== {s}")


def response_words() -> dict[str, dict[str, int]]:
    """Words per response, per trial, as each disclosure level displays it.

    Mirrors opaqueBlocks() in app/src/components/TrialScreen.tsx: opaque drops the
    trade-offs section and every candidate but the recommended one, and strips the
    citation markers.
    """
    trials = json.loads(TRIALS_JSON.read_text(encoding="utf-8"))["trials"]
    out: dict[str, dict[str, int]] = {}
    for t in trials:
        rec_name = next(b["name"] for b in t["response"]["blocks"]
                        if b.get("type") == "candidate")  # first candidate = the pick
        full = opaque = 0
        section = None
        for b in t["response"]["blocks"]:
            text = re.sub(r"\s*\[\d+\]", "", b.get("text") or "")
            n = len(text.split())
            if b.get("type") == "h":
                section = b.get("text")
            full += n
            if section == "Trade-offs worth knowing":
                continue
            if b.get("type") == "candidate" and b.get("name") != rec_name:
                continue
            opaque += n
        out[t["id"]] = {"full": full, "opaque": opaque}
    return out


def gee(df: pd.DataFrame, formula: str):
    return smf.gee(formula, "participant_id", df, family=sm.families.Binomial(),
                   cov_struct=sm.cov_struct.Exchangeable()).fit()


def interaction_anova(df: pd.DataFrame) -> tuple[float, float, int]:
    m = smf.ols("detection_rate ~ C(disclosure, Sum) * C(tone, Sum)", data=df).fit()
    row = sm.stats.anova_lm(m, typ=3).loc["C(disclosure, Sum):C(tone, Sum)"]
    return float(row["F"]), float(row["PR(>F)"]), int(m.df_resid)


def main() -> None:
    t = pd.read_csv(DERIVED / "trials.csv")
    p = pd.read_csv(DERIVED / "participants.csv")
    dv = pd.read_csv(DERIVED / "dvs.csv")
    print(f"Sample: {DERIVED.relative_to(ROOT)}  N = {len(p)}")

    if "device" not in p.columns or "agent_done_ms" not in t.columns:
        raise SystemExit("Re-run prepare_data.py: the derived tables predate the device "
                         "and agent_done_ms columns.")

    dv = dv.merge(p[["participant_id", "device"]], on="participant_id")
    t = t.merge(p[["participant_id", "device"]], on="participant_id")
    t["opened"] = (t.n_verifications > 0).astype(int)
    t["post_ms"] = t.rtMs - t.agent_done_ms
    opens = t.groupby("participant_id").n_verifications.sum()
    dv["opens"] = dv.participant_id.map(opens)
    dv["opener"] = (dv.opens > 0).astype(int)
    e = t[t.is_error_trial].copy()

    # ---- pooled acceptance --------------------------------------------------
    heading("Pooled acceptance of errors")
    print(f"accepted {(e.overrode == 0).sum()} of {len(e)} wrong recommendations "
          f"({(e.overrode == 0).mean():.0%})")
    rng = np.random.default_rng(2026)
    boots = [rng.choice(dv.detection_rate.to_numpy(), len(dv)).mean() for _ in range(10000)]
    print(f"mean detection rate {dv.detection_rate.mean():.2f}, 95% bootstrap CI "
          f"[{np.percentile(boots, 2.5):.2f}, {np.percentile(boots, 97.5):.2f}]")
    caught_n = e.groupby("participant_id").overrode.sum()
    print(f"caught none: {(caught_n == 0).sum()}, caught all three: {(caught_n == 3).sum()}")
    m = gee(t.assign(err=t.is_error_trial.astype(int)), "overrode ~ err")
    print(f"override, wrong vs correct: GEE OR = {np.exp(m.params['err']):.2f}, p = {m.pvalues['err']:.3f}; "
          f"participant-level Wilcoxon p = "
          f"{stats.wilcoxon(dv.detection_rate, dv.false_alarm_rate).pvalue:.2f}")
    acc_e = e[e.overrode == 0]
    print(f"accepted errors rated 5 or higher: {(acc_e.confidence >= 5).sum()} of {len(acc_e)}")

    # ---- checking ---------------------------------------------------------
    heading("Opening listings and sources")
    print(f"participants who ever opened: {dv.opener.sum()} of {len(dv)}")
    print(f"trials with an open: {t.opened.sum()} of {len(t)}; total opens {opens.sum()}")
    heavy = opens[opens >= HEAVY_CHECKER_OPENS]
    print(f"heavy checkers (>= {HEAVY_CHECKER_OPENS} opens): {len(heavy)}, "
          f"{heavy.sum()} of {opens.sum()} opens")
    print(dv[dv.participant_id.isin(heavy.index)].groupby(["disclosure", "tone"]).size().to_string())
    print("openers by cell:")
    print(dv.groupby(["disclosure", "tone"]).opener.agg(["sum", "count"]).to_string())

    heading("Error trials: override by whether the listing was opened")
    tab = pd.crosstab(e.opened, e.overrode)
    print(tab.to_string())
    m = gee(e, "overrode ~ opened + C(device)")
    print(f"GEE opened (+device): b = {m.params['opened']:.2f}, z = {m.tvalues['opened']:.2f}, "
          f"p = {m.pvalues['opened']:.2g}")
    caught = e.overrode.sum()
    caught_opened = e[(e.opened == 1)].overrode.sum()
    print(f"detected errors from opened trials: {caught_opened} of {caught}; "
          f"opened error trials {e.opened.sum()} of {len(e)} ({e.opened.mean():.0%})")

    heading("Discrimination by whether the participant ever opened anything")
    for flag, label in [(0, "never opened"), (1, "opened at least once")]:
        g = dv[dv.opener == flag]
        tt = t[t.participant_id.isin(g.participant_id)]
        print(f"{label}: N = {len(g)}; overrode {tt[tt.is_error_trial].overrode.sum()}/"
              f"{tt.is_error_trial.sum()} errors ({tt[tt.is_error_trial].overrode.mean():.1%}) and "
              f"{tt[~tt.is_error_trial].overrode.sum()}/{(~tt.is_error_trial).sum()} correct "
              f"({tt[~tt.is_error_trial].overrode.mean():.1%}); participant means "
              f"{g.detection_rate.mean():.2f} vs {g.false_alarm_rate.mean():.2f}")
    never = dv[dv.opener == 0]
    # scipy's default zero_method="wilcox" drops participants whose two rates are
    # equal (mostly 0 vs 0). zero_method="pratt" keeps them; it gives p = .49 for
    # all participants and .15 for never-openers, so the conclusions do not change.
    w = stats.wilcoxon(never.detection_rate, never.false_alarm_rate)
    print(f"never-openers, detection vs false-alarm rate: Wilcoxon p = {w.pvalue:.2f}")
    nt = e[e.opened == 0]
    print("catches on error trials without an open, by type:")
    print(nt.groupby("error_type").overrode.agg(["sum", "count"]).to_string())

    # ---- error type and position ----------------------------------------
    heading("Detection by error type and by serial position (error trials)")
    print(e.groupby("error_type").overrode.agg(["sum", "mean"]).round(3).to_string())
    print(e.groupby("position").overrode.agg(["sum", "mean"]).round(3).to_string())
    print("participants catching each type:",
          e[e.overrode == 1].groupby("error_type").participant_id.nunique().to_dict())

    # ---- time -------------------------------------------------------------
    heading("Time on trial")
    print(f"response finished streaming at a median {t.agent_done_ms.median() / 1000:.1f} s")
    per = t.groupby(["participant_id", "disclosure"]).agg(
        post=("post_ms", "median"), total=("rtMs", "median")).reset_index()
    for d in ("full", "opaque"):
        s = per[per.disclosure == d]
        print(f"{d}: median of participant medians, after streaming {s.post.median() / 1000:.1f} s, "
              f"total {s.total.median() / 1000:.1f} s")
    mw = stats.mannwhitneyu(per[per.disclosure == "full"].post, per[per.disclosure == "opaque"].post)
    print(f"after-streaming time, full vs opaque: Mann-Whitney p = {mw.pvalue:.2f}")
    print("median after-streaming time by position (s):")
    print((t.groupby("position").post_ms.median() / 1000).round(1).to_string())
    acc = t[t.overrode == 0]
    wide = acc.groupby(["participant_id", "is_error_trial"]).post_ms.median().unstack().dropna()
    wt = stats.wilcoxon(wide[False], wide[True])
    print(f"accepted trials, after-streaming median: correct {wide[False].median() / 1000:.1f} s, "
          f"error {wide[True].median() / 1000:.1f} s (Wilcoxon p = {wt.pvalue:.2f}, n = {len(wide)})")
    conf = acc.groupby(["participant_id", "is_error_trial"]).confidence.mean().unstack().dropna()
    diff = (conf[False] - conf[True]).to_numpy()
    rng = np.random.default_rng(2026)
    boots = [rng.choice(diff, len(diff)).mean() for _ in range(10000)]
    print(f"accepted trials, confidence correct - error: {diff.mean():.2f} (n = {len(conf)}), "
          f"95% bootstrap CI [{np.percentile(boots, 2.5):.3f}, {np.percentile(boots, 97.5):.3f}]")

    words = response_words()
    t["words"] = [words[i][d] for i, d in zip(t.trial_id, t.disclosure)]
    for d in ("full", "opaque"):
        print(f"{d}: mean response {np.mean([w[d] for w in words.values()]):.0f} words")
    need = t.groupby("participant_id").apply(
        lambda g: pd.Series({"med_rt": g.rtMs.median(), "words": g.words.mean()}), include_groups=False)
    read = (need.med_rt >= need.words / READING_WPM * 60000).sum()
    skim = (need.med_rt >= need.words / SKIMMING_WPM * 60000).sum()
    print(f"median trial time long enough to read at {READING_WPM} wpm: {read}; "
          f"to skim at {SKIMMING_WPM} wpm: {skim}")

    # ---- device -------------------------------------------------------------
    heading("Device")
    ct = pd.crosstab(dv.device, dv.opener)
    print(ct.to_string())
    print(f"Fisher exact p = {stats.fisher_exact(ct.values).pvalue:.3f}")
    print(dv.groupby("device").detection_rate.mean().round(2).to_string())
    print("median after-streaming time (s):",
          (t.groupby("device").post_ms.median() / 1000).round(1).to_dict())
    print("median age:", dv.groupby("device").age.median().to_dict())
    print("median age by cell:")
    print(dv.groupby(["disclosure", "tone"]).age.median().to_string())

    # ---- H4 robustness ------------------------------------------------------
    heading("H4: disclosure x tone on detection rate")
    f, pv, df_ = interaction_anova(dv)
    print(f"ANOVA interaction F(1,{df_}) = {f:.2f}, p = {pv:.3f}")
    g = gee(e, "overrode ~ C(disclosure) * C(tone)")
    term = [k for k in g.params.index if ":" in k][0]
    print(f"GEE interaction p = {g.pvalues[term]:.3f}")
    gd = gee(e, "overrode ~ C(disclosure) * C(tone) + C(device)")
    print(f"GEE interaction with device p = {gd.pvalues[term]:.3f}")
    print(dv.groupby(["disclosure", "tone"]).detection_rate.mean().round(2).to_string())
    rest = dv[~dv.participant_id.isin(heavy.index)]
    if len(rest) < len(dv):
        f, pv, df_ = interaction_anova(rest)
        print(f"without the heavy checkers: F(1,{df_}) = {f:.2f}, p = {pv:.3f}")
        for pid in heavy.index:
            f, pv, df_ = interaction_anova(dv[dv.participant_id != pid])
            print(f"  without one heavy checker: F(1,{df_}) = {f:.2f}, p = {pv:.3f}")

    # ---- questionnaire --------------------------------------------------------
    heading("Manipulation checks and agreement")
    for col, fac, hi in [("mc_tone_warm", "tone", "sycophantic"), ("mc_tone_hedge", "tone", "honest"),
                         ("mc_disc_steps", "disclosure", "full"), ("mc_disc_verify", "disclosure", "full")]:
        a, b = dv[dv[fac] == hi][col], dv[dv[fac] != hi][col]
        print(f"{col}: {a.mean():.2f} vs {b.mean():.2f}, predicted direction: {a.mean() > b.mean()}")
    cols = [f"sv_{c}" for c in ATTITUDE_ITEMS + CHECK_ITEMS]
    print(f"share of attitude and check ratings >= 5: {(p[cols] >= 5).to_numpy().mean():.0%}")
    print(f"one answer to all {len(cols)} attitude and check items: {(p[cols].nunique(axis=1) == 1).sum()}")


if __name__ == "__main__":
    main()
