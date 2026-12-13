# 2175 分母限定名入判据矩阵: 2173六行「分母>0/=0」按2171三物逐行重写
# 三物: denom_issued / denom_attempts (2166式6/3) 与 denom_main_filled_verified (2167式0)
# 只判据不下单; GO仅纸面记录/主判计数资格. 纯本地构造干跑, trials=0.
GAPS={"G1":"isST留空","G2":"记录器可达性未核实","G3":"capture_ts_auction未落盘",
"G4":"首分钟bar源未verified","G5":"primary_ledger未定","G6":"未填充计分子/递补未裁定",
"G7":"补账/冲减未实现","G8":"校验器语义盲区/枚举占位"}

def verdict(gaps, reconciler_pass, denom_issued, denom_attempts,
            denom_main_filled_verified, conservation_ok=True):
    """有序首命中唯一结论. 三分母必须限定名传入, 任一None=该物未核实/被拒给."""
    gaps=set(gaps); assert gaps<=set(GAPS), gaps
    triple={"denom_issued":denom_issued,"denom_attempts":denom_attempts,
            "denom_main_filled_verified":denom_main_filled_verified}
    if not conservation_ok:
        return "NO_GO_STOP_BOOKING"                       # 行1 守恒破优先, 三分母取值无关
    missing=[k for k,v in triple.items() if v is None]
    if (not reconciler_pass) or missing:
        return "NO_GO_REFUSE_DENOM"                       # 行2 FAIL或任一限定名分母None
    if min(triple.values())<0 or not (denom_issued>=denom_attempts>=denom_main_filled_verified):
        return "NO_GO_INCONSISTENT_DENOM_TRIPLE"          # 行2b 三物层级破: issued>=attempts>=filled_verified
    if gaps and denom_main_filled_verified>0:
        return "NO_GO_INCONSISTENT"                       # 行3 GAP下filled_verified误计主判(issued/attempts>0本身正常)
    if gaps and denom_main_filled_verified==0:
        return "GO_RECORD_ONLY"                           # 行4 GAP降级只记录, 即使issued=6/attempts=3
    if not gaps and denom_main_filled_verified>0:
        return "GO_PAPER_MAIN"                            # 行5 无GAP+PASS+filled_verified>0才主判计数
    if denom_issued==0 and denom_attempts==0:
        return "GO_PAPER_EMPTY_RECORD"                    # 行6a 三物全0空账
    return "GO_RECORD_ATTEMPTS_ONLY"                      # 行6b filled_verified=0但issued/attempts>0:只记尝试不计filled主判

MATRIX=[
 "1 S8守恒破(三分母无关) -> NO_GO_STOP_BOOKING",
 "2 对账器FAIL/无PASS 或 denom_issued/denom_attempts/denom_main_filled_verified任一=None -> NO_GO_REFUSE_DENOM",
 "2b 非负/层级破 not(denom_issued>=denom_attempts>=denom_main_filled_verified) -> NO_GO_INCONSISTENT_DENOM_TRIPLE",
 "3 GAP触发 且 denom_main_filled_verified>0 -> NO_GO_INCONSISTENT(降级filled误计主判;denom_issued/attempts>0不触发本行)",
 "4 GAP触发 且 denom_main_filled_verified=0 -> GO_RECORD_ONLY(即使denom_issued=6/denom_attempts=3)",
 "5 无GAP+PASS 且 denom_main_filled_verified>0 -> GO_PAPER_MAIN(cum里程碑未达不判停不偷看)",
 "6a 无GAP+PASS 且 denom_main_filled_verified=0 且 denom_issued=denom_attempts=0 -> GO_PAPER_EMPTY_RECORD",
 "6b 无GAP+PASS 且 denom_main_filled_verified=0 且 denom_issued/denom_attempts>0 -> GO_RECORD_ATTEMPTS_ONLY",
]
checks=[]
def ck(name,cond,detail=""):
    checks.append(bool(cond)); print(f"{'PASS' if cond else 'FAIL'} {name} {detail}".rstrip())

print("== 2175判据矩阵(限定名,首命中唯一;裸称分母禁用) ==")
for r in MATRIX: print(r)
print("三物源: 2166 denom_issued=6/denom_attempts=3(filled2的verified未单列=未核实); "
      "2167同分区denom_issued/attempts式=6/3但denom_main_filled_verified=0 (2171)")

