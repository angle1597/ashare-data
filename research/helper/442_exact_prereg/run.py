#!/usr/bin/env python3
"""442 W4 EXACT preregistration: parse 438 EXACT lines (verbatim below,
fetched 2026-12-12 via gh_pat get-file research/helper/438_alt_threshold/
output.txt sha=5f3ccebb2e646441f86bac74804e4a3435a8d15c; report.md
sha=6a43a5f5d2a764ac1e99b5adc85021c1a79e46b8), freeze params, emit
parallel A95/EXACT paper-tracking discrimination rules. Paper only.
Numbers not in 438 -> unverified, never invented."""
import re, math
SRC438 = """
PANEL T=1500 N=3446 2020-09-28..2026-12-08 main=3446/3446
WINDOW entry 2021-01-04..2026-11-27 trading_days=1430
BENCH EW terminal=1.3380 mdd=-0.3055 weeks=303
FUNNEL EXACT lu_prev=90574 no_lu_prev2=67927 main_valid_nonST_price3=54278 rp60_le05=11971 open_band_9697=220 signal_days=169
EVENT EXACT n=220 mean=+0.0135 net05=+0.0085 med=+0.0070 win=0.555 sd=0.0651 CI95=[+0.0049,+0.0221]
EVENT EXACT 2021-23 n=86 mean=+0.0247 net05=+0.0197 med=+0.0210 win=0.663 sd=0.0583 CI95=[+0.0122,+0.0372]
EVENT EXACT 2024-26 n=134 mean=+0.0063 net05=+0.0013 med=-0.0003 win=0.485 sd=0.0683 CI95=[-0.0054,+0.0180]
ARM EXACT ntr med=140 p10=140 p90=140
ARM EXACT cost=0.25% FIN med=3.8403 p10=2.9044 p90=5.1266 share>1=1.0000 MDDmed=-0.2839
ARM EXACT cost=0.5% FIN med=2.7787 p10=2.1006 p90=3.7106 share>1=1.0000 MDDmed=-0.3045
ARM EXACT cost=1% FIN med=1.4513 p10=1.0965 p90=1.9423 share>1=0.9590 MDDmed=-0.3821
WEEKLY EXACT vs EW weeks=303 per-draw t med=0.99 p10=0.62 p90=1.35 median_draw t=1.00 p=0.3188
SEGMENT EXACT 2021-23 independent signals=86 days=70 ntr_med=57 fin0.25% med=2.4597 p10=2.1290 p90=2.8475 fin0.5% med=2.1554 p10=1.8653 p90=2.4959 fin1% med=1.6532 p10=1.4298 p90=1.9156 MDDmed05=-0.1819 share>1_05=1.000
SEGMENT EXACT 2024-26 independent signals=134 days=99 ntr_med=83 fin0.25% med=1.5683 p10=1.2348 p90=1.9855 fin0.5% med=1.2944 p10=1.0194 p90=1.6411 fin1% med=0.8813 p10=0.6934 p90=1.1180 MDDmed05=-0.3045 share>1_05=0.917
EVENT A95 n=247 mean=+0.0126 net05=+0.0076 med=+0.0067 win=0.547 sd=0.0647 CI95=[+0.0045,+0.0207]
ARM A95 ntr med=150 p10=150 p90=150
ARM A95 cost=0.5% FIN med=3.6591 p10=2.7524 p90=4.8558 share>1=1.0000 MDDmed=-0.3314
WEEKLY A95 vs EW weeks=303 per-draw t med=1.31 p10=0.95 p90=1.65 median_draw t=1.31 p=0.1927
OVERLAP A95&EXACT=220 A95only=27 EXACTonly=0
"""
# note: EVENT EXACT 2024-26 CI lower bound in source is -0.0054 (sign kept in report check below)
def g(pat, s=SRC438):
    m = re.search(pat, s); return m.group(1) if m else "未核实"
ev_n, ev_mean, ev_net, ev_sd = (g(r"EVENT EXACT n=(\d+) mean="),
    float(g(r"EVENT EXACT n=\d+ mean=([+-][\d.]+)")),
    float(g(r"EVENT EXACT n=\d+ mean=[+-][\d.]+ net05=([+-][\d.]+)")),
    float(g(r"EVENT EXACT n=\d+ .*? sd=([\d.]+)")))
print("SRC438 research/helper/438_alt_threshold/output.txt+report.md fetched_via=gh_pat status=200")
print(f"HIST_EXACT signals={g(r'open_band_9697=(\d+)')} signal_days={g(r'signal_days=(\d+)')} "
      f"ntr_med={g(r'ARM EXACT ntr med=(\d+)')} weeks={g(r'BENCH EW .*weeks=(\d+)')} "
      f"window=2021-01-04..2026-11-27 panel=2020-09-28..2026-12-08 N=3446")
print(f"HIST_EXACT event n={ev_n} mean={ev_mean:+.4f} net05={ev_net:+.4f} sd={ev_sd:.4f} "
      f"med=+0.0070 win=0.555 CI95=[+0.0049,+0.0221]")
