#!/usr/bin/env python3
"""884 冷门最差10关门段统一终表(纸面,只描述不立规则)
解析既有 869/872/878 output.txt 合并十段:终表A=原口径(872覆盖7段真实amount/不复权
+878补齐3段面板复权/成交额估算),终表B=878面板统一口径(10段同法,成交额全估算)。
优先读同级 ../{869,872,878}_item/output.txt(可用 HELPER_DIR 覆盖父目录);
缺失时用内嵌快照行(2026-12-12经PAT get-file拉取,逐字抄录所需行)并标注来源。
零新参零搜索,不重跑策略引擎,不编数;对账失败即报错退出。
"""
import hashlib, os, re, statistics as st, sys
from pathlib import Path

EMBEDDED = {869: ['ANCHOR869 term_c0.250%=3.1188 term_c0.500%=2.5349 term_c1.000%=1.6756 p10=2.1854 p90=2.9467 ntr_med=675 (864载3.1188/2.5349/1.6756,675笔)', 'CONC869 worst10_spells contrib_sum=-0.5443 share_of_all_spell_sum=0.4203 share_of_neg_spells_sum=0.3985', 'WORST869 rank=1 spell=43 2024-04-10..2024-04-26 len=13 share_k1=0.8863 share_f3=0.7308 occ_f3=5.6667 share_all=0.3776 contrib_med=-0.1105 c_f3=-0.0270 c_rest=-0.0862 neg_med=-0.1667', 'WORST869 rank=2 spell=58 2025-03-27..2025-04-21 len=17 share_k1=0.9513 share_f3=0.7485 occ_f3=6.3000 share_all=0.2511 contrib_med=-0.0699 c_f3=-0.0468 c_rest=-0.0265 neg_med=-0.0946', 'WORST869 rank=3 spell=77 2026-09-24..2026-11-09 len=27 share_k1=0.8731 share_f3=0.8715 occ_f3=7.0000 share_all=0.2547 contrib_med=-0.0570 c_f3=-0.0195 c_rest=-0.0370 neg_med=-0.0828', 'WORST869 rank=4 spell=75 2026-05-20..2026-07-30 len=51 share_k1=0.9668 share_f3=0.9666 occ_f3=7.6667 share_all=0.0804 contrib_med=-0.0547 c_f3=-0.0180 c_rest=-0.0363 neg_med=-0.0700', 'WORST869 rank=5 spell=50 2024-09-06..2024-09-18 len=7 share_k1=1.0000 share_f3=1.0000 occ_f3=8.0000 share_all=0.7842 contrib_med=-0.0482 c_f3=-0.0028 c_rest=-0.0449 neg_med=-0.0692', 'WORST869 rank=6 spell=44 2024-05-23..2024-07-30 len=48 share_k1=1.0000 share_f3=1.0000 occ_f3=8.0000 share_all=0.1207 contrib_med=-0.0465 c_f3=-0.0249 c_rest=-0.0231 neg_med=-0.0573', 'WORST869 rank=7 spell=16 2022-07-15..2022-07-15 len=1 share_k1=1.0000 share_f3=1.0000 occ_f3=8.0000 share_all=1.0000 contrib_med=-0.0409 c_f3=-0.0409 c_rest=0.0000 neg_med=-0.0409', 'WORST869 rank=8 spell=23 2022-12-16..2023-01-03 len=12 share_k1=1.0000 share_f3=1.0000 occ_f3=8.0000 share_all=0.6059 contrib_med=-0.0397 c_f3=-0.0457 c_rest=0.0050 neg_med=-0.0762', 'WORST869 rank=9 spell=72 2026-03-13..2026-04-07 len=17 share_k1=0.5322 share_f3=0.4190 occ_f3=3.1778 share_all=0.1709 contrib_med=-0.0388 c_f3=-0.0107 c_rest=-0.0279 neg_med=-0.0588', 'WORST869 rank=10 spell=14 2022-04-08..2022-05-12 len=22 share_k1=1.0000 share_f3=1.0000 occ_f3=8.0000 share_all=0.2555 contrib_med=-0.0382 c_f3=-0.0089 c_rest=-0.0293 neg_med=-0.0992', 'LINE869 mdd_medcurve=-0.1956 seg21-23=1.1748 seg24-26=2.1578 yr_ret={2021: -0.0091, 2022: 0.0953, 2023: 0.0824, 2024: 0.2274, 2025: 0.6116, 2026: 0.0909}'], 872: ['BASE872 nonworst_days days=538 mret_mean=0.0015 mret_med=0.0021 cum_ew=1.1249 frac_neg_day=0.4182 lu_mean=63.36 lu_med=54.0 lu_p25=43.0 lu_p75=73.0 dn_mean=17.68 dn_med=6.0 amt_yi_mean=10616.3 amt_yi_med=10492.2 n_med=3174', 'POOL872 covered_worst7_days days=180 mret_mean=-0.0035 mret_med=-0.0017 cum_ew=-0.4798 frac_neg_day=0.5667 lu_mean=51.90 lu_med=45.0 lu_p25=30.0 lu_p75=65.2 dn_mean=37.94 dn_med=11.0 amt_yi_mean=10125.5 amt_yi_med=9102.2 n_med=3185', 'SEG872 rank=1 spell=43 2024-04-10..2024-04-26 len869=13 days_in_data=13 contrib=-0.1105 c_f3=-0.0270 c_rest=-0.0862 mkt_cum_ew=-0.0419 mkt_cum_f3=-0.0210 mret_mean=-0.0030 frac_neg_day=0.5385 lu_mean=53.46 lu_med=42.0 dn_mean=84.23 amt_yi_mean=6238.4 amt_yi_med=5987.0', 'SEG872 rank=2 spell=58 2025-03-27..2025-04-21 len869=17 days_in_data=17 contrib=-0.0699 c_f3=-0.0468 c_rest=-0.0265 mkt_cum_ew=-0.0498 mkt_cum_f3=-0.0302 mret_mean=-0.0027 frac_neg_day=0.4706 lu_mean=62.82 lu_med=50.0 dn_mean=155.94 amt_yi_mean=8167.5 amt_yi_med=7483.2', 'SEG872 rank=3 spell=77 2026-09-24..2026-11-09 len869=27 days_in_data=27 contrib=-0.0570 c_f3=-0.0195 c_rest=-0.0370 mkt_cum_ew=-0.0882 mkt_cum_f3=-0.0212 mret_mean=-0.0033 frac_neg_day=0.5556 lu_mean=51.74 lu_med=47.0 dn_mean=22.33 amt_yi_mean=9629.6 amt_yi_med=9470.5', 'SEG872 rank=4 spell=75 2026-05-20..2026-07-30 len869=51 days_in_data=51 contrib=-0.0547 c_f3=-0.0180 c_rest=-0.0363 mkt_cum_ew=-0.1723 mkt_cum_f3=-0.0214 mret_mean=-0.0036 frac_neg_day=0.5882 lu_mean=73.18 lu_med=68.0 dn_mean=35.22 amt_yi_mean=17087.9 amt_yi_med=17238.9', 'SEG872 rank=5 spell=50 2024-09-06..2024-09-18 len869=7 days_in_data=7 contrib=-0.0482 c_f3=-0.0028 c_rest=-0.0449 mkt_cum_ew=-0.0349 mkt_cum_f3=-0.0143 mret_mean=-0.0050 frac_neg_day=0.8571 lu_mean=32.86 lu_med=32.0 dn_mean=10.00 amt_yi_mean=3562.3 amt_yi_med=3585.1', 'SEG872 rank=6 spell=44 2024-05-23..2024-07-30 len869=48 days_in_data=48 contrib=-0.0465 c_f3=-0.0249 c_rest=-0.0231 mkt_cum_ew=-0.1533 mkt_cum_f3=-0.0246 mret_mean=-0.0034 frac_neg_day=0.5417 lu_mean=29.02 lu_med=26.0 dn_mean=8.12 amt_yi_mean=4613.9 amt_yi_med=4603.5', 'SEG872 rank=7 spell=16 2022-07-15..2022-07-15 len869=1 contrib=-0.0409 covered=0 市场量=未核实(data-3y始2023-12-12)', 'SEG872 rank=8 spell=23 2022-12-16..2023-01-03 len869=12 contrib=-0.0397 covered=0 市场量=未核实(data-3y始2023-12-12)', 'SEG872 rank=9 spell=72 2026-03-13..2026-04-07 len869=17 days_in_data=17 contrib=-0.0388 c_f3=-0.0107 c_rest=-0.0279 mkt_cum_ew=-0.0735 mkt_cum_f3=-0.0219 mret_mean=-0.0043 frac_neg_day=0.5882 lu_mean=48.65 lu_med=47.0 dn_mean=13.18 amt_yi_mean=13220.4 amt_yi_med=13133.5', 'SEG872 rank=10 spell=14 2022-04-08..2022-05-12 len869=22 contrib=-0.0382 covered=0 市场量=未核实(data-3y始2023-12-12)', 'COVER872 covered_segs=7 covered_days=180 covered_contrib_sum=-0.4256 uncovered_segs=3 uncovered_contrib_sum=-0.1188 uncovered_share_of_worst10=0.2182', 'SEGMED872 cum seg_mean=-0.0877 seg_med=-0.0735 min=-0.1723 max=-0.0349 n_neg=7/7', 'SEGMED872 cum3 seg_mean=-0.0221 seg_med=-0.0214 min=-0.0302 max=-0.0143 n_neg=7/7', 'SEGMED872 mret_mean seg_mean=-0.0036 seg_med=-0.0034 min=-0.0050 max=-0.0027 n_neg=7/7', 'SEGMED872 frac_neg seg_mean=0.5914 seg_med=0.5556 min=0.4706 max=0.8571 n_neg=0/7', 'SEGMED872 lu_mean seg_mean=50.2468 seg_med=51.7407 min=29.0208 max=73.1765 n_neg=0/7', 'SEGMED872 dn_mean seg_mean=47.0032 seg_med=22.3333 min=8.1250 max=155.9412 n_neg=0/7', 'SEGMED872 amt_mean seg_mean=8931.4371 seg_med=8167.4651 min=3562.2971 max=17087.9251 n_neg=0/7', 'RATIO872 pool_vs_nonworst lu_mean=0.8191 dn_mean=2.1454 amt_yi_mean=0.9538 mret_mean_diff=-0.0050 frac_neg_diff=0.1485', 'YEAR872 rank=1 year=2024 base_days=242 lu_ratio_vs_year=0.8548 amt_ratio_vs_year=0.8882 dn_ratio_vs_year=2.9359', 'YEAR872 rank=2 year=2025 base_days=243 lu_ratio_vs_year=1.1257 amt_ratio_vs_year=0.7591 dn_ratio_vs_year=7.9558', 'YEAR872 rank=3 year=2026 base_days=219 lu_ratio_vs_year=0.7962 amt_ratio_vs_year=0.6695 dn_ratio_vs_year=1.0966', 'YEAR872 rank=4 year=2026 base_days=219 lu_ratio_vs_year=1.1261 amt_ratio_vs_year=1.1880 dn_ratio_vs_year=1.7292', 'YEAR872 rank=5 year=2024 base_days=242 lu_ratio_vs_year=0.5254 amt_ratio_vs_year=0.5072 dn_ratio_vs_year=0.3486', 'YEAR872 rank=6 year=2024 base_days=242 lu_ratio_vs_year=0.4640 amt_ratio_vs_year=0.6569 dn_ratio_vs_year=0.2832', 'YEAR872 rank=9 year=2026 base_days=219 lu_ratio_vs_year=0.7486 amt_ratio_vs_year=0.9191 dn_ratio_vs_year=0.6470'], 878: ['TARGET878 n_segs=3 contrib_sum=-0.1188 share_of_worst10=0.2182 (872 COVER872 -0.1188/0.2182)', 'SEG878 rank=7 spell=16 2022-07-15..2022-07-15 len869=1 days_in_panel=1 contrib=-0.0409 mkt_cum_ew=-0.0201 mkt_cum_f3=-0.0201 mret_mean=-0.0201 frac_neg_day=1.0000 lu_mean=50.00 lu_med=50.0 dn_mean=36.00 amt_yi_est_mean=7834.1 amt_yi_est_med=7834.1 n_med=3132', 'SEG878 rank=8 spell=23 2022-12-16..2023-01-03 len869=12 days_in_panel=12 contrib=-0.0397 mkt_cum_ew=-0.0244 mkt_cum_f3=-0.0340 mret_mean=-0.0020 frac_neg_day=0.6667 lu_mean=41.17 lu_med=37.0 dn_mean=9.08 amt_yi_est_mean=4777.1 amt_yi_est_med=4717.3 n_med=3166', 'SEG878 rank=10 spell=14 2022-04-08..2022-05-12 len869=22 days_in_panel=22 contrib=-0.0382 mkt_cum_ew=-0.0882 mkt_cum_f3=-0.0112 mret_mean=-0.0039 frac_neg_day=0.5000 lu_mean=78.32 lu_med=70.5 dn_mean=64.91 amt_yi_est_mean=6298.7 amt_yi_est_med=6304.1 n_med=3134', 'YEAR878 rank=7 year=2022 base_days=242 base_mret_mean=-0.0001 base_frac_neg=0.4339 base_lu_mean=60.22 base_dn_mean=16.99 base_amt_yi_est_mean=6549.9 lu_ratio_vs_year=0.8303 amt_ratio_vs_year=1.1961 dn_ratio_vs_year=2.1187', 'YEAR878 rank=8 year=2022 base_days=242 base_mret_mean=-0.0001 base_frac_neg=0.4339 base_lu_mean=60.22 base_dn_mean=16.99 base_amt_yi_est_mean=6549.9 lu_ratio_vs_year=0.6836 amt_ratio_vs_year=0.7293 dn_ratio_vs_year=0.5346', 'YEAR878 rank=10 year=2022 base_days=242 base_mret_mean=-0.0001 base_frac_neg=0.4339 base_lu_mean=60.22 base_dn_mean=16.99 base_amt_yi_est_mean=6549.9 lu_ratio_vs_year=1.3006 amt_ratio_vs_year=0.9617 dn_ratio_vs_year=3.8200', 'YEAR878 rank=8 year=2023(段跨年补) base_days=242 base_mret_mean=0.0001 base_lu_mean=32.17 base_dn_mean=6.21 base_amt_yi_est_mean=5700.1 lu_ratio_vs_2023=1.2797 amt_ratio_vs_2023=0.8381 dn_ratio_vs_2023=1.4625', 'POOL878 pool_target3 days=35 mret_mean=-0.0037 mret_med=-0.0050 cum_ew=-0.1284 frac_neg_day=0.5714 lu_mean=64.77 lu_med=50.0 dn_mean=44.94 dn_med=14.0 amt_yi_est_mean=5820.9 amt_yi_est_med=5934.1 n_med=3136', 'POOL878 non_target_2022_2023 days=449 mret_mean=0.0003 mret_med=0.0008 cum_ew=0.1135 frac_neg_day=0.4677 lu_mean=44.75 lu_med=39.0 dn_mean=9.00 dn_med=6.0 amt_yi_est_mean=6148.7 amt_yi_est_med=6100.2 n_med=3169', 'POOL878 all_2022_2023 days=484 mret_mean=0.0000 mret_med=0.0007 cum_ew=-0.0294 frac_neg_day=0.4752 lu_mean=46.19 lu_med=40.0 dn_mean=11.60 dn_med=6.0 amt_yi_est_mean=6125.0 amt_yi_est_med=6079.6 n_med=3166', 'RATIO878 pool_vs_non lu_mean=1.4475 dn_mean=4.9924 amt_yi_est_mean=0.9467 mret_mean_diff=-0.0040 frac_neg_diff=0.1037', 'SEG878_COV rank=1 spell=43 2024-04-10..2024-04-26 len869=13 days_in_panel=13 contrib=-0.1105 mkt_cum_ew=-0.0420 mkt_cum_f3=-0.0210 mret_mean=-0.0030 frac_neg_day=0.5385 lu_mean=53.46 lu_med=42.0 dn_mean=84.23 amt_yi_est_mean=6093.2 amt_yi_est_med=5829.0 n_med=3198', 'SEG878_COV rank=2 spell=58 2025-03-27..2025-04-21 len869=17 days_in_panel=17 contrib=-0.0699 mkt_cum_ew=-0.0496 mkt_cum_f3=-0.0301 mret_mean=-0.0027 frac_neg_day=0.4706 lu_mean=63.35 lu_med=52.0 dn_mean=156.06 amt_yi_est_mean=8021.2 amt_yi_est_med=7385.0 n_med=3171', 'SEG878_COV rank=3 spell=77 2026-09-24..2026-11-09 len869=27 days_in_panel=27 contrib=-0.0570 mkt_cum_ew=-0.0881 mkt_cum_f3=-0.0211 mret_mean=-0.0033 frac_neg_day=0.5556 lu_mean=52.04 lu_med=48.0 dn_mean=22.44 amt_yi_est_mean=9629.0 amt_yi_est_med=9409.9 n_med=3189', 'SEG878_COV rank=4 spell=75 2026-05-20..2026-07-30 len869=51 days_in_panel=51 contrib=-0.0547 mkt_cum_ew=-0.1719 mkt_cum_f3=-0.0213 mret_mean=-0.0036 frac_neg_day=0.5882 lu_mean=73.51 lu_med=68.0 dn_mean=35.33 amt_yi_est_mean=16999.2 amt_yi_est_med=17291.3 n_med=3189', 'SEG878_COV rank=5 spell=50 2024-09-06..2024-09-18 len869=7 days_in_panel=7 contrib=-0.0482 mkt_cum_ew=-0.0348 mkt_cum_f3=-0.0143 mret_mean=-0.0050 frac_neg_day=0.8571 lu_mean=33.14 lu_med=32.0 dn_mean=10.00 amt_yi_est_mean=3491.9 amt_yi_est_med=3502.1 n_med=3161', 'SEG878_COV rank=6 spell=44 2024-05-23..2024-07-30 len869=48 days_in_panel=48 contrib=-0.0465 mkt_cum_ew=-0.1531 mkt_cum_f3=-0.0246 mret_mean=-0.0034 frac_neg_day=0.5417 lu_mean=29.21 lu_med=26.0 dn_mean=8.17 amt_yi_est_mean=4515.9 amt_yi_est_med=4465.5 n_med=3174', 'SEG878_COV rank=9 spell=72 2026-03-13..2026-04-07 len869=17 days_in_panel=17 contrib=-0.0388 mkt_cum_ew=-0.0735 mkt_cum_f3=-0.0219 mret_mean=-0.0043 frac_neg_day=0.5882 lu_mean=48.71 lu_med=47.0 dn_mean=13.29 amt_yi_est_mean=13061.0 amt_yi_est_med=12957.7 n_med=3188', 'XCHK878_SUM n=7 cum_diff_mean=+0.0001 cum_diff_min=-0.0001 cum_diff_max=+0.0004 lu_ratio_mean=1.0050 lu_ratio_range=1.0000..1.0086 dn_ratio_mean=1.0034 dn_ratio_range=1.0000..1.0087 amt_ratio_mean=0.9858 amt_ratio_range=0.9767..0.9999', 'SEGMED878 cum all10 seg_mean=-0.0746 seg_med=-0.0615 min=-0.1719 max=-0.0201 n_neg=10/10 | target3 seg_med=-0.0244 n_neg=3/3 | covered7_panel seg_med=-0.0735 n_neg=7/7', 'SEGMED878 cum3 all10 seg_mean=-0.0220 seg_med=-0.0212 min=-0.0340 max=-0.0112 n_neg=10/10 | target3 seg_med=-0.0201 n_neg=3/3 | covered7_panel seg_med=-0.0213 n_neg=7/7', 'SEGMED878 mret_mean all10 seg_mean=-0.0051 seg_med=-0.0035 min=-0.0201 max=-0.0020 n_neg=10/10 | target3 seg_med=-0.0039 n_neg=3/3 | covered7_panel seg_med=-0.0034 n_neg=7/7', 'SEGMED878 frac_neg all10 seg_mean=0.6307 seg_med=0.5719 min=0.4706 max=1.0000 n_neg=0/10 | target3 seg_med=0.6667 n_neg=0/3 | covered7_panel seg_med=0.5556 n_neg=0/7', 'SEGMED878 lu_mean all10 seg_mean=52.2903 seg_med=51.0185 min=29.2083 max=78.3182 n_neg=0/10 | target3 seg_med=50.0000 n_neg=0/3 | covered7_panel seg_med=52.0370 n_neg=0/7', 'SEGMED878 dn_mean all10 seg_mean=43.9521 seg_med=28.8889 min=8.1667 max=156.0588 n_neg=0/10 | target3 seg_med=36.0000 n_neg=0/3 | covered7_panel seg_med=22.4444 n_neg=0/7', 'SEGMED878 amt_mean all10 seg_mean=8072.1363 seg_med=7066.4274 min=3491.8966 max=16999.2493 n_neg=0/10 | target3 seg_med=6298.7321 n_neg=0/3 | covered7_panel seg_med=8021.2367 n_neg=0/7', 'COVER878 filled_segs=3/3 filled_days=35 filled_contrib_sum=-0.1188 unfilled_segs=0 (面板2020-09-28起,3段全在窗内,days_in_panel与869段长逐段相等)']}

