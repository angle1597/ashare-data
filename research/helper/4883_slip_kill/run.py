#!/usr/bin/env python3
"""4883: align critical slippage (4871) with paper slip kill gate >0.15% (4819/4871).
Analytic only, no ledger booking, paper 0/30. formal_pass=0.
Buy-only main: T(s)=T0/(1+s)^N ; critical s*=(T0/1.5)^(1/N)-1
Both-side sensitivity: T=T0*((1-s)/(1+s))^N
"""
import math
GATE=0.0015
cands=[("62爆发日",2.7307,None),("548",1.9259,29),("632",1.5274,26)]
def crit_buy(T,N,target=1.5): return (T/target)**(1/N)-1
def crit_both(T,N,target=1.5):
    r=(target/T)**(1/N); return (1-r)/(1+r)
def term_buy(T,N,s): return T/(1+s)**N
def term_both(T,N,s): return T*((1-s)/(1+s))**N
print(f"kill_gate one-sided slip > {GATE*100:.3f}% (4819: strict >, =0.15% no mark; 4871: median>0.15% downgrade)")
for name,T,N in cands:
    print(f"\n== {name} T0@0.5%cost={T} N={N if N else '未核实/HOLD'}")
    if N:
        cb,ct=crit_buy(T,N),crit_both(T,N)
        print(f"  critical buy-only s*(->1.5)={cb*100:.3f}%/roundtrip  ratio_to_gate={cb/GATE:.3f}")
        print(f"  critical both-side s*(->1.5)={ct*100:.3f}%/leg      ratio_to_gate={ct/GATE:.3f}")
        print(f"  critical buy-only s*(->1.0)={crit_buy(T,N,1.0)*100:.3f}%/roundtrip")
        for s in [0.0007,0.0010,GATE,0.0020,0.0030]:
            print(f"  s={s*100:.3f}% buy_only_T={term_buy(T,N,s):.4f} both_T={term_both(T,N,s):.4f} gate_trigger_median={int(s>GATE)}")
        print(f"  verdict: {'critical<gate: breaks 1.5 BEFORE kill gate triggers' if cb<GATE else 'critical>gate: kill gate triggers before 1.5 breaks'}")
    else:
        for s in [GATE,0.0020,0.0030]:
            ncrit=math.log(T/1.5)/math.log(1+s)
            ncrit_b=math.log(T/1.5)/math.log((1+s)/(1-s))
            print(f"  s={s*100:.3f}% Ncrit_buy(->1.5)={ncrit:.1f} Ncrit_both={ncrit_b:.1f}")
        for N_ in [100,200,300,400]:
            print(f"  illustr N={N_} crit_buy={crit_buy(T,N_)*100:.3f}% crit_both={crit_both(T,N_)*100:.3f}% T@gate_buy={term_buy(T,N_,GATE):.4f}")
        print("  note: record 0.2% one-sided halves already fail (4871); whether 0.15% passes halves 未核实; N unknown so no single critical")
# assertions vs 4871
assert abs(crit_buy(1.5274,26)*100-0.070)<0.001
assert abs(crit_buy(1.9259,29)*100-0.866)<0.001
assert abs(term_buy(1.5274,26,0.003)-1.4130)<0.0005
assert abs(term_buy(1.9259,29,0.003)-1.7657)<0.0005
assert term_buy(1.5274,26,GATE)<1.5<term_buy(1.9259,29,GATE)
print("\npaper_ledger=0/30 booked=0 formal_pass=0")
print("ALL_ASSERTIONS=PASS")
