"""1810 delta resync mechanics: descriptive recomputation from 1805/1800 per-delta rows.
No engine rerun, no holding-period change, no threshold scan, no passing verdict.
Mechanism (1800 run.py design): baseline attempt t, entry t, exit t+10 (delayed past
limit-down/suspension), next attempt = first candidate day >= exit (occupied: no new
open), so attempt interval = 10 + w, w = wait for next candidate day. Shifted comb:
attempt t+delta rolled forward to next candidate day, deduped; attempt during hold
(busy_until=entry+10) skipped. delta=20 was NOT run: only bounds/formulas, labelled
expectation/unverified. Source rows transcribed from 1805 output.txt (=1800 SHIFT)."""
import math
import numpy as np

# delta, term_med, log_mean, log_sd, trades_med, att_jaccard_vs0_med, roll_fwd_mean (flat0.5%, 30 seeds)
SHIFT = [
 (0,2.3442,0.7576,0.5778,98,1.0000,0.00),(1,1.8563,0.6590,0.6214,84,0.0370,1.73),
 (2,1.9587,0.7318,0.5601,81,0.0426,1.77),(3,1.5135,0.3054,0.6049,81,0.0484,2.21),
 (4,1.0413,0.1469,0.4297,79,0.0541,2.45),(5,1.8254,0.6827,0.4892,77,0.0773,3.18),
 (6,1.6717,0.5506,0.5607,78,0.0894,3.29),(7,2.0861,0.8718,0.7033,78,0.1017,3.82),
 (8,1.7470,0.4481,0.4704,75,0.1143,3.62),(9,1.1170,0.1188,0.5491,79,0.1747,3.85),
 (10,2.1508,0.6925,0.5498,96,0.9797,4.00)]
HOLD=10; WINDOW_DAYS=1431; CAND_DAYS=736  # 1800/1805 funnel: 1431 days -> 736 candidate days
checks=[]
def chk(name,cond): checks.append((name,bool(cond))); print(f"CHECK {name} {'PASS' if cond else 'FAIL'}")

d=np.array([r[0] for r in SHIFT],float); med=np.array([r[1] for r in SHIFT]); lm=np.array([r[2] for r in SHIFT])
sd=np.array([r[3] for r in SHIFT]); tr=np.array([r[4] for r in SHIFT],float); jac=np.array([r[5] for r in SHIFT]); roll=np.array([r[6] for r in SHIFT])
print("SRC 1805/1800 SHIFT delta0..10 flat0.5% 30seeds/delta; delta20 NOT run (expectation only)")
print("PERDELTA delta phase_residue_mod10 term_med med_ratio_vs0 log_mean trades trades_ret att_jaccard roll_fwd_mean per_trade_log_mean")
for i,r in enumerate(SHIFT):
    print(f"PERDELTA {r[0]} {r[0]%HOLD} {med[i]:.4f} {med[i]/med[0]:.4f} {lm[i]:.4f} {int(tr[i])} {tr[i]/tr[0]:.4f} {jac[i]:.4f} {roll[i]:.2f} {lm[i]/tr[i]:.5f}")
# comb period: interval = HOLD + w; delta=10 roll_fwd estimates mean w (t+10 rolls to next tooth t+10+w)
w_mean=roll[10]; interval_mean=HOLD+w_mean
print(f"COMB hold={HOLD} interval_formula=10+w w_mean_from_delta10_roll={w_mean:.2f} interval_mean_implied={interval_mean:.2f} window_over_trades0={WINDOW_DAYS/tr[0]:.2f} note=window/trades includes pre-first-candidate span,only_order_check")
print(f"SNAP delta10 t+10<=next_tooth_t+10+w gap_pool_empty_by_construction roll_snaps_to_next_tooth jaccard={jac[10]:.4f} trades_ret={tr[10]/tr[0]:.4f} term_med={med[10]:.4f} med_ratio_vs0={med[10]/med[0]:.4f} dlog_vs0={lm[10]-lm[0]:+.4f}")
for lab,idx in [("delta1_9",slice(1,10)),("delta10",slice(10,11))]:
    print(f"GROUP {lab} log_mean_of_means={lm[idx].mean():.4f} term_med_mean={med[idx].mean():.4f} trades_mean={tr[idx].mean():.2f} trades_ret_mean={(tr[idx]/tr[0]).mean():.4f} jaccard_mean={jac[idx].mean():.4f} jaccard_max={jac[idx].max():.4f} roll_mean={roll[idx].mean():.2f} per_trade_log={lm[idx].mean()/tr[idx].mean():.5f}")
