#!/usr/bin/env python3
"""2857 turnover单位守卫草案: provenance turnover_unit声明 + 批次中位量级sanity.

只草案不启用: 不改六项数值, 不改验收器. 阈值由3年主板面板真实分布推导
(2851: turnover为百分数口径, 中位1.6773, 最大91.6783, 上限100误杀0;
 风险=小数口径如0.0135填入百分数列, <=100守卫拦不住, 静默低估100倍).
合成夹具以面板最低中位日的真实分布为底构造两口径批次, 判别行为逐例断言.
"""
import os
import numpy as np
import pandas as pd

PANEL = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output.txt")

# 草案参数(未启用): 阈值在 main() 里由面板中位 M 推导, 此处仅结构参数
MIN_SYMBOLS = 500          # 批次广度代理: 低于此中位不可与全市场分布比, 判INDETERMINATE
SHARE_BELOW_LO_MAX = 0.10  # 次级层: 低于lo的行占比上限(面板日批次历史最大4.07%, 取>2倍)
CAP_PCT = 100.0            # 2851已核上限(百分数口径), 本项不改


def guard(values, declared_unit, n_symbols, lo, hi, frac_lo):
    """草案守卫. 返回 (verdict, action). fail-closed: 一切不确定=FAIL, 不静默放行/不猜单位.

    顺序: 声明 -> 广度 -> 中位量级与声明一致性 -> (fraction才转换并复检) -> 次级占比层.
    """
    v = np.asarray(values, dtype=float)
    if declared_unit not in ("percent", "fraction"):
        return "FAIL", "MISSING_OR_INVALID_DECLARATION"  # 缺失/拼写变体一律fail, 不设默认
    if len(v) == 0 or not np.all(np.isfinite(v)) or np.any(v < 0):
        return "FAIL", "EMPTY_OR_NONFINITE_OR_NEGATIVE"  # 与现ITEM2有限非负同向
    if n_symbols < MIN_SYMBOLS:
        return "FAIL", "INDETERMINATE_SMALL_OR_NARROW_BATCH"
    med = float(np.median(v))
    if declared_unit == "percent":
        if med < lo:
            return "FAIL", "SUSPECT_FRACTION_MISFILL"      # 2851静默风险在此被拦
        if med > hi:
            return "FAIL", "SUSPECT_X100_OVERSCALE"
        if float((v < lo).mean()) > SHARE_BELOW_LO_MAX:
            return "FAIL", "SUSPECT_MIXED_UNIT_ROWS"       # 中位过但低值行占比异常
        return "PASS", "NO_CONVERSION"
    # declared fraction: 仅当量级确为小数口径才允许x100转换, 转换后按百分数全套复检
    if med >= lo:
        return "FAIL", "DECLARATION_MISMATCH_NO_CONVERSION"  # 已是百分数尺度, 转换=放大100倍
    if med < frac_lo:
        return "FAIL", "TOO_LOW_EVEN_FOR_FRACTION"            # 疑二次除100
    conv = v * 100.0
    if not (lo <= float(np.median(conv)) <= hi):
        return "FAIL", "CONVERTED_MEDIAN_OUT_OF_BAND"
    if float(conv.max()) > CAP_PCT:
        return "FAIL", "CONVERTED_EXCEEDS_CAP100"
    if float((conv < lo).mean()) > SHARE_BELOW_LO_MAX:
        return "FAIL", "SUSPECT_MIXED_UNIT_ROWS"
    return "PASS", "CONVERT_FRACTION_X100_LOGGED"


