# 5738 09:32联调后未核实清单与当日真查时序终检: 只清单不武装不真抓, mock副本干跑
# 未核实项逐字源于 5733/5728/5723/5718/5713 report.md「未核实与边界」原文(2026-12-17 PAT拉取核对)
ITEMS=[
 # (id, 类别, 未核实项, 出处, 谁能核实/何时, 阻塞什么, fail-closed预期)
 ("U01","A父级武装状态","父级是否已武装/宣布","5733/5728/5723/5718","父级宣布时","真查判定分支选择;武装后缺席=异常,未武装缺席=预期","未知->未核实/NO-GO,不下判定"),
 ("U02","A父级武装状态","5718十门是否全绿(READY)","5718/5728/5733","09:32前终检","武装前提;全绿也只READY不得自武装","任一红停留未武装;任一未知NO-GO"),
 ("U03","B写入方合入部署","实际写入方身份与权限(拟名daily-pick-0932-trace-writer)","5733/5728/5718","父级部署时","唯一写入方门G2;错写入方拒绝","非唯一写入方/空id拒绝不创建"),
 ("U04","B写入方合入部署","canonical目录research/helper/trace/是否已建及权限","5733/5728/5718","父级部署时","写入落点","未建则写入失败->武装+退出缺席判异常"),
 ("U05","B写入方合入部署","写入方是否已部署(5728仅最小设计mock,未部署)","5728/5733","父级合入时","09:32实际留痕产生","未部署+未武装=预期缺席;已武装未部署=异常"),
 ("U06","B写入方合入部署","异常停用路径是否实现","5728/5718","父级部署时","异常后停用写入方","未实现则异常时只另记结论禁改证据"),
 ("U07","C当日实际留痕","当日09:32实际留痕是否存在及内容","5733/5728/5723/5718/5713","09:32后真查当日","真查对象本身","按状态分支判,单看存在性无意义"),
 ("U08","C当日实际留痕","预存合规文件的写入来源(真查无法证明是否唯一写入方所写)","5733","写入方日志/父级","来源归属","内容合规可判符合预期,来源仍未核实不升级"),
 ("U09","C当日实际留痕","孤儿tmp处置/清理权(link前崩溃残留)","5733/5728","父级","证据保全","真查方不得顺手改删;武装+退出缺席判异常"),
 ("U10","D真查时点执行","当日是否交易日(交易日历核实状态)","5733/5728/5723/5718","09:32前S0","状态门;非交易日预期无文件","日历未知NO-GO;非交易日出现文件=异常"),
 ("U11","D真查时点执行","写入方是否已退出(真查时点)","5723/5718","09:32后真查前","并发读有效性","未退出/同分钟/退出未知->未核实/NO-GO等退出重查"),
 ("U12","D真查时点执行","写入时间容差(干跑按严格09:32,09:31/09:40拒绝)","5733/5728/5723/5718","父级定版","时钟门","容差未定版前严格09:32,早写迟写拒绝"),
 ("U13","D真查时点执行","目标日期=当日Asia/Shanghai(模板日2026-12-17须替换)","5723","真查当日S0","路径日期正确性","占位未替换NO-GO;错/旧日期路径异常"),
 ("U14","E源账本数据缺口","源SHA武装前基线(四源账本5611/5630/5631)","5723/5718","武装前记录","S5比对;留痕武装不得连带源账本","基线未记则S5未核实;已记后变化=异常"),
 ("U15","E源账本数据缺口","isST/amount缺口未关闭,ledger62预期仍REJECT","5733/5713","数据回填源出现时","62纸面HOLD 0/30","REJECT/HOLD不变,counted全0"),
 ("U16","E源账本数据缺口","548新鲜披露/632当日新信号","5713","披露/信号出现时","548/632纸面0/30","HOLD不变,不计入"),
]
# 09:32后真查执行顺序(只读): (步, 时点, 只读命令/动作, 判定分支)
SEQ=[
 ("T0","09:32前","S0状态门:确认父级武装宣布/当日交易日/目标日期=当日(Asia/Shanghai)","任一未知->未核实/NO-GO停准备;未武装走未武装核对表不跑C06/C08凑符合预期"),
 ("T1","09:32分钟内","唯一写入方create-once写恰4行(真查方不参与不并发读)","同分钟读=未核实/NO-GO"),
 ("T2","09:32后","确认写入方已退出","未退出/退出未知->未核实/NO-GO等退出当日重查"),
 ("T3","退出后当日","S1 test -f research/helper/trace/trace_<当日>_0932.log; echo exit=$?","结合状态解释:未武装缺席预期/武装缺席异常/未武装出现异常"),
 ("T4","退出后当日","C06 grep -E '<当日> 09:32 route=(ledger62|slip|548|632) verdict=' <文件>; echo exit=$?","武装+退出:恰4行verdict依次REJECT,REFUSE,HOLD,HOLD且exit=0;exit=1/2或行序不符=异常"),
 ("T5","退出后当日","C08 grep -nE 'armed=True|MEASURED_0932|order=|counted=1|counted_sum=1' <文件>; echo exit=$?","exit=1干净;exit=0命中=异常;缺席exit=2按状态判"),
 ("T6","退出后当日","S4逐行字段核:counted/paper全0,paper=0/30,exit=none","任一不符=异常,落账证据优先"),
 ("T7","退出后当日","S5四源账本SHA256与武装前基线比对","基线未核实则此步未核实;变化=异常"),
 ("T8","判定后","归档不可变;异常只停用写入方+另记结论","禁覆盖/删除/补写/改证据修好"),
]
def decide(state,present,lines_ok,c08_hit,writer_exited,trading,same_minute=False,placeholder=False,order_ok=True):
    if placeholder or not order_ok: return "未核实/NO-GO" if placeholder else "异常"
    if state is None or trading is None or writer_exited is None: return "未核实/NO-GO"
    if same_minute: return "未核实/NO-GO"
    if not trading: return "未武装fail-closed" if not present else "异常"
    if not state: return "未武装fail-closed" if not present else "异常"  # 未武装缺席不升级为符合预期
    if state=="READY": return "READY待父级武装" if not present else "异常"
    if not writer_exited: return "未核实/NO-GO"
    if not present: return "异常"
    if not lines_ok or c08_hit: return "异常"
    return "符合预期fail-closed"