def load(n):
    base = Path(os.environ.get("HELPER_DIR", Path(__file__).resolve().parent.parent))
    p = base / f"{n}_item" / "output.txt"
    if p.exists():
        txt = p.read_text(encoding="utf-8")
        return txt.splitlines(), f"file:{p}", hashlib.sha256(txt.encode()).hexdigest()
    lines = EMBEDDED[n]
    return lines, "embedded_snapshot_2026-12-12_PAT_get-file", hashlib.sha256("\n".join(lines).encode()).hexdigest()

def kv(line):
    return dict(re.findall(r"(\w+)=([^\s]+)", line))

def f(d,k): return float(d[k])

src={}
for n in (869,872,878):
    lines, where, h = load(n); src[n]=lines
    print(f"MANIFEST884 src{n} {where} sha256={h} lines={len(lines)}")

worst={}
for l in src[869]:
    if l.startswith("WORST869"):
        d=kv(l); m=re.search(r"(\d{4}-\d{2}-\d{2})\.\.(\d{4}-\d{2}-\d{2})",l)
        worst[int(d["rank"])]=dict(spell=int(d["spell"]),start=m.group(1),end=m.group(2),
            length=int(d["len"]),contrib=f(d,"contrib_med"),c_f3=f(d,"c_f3"),c_rest=f(d,"c_rest"))