def main():
    df = pd.read_csv(PANEL, usecols=["date", "code", "turnover"]).dropna(subset=["turnover"])
    vals = df["turnover"].to_numpy()
    M = float(np.median(vals))               # 面板中位(百分数口径, 2851)
    lo, hi, frac_lo = M / 10.0, M * 10.0, M / 1000.0
    # lo = sqrt(M * M/100): 百分数中位与小数中位(M/100)的几何中点, 对数尺度等距
    g = df.groupby("date")["turnover"]
    daily_med = g.median()
    daily_share_below = g.apply(lambda s: float((s < lo).mean()))
    low_day, high_day = daily_med.idxmin(), daily_med.idxmax()
    base = df.loc[df["date"] == low_day, "turnover"].to_numpy()  # 最冷日真实分布作夹具底
    rng = np.random.default_rng(2857)

    lines = []
    lines.append(f"panel={PANEL}")
    lines.append(f"rows_nonempty={len(vals)} days={df['date'].nunique()} "
                 f"date_min={df['date'].min()} date_max={df['date'].max()}")
    q = {p: float(np.percentile(vals, p)) for p in (1, 5, 10, 25, 50, 75, 90, 99)}
    lines.append("panel_turnover_percentiles " + " ".join(f"p{p}={q[p]:.6g}" for p in q)
                 + f" max={vals.max():.6g}")
    lines.append(f"panel_median_M={M:.6g} fraction_median_equiv={M/100:.6g}")
    lines.append(f"derived_thresholds lo=M/10={lo:.6g} hi=M*10={hi:.6g} frac_lo=M/1000={frac_lo:.6g}")
    lines.append(f"daily_batch_median min={daily_med.min():.6g}@{low_day} "
                 f"p5={daily_med.quantile(0.05):.6g} median={daily_med.median():.6g} "
                 f"p95={daily_med.quantile(0.95):.6g} max={daily_med.max():.6g}@{high_day}")
    lines.append(f"daily_batch_n min={int(g.size().min())} max={int(g.size().max())}")
    lines.append(f"fraction_filled_daily_median_range=[{daily_med.min()/100:.6g},{daily_med.max()/100:.6g}] "
                 f"separation_gap_ratio={daily_med.min()/(daily_med.max()/100):.4g}x "
                 f"lo_margin_below_percent_min={daily_med.min()/lo:.4g}x "
                 f"lo_margin_above_fraction_max={lo/(daily_med.max()/100):.4g}x "
                 f"hi_margin_above_percent_max={hi/daily_med.max():.4g}x")
    lines.append(f"share_below_lo overall={float((vals<lo).mean()):.4%} "
                 f"daily_max={daily_share_below.max():.4%}@{daily_share_below.idxmax()} "
                 f"draft_cap={SHARE_BELOW_LO_MAX:.0%}")
    # 广度代理依据: 最冷日随机子样本中位稳定性(选择性窄批次不在此列, 见report边界)
    for n in (50, 500):
        ms = [float(np.median(rng.choice(base, n, replace=False))) for _ in range(500)]
        lines.append(f"coldest_day_subsample n={n} median_p5={np.percentile(ms,5):.6g} "
                     f"median_min={min(ms):.6g} all_above_lo={int(min(ms)>lo)}")

    # ---- 合成两口径夹具(底=最冷日真实分布, 标SYNTHETIC, 非真实补数) ----
    n_sym = len(base)
    mixed30 = base.copy(); idx = rng.choice(n_sym, int(0.30*n_sym), replace=False); mixed30[idx] /= 100.0
    mixed05 = base.copy(); idx = rng.choice(n_sym, int(0.05*n_sym), replace=False); mixed05[idx] /= 100.0
    frac_with_135 = base / 100.0; frac_with_135 = np.append(frac_with_135, 1.35)  # 真135%日
    cases = [
        # name, values, declared, n_symbols, expected_verdict, expected_action
        ("A_percent_declared_percent_values_coldest_day", base, "percent", n_sym, "PASS", "NO_CONVERSION"),
        ("B_percent_declared_fraction_misfill_silent_risk", base/100.0, "percent", n_sym, "FAIL", "SUSPECT_FRACTION_MISFILL"),
        ("C_fraction_declared_fraction_values_convert", base/100.0, "fraction", n_sym, "PASS", "CONVERT_FRACTION_X100_LOGGED"),
        ("D_fraction_declared_percent_values_no_convert", base, "fraction", n_sym, "FAIL", "DECLARATION_MISMATCH_NO_CONVERSION"),
        ("E_missing_declaration_percent_values", base, None, n_sym, "FAIL", "MISSING_OR_INVALID_DECLARATION"),
        ("F_invalid_declaration_pct", base, "pct", n_sym, "FAIL", "MISSING_OR_INVALID_DECLARATION"),
        ("G_percent_declared_x100_overfill", base*100.0, "percent", n_sym, "FAIL", "SUSPECT_X100_OVERSCALE"),
        ("H_low_turnover_narrow_percent_batch_median0p08", np.full(600, 0.08), "percent", 600, "FAIL", "SUSPECT_FRACTION_MISFILL"),
        ("I_hot_percent_batch_median8", base*(8.0/np.median(base)), "percent", n_sym, "PASS", "NO_CONVERSION"),
        ("J_extreme_hot_percent_batch_median20", base*(20.0/np.median(base)), "percent", n_sym, "FAIL", "SUSPECT_X100_OVERSCALE"),
        ("K_small_batch_n50_percent", base[:50], "percent", 50, "FAIL", "INDETERMINATE_SMALL_OR_NARROW_BATCH"),
        ("L_fraction_declared_double_divided", base/10000.0, "fraction", n_sym, "FAIL", "TOO_LOW_EVEN_FOR_FRACTION"),
        ("M_fraction_declared_converted_max135pct", frac_with_135, "fraction", n_sym+1, "FAIL", "CONVERTED_EXCEEDS_CAP100"),
        ("N_mixed30pct_rows_fraction_median_passes", mixed30, "percent", n_sym, "FAIL", "SUSPECT_MIXED_UNIT_ROWS"),
        ("O_mixed5pct_rows_fraction_leak", mixed05, "percent", n_sym, "PASS", "NO_CONVERSION"),
    ]
    lines.append("fixtures SYNTHETIC base=coldest_day_real_distribution:")
    ok = 0
    for name, v, decl, ns, exp_v, exp_a in cases:
        verdict, action = guard(v, decl, ns, lo, hi, frac_lo)
        match = int(verdict == exp_v and action == exp_a)
        ok += match
        lines.append(f"  {name} declared={decl} n={len(v)} median={float(np.median(v)):.6g} "
                     f"share_below_lo={float((np.asarray(v)<lo).mean()):.2%} "
                     f"verdict={verdict} action={action} expected={exp_v}/{exp_a} match={match}")
    lines.append(f"fixtures_match={ok}/{len(cases)}")
    assert ok == len(cases), "fixture mismatch"
    lines.append(f"OVERALL item=2857 panel_median={M:.6g} lo={lo:.6g} hi={hi:.6g} "
                 f"daily_median_range=[{daily_med.min():.6g},{daily_med.max():.6g}] "
                 f"fixtures={ok}/{len(cases)} draft_only=1 six_items_unchanged=1 "
                 f"formal_pass=0 trials=0_new paper_only=1 no_network=1")
    text = "\n".join(lines) + "\n"
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
    print(text, end="")


if __name__ == "__main__":
    main()
