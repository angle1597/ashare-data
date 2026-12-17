#!/usr/bin/env python3
"""5828 三候选脆弱性统一总表4: parse 5818(baseline)/5820/5821/5822/5823
report+output, assert anchors, print one summary table. Summary only, formal_pass=0."""
import re, pathlib, sys, math
WS = pathlib.Path.home() / "workspace"
def read(p):
    f = WS / p
    return f.read_text(encoding="utf-8") if f.exists() else ""
src = {}
for n in ["5818","5820","5821","5822","5823"]:
    src[n] = (read(f"{n}_task/report.md"), read(f"{n}_task/output.txt"))
    print(f"SOURCE {n}_task report_chars={len(src[n][0])} output_chars={len(src[n][1])}")
    assert src[n][0] and src[n][1], f"missing source {n}"
r5818,o5818 = src["5818"]; r5820,o5820 = src["5820"]; r5821,o5821 = src["5821"]
r5822,o5822 = src["5822"]; r5823,o5823 = src["5823"]

def grab(pat, text, label):
    m = re.search(pat, text)
    assert m, f"UNVERIFIED {label}: pattern not found"
    return m.groups() if len(m.groups()) > 1 else m.group(1)

# --- baseline from 5818 output TABLE lines ---
b62  = grab(r"62  \| joint (\d\.\d{4}/\d\.\d{4}/\d\.\d{4}) \| del-sh605058\(pool\) (\d\.\d{4}/\d\.\d{4}/\d\.\d{4}) \| pct B-broad (\d\d\.\d\d) joint_elig (\d\d\.\d\d)", o5818, "62 baseline")
b548 = grab(r"548 \| joint (\d\.\d{4}/\d\.\d{4}/\d\.\d{4}) \| del-clusterA (\d\.\d{4}/\d\.\d{4}/\d\.\d{4}) \| pct joint B-broad (\d\d\.\d\d).*delA paired (\d\d\.\d\d) vs-med (\d\d\.\d\d)", o5818, "548 baseline")
b632 = grab(r"632 \| joint (\d\.\d{4}/\d\.\d{4}/\d\.\d{4}) \| del-2024-02-month (\d\.\d{4}/\d\.\d{4}/\d\.\d{4}) \| pct joint B-broad (\d\d\.\d\d).*del-month range (\d\d\.\d\d)-(\d\d\.\d\d).*del-top1@1% (\d\.\d{4})", o5818, "632 baseline")

# --- 5820: 548 del 2026-11-02 ---
del1102 = grab(r"DEL1102 trades=21 med30 cost0\.25=(\d\.\d{4}) cost0\.5=(\d\.\d{4}) cost1\.0=(\d\.\d{4})", o5820, "548 del1102 triple")
p_broad_med  = grab(r"PCT Del1102_Mixture_broad_cost0\.01_vs_med30 .*pctile=(\d\d\.\d\d)", o5820, "5820 broad vs-med")
p_broad_pair = grab(r"PCT Del1102_Mixture_broad_cost0\.01_vs_paired .*pctile=(\d\d\.\d\d)", o5820, "5820 broad paired")
p_joint_med  = grab(r"PCT Del1102_Mixture_joint_elig_cost0\.01_vs_med30 .*pctile=(\d\d\.\d\d)", o5820, "5820 joint vs-med")
p_joint_pair = grab(r"PCT Del1102_Mixture_joint_elig_cost0\.01_vs_paired .*pctile=(\d\d\.\d\d)", o5820, "5820 joint paired")
assert "Bonferroni" in r5820 and "封顶 1" in r5820

# --- 5821: 632 gap groups @1% (+ recompute product) ---
grp = {}
for g in ["le90","91_180","gt180"]:
    grp[g] = grab(rf"GRP cost=0\.0100 group={g} trades=(\d+) subprod=(\d\.\d{{4}}).*top1_logshare_pos_in_grp=(\d\.\d{{4}}) top1_logshare_total_in_grp=[-\d.]+ top3_logshare_pos_in_grp=(\d\.\d{{4}})", o5821, f"632 grp {g}")
