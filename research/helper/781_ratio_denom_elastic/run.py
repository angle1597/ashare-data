# 781 denominator reciprocal nonlinearity / elasticity (descriptive, frozen 756 shares)
# ratio = bench/net ; shares in percent units (pp steps)
cases = {
 "top2_ev":   dict(bench=94.6, net=3.4),
 "top2_day":  dict(bench=90.2, net=13.0),
 "three_ev":  dict(bench=92.1, net=2.6),
 "three_day": dict(bench=88.8, net=23.5),
}
for name,c in cases.items():
    b,n=c["bench"],c["net"]; r=b/n
    print(f"CASE781 {name} bench={b:.1f}% net={n:.1f}% ratio={r:.4f}x dln_per_pp_net={-100/n:.2f}%/pp dln_per_pp_bench={100/b:.2f}%/pp sens_ratio={r:.2f}x")
    for d in (0.1,0.5):
        up = n/(n+d)-1; dn = n/(n-d)-1; lin=d/n
        bup=d/b
        print(f"STEP781 {name} d={d}pp net+{d}: {up*100:+.3f}% net-{d}: {dn*100:+.3f}% linear_pm={lin*100:.3f}% asym_|dn/up|={abs(dn/up):.3f} bench_pm{d}pp: +/-{bup*100:.3f}% (linear, symmetric)")
# amplification across weighting: sensitivity scales as 1/net
for a,b_ in [("top2_ev","top2_day"),("three_ev","three_day")]:
    na,nb=cases[a]["net"],cases[b_]["net"]
    print(f"AMP781 {a}_vs_{b_} sens_amp={nb/na:.4f}x (=denominator factor 756) net {na}->{nb}")
print("ELAST781 log-log elasticity: dln ratio/dln net = -1, /dln bench = +1 (equal magnitude); pp-sensitivity differs by 1/share, hence small-denominator amplification is a pp-unit effect")
print("NOTE781 descriptive only; frozen 756 shares, ex-post top2/3wk, df_distinct=2, no significance; mechanism unverified; paper only")
print("DONE781")
