# 2173 首日go/no-go判据矩阵: 2168执行单+GAP8(2156)+对账器PASS(2164)+分母状态(2166/2167)
# 只判据不下单; GO仅指纸面记录/主判计数资格, 非真钱非过线. 纯本地构造干跑.
GAPS={"G1":"isST留空事前失败(09:25)","G2":"记录器可达性未核实(09:25)","G3":"capture_ts_auction未落盘(09:25)",
"G4":"首分钟bar源未verified(09:31)","G5":"primary_ledger未定(盘后)","G6":"未填充计分子/递补未裁定(盘后)",
"G7":"C1补账/冲减未实现(盘后)","G8":"校验器语义盲区/枚举占位(盘后)"}
STEPS=[f"S{i}" for i in range(1,10)]  # 2168九步 S1备单 S2 G1 S3 G2 S4 G3 S5 G4 S6入账 S7 G5-G8 S8守恒 S9判停位

def verdict(gaps, reconciler_pass, denom_main, conservation_ok=True):
    """有序判据, 首命中即唯一结论. denom_main=None表示对账器无PASS拒绝给分母(2164)."""
    gaps=set(gaps)
    assert gaps<=set(GAPS), gaps
    if not conservation_ok:
        return "NO_GO_STOP_BOOKING"      # 2168 S8守恒破:停入账排查不宣称完成
    if (not reconciler_pass) or denom_main is None:
        return "NO_GO_REFUSE_DENOM"      # 2164:无PASS令牌拒绝给判停分母,缺口显性
    if gaps and denom_main>0:
        return "NO_GO_INCONSISTENT"      # 2167:降级filled误计主判分母,须纠正重对账
    if gaps and denom_main==0:
        return "GO_RECORD_ONLY"          # 2156/2167:降级记录,只记录不计主判不可宣称全就绪
    if not gaps and denom_main>0:
        return "GO_PAPER_MAIN"           # 2166型:分母单计(如issued6/attempts3),cum<30不判停
    return "GO_PAPER_EMPTY_RECORD"       # 无缺口无filled:空账记录,分母0不判停

checks=[]
def ck(name,cond,detail=""):
    checks.append(cond); print(f"{'PASS' if cond else 'FAIL'} {name} {detail}")

print("== 判据矩阵(有序,首命中唯一) ==")
for i,row in enumerate([
 "1 S8守恒破 -> NO_GO_STOP_BOOKING",
 "2 对账器FAIL/无PASS/分母None -> NO_GO_REFUSE_DENOM",
 "3 GAP触发且主判分母>0 -> NO_GO_INCONSISTENT(降级误计)",
 "4 GAP触发且分母=0 -> GO_RECORD_ONLY",
 "5 无GAP且分母>0 -> GO_PAPER_MAIN(cum未达30/43/97/385不判停不偷看)",
 "6 无GAP且分母=0 -> GO_PAPER_EMPTY_RECORD"],1): print(row)
print(f"GAP8={GAPS}\n执行单步={STEPS} (S2-S5对应G1-G4,S7对应G5-G8,S8守恒,S9判停位)")

print("\n== 全组合枚举唯一性 ==")
# GAP代表类: 无/单项每项/组合B/全8 x 对账PASS/FAIL x 分母{None,0,3} x 守恒{T,F}
gap_cases=[set()]+[{g} for g in GAPS]+[{"G1","G2","G4","G5"},set(GAPS)]
seen={}
for gaps in gap_cases:
 for rp in (True,False):
  for denom in (None,0,3):
   for cons in (True,False):
    v=verdict(gaps,rp,denom,cons); seen.setdefault(v,0); seen[v]+=1
print(f"enumerated={sum(seen.values())} verdict_counts={seen}")
ck("enum_all_single_verdict", sum(seen.values())==len(gap_cases)*2*3*2==132)
ck("fail_always_no_go", all(verdict(g,False,d,c).startswith("NO_GO") for g in gap_cases for d in (None,0,3) for c in (True,False)))
ck("gap_never_full_go", all(verdict(g,True,0,True)=="GO_RECORD_ONLY" for g in gap_cases if g))
ck("gap_positive_denom_no_go", all(verdict(g,True,3,True)=="NO_GO_INCONSISTENT" for g in gap_cases if g))

print("\n== 三情形干跑(构造,非真实发生) ==")
scen=[
 ("A全就绪假设", set(), True, 3, True, "GO_PAPER_MAIN",
  "2166型分母单计issued6/attempts3,cum<30;现实GAP8仍在不可宣称全就绪(2168)"),
 ("B组合B降级", {"G1","G2","G4","G5"}, True, 0, True, "GO_RECORD_ONLY",
  "2167:filled2全降级分母0只记录,对账PASS也只记录不计主判"),
 ("C对账器FAIL", set(), False, None, True, "NO_GO_REFUSE_DENOM",
  "2164:无PASS拒绝给分母,即使无GAP也不得官方汇总/判停"),
]
for name,gaps,rp,denom,cons,exp,note in scen:
    v=verdict(gaps,rp,denom,cons); print(f"{name}: gaps={sorted(gaps)} reconciler_pass={rp} denom_main={denom} -> {v} | {note}")
    ck(f"scenario_{name}", v==exp)
ck("three_unique", len({verdict(g,rp,d,c) for _,g,rp,d,c,_,_ in scen})==3)
# 附加负例: 守恒破优先于一切; isST单项(G1)分母0只记录
ck("conservation_priority", verdict(set(),True,3,False)=="NO_GO_STOP_BOOKING")
ck("g1_only_record", verdict({"G1"},True,0,True)=="GO_RECORD_ONLY")
ck("empty_day", verdict(set(),True,0,True)=="GO_PAPER_EMPTY_RECORD")
print(f"\nSUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")
assert all(checks)
