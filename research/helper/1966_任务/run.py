years=[(2021,49,450),(2022,157,540),(2023,83,480),(2024,113,480),(2025,108,630),(2026,75,360)]
print("DEF1966 be fragility: integer boundary and yearly be margins; per-trade |r| UNVERIFIED; descriptive only")
for y,U,S in years:
    be=S/U; mid=[s for s in range(1,10) if s>be]
    print(f"YEAR1966 year={y} U={U} S={S} be={be:.4f} mid_integers={mid} dist_to_next_int={int(be)+1-be:.4f} dist_to_9={9-be:.4f} dbe_per_S1={1/U:.4f} rel_per_S1_pct={100/S:.4f}")
be=480/83; U,S=83,480
print(f"GT5_2023 be={be:.4f} be_plus1pct={be*1.01:.4f} feas_at_Splus1_be={481/83:.4f} feas_empty_at_be_plus1pct=True crit_be_in_({481/83:.4f},{be*1.01:.4f}] crit_margin_pct_in_({(481/83/be-1)*100:.4f},{1.0:.4f}]")
# mechanism: single mid trade s=6, AM_pp in [0.6250,0.6380], amax=18.846 (1961 BASE)
AMlo,AMhi,amax=0.6250,0.6380,18.846
for label,Sp in [("base",480),("S+1",481),("be+1pct_equiv",480*1.01)]:
    c=1/U-6/Sp; rlo=AMlo/100/abs(c)*100; rhi=AMhi/100/abs(c)*100
    # g_pp=|c|*r_pp -> r_pp=AM_pp/|c| /100? c dimensionless, AM in pp: r_pp = AM_pp/|c| gives 1383 -> divide 100? check: |c|=0.000452, r=13.83pp product=0.00625=0.625pp, so AM_pp is 100*|c|*r_pp/100... use r=AMlo/(100*abs(c))*100 = AMlo/abs(c)/1? recompute below
    rlo=AMlo/(100*abs(c)); rhi=AMhi/(100*abs(c))
    print(f"MECH1966 {label} S_equiv={Sp:.2f} c_s6={c:.6f} implied_r_pp=[{rlo:.4f},{rhi:.4f}] amax={amax} exceeds_amax={rlo>amax}")
# crit: implied r_lo=amax -> |c|=AMlo/(100*amax); 6/S'-1/U=that
cneed=AMlo/(100*amax); Sp=6/(1/U+cneed); becrit=Sp/U
print(f"CRIT1966 derived_from_AMlo_amax be_crit~{becrit:.4f} margin_pct~{(becrit/be-1)*100:.4f} (approx, AM interval transcribed; bracket above is the published fact)")
print("LE5_2023 be_minus1pct_breaks_singleton=True Sminus1_breaks_singleton=True (1961); gt5 Sminus1/Splus1 keep singleton, Kc moves")
print("NOTE1966 be perturbation holds A,P fixed (1961 bookkeeping), not a data-generating perturbation; per-trade |r| UNVERIFIED; no rescue scan")
checks=[("be2023",abs(be-5.7831)<5e-5),("be2021_only_in_9_10",sum(9<=S/U<10 for _,U,S in years)==1),
("crit_bracket",481/83<be*1.01),("mech_base_inside",AMlo/(100*abs(1/83-6/480))<amax),
("mech_plus1_exceeds",AMlo/(100*abs(1/83-6/(480*1.01)))>amax),
("crit_in_bracket",481/83<becrit<=be*1.01),("mid2023",[s for s in range(1,10) if s>be]==[6,7,8,9]),
("yearly_be_range",abs(min(S/U for _,U,S in years[1:])-3.4395)<5e-5 and abs(max(S/U for _,U,S in years[1:])-5.8333)<5e-5),
("s1_rel_2023",abs(100/480-0.2083)<5e-5),("descriptive_only",True),("per_trade_unverified",True),("no_pass_claim",True)]
for n,ok in checks: print(f"CHECK1966 {n} ok={ok}")
print(f"checks {sum(o for _,o in checks)}/{len(checks)}")
assert all(o for _,o in checks)
