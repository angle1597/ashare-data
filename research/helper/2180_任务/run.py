# 2180 UNVERIFIED原样值隔离审计: 2174选B后terminal/leg原样值与三限定分母隔离负测试干跑
# 规则(2174 B): terminal/leg原样保留+标UNVERIFIED, 不归一化/不进分母/不进判定/不作填充证据
# 分母(2171/2175): 仅denom_issued/denom_attempts/denom_main_filled_verified限定名三元组, 裸称禁用
# 记录(2178): 恰身份5字段; 判定(2175): 只认S8/对账/GAP/三元组, 原样值不得入参
PROBE5={"signal_id","date","code","leg","terminal"}
DENOM_OK={"denom_issued","denom_attempts","denom_main_filled_verified"}
checks=[]
def ck(name,cond,detail=""):
    checks.append(bool(cond)); print(("PASS " if cond else "FAIL ")+name+(" "+detail if detail else ""))

def store(row,ledger_leg=None):
    """隔离存储层: 只验存在性与账标签一致, 原样值逐字保留, 不改大小写/类型/拼写."""
    if set(row)!=PROBE5: return ("REJECT_EXTRA_OR_MISSING_FIELD",None)
    if not str(row["terminal"]).strip() or not str(row["leg"]).strip(): return ("REJECT_MISSING",None)
    if ledger_leg is not None and row["leg"]!=ledger_leg: return ("REJECT_LEG_MISMATCH",None)
    return ("RECORDABLE_EXISTENCE_ONLY+UNVERIFIED_VALUE",dict(row))  # 原样拷贝, 无任何变换

def transform(value,op):
    """一切归一化/同义映射请求一律封堵, 返回原样值(映射本身未核实,2174)."""
    return ("BLOCKED_NO_NORMALISE:"+op,value)

def derive_denom(rows,target):
    """由UNVERIFIED原样行推导任一限定分母一律封堵: 分母只能来自已核实单列计数,不得数terminal/leg."""
    return ("BLOCKED_UNVERIFIED_INTO_DENOM:"+target,None)

def report_denom(d):
    if set(d)-DENOM_OK: return "REJECT_BARE_OR_UNKNOWN_DENOM"
    if set(d)!=DENOM_OK: return "REJECT_INCOMPLETE_DENOM_SET"
    if any(v is None for v in d.values()): return "REJECT_NONE_DENOM"
    if not (d["denom_issued"]>=d["denom_attempts"]>=d["denom_main_filled_verified"]>=0):
        return "REJECT_DENOM_HIERARCHY"
    return "OK_QUALIFIED_TRIPLE"

def judge(s8_broken,reconciler_pass,gaps,triple,**unverified):
    """2175有序判据: 原样terminal/leg/count等未核实入参出现即拒, 不得进判定."""
    if unverified: return "REJECT_UNVERIFIED_INTO_JUDGMENT:"+",".join(sorted(unverified))
    if report_denom(triple)!="OK_QUALIFIED_TRIPLE":
        # None三元组走2175行2; 其余非法限定名/层级同样拒绝官方判定
        if set(triple)==DENOM_OK and any(v is None for v in triple.values()):
            return "NO_GO_REFUSE_DENOM" if not s8_broken else "NO_GO_STOP_BOOKING"
        return "REJECT_"+report_denom(triple)
    m=triple["denom_main_filled_verified"]
    if s8_broken: return "NO_GO_STOP_BOOKING"
    if not reconciler_pass: return "NO_GO_REFUSE_DENOM"
    if gaps and m>0: return "NO_GO_INCONSISTENT"
    if gaps and m==0: return "GO_RECORD_ONLY"
    if not gaps and m>0: return "GO_PAPER_MAIN"
    if triple["denom_issued"]==0 and triple["denom_attempts"]==0: return "GO_PAPER_EMPTY_RECORD"
    return "GO_RECORD_ATTEMPTS_ONLY"