print(f"MISPHASE delta1_9 jaccard_monotone_increasing={bool(np.all(np.diff(jac[1:11])>0))} jaccard_delta9={jac[9]:.4f} jump_delta9_to_10={jac[10]-jac[9]:.4f} trades_jump_delta9_to_10={int(tr[10]-tr[9])} note=delta9_partial_snap_when_pool_empty_until_next_tooth")
# ideal boundary-only loss if shift by m teeth lost exactly m teeth and nothing else (n=98 baseline trades med as tooth proxy)
n=tr[0]
for m in (1,2):
    print(f"BOUNDARY_IDEAL m={m} delta={10*m} teeth_lost={m} jaccard_ideal={(n-m)/n:.4f} trades_ideal={int(n-m)}" + (f" observed_jaccard={jac[10]:.4f} jaccard_shortfall_vs_ideal={jac[10]-(n-m)/n:+.4f} observed_trades={int(tr[10])} trades_shortfall_vs_ideal={int(tr[10]-(n-m))}" if m==1 else " observed=NOT_RUN"))
# delta=20 snap condition: t+20 vs second next tooth t+20+w1+w2; empty-pool guarantee only from t1+10=t+20+w1,
# so snap to t2 requires no candidate day in [t+20, t+20+w1). Illustrative bound under independence (unverified).
p_cand=CAND_DAYS/WINDOW_DAYS
print(f"DELTA20_EXPECTATION status=NOT_RUN_unverified nominal_phase_residue={20%HOLD} snap_requires=no_candidate_in_[t+20,t+20+w1) w1_mean={w_mean:.2f} cand_day_density={p_cand:.4f} illustrative_P_no_cand_at_mean_w_indep={(1-p_cand)**w_mean:.4f} note=Jensen_lower_bound_under_independence_only,candidate_clustering_unverified")
print(f"DELTA20_EXPECTATION jaccard_direction=well_below_delta10_{jac[10]:.4f}_toward_delta1_9_mean_{jac[1:10].mean():.4f} trades_direction=le_delta10_{int(tr[10])}_busy_skip_from_roll_compression log_terminal_direction=le_delta10_{lm[10]:.4f}_regress_toward_delta1_9_mean_{lm[1:10].mean():.4f} point_values=NOT_GIVEN_unverified")
# conditional arithmetic only: if k extra trades lost vs delta10 at delta10 per-trade log mean, log terminal shifts by -k*per_trade
pt10=lm[10]/tr[10]
for k in (1,2,5,10,17):
    print(f"CONDITIONAL extra_trades_lost_vs_delta10={k} dlog_at_delta10_per_trade={-k*pt10:+.4f} terminal_factor={math.exp(-k*pt10):.4f} note=arithmetic_under_constant_per_trade_assumption_not_a_forecast")
print(f"REGRESSION_CONTEXT delta1_9_log_mean_sd_ddof1={lm[1:10].std(ddof=1):.4f} delta10_minus_delta1_9_mean={lm[10]-lm[1:10].mean():+.4f} ratio_to_sd={(lm[10]-lm[1:10].mean())/lm[1:10].std(ddof=1):.4f} delta7_log_mean={lm[7]:.4f} note=single_delta10_realisation_cannot_separate_date_identity_edge_from_redraw_luck")
chk("delta10_jaccard_0.9797",abs(jac[10]-0.9797)<1e-9)
chk("delta10_trades_ret_0.9796",abs(tr[10]/tr[0]-0.9796)<5e-4)
chk("delta10_med_ratio_0.9175",abs(med[10]/med[0]-0.9175)<5e-4)
chk("delta1_9_jaccard_mean_0.0822",abs(jac[1:10].mean()-0.0822)<5e-4)
chk("jaccard_monotone_delta1_10",bool(np.all(np.diff(jac[1:11])>0)))
chk("interval_mean_14_from_roll10",abs(interval_mean-14.00)<1e-9)
chk("boundary_ideal_m1_jaccard_0.9898",abs((n-1)/n-0.9898)<5e-4)
chk("delta20_not_in_source",20 not in [r[0] for r in SHIFT])
print("TRIALS1810 recomputed_cells=11delta_x30seeds_from_1805 delta20_formulas_only no_new_engine_paths no_holding_change no_threshold_scan prior_cumulative=unverified")
print(f"CHECKS n={len(checks)} fails={sum(not c for _,c in checks)}")
assert all(c for _,c in checks)