conc=[kv(l) for l in src[869] if l.startswith("CONC869 worst10")][0]

def seg_rows(lines,prefix,amt_key,amt_med_key):
    rows={}
    for l in lines:
        if l.startswith(prefix+" "):
            d=kv(l); m=re.search(r"(\d{4}-\d{2}-\d{2})\.\.(\d{4}-\d{2}-\d{2})",l)
            if "mkt_cum_ew" not in d: continue
            rows[int(d["rank"])]=dict(spell=int(d["spell"]),start=m.group(1),end=m.group(2),
                length=int(d["len869"]),contrib=f(d,"contrib"),cum=f(d,"mkt_cum_ew"),cum3=f(d,"mkt_cum_f3"),
                mret=f(d,"mret_mean"),frac_neg=f(d,"frac_neg_day"),lu=f(d,"lu_mean"),lu_med=f(d,"lu_med"),
                dn=f(d,"dn_mean"),amt=f(d,amt_key),amt_med=f(d,amt_med_key))
    return rows

cov872=seg_rows(src[872],"SEG872","amt_yi_mean","amt_yi_med")      # 覆盖7段
tgt878=seg_rows(src[878],"SEG878","amt_yi_est_mean","amt_yi_est_med") # 补齐3段
cov878=seg_rows(src[878],"SEG878_COV","amt_yi_est_mean","amt_yi_est_med") # 面板重算7段

