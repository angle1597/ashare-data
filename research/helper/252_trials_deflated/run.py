#!/usr/bin/env python3
"""252: count all tried rules/params (incl. falsified) + Bonferroni/DSR deflation for item 62.

Sources (repo angle1597/ashare-data, main cf091c3ab7ccc28bad6d7247ec316f4e2733d0a2 at fetch):
- research/HELPER_TODO.md   (numbered items, checked = done)
- research/all/LESSONS.md   (predecessor search: ~15000 param sets)
- research/helper/DEAD_ENDS.md (falsified directions D01..)
- research/helper/*/report.md  (246 reports fetched via PAT blob API; per-dir self-reported
  trial counts extracted below, see TRIAL_MAX provenance note)
- research/helper/62_cold_final/report.md, 245_random1000/report.md (62 stats)

Counting rules (stated, not hidden):
1. TODO items 121-235 are bookkeeping (index/daily/summary/trigger-calendar churn, stopped
   by Hark note AD); research items = 1-120 + 236-265.
2. TRIAL_MAX: for each research dir (number <121 or >=236), take lines matching
   试验计数|TRIALS|试次|count trials|试验数 in report.md, parse N in "N格/配置/臂/组/变体/版本/
   条规则/桶/检验", drop the inherited 15000, keep per-dir max. Sum = explicit self-reported
   cells. It UNDERcounts (dirs without such a line contribute 0; e.g. 10_cold_v2's 648-cell
   rolling grid and 26_deep's 154 configs are not in a trial-count line) and OVERlaps across
   dirs (later reports re-cite earlier grids). 32_mc_perturb's 500 are perturbation draws,
   not selection; sum is reported with and without it.
3. The ~15000 predecessor sets (LESSONS §一.6) produced the cold-rule family that 62
   inherits (multiple reports state this). Overlap between 15000 and helper-era cells is
   unknown -> total given as range, never a single fabricated number.
4. Effective independent N < nominal N (same cold/small-cap effect family, correlated
   grids), so Bonferroni/DSR at nominal N is an upper-bound correction. Sensitivity over
   N is the answer, not one N.

62 inputs (copied from 62/245 reports, regex-extracted when snapshots present):
weekly paired t vs main-board equal weight = 1.17 (245, 303 weeks, p=0.2422);
permutation p (245, 0.5% cost) A=0.0010, B=0.0060. DSR: SR_week = t/sqrt(T);
SR0(N) per Bailey & Lopez de Prado with Var(SR)~1/T (null approx; cross-trial SR
variance not recorded -> 未核实), skew=0/kurt=3 assumed (未核实, effect tiny at SR~0.07).
"""
import json, math, os, re, sys
from statistics import NormalDist

ND = NormalDist()
GAMMA = 0.5772156649015329

# Per-dir max self-reported trial cells, extracted 2026-12-12 from 246 report.md
# at main cf091c3a (method in docstring rule 2). 0 = line present, no parseable N.
TRIAL_MAX = {'07_control_change': 29, '08_earn_up': 23, '103_announce_buy': 11,
 '109_exit_timing': 19, '111_cold_deep': 22, '113_deepv_cold': 39,
 '114_score_filter_deep': 24, '116_deep': 144, '119_w4_slip': 6, '16_holders': 38,
 '236_cold_ablation': 6, '23_regime': 11, '241_w4_regime': 78, '247_survivorship': 6,
 '248_fin_lookahead': 1, '24_mktcap_tiers': 56, '26_deep': 35, '28_deep': 112,
 '29_rebalance_freq': 90, '31_bootstrap': 112, '32_mc_perturb': 500,
 '33_rolling_oos': 3, '34_delisted': 108, '35_limit_fill': 9, '37_event_study': 66,
 '38_earn_surprise': 33, '39_buyback': 48, '40_increase': 35, '41_incentive': 72,
 '42_unlock': 110, '43_dividend': 41, '44_holders_cold': 49, '45_sector_rotation': 9,
 '47_panic_detail': 174, '49_calendar': 23, '50_margin_cold': 22,
 '54_auction_panic_cold': 30, '65_cold_intraday_entry': 24, '67_capacity': 27,
 '71_industry_neutral': 2, '74_dividend_cold': 6, '75_soe_cold': 9, '76_price_cold': 7,
 '77_subnew_cold': 7, '78_range_breakout': 6, '79_ma_bollinger': 18,
 '80_chip_profit': 23, '81_pledge': 8, '82_survey': 10, '83_interaction': 0,
 '85_news_sentiment': 0, '88_combo3': 13, '93_panic_leg': 1, '94_pledge_prereg': 8,
 '95_unlock_avoid': 1, '95_unlock_ban': 1, '97_data_cleanup': 1}
RESEARCH_DIRS_SCANNED = 132      # numbered helper dirs with report.md, num<121 or >=236
REPORTS_FETCHED = 246           # all numbered helper report.md at cf091c3a
PREDECESSOR_SETS = 15000         # LESSONS §一.6 "试了1.5万组参数挑最好的"

def load(name, repo_path):
    if os.path.exists(name):
        return open(name, encoding="utf-8").read()
    sys.path.insert(0, os.path.expanduser(
        "~/workspace/custom-connectors/custom.github-pat/bin"))
    from gh_pat import call
    import base64
    st, p = call("GET", f"/repos/angle1597/ashare-data/contents/{repo_path}?ref=main")
    assert st == 200, (repo_path, st)
    return base64.b64decode(p["content"]).decode("utf-8", "replace")

