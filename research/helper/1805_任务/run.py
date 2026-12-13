"""1805 phase x pick interaction structure: descriptive recomputation from 1800 output per-delta rows.
No engine rerun, no threshold scan, no passing verdict. Stock-level pick identity lists are not in
1800 output -> identity retention at stock level is unverified; only attempt-day Jaccard, trade-count
retention and pick-seed effect shrinkage (all from 1800 output) are described.
Source rows transcribed verbatim from research/helper/1800_任务/output.txt SHIFT/ANOVA/POOLED lines.
"""
import math
import numpy as np

# delta, term_med, log_mean, log_sd, trades_med, att_jaccard_vs0_med, roll_fwd_mean  (1800 SHIFT lines, flat0.5%, 30 seeds each)
SHIFT = [
 (0,2.3442,0.7576,0.5778,98,1.0000,0.00),(1,1.8563,0.6590,0.6214,84,0.0370,1.73),
 (2,1.9587,0.7318,0.5601,81,0.0426,1.77),(3,1.5135,0.3054,0.6049,81,0.0484,2.21),
 (4,1.0413,0.1469,0.4297,79,0.0541,2.45),(5,1.8254,0.6827,0.4892,77,0.0773,3.18),
 (6,1.6717,0.5506,0.5607,78,0.0894,3.29),(7,2.0861,0.8718,0.7033,78,0.1017,3.82),
 (8,1.7470,0.4481,0.4704,75,0.1143,3.62),(9,1.1170,0.1188,0.5491,79,0.1747,3.85),
 (10,2.1508,0.6925,0.5498,96,0.9797,4.00)]
# 1800 ANOVA shift: SS phase/pick/interaction, VC shares, grand/var, col sd; forced & offset pick SS for contrast
SS=(0.1623,0.2461,0.5916); VC=(0.1526,0.1891,0.6583); GRAND=0.5423; TOTVAR=0.3638
COL_SD=0.3039; ROW_SD=0.2544; PICK_SS_FORCED=0.8901; PICK_SS_OFFSET=0.9784
POOLED=(300,1.6508,0.8145,3.7635,79,0.5208,0.6024)  # n,med,p10,p90,trades,log_mean,log_sd delta1-10
BASE_FLAT_P10P90=(1.1194,4.0664)  # delta0 observed, for lognormal-implied calibration only
Z90=1.2815515655446004
checks=[]
def chk(name,cond): checks.append((name,bool(cond))); print(f"CHECK {name} {'PASS' if cond else 'FAIL'}")

d=np.array([r[0] for r in SHIFT],float); med=np.array([r[1] for r in SHIFT]); lm=np.array([r[2] for r in SHIFT])
sd=np.array([r[3] for r in SHIFT]); tr=np.array([r[4] for r in SHIFT],float); jac=np.array([r[5] for r in SHIFT]); roll=np.array([r[6] for r in SHIFT])
print("SRC 1800 SHIFT delta0..10 flat0.5% 30seeds/delta; ANOVA 11x30; pooled delta1-10 n=300")
print("PERDELTA delta term_med med_ratio_vs0 log_mean dlog_vs0 geomean log_sd var_within sd_ratio_vs0 implied_p10 implied_p90 trades trades_ret_vs0 att_jaccard roll_fwd_mean")
for i,r in enumerate(SHIFT):
    print(f"PERDELTA {r[0]} {med[i]:.4f} {med[i]/med[0]:.4f} {lm[i]:.4f} {lm[i]-lm[0]:+.4f} {math.exp(lm[i]):.4f} {sd[i]:.4f} {sd[i]**2:.4f} {sd[i]/sd[0]:.4f} {math.exp(lm[i]-Z90*sd[i]):.4f} {math.exp(lm[i]+Z90*sd[i]):.4f} {int(tr[i])} {tr[i]/tr[0]:.4f} {jac[i]:.4f} {roll[i]:.2f}")
print(f"IMPLIED_CALIB delta0 implied_p10={math.exp(lm[0]-Z90*sd[0]):.4f} observed_p10={BASE_FLAT_P10P90[0]:.4f} implied_p90={math.exp(lm[0]+Z90*sd[0]):.4f} observed_p90={BASE_FLAT_P10P90[1]:.4f} note=lognormal-implied,not_observed_for_delta1_10")
for lab,idx in [("delta1_9",slice(1,10)),("delta1_10",slice(1,11)),("delta10",slice(10,11))]:
    print(f"GROUP {lab} log_mean_of_means={lm[idx].mean():.4f} dlog_vs0={lm[idx].mean()-lm[0]:+.4f} term_med_mean={med[idx].mean():.4f} term_med_min={med[idx].min():.4f} term_med_max={med[idx].max():.4f} log_sd_mean={sd[idx].mean():.4f} var_within_mean={(sd[idx]**2).mean():.4f} trades_mean={tr[idx].mean():.2f} trades_ret_mean={(tr[idx]/tr[0]).mean():.4f} jaccard_mean={jac[idx].mean():.4f} jaccard_max={jac[idx].max():.4f}")
