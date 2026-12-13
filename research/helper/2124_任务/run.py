#!/usr/bin/env python3
"""2124 half-weight stop-leg shadow preregistration.
Self-contained: embeds only numbers verified in 2116/2117/2119 reports+outputs,
recomputes identities, frequencies and sample-size arithmetic. No market data,
no threshold scan (trials=1 preregistration), no pass claim.
"""
import math, statistics as st

# ---- verified anchors (2119 output.txt, cost 0.5% unless noted) ----
COMBO = {  # stop_w: term_med, p10, p90, mdd_med, mdd_worst, seg2123, seg2426, wk_t0, wk_tEW
 0.0: dict(term=2.2409,p10=1.9435,p90=2.8729,mdd=-0.1352,mddw=-0.1769,seg=(1.7440,1.3121),yrs=(1.2631,1.1828,1.1942,0.9977,1.3012,0.9764),wkt=2.744,wkew=0.727,over=0.7694),
 0.5: dict(term=2.6265,p10=2.1300,p90=3.1155,mdd=-0.1528,mddw=-0.2123,seg=(1.8022,1.4723),yrs=(1.2631,1.1943,1.1942,1.1012,1.3179,0.9543),wkt=3.028,wkew=1.347,over=0.8724),
 1.0: dict(term=2.9536,p10=2.2480,p90=3.4272,mdd=-0.1859,mddw=-0.2525,seg=(1.8084,1.6556),yrs=(1.2631,1.1945,1.1942,1.2211,1.3531,0.9254),wkt=2.959,wkew=1.857,over=0.9720),
}
COMBO_TERM_COST = {0.0025:(2.6519,3.2045,3.8483),0.005:(2.2409,2.6265,2.9536),0.01:(1.4721,1.6596,1.7996)}  # w=0/0.5/1
UNGATED_TERM, UNGATED_MDD, EQW_TERM = 3.0055, -0.2045, 1.3631
CHECKS_N, WINDOW_DAYS, NWEEKS = 58, 1431, 302
# leg: months CONT/HALVE/STOP/RECOVER, episodes, missed, avoided(censored), stop_days, forgone w0/w05, term w0/w05/w1, mdd w0/w05/w1
LEGS = {
 "62":    dict(months=(26,3,22,7),  ep=7, missed=4, avoided=3, cens=0, stop_days=443, forgone=(1.2832,1.0992), term=(1.6023,1.9366,2.3195), mdd=(-0.3352,-0.3577,-0.4169)),
 "W4":    dict(months=(43,11,3,1),  ep=2, missed=1, avoided=1, cens=1, stop_days=59,  forgone=(1.0439,1.0142), term=(3.2780,3.2989,3.3232), mdd=(-0.3307,-0.3307,-0.3425)),
 "PANIC": dict(months=(34,13,8,3),  ep=4, missed=3, avoided=1, cens=1, stop_days=159, forgone=(1.3398,1.1360), term=(1.6972,2.0017,2.2739), mdd=(-0.1941,-0.2063,-0.3227)),
}
# 2119 EPISODE2119 cost=0.005: (leg, shadow_med, applied_w05, verdict, censored)
EPISODES = [
 ("62",0.9615,0.9852,"AVOIDED",0),("62",1.0212,1.0132,"MISSED",0),("62",1.0244,1.0219,"MISSED",0),
 ("62",1.1351,1.0680,"MISSED",0),("62",0.9870,0.9955,"AVOIDED",0),("62",1.0479,1.0286,"MISSED",0),
 ("62",0.9585,0.9792,"AVOIDED",0),("W4",1.1217,1.0634,"MISSED",0),("W4",0.9170,0.9612,"AVOIDED",1),
 ("PANIC",1.2343,1.1214,"MISSED",0),("PANIC",1.1942,1.0946,"MISSED",0),("PANIC",1.0648,1.0352,"MISSED",0),
 ("PANIC",0.8536,0.9282,"AVOIDED",1),
]
LANDING = {"62":(0.9678,0.8752,0.9371),"W4":(0.7738,0.9483,0.7494),"PANIC":(0.8818,0.8780,0.8050)}  # sel126,sel252,f_act126 @2026-11-30, tier STOP all
REC_SHARE_2119, RET_SHARE_2119 = 0.5749, 0.6540