print("\n== 132组合重枚举唯一性 ==")
# GAP代表类11(无/单项8/组合B/全8) x 对账2 x 分母三元组档3 x 守恒2 = 132
# 三元组档: None档 / 主判零档(6,3,0)=2167型 / 主判正档(6,3,2)=构造filled_verified>0(非声称2166 verified=2)
gap_cases=[set()]+[{g} for g in GAPS]+[{"G1","G2","G4","G5"},set(GAPS)]
profiles=[(None,None,None),(6,3,0),(6,3,2)]
seen={}; combos=0
for gaps in gap_cases:
 for rp in (True,False):
  for (di,da,df) in profiles:
   for cons in (True,False):
    v=verdict(gaps,rp,di,da,df,cons); combos+=1; seen[v]=seen.get(v,0)+1
print(f"enumerated={combos} profiles={profiles} verdict_counts={seen}")
ck("enum_132_single_verdict", combos==11*2*3*2==132 and sum(seen.values())==132)
ck("enum_counts_66_44_10_10_1_1", seen=={"NO_GO_STOP_BOOKING":66,"NO_GO_REFUSE_DENOM":44,
   "NO_GO_INCONSISTENT":10,"GO_RECORD_ONLY":10,"GO_PAPER_MAIN":1,"GO_RECORD_ATTEMPTS_ONLY":1}, str(seen))
ck("fail_always_no_go", all(verdict(g,False,*p,c).startswith("NO_GO")
   for g in gap_cases for p in profiles for c in (True,False)))
ck("gap_never_full_go", all(verdict(g,True,*p,True)!="GO_PAPER_MAIN"
   for g in gap_cases if g for p in profiles))
ck("gap_filled_pos_inconsistent", all(verdict(g,True,6,3,2,True)=="NO_GO_INCONSISTENT"
   for g in gap_cases if g))
ck("gap_filled_zero_record_despite_issued_attempts_pos",
   all(verdict(g,True,6,3,0,True)=="GO_RECORD_ONLY" for g in gap_cases if g),
   "旧裸读issued>0/attempts>0会误落行3,限定filled_verified=0才行4")

print("\n== 三情形重演(构造,非真实发生) ==")
scen=[
 ("A全就绪构造档",set(),True,(6,3,2),True,"GO_PAPER_MAIN",
  "filled_verified>0为构造假设;2166 filled2的verified未单列未核实,不得冒充源数据"),
 ("B组合B降级",{"G1","G2","G4","G5"},True,(6,3,0),True,"GO_RECORD_ONLY",
  "2167型:issued/attempts式6/3但filled_verified=0,只记录不计主判"),
 ("C对账器FAIL",set(),False,(None,None,None),True,"NO_GO_REFUSE_DENOM",
  "无PASS三物全None,拒绝官方汇总/判停"),
]
for name,gaps,rp,(di,da,df),cons,exp,note in scen:
    v=verdict(gaps,rp,di,da,df,cons)
    print(f"{name}: gaps={sorted(gaps)} pass={rp} denom_issued={di} denom_attempts={da} "
          f"denom_main_filled_verified={df} -> {v} | {note}")
    ck(f"scenario_{name}", v==exp)
ck("three_unique", len({verdict(g,rp,*p,c) for _,g,rp,p,c,_,_ in scen})==3)
# A按源数据重演: 2166只有issued6/attempts3, filled_verified未核实=None -> 拒绝, 旧裸分母=3掩盖此缺口
vA_src=verdict(set(),True,6,3,None,True)
print(f"A源数据版: denom_issued=6 denom_attempts=3 denom_main_filled_verified=None(未核实) -> {vA_src}")
ck("scenario_A_sourced_filled_unverified_refused", vA_src=="NO_GO_REFUSE_DENOM")
ck("partial_none_any_named_refused",
   verdict(set(),True,None,3,2,True)==verdict(set(),True,6,None,2,True)==
   verdict(set(),True,6,3,None,True)=="NO_GO_REFUSE_DENOM")
ck("conservation_priority", verdict(set(),True,6,3,2,False)=="NO_GO_STOP_BOOKING")
ck("empty_triple_zero", verdict(set(),True,0,0,0,True)=="GO_PAPER_EMPTY_RECORD")
ck("attempts_only_no_gap", verdict(set(),True,6,3,0,True)=="GO_RECORD_ATTEMPTS_ONLY")
ck("triple_hierarchy_break_captured",
   verdict(set(),True,3,6,0,True)==verdict(set(),True,6,3,4,True)==
   verdict(set(),True,6,3,-1,True)=="NO_GO_INCONSISTENT_DENOM_TRIPLE",
   "issued<attempts / attempts<filled_verified / 负数 均拒(132枚举外负例)")
ck("no_bare_denom_in_matrix", all("分母>" not in r and "分母=" not in r for r in MATRIX))
print(f"\nSUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")
assert all(checks)