print(f"RANGE delta0_10 log_mean_min={lm.min():.4f}@delta{int(d[lm.argmin()])} log_mean_max={lm.max():.4f}@delta{int(d[lm.argmax()])} range={lm.max()-lm.min():.4f} term_med_min={med.min():.4f} term_med_max={med.max():.4f} med_ratio_min={(med/med[0]).min():.4f} log_sd_min={sd.min():.4f}@delta{int(d[sd.argmin()])} log_sd_max={sd.max():.4f}@delta{int(d[sd.argmax()])}")
def rankcorr(a,b):
    ra=np.argsort(np.argsort(a)); rb=np.argsort(np.argsort(b)); return float(np.corrcoef(ra,rb)[0,1])
for name,x in [("jaccard",jac[1:10]),("trades",tr[1:10]),("roll_fwd",roll[1:10]),("log_sd",sd[1:10])]:
    print(f"RANKCORR delta1_9 log_mean_vs_{name} spearman={rankcorr(lm[1:10],x):+.4f} pearson={np.corrcoef(lm[1:10],x)[0,1]:+.4f} n=9 descriptive_only")
print(f"ANOVA SS_phase={SS[0]:.4f} SS_pick={SS[1]:.4f} SS_interaction={SS[2]:.4f} VC_phase={VC[0]:.4f} VC_pick={VC[1]:.4f} VC_interaction={VC[2]:.4f}")
print(f"VARPARTS grand_mean_recomputed={lm.mean():.4f} var_of_delta_means_ddof1={lm.var(ddof=1):.4f} mean_within_var={(sd**2).mean():.4f} total_var_1800={TOTVAR:.4f} within_share_of_total={(sd**2).mean()/TOTVAR:.4f}")
print(f"IDENTITY_PROXY att_jaccard_delta1_9_mean={jac[1:10].mean():.4f} max={jac[1:10].max():.4f} delta10={jac[10]:.4f} trades_ret_delta1_9_mean={(tr[1:10]/tr[0]).mean():.4f} delta10={tr[10]/tr[0]:.4f} stock_level_identity_retention=UNVERIFIED_no_per_trade_list_in_1800_output")
print(f"SEED_RETENTION pick_SS_shift={SS[1]:.4f} pick_SS_forced={PICK_SS_FORCED:.4f} pick_SS_offset={PICK_SS_OFFSET:.4f} ratio_vs_forced={SS[1]/PICK_SS_FORCED:.4f} col_mean_sd={COL_SD:.4f} baseline_log_sd={sd[0]:.4f} col_sd_ratio={COL_SD/sd[0]:.4f} row_mean_sd={ROW_SD:.4f}")
print(f"POOLED1800 delta1_10 n={POOLED[0]} term_med={POOLED[1]:.4f} p10={POOLED[2]:.4f} p90={POOLED[3]:.4f} trades_med={POOLED[4]} log_mean={POOLED[5]:.4f} log_sd={POOLED[6]:.4f} med_ratio_vs0={POOLED[1]/med[0]:.4f}")
chk("ss_sum_1",abs(sum(SS)-1)<1e-9); chk("vc_sum_1",abs(sum(VC)-1)<2e-4)
chk("grand_mean_match",abs(lm.mean()-GRAND)<5e-4); chk("var_delta_means_0.0647",abs(lm.var(ddof=1)-0.0647)<5e-4)
chk("mean_within_var_0.3143",abs((sd**2).mean()-0.3143)<5e-4)
chk("delta10_resync_jaccard_gt_0.9",jac[10]>0.9 and jac[1:10].max()<0.2)
chk("interaction_largest",SS[2]>SS[0] and SS[2]>SS[1])
print(f"TRIALS1805 recomputed_cells=11delta_x30seeds_from_1800 no_new_engine_paths no_threshold_scan prior_cumulative=unverified")
print(f"CHECKS n={len(checks)} fails={sum(not c for _,c in checks)}")
assert all(c for _,c in checks)