print("PREREG2124 half_stop_shadow stop_w=0.5 vs full_stop_control stop_w=0.0; discriminant_unchanged; current_rule_unchanged; paper_shadow_only; trials=1 thresholds_scanned=0 formal_pass=0")
print("RULE2124 STOP_if sel126<0.94 or sel252<0.96; HALVE_if sel126<0.98 or sel252<1.0 or f_act126<0.85 w=0.5; CONTINUE w=1; recovery_from_STOP sel126>=0.98 then RECOVER w=0.5_one_month; ONLY_DIFF=STOP_month_weight full=0.0 half=0.5")
print("START first monthly check AFTER 2026-12-14 registration (2027-01 check); 2026-12 landing all-STOP recorded_not_counted (retroactive counting forbidden)")
for leg,(s126,s252,f) in LANDING.items():
    print(f"LANDING2124 {leg} sel126={s126:.4f} sel252={s252:.4f} f_act126={f:.4f} tier=STOP")

# ---- tradeoff identity recomputation ----
rec = (math.log(COMBO[0.5]['term'])-math.log(COMBO[0.0]['term']))/(math.log(COMBO[1.0]['term'])-math.log(COMBO[0.0]['term']))
ret = (COMBO[0.5]['mdd']-COMBO[1.0]['mdd'])/(COMBO[0.0]['mdd']-COMBO[1.0]['mdd'])
print(f"TRADEOFF2124 combo_term w0/w05/w1={COMBO[0.0]['term']:.4f}/{COMBO[0.5]['term']:.4f}/{COMBO[1.0]['term']:.4f} "
      f"mdd={COMBO[0.0]['mdd']:.4f}/{COMBO[0.5]['mdd']:.4f}/{COMBO[1.0]['mdd']:.4f} "
      f"mdd_diff_half_minus_full_pp={(COMBO[0.5]['mdd']-COMBO[0.0]['mdd'])*100:.2f} worst_seed_diff_pp={(COMBO[0.5]['mddw']-COMBO[0.0]['mddw'])*100:.2f} "
      f"recovery_share_recomputed={rec:.4f} (2119={REC_SHARE_2119}) retained_share_recomputed={ret:.4f} (2119={RET_SHARE_2119})")
for c,(a,b,d) in COMBO_TERM_COST.items():
    r=(math.log(b)-math.log(a))/(math.log(d)-math.log(a))
    print(f"COST2124 flat={c} combo_term w0/w05/w1={a:.4f}/{b:.4f}/{d:.4f} recovery_share={r:.4f} ordering_w1>w05>w0={d>b>a}")

# ---- frequency / sample size ----
tot_stop_months = sum(v['months'][2] for v in LEGS.values())
tot_ep = sum(v['ep'] for v in LEGS.values()); tot_missed=sum(v['missed'] for v in LEGS.values())
print(f"FREQ2124 hist_checks={CHECKS_N} stop_leg_months_total={tot_stop_months}/{CHECKS_N*3} episodes_total={tot_ep} missed={tot_missed} avoided={tot_ep-tot_missed}")
for leg,v in LEGS.items():
    print(f"FREQ2124 {leg} months_CONT/HALVE/STOP/RECOVER={v['months']} stop_month_rate={v['months'][2]/CHECKS_N:.4f}/check episodes={v['ep']} ep_rate={v['ep']/CHECKS_N:.4f}/check stop_days={v['stop_days']} forgone_w0/w05={v['forgone'][0]:.4f}/{v['forgone'][1]:.4f}")
# binomial n (2117 formula) applied to episode missed-rate / stop-month share: time required
def n_binom(p,E): return math.ceil(1.96**2*p*(1-p)/E**2)
for E in (0.15,0.10,0.05):
    n=n_binom(0.5,E)
    print(f"SAMPLE2124 binomial_worst_p0.5 E=+-{E:.2f} n_episodes={n} expected_calendar_months_pooled3legs={n/(tot_ep/CHECKS_N):.1f} years={n/(tot_ep/CHECKS_N)/12:.2f} (rate={tot_ep/CHECKS_N:.4f} ep/month pooled, descriptive only)")
for target in (12,24,36):
    print(f"MILESTONE2124 pooled_stop_leg_months={target} expected_calendar_months={target/(tot_stop_months/CHECKS_N):.1f} years={target/(tot_stop_months/CHECKS_N)/12:.2f} (rate={tot_stop_months/CHECKS_N:.4f}/month)")
for leg,v in LEGS.items():
    print(f"MILESTONE2124 {leg} stop_leg_months=12 expected_calendar_months={12/(v['months'][2]/CHECKS_N):.1f} episodes=6 expected_calendar_months={6/(v['ep']/CHECKS_N):.1f}")