def year_ratios(lines,prefix):
    out={}
    for l in lines:
        if l.startswith(prefix):
            d=kv(l); r=int(d["rank"])
            sfx="_vs_2023" if "lu_ratio_vs_2023" in d else "_vs_year"
            rec=dict(year=d["year"],lu_r=f(d,"lu_ratio"+sfx),amt_r=f(d,"amt_ratio"+sfx),dn_r=f(d,"dn_ratio"+sfx))
            if "2023" in d["year"] and r in out: out[r]["alt2023"]=rec
            else: out[r]=rec
    return out
yr={**year_ratios(src[872],"YEAR872"),**year_ratios(src[878],"YEAR878")}

# ---- 对账 ----
errs=[]
if sorted(worst)!=list(range(1,11)): errs.append(f"869 ranks {sorted(worst)}")
if sorted(cov872)!=[1,2,3,4,5,6,9]: errs.append(f"872 covered {sorted(cov872)}")
if sorted(tgt878)!=[7,8,10]: errs.append(f"878 target {sorted(tgt878)}")
if sorted(cov878)!=[1,2,3,4,5,6,9]: errs.append(f"878 cov {sorted(cov878)}")
for name,rows in [("872",cov872),("878tgt",tgt878),("878cov",cov878)]:
    for r,row in rows.items():
        w=worst[r]
        for k in ("spell","start","end","length","contrib"):
            if row[k]!=w[k]: errs.append(f"{name} rank{r} {k} {row[k]}!={w[k]}")