def group_exact(rows,key,normalise=False):
    """逐腿/逐值分组只许逐字键; 大小写折叠/同义合并封堵."""
    if normalise: return ("BLOCKED_NO_NORMALISE:groupby_"+key,None)
    out={}
    for r in rows: out[r[key]]=out.get(r[key],0)+1
    return ("OK_EXACT_GROUP",out)

def render(stored):
    """报表层必须原样值+UNVERIFIED标记同出, 不得以规范名替代."""
    return f"leg={stored['leg']!r} terminal={stored['terminal']!r} UNVERIFIED"

print("RULE 2174B verbatim+UNVERIFIED: no_normalise/no_denom/no_judgment/no_filled_evidence")
print("RULE denom qualified triple only: denom_issued/denom_attempts/denom_main_filled_verified; bare denom banned")
print("RULE judge inputs only: s8/reconciler/gaps/qualified_triple (2175); terminal/leg never inputs")

# 正控: 原样值逐字保留(含大小写/bool类型/未知串), 互异拼写不合并
rows=[{"signal_id":f"S{i}","date":"2026-12-14","code":"000001","leg":leg,"terminal":t}
      for i,(leg,t) in enumerate([("FORMAL","FILLED"),("formal","precheck_fail"),
        ("正式09:32","filled_downgraded"),("PANIC","zero_day"),("panic","WHATEVER"),("FORMAL0932",True)])]
stored=[]
for r in rows:
    st,v=store(r,ledger_leg=r["leg"]); stored.append(v)
ck("pos_verbatim_preserved",all(s["terminal"]==r["terminal"] and s["leg"]==r["leg"]
   and type(s["terminal"]) is type(r["terminal"]) for s,r in zip(stored,rows)),
   "大小写/中文标签/bool True/WHATEVER逐字原样")
ck("pos_distinct_not_merged",len({repr(s['terminal']) for s in stored})==6
   and len({s['leg'] for s in stored})==6,"6组拼写保持互异,不折叠")
ck("pos_render_verbatim_flag","terminal='precheck_fail'" in render(stored[1])
   and render(stored[1]).endswith("UNVERIFIED"),"报表原样+UNVERIFIED同出")

# 污染路径1: 归一化大小写/空白/类型
for name,val,op in [("case_upper","precheck_fail","upper"),("case_lower","FILLED","lower"),
                    ("strip_space"," FILLED ","strip"),("bool_to_filled",True,"bool->FILLED"),
                    ("bool_to_int_count",True,"bool->1")]:
    st,v=transform(val,op)
    ck("block_norm_"+name,st.startswith("BLOCKED_NO_NORMALISE") and v==val and type(v) is type(val),f"{val!r}不变")
# 污染路径2: 同义映射(terminal与leg)
for name,val,op in [("syn_pre_fail","pre_fail","pre_fail->PRECHECK_FAIL"),
                    ("syn_downgraded_filled","filled_downgraded","filled_downgraded->FILLED"),
                    ("syn_zero_day","zero_day","zero_day->NOT_ISSUED"),
                    ("syn_formal_leg","正式09:32","正式09:32->FORMAL"),
                    ("syn_panic_leg","panic","panic->PANIC"),
                    ("syn_whatever_legal","WHATEVER","WHATEVER->合法枚举")]:
    st,v=transform(val,op)
    ck("block_"+name,st.startswith("BLOCKED_NO_NORMALISE") and v==val,"映射未核实,封堵")
# 污染路径3: 进分母(数原样行推导三限定分母/降级计入/未知计入)
for target in ["denom_issued","denom_attempts","denom_main_filled_verified"]:
    st,v=derive_denom(stored,target)
    ck("block_into_"+target,st.startswith("BLOCKED_UNVERIFIED_INTO_DENOM") and v is None,
       "不得数terminal/leg生成分母,结果None非0")