prod = math.prod(float(grp[g][1]) for g in grp)
alt = grab(r"GRP_30SEED cost=0\.0100 group=91_180 .*subprod_min=(\d\.\d{4})", o5821, "632 alt 91-180")
alt2 = grab(r"GRP_30SEED cost=0\.0100 group=gt180 .*subprod_max=(\d\.\d{4})", o5821, "632 alt gt180")
ambig = grab(r"GAP_AMBIG .*trades_median_seed_n=(\d+)", o5821, "632 ambig trades")

# --- 5822: 62 random sync-down mechanical ---
net_b = grab(r"ASSERT5817 broad pctile_net_pp=(-\d\.\d\d) shapley_thr=(-\d\d\.\d\d) shapley_dist=\+(\d\d\.\d\d) offset_share=(\d\.\d{4}) dlog_rand_med=(-\d\.\d{4})", o5822, "62 broad net")
net_j = grab(r"ASSERT5817 joint_elig pctile_net_pp=(-\d\.\d\d) shapley_thr=(-\d\d\.\d\d) shapley_dist=\+(\d\d\.\d\d) offset_share=(\d\.\d{4}) dlog_rand_med=(-\d\.\d{4})", o5822, "62 joint net")
strat_dlog = grab(r"ASSERT5817 strat dlog_med_0\.0025->0\.01=(-\d\.\d{4})", o5822, "62 strat dlog")
naive = grab(r"ANALYTIC5822 B_broad 0\.0025->0\.0100 .*naive_dlog=-dc\*Nmean/8=(-\d\.\d{4}) actual_mean_perrep=(-\d\.\d{4}) ratio_mean=(\d\.\d{4})", o5822, "62 naive broad")
naive_j = grab(r"ANALYTIC5822 B_joint_elig 0\.0025->0\.0100 .*actual_mean_perrep=(-\d\.\d{4}) ratio_mean=(\d\.\d{4})", o5822, "62 naive joint")
B_strat = grab(r"EXPO5822 strat30 .*B_slotweight_factor mean=(\d\.\d{4})", o5822, "62 B strat")
B_broad = grab(r"EXPO5822 B_broad .*B_slotweight_factor mean=(\d\.\d{4})", o5822, "62 B broad")
B_joint = grab(r"EXPO5822 B_joint_elig .*B_slotweight_factor mean=(\d\.\d{4})", o5822, "62 B joint")
cnt = grab(r"COUNT5822 strat30_sched trades_counter=\{113: 9, 114: 21\} mean=(\d+\.\d+)", o5822, "62 trade count mean")

# --- 5823: paper legs ---
paper = re.findall(r"纸面=(\d+/\d+)", o5823)
assert len(paper) == 3, paper
# concentration substrings carried from 5818
conc = {"62_337.52%":"337.52%" in r5818, "548_2022log0.7711":"0.7711" in r5818,
        "632_top3poslog0.6565":"0.6565" in r5818, "632_backseg0.9279":"0.9279" in r5818}
for k,v in conc.items(): print(f"CONC {k} found={v}")