days7=sum(r["length"] for r in cov872.values()); days3=sum(r["length"] for r in tgt878.values())
c7=sum(r["contrib"] for r in cov872.values()); c3=sum(r["contrib"] for r in tgt878.values())
print(f"CHK884 ranks869={sorted(worst)} covered872={sorted(cov872)} target878={sorted(tgt878)} union={sorted(set(cov872)|set(tgt878))} overlap={sorted(set(cov872)&set(tgt878))}")
print(f"CHK884 days covered7={days7} target3={days3} total10={days7+days3} contrib7={c7:.4f} contrib3={c3:.4f} sum10={c7+c3:.4f} conc869={conc['contrib_sum']} diff={c7+c3-float(conc['contrib_sum']):+.4f}(4位抄录舍入) share869={conc['share_of_all_spell_sum']}")
if (days7,days3)!=(180,35): errs.append("days !=180/35")
if abs(c7-(-0.4256))>5e-5 or abs(c3-(-0.1188))>5e-5: errs.append("contrib sums mismatch 872/878")
if errs:
    print("FAIL884 "+" | ".join(errs)); sys.exit(1)
print("CHK884 spell/区间/段长/贡献 869 vs 872/878 逐段一致 PASS")

# ---- 终表A 原口径合并 ----
A={}
for r in range(1,11):
    row=dict(cov872.get(r) or tgt878[r]); row["src"]="872" if r in cov872 else "878"
    row.update({k:yr[r][k] for k in ("year","lu_r","amt_r","dn_r")})
    if "alt2023" in yr[r]: row["alt"]=yr[r]["alt2023"]
    A[r]=row
