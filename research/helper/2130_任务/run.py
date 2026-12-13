#!/usr/bin/env python3
"""2130 W4的92中间区裁定材料:维持/退役/延长三选项样本与时间代价对照.
只引用2125/2120/2113/2117既有数字+算术重算;不预设结论、不改判别线、不扫阈值.
假设(明示):A1频率沿历史1431日窗不变;A2年=交易日/242(2113/2117同款);
A3日历日=交易日*365.25/242;A4概率/CI用正态近似+逐笔独立+历史sigma,周t未计入概率;
A5延长按累计均值同线重判(0.005/0.01不变)仅为对照口径,是否采用待裁定,非既定规则."""
import math

# --- 源常量(出处见行尾) ---
n92, retire_lt, keep_ge, keep_t_gt = 50, 0.005, 0.01, 2   # 92原文,经2125 SRC92
freq_band, freq_seq = 247/1431, 150/1431                  # 2120带内247/成交150,1431日;2125/2113同
sigma_alloc, sigma_lot = 0.062085, 0.057730               # 2113 LEG2113 W4逐笔净收益sigma中位(0.5%成本)
mu_hist = 0.010340                                        # 2113 W4净均值中位(分配资本口径)
odd_med, even_med = 2.1283, 1.6787                        # 2120分半中位(奇4/5偶3/5,均未全过)
milestones_exec = (30, 43, 97, 385)                       # 2117执行里程碑(经2125)

def zone(mean, wk_t, n=n92):
    if n < n92: return "未满50只记录不判定"
    if mean < retire_lt: return "退役区"
    if mean >= keep_ge and wk_t > keep_t_gt: return "维持区"
    return "中间区(92未规定)"

def days(n, freq): return n / freq
def yrs(td): return td / 242
def cal(td): return td * 365.25 / 242
def Phi(x): return 0.5 * (1 + math.erf(x / math.sqrt(2)))

print("SRC92 n=%d retire_mean_lt=%.3f keep_mean_ge=%.3f_and_wkt_gt=%d middle=mean>=%.3f_and_(mean<%.3f_or_wkt<=%d) from=2026-12-14 cost=0.5%%"
      % (n92, retire_lt, keep_ge, keep_t_gt, retire_lt, keep_ge, keep_t_gt))
print("SRCFREQ band=247/1431=%.6f/day seq=150/1431=%.6f/day ratio_seq_over_band_days=%.4f (2120/2125/2113)"
      % (freq_band, freq_seq, freq_band / freq_seq))
print("SRCSIGMA sigma_alloc=%.6f sigma_lot=%.6f mu_hist_med=%.6f (2113,0.5%%成本) odd_med=%.4f(4/5) even_med=%.4f(3/5) (2120)"
      % (sigma_alloc, sigma_lot, mu_hist, odd_med, even_med))
print("ASSUME A1_freq_const A2_year=td/242 A3_cal=td*365.25/242 A4_normal_indep_hist_sigma_wkt_excluded A5_extend_cumulative_same_lines_for_comparison_only")

# 中间区划分演示(构造值只验逻辑)
for mean, t in [(0.0049, 3.0), (0.005, 3.0), (0.0099, 3.0), (0.010, 2.0), (0.010, 2.1), (0.020, 1.0)]:
    print("ZONE mean=%.4f wk_t=%.1f -> %s" % (mean, t, zone(mean, t)))

# 满50本身的代价(三选项共同前置,已沉没/待付取决于裁定时点;纸面现0笔2125)
for label, f in [("band", freq_band), ("seq", freq_seq)]:
    td = days(n92, f)
    print("BASE50 %s td=%.1f yrs=%.3f cal=%.1f" % (label, td, yrs(td), cal(td)))

# 三选项新增代价:维持/退役新增0笔;延长按增量k与总量N
print("OPT maintain add_trades=0 add_td_band=0.0 add_td_seq=0.0 terminal_date=undefined_unless_new_rule ongoing_signals_per_242d band=%.2f seq=%.2f"
      % (freq_band * 242, freq_seq * 242))