# --- anchor asserts (task-given + baseline) ---
assert b62[0]=="1.1396/1.0970/1.0177" and b62[1]=="1.0635/1.0254/0.9544" and b62[2:]==("67.80","70.30"), b62
assert b548[0]=="2.4452/2.3339/2.1157" and b548[1]=="2.0476/1.9525/1.7724" and b548[2:]==("99.80","94.40","97.00"), b548
assert b632[0]=="1.4586/1.3852/1.2482" and b632[1]=="1.2056/1.1472/1.0381" and b632[2:]==("81.20","76.30","81.10","0.9169"), b632
assert del1102==("1.8920","1.8060","1.6427"), del1102          # task: 删2026-11-02终值1.6427
assert p_broad_med=="96.30" and p_broad_pair=="94.80", (p_broad_med,p_broad_pair)  # task: broad96.30/配对94.80
assert p_joint_med=="96.50" and p_joint_pair=="94.50"
assert (grp["le90"][1],grp["91_180"][1],grp["gt180"][1])==("0.9927","1.1761","1.0691"), grp  # task间隔分组
assert abs(prod-1.2482) < 5e-4, prod  # recompute: group subprods multiply to joint@1%
assert (grp["le90"][0],grp["91_180"][0],grp["gt180"][0])==("7","11","4") and ambig=="8"
assert net_b[0]=="-2.20" and net_j[0]=="-2.50" and strat_dlog=="-0.1131"
assert naive==("-0.1066","-0.1028","0.9646") and naive_j==("-0.1024","0.9610")
assert (B_strat,B_broad,B_joint)==("1.0497","0.9602","0.9549") and cnt=="113.700"
assert paper==["0/30"]*3 and all(conc.values())
print(f"RECOMPUTE 632 grp prod@1%={prod:.4f} vs joint 1.2482 OK; 62 naive/strat dlog ratio={float(naive[0])/float(strat_dlog):.4f}")
print("ASSERT anchors OK: 62 joint@1%=1.0177 pct 67.80/70.30 net-pp -2.20/-2.50 naive -0.1066 strat-dlog -0.1131; "
      "548 joint=2.1157 delA=1.7724 del1102=1.6427 broad 96.30 paired 94.80; "
      "632 joint=1.2482 del-month=1.0381 gap@1% 0.9927/1.1761/1.0691; paper each 0/30")

print("\nTABLE 5828 (costs 0.25%/0.5%/1%; pct @1% unless noted)")
print(f"62  | joint {b62[0]} | del-sh605058(pool) {b62[1]} | pct B-broad {b62[2]} joint_elig {b62[3]} (5818/5822) "
      f"| NEW5822 sync-down mechanical: cost 0.25->1% pct net {net_b[0]}pp broad/{net_j[0]}pp joint, offset {float(net_b[3])*100:.2f}%/{float(net_j[3])*100:.2f}%; "
      f"naive dlog {naive[0]} vs rand mean {naive[1]}/{naive_j[0]} (ratio {naive[2]}/{naive_j[1]}) vs strat {strat_dlog}; trades 113-114 (mean {cnt}, 14.213/slot), slot-weight B strat {B_strat} vs rand {B_broad}/{B_joint}; 322 pool != exposure "
      f"| conc sh605058 sum_net 337.52%, all 2024-2026 (5818) | paper {paper[0]} | HOLD")
print(f"548 | joint {b548[0]} | del-clusterA {b548[1]} | NEW5820 del-2026-11-02(from delA,21 trades) {'/'.join(del1102)} "
      f"| pct joint B-broad {b548[2]} (5818); delA paired {b548[3]} vs-med {b548[4]} (5818); del1102 broad vs-med {p_broad_med} paired {p_broad_pair}, joint_elig vs-med {p_joint_med} paired {p_joint_pair} (5820); Bonferroni p capped 1 "
      f"| conc 2022 log share 0.7711 (5818); del-day cuts level -0.1298@1% not pct uniqueness (5820) | paper {paper[1]} | HOLD")
print(f"632 | joint {b632[0]} | del-2024-02-month {b632[1]} (del-top1@1% {b632[5]}) "
      f"| NEW5821 gap subprod@1% le90({grp['le90'][0]}tr) {grp['le90'][1]} / 91-180({grp['91_180'][0]}tr) {grp['91_180'][1]} / gt180({grp['gt180'][0]}tr) {grp['gt180'][1]} (prod={prod:.4f}); "
      f"top1/top3 pos-log@1% {grp['le90'][2]}/{grp['le90'][3]}, {grp['91_180'][2]}/{grp['91_180'][3]}, {grp['gt180'][2]}/{grp['gt180'][3]}; alt-sched 91-180 {alt} gt180 {alt2}; {ambig}/22 switch group nearest-vs-farthest "
      f"| pct joint B-broad {b632[2]} (5818); del-month range {b632[3]}-{b632[4]} (5818) | conc del-month top3 pos-log 0.6565, back-seg@1% 0.9279 (5818) | paper {paper[2]} | HOLD")
print("formal_pass=0 (summary only, no new pass claim; all HOLD paper 0/30)")
sys.exit(0)
