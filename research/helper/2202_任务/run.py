items=[
 ("生成器sha","gh_pat.py get-file angle1597 ashare-data research/helper/2129_任务/run.py 取sha字段","sha与09:01基线逐字相等; 拉不到=DEGRADED_UNKNOWN"),
 ("三锚310/314/315行","同上拉2129 run.py文本核三锚行号/上下文(2177口径)","三锚GREEN; AMBER重定位/REVIEW禁落码/RED规格失效"),
 ("UNVERIFIED计数=4","拉2129生成器输出/2186计数口径核UNVERIFIED计数(2186: 09:09计数4)","计数=4; 不等禁落码待复核"),
 ("三前置明示位P1/P2/P3","未核实: 真实数据源提供classification/main_counted/reconciliation明示位的命令无已核实路径(2185边界)","三位齐备且数据一致; 缺任一=None+NO_GO_REFUSE_DENOM"),
]
for name,cmd,exp in items: print(f"ITEM {name} | 命令={cmd} | 期望值域={exp}")
no_cmd=[n for n,c,_ in items if c.startswith("未核实")]
print(f"items={len(items)} no_command={no_cmd} verdict={'FIRST_WINDOW_NOT_JUDGEABLE' if no_cmd else 'JUDGEABLE'}")
checks=[len(items)==4,len(no_cmd)==1]
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")