print("OPT retire add_trades=0 add_td_band=0.0 add_td_seq=0.0 foregone_signals_per_242d band=%.2f seq=%.2f rebuild50_td_band=%.1f rebuild50_td_seq=%.1f(new_version_new_count_2117)"
      % (freq_band * 242, freq_seq * 242, days(50, freq_band), days(50, freq_seq)))
for k in (50, 100, 150, 335):
    print("OPT extend add_k=%d total_N=%d add_td_band=%.1f add_yrs_band=%.3f add_cal_band=%.1f add_td_seq=%.1f add_yrs_seq=%.3f add_cal_seq=%.1f total_td_band=%.1f total_td_seq=%.1f"
          % (k, n92 + k, days(k, freq_band), yrs(days(k, freq_band)), cal(days(k, freq_band)),
             days(k, freq_seq), yrs(days(k, freq_seq)), cal(days(k, freq_seq)),
             days(n92 + k, freq_band), days(n92 + k, freq_seq)))

# 精度目标所需总量(2113公式n=(1.96sigma/hw)^2重算)与相对50的新增
for hw in (0.01, 0.005, 0.0025):
    for label, sig in [("alloc", sigma_alloc), ("lot", sigma_lot)]:
        nreq = (1.96 * sig / hw) ** 2
        add = max(0.0, nreq - n92)
        print("PREC hw=%.4f %s n_req=%.2f ceil=%d add_over50=%.2f add_td_band=%.1f add_td_seq=%.1f total_td_seq=%.1f total_yrs_seq=%.3f"
              % (hw, label, nreq, math.ceil(nreq), add, days(add, freq_band), days(add, freq_seq),
                 days(nreq, freq_seq), yrs(days(nreq, freq_seq))))

# 各总量下净均值CI半宽(alloc)
for n in (50, 100, 150, 200, 385, 593):
    print("CIHW n=%d se=%.5f hw95=%.5f hw_over_middle_width0.005=%.2f" % (n, sigma_alloc / math.sqrt(n),
          1.96 * sigma_alloc / math.sqrt(n), 1.96 * sigma_alloc / math.sqrt(n) / 0.005))

# 真均值情景下落区概率(只均值线,周t未计:维持概率为上界,中间概率为下界)
for n in (50, 100, 150):
    se = sigma_alloc / math.sqrt(n)
    for mu in (0.0, 0.005, 0.0075, 0.01, 0.015):
        p_ret = Phi((retire_lt - mu) / se)
        p_mid = Phi((keep_ge - mu) / se) - p_ret
        p_keepmean = 1 - Phi((keep_ge - mu) / se)
        print("PROB n=%d mu=%.4f se=%.5f p_retire=%.4f p_middle_meanonly=%.4f p_mean_ge0.01=%.4f sum=%.4f"
              % (n, mu, se, p_ret, p_mid, p_keepmean, p_ret + p_mid + p_keepmean))

# 延长后累计均值同线重判时,新增段均值m2须达到的门槛(给定首50均值m1)
for m1 in (0.005, 0.0075, 0.01):
    for k in (50, 100, 150):
        need_keep = (keep_ge * (n92 + k) - n92 * m1) / k
        need_ret = (retire_lt * (n92 + k) - n92 * m1) / k
        print("NEEDM2 m1=%.4f add_k=%d total_N=%d m2_ge_for_cum_keep=%.4f m2_lt_for_cum_retire=%.4f m2_middle_width=%.4f"
              % (m1, k, n92 + k, need_keep, need_ret, need_keep - need_ret))

# 周t缩放(其余不变的纯算术: t正比于sqrt(周数);周t口径未核实2125-GAP3,非预测)
for t0 in (1.0, 1.5, 1.8, 2.0):
    print("TSCALE t_at50=%.1f weeks_multiplier_to_reach2=%.4f extra_weeks_frac=%.4f note=ceteris_paribus_only"
          % (t0, (2 / t0) ** 2, (2 / t0) ** 2 - 1))

# 执行里程碑与延长总量的先后(2117,全band/顺序天数;执行判停可先于92延长裁定触发)
for n in milestones_exec:
    print("EXEC2117 n=%d td_band=%.1f td_seq=%.1f" % (n, days(n, freq_band), days(n, freq_seq)))

