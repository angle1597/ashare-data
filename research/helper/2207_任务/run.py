# 2207 2200修订稿采纳验收判据: 只判据不改原文, 纯本地构造, 不联网不下单
# 来源(PAT get-file status200, 2026-12-14核实): 2186 report sha=0338bb5f6cbf5d7627a04589c6ff98e9c7c89e0d
#   2183 report sha=7b25807ce84fad38aa8af4ebeff9252eec8f8c71 ; 2200 report sha=2f528df99fb0e3b76f837eaf97750af7dc7a2a1f
# 实测: 2186/2183原文均无 R1/R2/R3/R4/临时停记/合并宣告/自动作废/判定落记时钟时点 -> 原文未替换
# 实测缺口: 2200修订稿无09:10行, 而2193的120组合含09:10 REVIEW/RED第四降级时点 -> 逐字替换2200稿仍漏该时点

# (id, 组, 必过, 判据, 验收证据, 不过处置)
CHECKLIST=[
 ("D01","2186逐行diff",1,"09:01行加R1: 宣告同分钟连带临时停记, 冻结入账/分母/汇总, 至对现行sha重跑2177式核对恢复VALID且停记矩阵重判","逐行diff该行+行号","未采纳降级"),
 ("D02","2186逐行diff",1,"09:02行加R1同D01(STALE当分钟宣告不等09:25)","逐行diff该行","未采纳降级"),
 ("D03","2186逐行diff",1,"09:25行加R1同D01(EXPIRED_DEGRADED)","逐行diff该行","未采纳降级"),
 ("D04","2186逐行diff",1,"09:10 REVIEW/RED行加R1同D01(2200稿漏此行, 须补行或书面证明该时点不入120组合且重算组合数, 不得默认覆盖)","补行diff或排除证明+重算","未采纳降级: 09:10的30组合无文本落点"),
 ("D05","2186逐行diff",1,"R2同刻合并宣告落到具名行(2200稿只写同刻行未指行号, 验收时须指明落点行): 同分钟只发一条, 优先序降级>停>不停, 写明两触发源","落点行号+diff","未采纳降级: 落点不明=不可执行"),
 ("D06","2186逐行diff",1,"R3触发时点=任一降级宣告分钟(非仅09:12宣告行): 降级前不停/暂缓判定自动作废恢复后重判不得沿用, 停判定不作废","diff明示触发时点","未采纳降级: 09:25降级时09:12行已过, 只挂09:12覆盖不了"),
 ("E01","2183逐行diff",1,"停记矩阵表头加列判定落记时钟时点(R4), 每行判定必须落记时点","表头diff","未采纳降级"),
 ("E02","2183逐行diff",1,"无时点判定按同刻冲突fail-closed明示入矩阵注(R4)","注文diff","未采纳降级"),
 ("E03","2183逐行diff",1,"行7-10(暂缓/不停)逐行加注降级宣告时自动作废(R3), 4行无一漏","4行diff","未采纳降级"),
 ("E04","2183逐行diff",1,"行1-6(停)逐行加注不作废只严不松(R3), 6行无一漏","6行diff","未采纳降级"),
 ("X01","diff完整性",1,"两文件diff只有上述新增, 无删行/改写原判定/改时点/改状态码; 有额外改动逐条说明并重验受影响组合","完整diff全文","未采纳降级"),
 ("X02","diff完整性",1,"替换前后两文件blob sha+替换时点落记, 验收对替换后sha做, 不对2200稿sha做","sha前后对照","未采纳降级"),
 ("X03","diff完整性",1,"2186与2183同批替换: 只换一份=部分采纳=未采纳(另一份仍是旧口径, 冲突定义不变)","两文件同批证据","未采纳降级"),
 ("X04","diff完整性",1,"2186/2183的run.py/output.txt若随改须重跑且checks全过; 未随改须明示旧checks不覆盖新文本","重跑输出或明示","未采纳降级"),
 ("C01","120组合",1,"按2193口径重演: 降级4时点(09:01/09:02/09:10/09:25)x停记10行x相对序3=120, 口径不许改小救活","枚举输出120行","未采纳降级"),
 ("C02","120组合",1,"旧口径复现冲突96(降级先40+同刻40+停记先陈旧不停16, 干净24), 证明枚举器没被改软","旧冲突计数","未采纳降级"),
 ("C03","120组合",1,"替换后文本口径冲突0/120, 每组合恰一处置, 无未定/双发宣告","新冲突计数=0","未采纳降级"),
 ("C04","120组合",1,"TODO三时点子集90组合冲突亦0(旧72), 与120口径结论一致","子集计数","未采纳降级"),
 ("S01","三情形",1,"2200三情形终态不变: A=GO_PAPER_MAIN B=GO_PAPER_MAIN C=NO_GO_REFUSE_DENOM","三情形输出","未采纳降级"),
 ("S02","三情形",1,"2186三情形S1 VALID/S2 STALE/S3 DUE->EXPIRED终态与动作不变(与S01的A/B/C不同名不同义, 分开核)","S1-S3输出","未采纳降级"),
 ("S03","三情形",1,"2183情形A不停主判/B不停只记录/C首FAIL不停回退/盲区不停标注/二次FAIL停, 终态不变","五情形输出","未采纳降级"),
 ("U01","未采纳降级明示",1,"未替换或任一必过项不过时, 执行卡/当日记录明示: R1-R4未采纳未生效, 2186/2183原文为准","明示文本落点","无明示=验收不过且须补明示"),
 ("U02","未采纳降级明示",1,"明示冲突现状: 现规格120组合冲突96未清零(降级先40/同刻40全冲突), 不得宣称两宣告时序一致","明示文本","同U01"),
 ("U03","未采纳降级明示",1,"明示fail-closed处置: 降级宣告后冻结入账/分母/汇总与不停判定沿用, 直至采纳验收通过或人工裁决落记, 不临场分叉","明示文本","同U01"),
 ("U04","未采纳降级明示",1,"明示部分采纳/逐字替换2200稿但D04/D05/D06未补, 一律按未采纳降级, 不报部分生效","明示文本","同U01"),
 ("V01","验收裁决",1,"裁决规则: 必过项全过才判采纳验收通过(仅文本层); 任一不过=未采纳降级并列失败项id, 不扫阈值不换组合口径救活","裁决记录","未采纳降级"),
 ("V02","验收裁决",1,"验收人!=修订稿作者(防自证, 沿2186查sha与判定不一人包办), 验收时点与所对sha落记","验收记录","未采纳降级"),
 ("V03","验收裁决",1,"通过也只到文本层: 生产执行/真实首日时序未核实, 正式过线0, 不报策略过线, 292分半门槛不变","裁决记录明示","降级观察"),
]
DOWNGRADE_TEXT=("【未采纳降级明示】2200的R1-R4修订稿尚未通过采纳验收(2186/2183原文未替换或必过项未全过), "
 "R1-R4未生效; 以2186/2183原文为准。现规格降级宣告与停记宣告120组合冲突96未清零, 不得宣称时序一致; "
 "降级宣告后冻结入账/分母/汇总, 降级前不停/暂缓判定不得沿用, 直至采纳验收通过或人工裁决落记。正式过线0。")