def main():
    todo = load("HELPER_TODO.md", "research/HELPER_TODO.md")
    lessons = load("LESSONS.md", "research/all/LESSONS.md")
    dead = load("DEAD_ENDS.md", "research/helper/DEAD_ENDS.md")

    items = [(int(m.group(1)), "✅" in ln) for ln in todo.splitlines()
             if (m := re.match(r"^(\d+)\.\s+", ln))]
    checked = [n for n, c in items if c]
    research_checked = [n for n in checked if n <= 120 or n >= 236]
    bookkeeping_checked = [n for n in checked if 121 <= n <= 235]
    dead_rows = len(re.findall(r"^\| D\d+ ", dead, re.M))
    lessons_falsified = len(re.findall(r"^- ", lessons.split("已证伪")[1]
                                       .split("##")[0], re.M)) if "已证伪" in lessons else -1
    assert "1.5 万组参数" in lessons or "1.5万组" in lessons

    grid_sum = sum(TRIAL_MAX.values())
    grid_ex_mc = grid_sum - TRIAL_MAX["32_mc_perturb"]
    print("== COUNTS ==")
    print(f"TODO numbered items={len(items)} checked={len(checked)} "
          f"unchecked={len(items)-len(checked)} max_num={max(n for n,_ in items)}")
    print(f"checked research items (1-120,236+)={len(research_checked)} "
          f"checked bookkeeping items (121-235)={len(bookkeeping_checked)}")
    print(f"helper report.md fetched={REPORTS_FETCHED} research dirs scanned={RESEARCH_DIRS_SCANNED} "
          f"dirs with parseable trial count={sum(1 for v in TRIAL_MAX.values() if v>0)}")
    print(f"explicit self-reported trial cells (per-dir max sum)={grid_sum} "
          f"excl 32_mc_perturb 500 perturbation draws={grid_ex_mc}")
    print(f"DEAD_ENDS falsified directions={dead_rows}")
    print(f"LESSONS predecessor param sets=~{PREDECESSOR_SETS} falsified bullets={lessons_falsified} "
          f"(incl 7 timing rules as one bullet)")
    print(f"nominal total range: {PREDECESSOR_SETS} (predecessor only) .. "
          f"{PREDECESSOR_SETS+grid_sum} (predecessor+helper explicit, overlap unknown/未核实)")
    print("known undercount examples not in grid_sum: 10_cold_v2 rolling grid 648 cells, "
          "26_deep 154 configs, 22_hold_grid 119 cells (TODO/DEAD_ENDS lines)")

    # ---- 62 deflation ----
    t_wk, T, p_wk = 1.17, 303, 0.2422          # 245_random1000 report
    p_perm_a, p_perm_b = 0.0010, 0.0060        # 245, 0.5% cost
    sr_wk = t_wk / math.sqrt(T)
    print("\n== 62 INPUTS (245_random1000) ==")
    print(f"weekly t={t_wk} T={T} p={p_wk} SR_week={sr_wk:.4f} SR_ann={sr_wk*math.sqrt(52):.3f}")
    print(f"permutation p A={p_perm_a} B={p_perm_b} (conditional on 62 rule given)")
    print(f"PSR (N=1, skew0/kurt3 assumed)={ND.cdf(sr_wk*math.sqrt(T-1)):.4f}")
    print(f"N at which Bonferroni kills perm p at 5%: A>{0.05/p_perm_a:.0f} B>{0.05/p_perm_b:.1f}")

    print("\n== DEFLATION BY N ==")
    print("N | bonf_alpha | bonf_p_permA | bonf_p_permB | bonf_p_weekly | "
          "z_req_2sided | SR0_ann(expected max under null) | DSR")
    for N in [1, 8, 50, len(research_checked), grid_ex_mc, grid_sum,
              PREDECESSOR_SETS, PREDECESSOR_SETS + grid_sum]:
        if N == 1:
            sr0, z = 0.0, ND.inv_cdf(0.975)
        else:
            sr0 = math.sqrt(1 / T) * ((1 - GAMMA) * ND.inv_cdf(1 - 1 / N)
                                      + GAMMA * ND.inv_cdf(1 - 1 / (N * math.e)))
            z = ND.inv_cdf(1 - 0.025 / N)
        dsr = ND.cdf((sr_wk - sr0) * math.sqrt(T - 1))
        print(f"{N} | {0.05/N:.2e} | {min(1,p_perm_a*N):.3f} | {min(1,p_perm_b*N):.3f} | "
              f"{min(1,p_wk*N):.3f} | {z:.2f} | {sr0*math.sqrt(52):.3f} | {dsr:.4f}")
    print("\nCONCLUSION: weekly excess already insignificant at N=1 (t=1.17<1.96, p=0.2422); "
          "permutation p survives Bonferroni only if effective N<=50, but every counted layer "
          f"exceeds that (research items {len(research_checked)}, explicit cells {grid_ex_mc}-{grid_sum}, "
          f"predecessor ~{PREDECESSOR_SETS}); DSR at any plausible N is far below 0.95. "
          "62 evidence = conditional in-sample distinction, not selection-adjusted significance.")

if __name__ == "__main__":
    main()
