clauses=[
 ("原样值只记存在性","2194_任务/run.py gate(规格演练)","生产对账代码文件/函数未核实"),
 ("归一化/折叠/嵌入拒入分母判定","2194 gate norm+CORE子串拒(规格演练)","生产未核实"),
 ("record_id/分母/判定表允许清单逐字命中","2194 gate ALLOW逐字(规格演练)","生产允许清单来源未核实"),
 ("无自由文本字段(note仅枚举ok)","2194 gate note枚举(规格演练)","生产字段schema未核实"),
 ("类型严格(None/数字/嵌套拒)","2194 gate walk类型判(规格演练)","生产未核实"),
 ("表内唯一性(防重复凑数)","2194 gate2唯一性(规格演练)","生产未核实"),
]
for name,spec,prod in clauses: print(f"CLAUSE {name} | 规格落点={spec} | 生产落点={prod} | 判定=未采纳")
prod_landed=sum(1 for _,_,p in clauses if "未核实" not in p)
print(f"clauses={len(clauses)} production_landed={prod_landed} verdict={'ADOPTED' if prod_landed==len(clauses) else 'NOT_ADOPTED_FAIL_CLOSED'}")
checks=[len(clauses)==6,prod_landed==0]
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")