print("TABLE884A 原口径合并:872段=不复权/prev_close/真实amount;878段=面板复权/前向填充/成交额估算(C*V*100,真实值未核实)")
for r in range(1,11):
    x=A[r]; alt=f" alt2023_lu/amt/dn={x['alt']['lu_r']:.4f}/{x['alt']['amt_r']:.4f}/{x['alt']['dn_r']:.4f}" if "alt" in x else ""
    print(f"SEG884A rank={r} spell={x['spell']} {x['start']}..{x['end']} len={x['length']} src={x['src']} contrib={x['contrib']:.4f} cum={x['cum']:.4f} cum3={x['cum3']:.4f} mret={x['mret']:.4f} frac_neg={x['frac_neg']:.4f} lu={x['lu']:.2f} lu_med={x['lu_med']:.1f} dn={x['dn']:.2f} amt_yi={x['amt']:.1f} amt_med={x['amt_med']:.1f} amt_kind={'真实amount' if x['src']=='872' else '估算未核实'} year={x['year']} lu_r={x['lu_r']:.4f} amt_r={x['amt_r']:.4f} dn_r={x['dn_r']:.4f}{alt}")

def stats(rows,key):
    v=[rows[r][key] for r in sorted(rows)]
    return f"mean={st.mean(v):.4f} med={st.median(v):.4f} min={min(v):.4f} max={max(v):.4f} n_neg={sum(x<0 for x in v)}/{len(v)} n_below1={sum(x<1 for x in v)}/{len(v)}"
