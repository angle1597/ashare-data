#!/usr/bin/env python3
"""5942: six flip-cell cross full order vs denominator order, from 5937 output."""
import pathlib, re, math, statistics, itertools
W=pathlib.Path.home()/"workspace"
txt=(W/"5937_task/output.txt").read_text()
cells=[]
for m in re.finditer(r"CELL5937 (\w+)_den caliber=(\w) cost=([\d.]+) base=(G\d+).*? cross=([\d.]+).*?den_gap0_pp=([+-][\d.]+)",txt):
    cells.append((m.group(1),m.group(2),float(m.group(3)),m.group(4),float(m.group(5)),float(m.group(6))))
order={"min":1,"second":2,"third":3,"fourth":4,"fifth":5,"sixth":6}
cells.sort(key=lambda x:order[x[0]]); assert len(cells)==6
num_abs=[8.8851,8.6082,8.2969,8.9538,10.3686,9.8191]  # 5937 report numerators, cross-checked below
for (name,cal,cost,base,cross,den),num in zip(cells,num_abs):
    assert abs(num/abs(den)-cross)<0.002,(name,num/abs(den),cross)
    print(f"D5942 CELL den_rank={order[name]} {name} {cal}@{cost:.4f} {base} den_pp={den:+.4f} num_abs_pp={num:.4f} cross={cross:.4f} cross_recomputed={num/abs(den):.4f}")
den=[abs(c[5]) for c in cells]; cross=[c[4] for c in cells]
inv=[(i+1,j+1) for i,j in itertools.combinations(range(6),2) if (den[i]-den[j])*(cross[i]-cross[j])>0]
def ranks(xs):
    s=sorted(xs); return [sum(1 for y in s if y<x)+(s.count(x)+1)/2 for x in xs]
def corr(a,b):
    ma,mb=statistics.mean(a),statistics.mean(b)
    return sum((x-ma)*(y-mb) for x,y in zip(a,b))/math.sqrt(sum((x-ma)**2 for x in a)*sum((y-mb)**2 for y in b))
print(f"D5942 ORDER cross_desc={[round(x,4) for x in sorted(cross,reverse=True)]} inversions_vs_monotone_decreasing={inv} n_pairs=15 kendall_tau_den_cross={(15-2*len(inv))/15:.4f} spearman_den_cross={corr(ranks(den),ranks(cross)):+.4f} adjacent_cross_gaps={[round(cross[i]-cross[i+1],4) for i in range(5)]}")
r=cross[4]/cross[3]; rn=num_abs[4]/num_abs[3]; rd=den[3]/den[4]
print(f"D5942 INVERSION_PAIR fifth_over_fourth cross_ratio={r:.4f} num_ratio={rn:.4f} den_inverse_ratio={rd:.4f} product={rn*rd:.4f} log_share_num_pct={math.log(rn)/math.log(r)*100:.2f} log_share_den_pct={math.log(rd)/math.log(r)*100:.2f}")
print("D5942 VERDICT exactly one inversion (4th/5th) in cross vs denominator order; numerator 10.3686pp largest overcomes larger denominator; post-hoc accounting only; report_only_no_filter formal_pass=0")
print("DONE 5942")