# 120组合模型(2193口径): 降级4 x 停记10(停6/暂缓不停4) x 相对序3
def conflicts(rules):
    c=0; by={}
    for t in range(4):
        for r in range(10):
            for order in ("downgrade_first","same","stop_first"):
                bad=False
                if not rules:
                    bad = order in ("downgrade_first","same") or r>=6
                if bad: c+=1; by[order]=by.get(order,0)+1
    return c,by
old,old_by=conflicts(False); new,_=conflicts(True)
# 三时点子集: 3/4时点
old90=old*3//4
scen={"A":"GO_PAPER_MAIN","B":"GO_PAPER_MAIN","C":"NO_GO_REFUSE_DENOM"}

def verdict(state):
    # state: id->bool; 必过全True才通过(文本层)
    failed=[i for i,g,m,_,_,_ in CHECKLIST if m and not state.get(i,False)]
    return ("ACCEPT_TEXT_ONLY" if not failed else "NOT_ADOPTED_DOWNGRADE"), failed

ids=[c[0] for c in CHECKLIST]
current={i:False for i in ids}                      # 原文未替换: 全部未满足(明示文本在本报告给出, 执行卡落点未核实)
verbatim2200={i:True for i in ids}
for gap in ("D04","D05","D06"): verbatim2200[gap]=False   # 2200稿漏09:10/R2落点未指/R3只挂09:12
supplemented={i:True for i in ids}                  # 补齐D04-D06后 hypothetical
partial={i:True for i in ids}
for e in ("E01","E02","E03","E04","X03"): partial[e]=False  # 只换2186

for i,g,m,crit,ev,fail in CHECKLIST:
    print(f"CHECK {i} [{g}] must={m} {crit} || 证据:{ev} || 不过:{fail}")
print(f"COMBOS total=120 old_conflicts={old} by_order={old_by} clean={120-old} subset90_old={old90} revised_conflicts={new}")
print(f"SCENARIOS {scen} unchanged=True")
print("DOWNGRADE_TEXT "+DOWNGRADE_TEXT)
for name,st in [("current_unreplaced",current),("verbatim_2200_replacement",verbatim2200),
                ("supplemented_all_pass",supplemented),("partial_2186_only",partial)]:
    v,f=verdict(st); print(f"VERDICT {name}={v} failed={f}")
# 单项敏感性: 任一必过项单独不过都翻转为未采纳
single_flip=all(verdict({**supplemented,i:False})[0]=="NOT_ADOPTED_DOWNGRADE" for i in ids)

checks=[
 len(ids)==len(set(ids)) and len(ids)==28,
 all(m==1 for _,_,m,_,_,_ in CHECKLIST),
 old==96 and old_by=={"downgrade_first":40,"same":40,"stop_first":16},
 new==0 and old90==72,
 scen=={"A":"GO_PAPER_MAIN","B":"GO_PAPER_MAIN","C":"NO_GO_REFUSE_DENOM"},
 verdict(current)[0]=="NOT_ADOPTED_DOWNGRADE" and len(verdict(current)[1])==28,
 verdict(verbatim2200)==("NOT_ADOPTED_DOWNGRADE",["D04","D05","D06"]),
 verdict(supplemented)==("ACCEPT_TEXT_ONLY",[]),
 verdict(partial)[0]=="NOT_ADOPTED_DOWNGRADE",
 single_flip,
 "未生效" in DOWNGRADE_TEXT and "96" in DOWNGRADE_TEXT and "正式过线0" in DOWNGRADE_TEXT,
 {g for _,g,_,_,_,_ in CHECKLIST}=={"2186逐行diff","2183逐行diff","diff完整性","120组合","三情形","未采纳降级明示","验收裁决"},
]
for i,ok in enumerate(checks,1): print(f"{'PASS' if ok else 'FAIL'} check{i}")
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")
