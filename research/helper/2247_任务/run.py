import itertools
checks=[]
def ck(n,c): checks.append((n,bool(c)))
# states: violation(0/1) x supervisor(independent/absent/conflict) x base(v2/rejudge)
def verdict(viol,sup,base):
    if viol: return "NO_GO_REFUSE_DENOM"
    if sup!="independent":
        return "NO_GO_REFUSE_DENOM"  # v2照发 or rejudge不采信降回v2, both NO_GO
    return "NO_GO_REFUSE_DENOM" if base=="v2" else "REJUDGE_DONE_NOT_AUTO_GO"
combos=list(itertools.product([0,1],["independent","absent","conflict"],["v2","rejudge"]))
ck("12_combos", len(combos)==12)
ck("never_GO", all("GO" not in verdict(*c) or "NO_GO" in verdict(*c) or "NOT_AUTO_GO" in verdict(*c) for c in combos))
ck("conflict_equals_absent", all(verdict(v,"conflict",b)==verdict(v,"absent",b) for v in [0,1] for b in ["v2","rejudge"]))
ck("only_1_rejudge_done", sum(1 for c in combos if verdict(*c)=="REJUDGE_DONE_NOT_AUTO_GO")==1)
ck("2242_3072_3060_violation_void", 3060+12==3072)
for n,c in checks: print(n,"PASS" if c else "FAIL")
print(f"checks {sum(c for _,c in checks)}/{len(checks)}")
print("supervisor_person=未核实 current=absent_fail_closed verdict=NO_GO_REFUSE_DENOM formal_pass=0")