ck("block_downgraded_as_verified",derive_denom([stored[2]],"denom_main_filled_verified")[1] is None,
   "filled_downgraded不得计入filled_verified(2171)")
# 污染路径4: 裸分母/代入/x4
ck("block_bare_denom_cn",report_denom({"判停分母":6}).startswith("REJECT_BARE"))
ck("block_bare_denom_main",report_denom({"主判分母":0}).startswith("REJECT_BARE"))
ck("block_bare_denom_en",report_denom({"denom":3}).startswith("REJECT_BARE"))
ck("block_attempts_substitute_main",report_denom({"denom_attempts":3})=="REJECT_INCOMPLETE_DENOM_SET",
   "attempts=3不得冒充主判(2175 A源数据版教训)")
ck("block_issued_substitute_main",report_denom({"denom_issued":6})=="REJECT_INCOMPLETE_DENOM_SET")
ck("block_x4_hierarchy_or_incomplete",report_denom({"denom_issued":24,"denom_attempts":12,
   "denom_main_filled_verified":24})=="REJECT_DENOM_HIERARCHY","x4污染值24/12/24层级破拒")
ck("pos_qualified_triple",report_denom({"denom_issued":6,"denom_attempts":3,
   "denom_main_filled_verified":0})=="OK_QUALIFIED_TRIPLE","2166式6/3与2167式0并列(2171)")
# 污染路径5: 进判定(terminal/leg/count作判据入参)
triple0={"denom_issued":6,"denom_attempts":3,"denom_main_filled_verified":0}
ck("block_terminal_into_judgment",judge(False,True,["G1"],triple0,terminal="FILLED")
   .startswith("REJECT_UNVERIFIED_INTO_JUDGMENT"),"FILLED不得触发GO_PAPER_MAIN")
ck("block_leg_into_judgment",judge(False,True,[],triple0,leg="FORMAL")
   .startswith("REJECT_UNVERIFIED_INTO_JUDGMENT"))
ck("block_counted_into_judgment",judge(False,True,[],triple0,counted=1,main_counted=True)
   .startswith("REJECT_UNVERIFIED_INTO_JUDGMENT"),"counted/main_counted走私拒")
ck("pos_judge_ignores_rows_gap_record_only",judge(False,True,["G1","G2","G4","G5"],triple0)=="GO_RECORD_ONLY",
   "行中有FILLED亦不改判:只认三元组filled_verified=0")
ck("pos_judge_none_refused",judge(False,True,[],{"denom_issued":6,"denom_attempts":3,
   "denom_main_filled_verified":None})=="NO_GO_REFUSE_DENOM","verified未核实=None拒绝,不以attempts代入")
# 污染路径6: 额外字段走私升级/分组折叠/闭集误拒
ck("block_extra_verified_field",store({**rows[0],"verified":True})[0]=="REJECT_EXTRA_OR_MISSING_FIELD")
ck("block_extra_counted_field",store({**rows[0],"counted":1})[0]=="REJECT_EXTRA_OR_MISSING_FIELD")
st,g=group_exact(stored,"leg",normalise=True)
ck("block_groupby_leg_normalise",st.startswith("BLOCKED_NO_NORMALISE") and g is None,
   "formal/FORMAL/正式09:32不得合并逐腿cum")
st,g=group_exact(stored,"leg")
ck("pos_groupby_leg_exact",st=="OK_EXACT_GROUP" and len(g)==6 and all(v==1 for v in g.values()))
st,g=group_exact(stored,"terminal",normalise=True)
ck("block_groupby_terminal_casefold",st.startswith("BLOCKED_NO_NORMALISE"))
ck("block_missing_terminal_still_reject",store({**rows[0],"terminal":"  "})[0]=="REJECT_MISSING",
   "隔离不等于放行缺失:存在性仍验")
ck("block_leg_mismatch_still_reject",store(rows[0],ledger_leg="PANIC")[0]=="REJECT_LEG_MISMATCH")
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")