gaps = ["92净均值分子口径(全band信号vs顺序单票成交)未核实,天数差%.3f倍,须首笔入账前定死(2125-GAP2)" % (freq_band / freq_seq),
        "92周t聚合口径(周定义/空仓周/权重)未核实,周t落区概率与延长周数不可算(2125-GAP3)",
        "未来信号频率/sigma未核实,天数与概率为历史窗假设下界(同日相关设计效应未扣,2113/2117)",
        "维持选项若无新判别时点则期限无界,监控人力/机会成本无源数据未核实",
        "退役后重启=新版本新计数(2117),旧50笔能否复用未核实",
        "延长增量/上限/停止规则未预注册:见中间区后再定延长有可选停止(optional stopping)问题,须裁定时一次定死增量与终点",
        "滑点线2110/2117冲突与执行判停独立于本三选项,任一选项下仍可触发降级(2125#4/#5)",
        "延长累计重判vs只判新增段:92原文未规定,本表A5只作对照口径,裁定须二选一写明"]
for i, g in enumerate(gaps, 1):
    print("GAP%d %s" % (i, g))

checks = {
    "zone_partition": zone(0.0049, 3.0) == "退役区" and zone(0.005, 3.0).startswith("中间区")
                      and zone(0.010, 2.0).startswith("中间区") and zone(0.010, 2.1) == "维持区"
                      and zone(0.020, 1.0).startswith("中间区"),
    "base50_days_match2125": abs(days(50, freq_band) - 289.7) < 0.05 and abs(days(50, freq_seq) - 477.0) < 0.05,
    "extend50_equals_base50": abs(days(50, freq_band) - days(100, freq_band) / 2) < 1e-9,
    "prec_hw005_match2113": abs((1.96 * sigma_alloc / 0.005) ** 2 - 592.30) < 0.05
                             and abs((1.96 * sigma_lot / 0.005) ** 2 - 512.12) < 0.05,
    "cihw50_gt_middle_width": 1.96 * sigma_alloc / math.sqrt(50) > 0.005 * 3,
    "prob_sums_to1": all(abs(Phi((retire_lt - mu) / (sigma_alloc / math.sqrt(50)))
                              + (Phi((keep_ge - mu) / (sigma_alloc / math.sqrt(50)))
                                 - Phi((retire_lt - mu) / (sigma_alloc / math.sqrt(50))))
                              + (1 - Phi((keep_ge - mu) / (sigma_alloc / math.sqrt(50)))) - 1) < 1e-12
                          for mu in (0.0, 0.0075, 0.015)),
    "needm2_arithmetic": abs((0.01 * 100 - 50 * 0.0075) / 50 - 0.0125) < 1e-12
                         and abs((0.005 * 100 - 50 * 0.0075) / 50 - 0.0025) < 1e-12,
    "needm2_width_shrinks_with_k": (0.01 * 200 - 50 * 0.0075) / 150 - (0.005 * 200 - 50 * 0.0075) / 150
                                   < (0.01 * 100 - 50 * 0.0075) / 50 - (0.005 * 100 - 50 * 0.0075) / 50,
    "tscale_arithmetic": abs((2 / 1.5) ** 2 - 1.7778) < 0.0001,
    "no_line_change": (retire_lt, keep_ge, keep_t_gt, n92) == (0.005, 0.01, 2, 50),
    "gaps_ge6": len(gaps) >= 6,
}
for k, v in checks.items():
    print("CHECK %s %s" % (k, "PASS" if v else "FAIL"))
print("CHECKS2130 %d/%d PASS" % (sum(checks.values()), len(checks)))
print("VERDICT2130 材料only不预设结论:维持/退役新增0笔0日(维持无新时点则无界,退役重启须重付满50约289.7/477.0交易日);延长+50再付289.7/477.0日、+100再付579.4/954.0日,CI半宽50笔0.01721->100笔0.01217->150笔0.00994仍大于中间区宽0.005,精度半宽0.005需总量约593笔;判别线0.005/0.01/周t>2不变,trials=0")