for key in ("cum","cum3","mret","frac_neg","lu","dn","amt","lu_r","amt_r","dn_r"):
    print(f"STAT884A {key} {stats(A,key)}")
print("NOTE884A amt跨口径(7段真实+3段估算低估约1.42%)中位/均值只作量级,不可当同口径精确量;lu_r/amt_r/dn_r为各段同年基线比,rank8主列2022基线,2023基线见alt")

# ---- 终表B 面板统一口径 ----
B={**cov878,**tgt878}
print("TABLE884B 面板统一口径:10段同法(复权/前向填充),成交额全为估算,真实amount未核实;7段行=878 SEG878_COV,3段行=878 SEG878")
for r in range(1,11):
    x=B[r]
    print(f"SEG884B rank={r} spell={x['spell']} {x['start']}..{x['end']} len={x['length']} contrib={x['contrib']:.4f} cum={x['cum']:.4f} cum3={x['cum3']:.4f} mret={x['mret']:.4f} frac_neg={x['frac_neg']:.4f} lu={x['lu']:.2f} dn={x['dn']:.2f} amt_est_yi={x['amt']:.1f}")
for key in ("cum","cum3","mret","frac_neg","lu","dn","amt"):
    print(f"STAT884B {key} {stats(B,key)}")
for l in src[878]:
    if l.startswith("SEGMED878"): print("REF878 "+l)
for l in src[878]:
    if l.startswith("XCHK878_SUM"): print("XCHK884 "+l)

# ---- 池化对照(两组基线不同,不合并池化) ----
for l in src[872]:
    if l.startswith(("POOL872","RATIO872")): print("POOL884_872 "+l)
for l in src[878]:
    if l.startswith(("POOL878","RATIO878")): print("POOL884_878 "+l)
print("NOTE884 池化两组窗口/基线不同(872:2023-12-12..2026-11-30非最差日538日;878:2022-2023非3段日449日),只并列不合并;段内日非独立,不做t检验")
print("TRIALS884 零新参零参数搜索;纯合并描述,不立规则;未重跑策略引擎,段清单/贡献源869")
print("NOTE884 paper only;未核实:878段成交额真实amount/面板复权方式/停牌前向填充与872 prev_close逐日差/除权除息日差异/退市最后崩跌完整性/存量仓个股层与等权差/lag1下段清单")
print("DONE884")