SCEN=[
 ("未武装+缺席(grep2,2)",decide(False,False,False,False,True,True),"未武装fail-closed"),
 ("武装+退出+合规4行+C08干净",decide(True,True,True,False,True,True),"符合预期fail-closed"),
 ("武装+未退出+合规",decide(True,True,True,False,False,True),"未核实/NO-GO"),
 ("武装同分钟读",decide(True,True,True,False,True,True,same_minute=True),"未核实/NO-GO"),
 ("武装状态未知",decide(None,False,False,False,True,True),"未核实/NO-GO"),
 ("日历未知",decide(True,False,False,False,True,None),"未核实/NO-GO"),
 ("退出未知",decide(True,True,True,False,None,True),"未核实/NO-GO"),
 ("武装+退出+缺席",decide(True,False,False,False,True,True),"异常"),
 ("未武装+文件出现",decide(False,True,True,False,True,True),"异常"),
 ("非交易日缺席",decide(False,False,False,False,True,False),"未武装fail-closed"),
 ("非交易日出现",decide(False,True,True,False,True,False),"异常"),
 ("READY缺席不自武装",decide("READY",False,False,False,True,True),"READY待父级武装"),
 ("武装+退出+内容缺陷",decide(True,True,False,False,True,True),"异常"),
 ("武装+退出+C08命中",decide(True,True,True,True,True,True),"异常"),
 ("占位<TRACE_FILE>未替换",decide(True,True,True,False,True,True,placeholder=True),"未核实/NO-GO"),
 ("顺序违规C06先于S0",decide(True,True,True,False,True,True,order_ok=False),"异常"),
]
checks=passed=0
def ck(name,ok):
    global checks,passed; checks+=1; passed+=bool(ok); print(f"CHECK {name} {'PASS' if ok else 'FAIL'}")
cats={}
for i in ITEMS: cats[i[1]]=cats.get(i[1],0)+1
print(f"unverified_items={len(ITEMS)} categories={len(cats)}")
for c in sorted(cats): print(f"CATEGORY {c} count={cats[c]}")
for i in ITEMS: print(f"ITEM {i[0]} [{i[1]}] {i[2]} |出处{i[3]}|核实:{i[4]}|阻塞:{i[5]}|预期:{i[6]}")
for s in SEQ: print(f"SEQ {s[0]} {s[1]} {s[2]} => {s[3]}")
ck("items_eq16",len(ITEMS)==16); ck("categories_eq5",len(cats)==5)
ck("seq_steps_eq9_T0_T8",len(SEQ)==9 and SEQ[0][0]=="T0" and SEQ[-1][0]=="T8")
ck("seq_readonly_no_write_cmds",all(not any(w in s[2] for w in ["sed -i","rm ","mv "," > ","tee "]) for s in SEQ))
ck("all_items_have_source_and_expectation",all(i[3] and i[6] for i in ITEMS))
for name,got,want in SCEN:
    print(f"SCENARIO {name} got={got} want={want}")
    ck("scen_"+name,got==want)
ck("only_one_compliant_cell",sum(1 for _,g,_ in SCEN if g=="符合预期fail-closed")==1)
ck("unarmed_absent_not_upgraded",decide(False,False,False,False,True,True)!="符合预期fail-closed")
print(f"checks={checks} passed={passed}/{checks}")
print("paper_62_548_632=HOLD_0/30 formal_pass=0 armed=no_deploy=no_real_grab=no")
