"""1978: margin fragility of 1973 borderline case (single-sample flips). Description only.
Baseline = 1973 synthetic drill '数学性必然' exact-threshold case. Thresholds frozen, not scanned."""
import math
Z=1.959963984540054
def wilson_lb(k,n):
    if n==0: return 0.0
    p=k/n; d=1+Z*Z/n
    return (p+Z*Z/(2*n)-Z*math.sqrt(p*(1-p)/n+Z*Z/(4*n*n)))/d
# baseline counts from 1973 report/output: dedup20 docs10 weeks4 shares .30/.50 -> max_doc=6,max_week=10
B=dict(g0=True,dedup=20,docs=10,weeks=4,max_doc=6,max_week=10,
       adj_k=14,adj_n=15,probe_n=100,probe_false=0,sem_k=14,sem_n=15,bd_ok=20,bd_n=20)
def gates(s):
    return {
     'G0': s['g0'],
     'G1': s['dedup']>=20 and s['docs']>=10 and s['weeks']>=4,
     'G2': s['max_doc']/s['dedup']<=0.30 and s['max_week']/s['dedup']<=0.50,
     'G3': s['adj_n']>=15 and s['adj_k']/s['adj_n']>=0.90 and wilson_lb(s['adj_k'],s['adj_n'])>=0.70,
     'G4': s['probe_n']>=100 and s['probe_false']==0,
     'G5': s['sem_n']>=15 and s['sem_k']/s['sem_n']>=0.90,
     'G6': s['bd_n']>=20 and s['bd_ok']==s['bd_n'],
    }
def verdict(s):
    g=gates(s); return all(g.values()), [k for k,v in g.items() if not v]
def pert(**kw):
    s=dict(B); s.update(kw); return s
# (label, state) single-sample perturbations; coupled counts updated where the same sample moves them
P=[
 ("基线", B),
 ("G1 删1登记(dedup19,份额分母同步)", pert(dedup=19)),  # shares recomputed on 19: 6/19,10/19
 ("G1 删唯一文档登记(docs9,dedup19)", pert(dedup=19,docs=9)),
 ("G1 删唯一周登记(weeks3,dedup19)", pert(dedup=19,weeks=3)),
 ("G2 增1登记入最大文档+最大周(7/21,11/21)", pert(dedup=21,max_doc=7,max_week=11)),
 ("G2 增1登记入最大文档非最大周(7/21,10/21)", pert(dedup=21,max_doc=7)),
 ("G2 增1登记入非最大文档最大周(6/21,11/21)", pert(dedup=21,max_week=11)),
 ("G2 增1登记入非最大文档非最大周(6/21,10/21)", pert(dedup=21)),
 ("G2 删1最大文档登记(5/19,dedup19)", pert(dedup=19,max_doc=5)),
 ("G2 删1最大周登记(9/19,dedup19)", pert(dedup=19,max_week=9)),
 ("G3 裁定翻转1条D->非D(13/15)", pert(adj_k=13)),
 ("G3 增1非D裁定(14/16)", pert(adj_n=16)),
 ("G3 增1 D裁定(15/16)", pert(adj_k=15,adj_n=16)),
 ("G3 删1 D裁定(13/14)", pert(adj_k=13,adj_n=14)),
 ("G3 删1非D裁定(14/14)", pert(adj_n=14)),
 ("G4 诚实探针出现1误拦(1/100)", pert(probe_false=1)),
 ("G4 探针少1处(0/99)", pert(probe_n=99)),
 ("G4 探针增1处无误拦(0/101)", pert(probe_n=101)),
 ("G5 语义翻转1条等价->不等价(13/15)", pert(sem_k=13)),
 ("G5 增1不等价(14/16)", pert(sem_n=16)),
 ("G5 删1等价(13/14)", pert(sem_k=13,sem_n=14)),
 ("G5 删1不等价(14/14)", pert(sem_n=14)),
 ("G6 边界演练翻转1项不过(19/20)", pert(bd_ok=19)),
 ("G6 边界演练少1项(19/19)", pert(bd_ok=19,bd_n=19)),
 ("G0 1条登记来源/冻结不合规(布尔翻转)", pert(g0=False)),
]
print("BASE1978 dedup=20 docs=10 weeks=4 max_doc=6/20=%.4f max_week=10/20=%.4f adj=14/15 prec=%.4f wilson_lb95=%.4f margin=%.4f honest=0/100 sem=14/15=%.4f boundary=20/20"
      %(6/20,10/20,14/15,wilson_lb(14,15),wilson_lb(14,15)-0.70,14/15))
print("CONTRAST1978 1973另一例 adj=18/20 prec=%.4f wilson_lb95=%.4f margin=%.4f (比例达标但下界差一线)"
      %(18/20,wilson_lb(18,20),wilson_lb(18,20)-0.70))
flips=0
for label,s in P:
    ok,failed=verdict(s)
    if label!="基线" and not ok: flips+=1
    print("PERT1978 %-42s doc_share=%.4f week_share=%.4f adj=%d/%d prec=%.4f wilson=%.4f sem=%.4f AND=%s failed=%s"
          %(label,s['max_doc']/s['dedup'],s['max_week']/s['dedup'],s['adj_k'],s['adj_n'],
            s['adj_k']/s['adj_n'],wilson_lb(s['adj_k'],s['adj_n']),s['sem_k']/s['sem_n'],
            "PASS" if ok else "FAIL", ",".join(failed) if failed else "none"))
print("SUM1978 perturbations=%d and_flip_to_fail=%d and_stay_pass=%d (基线不计入扰动数)"%(len(P)-1,flips,(len(P)-1)-flips))
checks=[]
checks.append(("wilson_14_15_eq_0.7018", round(wilson_lb(14,15),4)==0.7018))
checks.append(("wilson_18_20_eq_0.6990", round(wilson_lb(18,20),4)==0.6990))
checks.append(("shares_exact_threshold", 6/20==0.30 and 10/20==0.50))
checks.append(("baseline_and_pass", verdict(B)[0]))
checks.append(("remove_one_reg_fails_G1_G2_chain", verdict(pert(dedup=19))[1]==['G1','G2']))
checks.append(("add_outside_max_buckets_stays_pass", verdict(pert(dedup=21))[0]))
checks.append(("adj_flip_fails_G3", 'G3' in verdict(pert(adj_k=13))[1]))
checks.append(("honest_one_false_fails_G4", 'G4' in verdict(pert(probe_false=1))[1]))
checks.append(("sem_flip_fails_G5", 'G5' in verdict(pert(sem_k=13))[1]))
checks.append(("boundary_flip_fails_G6", 'G6' in verdict(pert(bd_ok=19))[1]))
for name,ok in checks: print("CHECK1978 %s ok=%s"%(name,ok))
print("NOTE1978 description only; thresholds frozen not scanned; no split-half change; formal_pass=0; real registration/adjudication UNVERIFIED")
print("checks %d/%d"%(sum(ok for _,ok in checks),len(checks)))