# paired episode log-diff half vs full (=log applied_w05, full applied=1.0), historical descriptive
diffs=[math.log(e[2]) for e in EPISODES]
mu,sd,med=st.mean(diffs),st.stdev(diffs),st.median(diffs)
n_power=math.ceil(((1.96+0.8416)*sd/abs(mu))**2) if mu else None
print(f"PAIRED2124 hist_episodes n={len(diffs)} logdiff_half_minus_full mean={mu:.4f} median={med:.4f} sd={sd:.4f} min={min(diffs):.4f} max={max(diffs):.4f} pos_share={sum(d>0 for d in diffs)/len(diffs):.4f}")
print(f"PAIRED2124 naive_power80_alpha05_n_episodes_to_detect_hist_mean={n_power} expected_calendar_months_pooled={n_power/(tot_ep/CHECKS_N):.1f} years={n_power/(tot_ep/CHECKS_N)/12:.2f} CAVEAT hist mean is in-sample/missed-dominated, not a planning effect size; NOT a judgment gate")
shadow=[e[1] for e in EPISODES]
print(f"EPISODE2124 shadow_med_geomean={math.exp(st.mean(math.log(s) for s in shadow)):.4f} missed_share={tot_missed/tot_ep:.4f} censored={sum(e[4] for e in EPISODES)}")

# ---- preregistered gates (operational, labelled) ----
print("GATE2124 integrity_immediate_stop: state_path_half!=full OR weights_differ_outside_STOP OR log_identity_err>1e-9 OR missing_month_check => pause,fix_ledger,no_judgment")
print("GATE2124 execution_2117: half_weight_layer separate stratum; audit_if fill_or_executable_point<0.95; stop_if Wilson95_upper<0.90 at n=30/43/97/385 only; slippage_median>0.15% at >=30 valid legs(buy>=10,sell>=10) downgrade; missing>10% audit >30% no_judgment; 403/429 stop_collect_record")
print("GATE2124 risk_gross_review: month_end half_combo_mdd_minus_full_combo_mdd < -0.05 (5pp, hist median diff -1.76pp worst-seed -3.54pp) OR half_combo_mdd < -0.25 => suspend_half_shadow_pending_new_prereg; operational_tolerance_not_statistical unverified")
print("GATE2124 descriptive_milestones: report_at pooled_stop_leg_months=12/24/36 AND episodes=6/12 (whichever reported, no_early_adoption); adoption_requires new_prereg + split_half_gate + user_decision; return_significance_not_judged")
print("COMPARE2124 same discriminant/state_path/legs/costs(flat0.5 primary,0.25/1 sensitivity)/daily_EW_combo/30seed_median_state; paired per-leg logdiff, forgone, missed(def shadow_factor>1 unchanged), mdd_diff, term_ratio; per-leg descriptive, pooled descriptive, no merged judgment")

checks=[]
def chk(name,cond): checks.append((name,bool(cond))); print(f"CHECK {name} {'PASS' if cond else 'FAIL'}")
chk("months_sum_58_each_leg", all(sum(v['months'])==58 for v in LEGS.values()))
chk("stop_leg_months_33", tot_stop_months==33)
chk("episodes_13_missed_8", tot_ep==13 and tot_missed==8 and len(EPISODES)==13)
chk("missed_def_shadow_gt1", all((e[1]>1)==(e[3]=="MISSED") for e in EPISODES))
chk("recovery_share_matches_2119", abs(rec-REC_SHARE_2119)<5e-4)
chk("retained_share_matches_2119_rounded_inputs", abs(ret-RET_SHARE_2119)<2e-3)  # 0.6529 vs 0.6540: 4dp-rounded mdd inputs
chk("term_ordering_all_costs", all(d>b>a for a,b,d in COMBO_TERM_COST.values()))
chk("mdd_ordering_half_between", COMBO[1.0]['mdd']<COMBO[0.5]['mdd']<COMBO[0.0]['mdd'])
chk("forgone_half_lt_full_all_legs", all(v['forgone'][1]<v['forgone'][0] for v in LEGS.values()))
chk("landing_all_stop", all(s126<0.94 or s252<0.96 for s126,s252,f in LANDING.values()))
chk("binomial_n_43_97_385", (n_binom(.5,.15),n_binom(.5,.10),n_binom(.5,.05))==(43,97,385))
chk("paired_diff_sign_matches_verdict", all((d>0)==(e[3]=="MISSED") for d,e in zip(diffs,EPISODES)))
chk("half_term_between_full_and_nostop", COMBO[0.0]['term']<COMBO[0.5]['term']<COMBO[1.0]['term']<UNGATED_TERM)
print(f"CHECKS {sum(c for _,c in checks)}/{len(checks)} all_pass={all(c for _,c in checks)} thresholds_scanned=0 formal_pass=0")
print("SUM2124 prereg_only current_rule_unchanged half_shadow_vs_full_stop descriptive_milestones_12_24_36_stop_leg_months no_return_judgment no_pass")