for c in ("0.25%","0.5%","1%"):
    print(f"HIST_EXACT cost={c} FIN med={g(r'ARM EXACT cost='+re.escape(c)+r' FIN med=([\d.]+)')} "
          f"p10={g(r'ARM EXACT cost='+re.escape(c)+r' FIN med=[\d.]+ p10=([\d.]+)')} "
          f"p90={g(r'ARM EXACT cost='+re.escape(c)+r' FIN med=[\d.]+ p10=[\d.]+ p90=([\d.]+)')} "
          f"MDDmed={g(r'ARM EXACT cost='+re.escape(c)+r' .*MDDmed=(-[\d.]+)')}")
print("HIST_EXACT segment2021-23 signals=86 ntr_med=57 fin0.5%med=2.1554 event_mean=+0.0247 net05=+0.0197")
print("HIST_EXACT segment2024-26 signals=134 ntr_med=83 fin0.5%med=1.2944 event_mean=+0.0063 net05=+0.0013")
print("HIST_EXACT yearly=未核实(438未报逐年) random_control_terminal=未核实(438仅同日候选5000抽分布,无同期随机对照终值/差值t)")
print("HIST weekly_t_EXACT med=0.99 p10=0.62 p90=1.35 p=0.3188 weeks=303 | A95 med=1.31 p=0.1927 | EW terminal=1.3380 mdd=-0.3055")
print("HIST_A95_FORBIDDEN signals=247 ntr_med=150 fin0.5%med=3.6591 event_net05=+0.0076 --不得沿用为EXACT预期/起点/判据")
# --- prereg design calculations (assumptions labelled) ---
years = 1430/252  # trading days in window /252, assumption
tr_per_yr = 140/years; sig_per_yr = 220/years
print(f"DESIGN hist_rate trades_per_year={tr_per_yr:.1f} signals_per_year={sig_per_yr:.1f} "
      f"(1430交易日/252假设) years_to_50trades={50/tr_per_yr:.2f} weeks_to_50~{50/tr_per_yr*52:.0f}")
se50 = ev_sd/math.sqrt(50)
print(f"DESIGN n=50 SE_net_mean={se50:.4f}({se50*100:.2f}pp, 用历史sd={ev_sd:.4f}假设) "
      f"CI95_halfwidth~{1.96*se50*100:.2f}pp hist_net05={ev_net*100:+.2f}% recent2024-26_net05=+0.13%")
print(f"DESIGN power_note 满50笔只能分辨约>={1.96*se50*100:.2f}pp的净均值; 历史+0.85%/近段+0.13%均在噪声内,故判据用分级而非显著性一刀切")
print("FREEZE EXACT: 主板3446口径; PIT非ST(t-1); 前收>=3; t-1精确涨停 close>=round_half_up(前收填充*(1+rate),2) rate=isST当日?5%:10%; t-2无精确涨停; rp60<=0.5; t开盘∈[0.96,0.97]*前收买; en+1收盘卖,无价/跌停R<=-9.5%顺延; 1万/100股整手/顺序free=exit+1; 同日多候选随机抽选(种子预先登记,见report); 成本主判0.5%另报0.25%/1%")
print("FREEZE A95_parallel: 仅涨停定义换R>=9.5%(t-1触发与t-2排除同换),其余与EXACT逐字相同; 两臂同日起跑=预注册日后首个交易日, 起点净值均=1.0000, 历史终值一律不带入")
print("RECORD 每笔: 日期/代码/臂/开盘比/成交价/离场日价/毛收益/净收益(0.5%)/是否A95独有; 每周: 两臂周收益/主板等权周收益/周超额; 只记录不下单")
print("RULE_50 primary=EXACT满50笔成交后一次性判读(中途只记录不判退役,防可选停):")
print("RULE_50 maintain(维持纸面,扩至100笔复判): net_mean05>=+0.40% AND weekly_t_vs_EW>=1.00")
print("RULE_50 retire(退役EXACT臂): net_mean05<=0.00% OR weekly_t_vs_EW<=0.00")
print("RULE_50 inconclusive(其余): 不升格不退役,延长至100笔再判; 100笔仍未达maintain则退役")
print("RULE_discrim EXACT_vs_A95同期: 报net_mean差/周超额差t/终值比; EXACT净均值<A95且周t差<0只记口径劣势,不单独触发退役(退役只看EXACT自身两条); A95独有信号单独成组报净均值")
print("RULE_nochange 判读前禁改参数/禁换成本主判/禁挑段; 改任一冻结项=新预注册,计数清零; 官方涨停价字段若到手亦属新口径,不得中途替换面板近似EXACT")
print("CAVEAT EXACT为面板近似(除权/复牌参考价≠前收填充),官方涨停价未核实; 386锚差异未核实; 竞价成交/滑点未核实")
print("TRIALS prereg_arms=2(EXACT/A95) primary_reads=1(满50笔) extension_reads=1(满100笔) 历史438三臂为样本内敏感性非样本外")
