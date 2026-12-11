import json, re, pathlib
base=pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-121-123"
todo=(base/"HELPER_TODO_snapshot.md").read_text()
research=json.load(open(base/"research_dir.json"))["payload"]
helper=json.load(open(base/"helper_dir.json"))["payload"]
lines=todo.splitlines()
numbered=[]
for ln in lines:
    m=re.match(r'^(\d+)\.\s',ln)
    if m: numbered.append((int(m.group(1)),ln))
checked=[(n,l) for n,l in numbered if '✅' in l]
unchecked=[(n,l) for n,l in numbered if '✅' not in l]
print(f"numbered={len(numbered)} checked={len(checked)} unchecked={len(unchecked)}")
print("unchecked_ids=" + ",".join(str(n) for n,_ in unchecked))
print(f"research_root_files={sum(1 for i in research if i['type']=='file')} helper_entries={len(helper)}")

# --- 121 00_index: only name-evident mappings, rest 未核实 ---
mapping={
 "lucky-origin-1.md":("无对应编号（18w幸运点探索）","结论未核实（见原文）"),
 "lucky-origin-2.md":("无对应编号（18w幸运点探索）","结论未核实（见原文）"),
 "lucky-origin-3.md":("无对应编号（18w幸运点探索）","结论未核实（见原文）"),
 "lucky-origin-4.md":("无对应编号（18w幸运点探索）","结论未核实（见原文）"),
 "debate-con-1.md":("115诚实总结前置辩论","结论见115：无策略全过线"),
 "debate-con-2.md":("115诚实总结前置辩论","结论见115：无策略全过线"),
 "debate-pro-1.md":("115诚实总结前置辩论","结论见115：无策略全过线"),
 "debate-pro-2.md":("115诚实总结前置辩论","结论见115：无策略全过线"),
 "debate-verdict.md":("K1/115","K1重算0.2208%；无正式过线"),
 "topic-dig-continuous.md":("无对应编号（散测选题）","13个散测选题已全灭（见动态调整节）"),
 "topic-firstboard-pullback.md":("无对应编号（散测选题）","已关闭方向，细节未核实"),
 "topic-focus-10d50.md":("K1相关","10日+50%随机命中约0.22%"),
 "topic-limitup-nextclose5d.md":("无对应编号","涨停次日收盘买持5证伪（见工单动态调整节）"),
 "topic-volume-attention.md":("无对应编号（散测选题）","结论未核实（见原文）"),
}
idx=["# 00_index — research/ 根目录文件索引（P3补丁要求，121项）","",
"生成：2026-12-11 晚。范围：research/ 根目录全部文件（目录不列）。对应工单号仅在文件名与工单主题明确对应时填写，其余标「未核实」，不猜测作者与结论；Hark已有文件与帮手今日文件未逐一区分，未核实。","",
"| 文件 | 字节 | 对应工单号 | 一句结论 |","|---|---|---|---|"]
for i in sorted([x for x in research if x['type']=='file'],key=lambda x:x['name']):
    n=i['name']
    if n=="HELPER_TODO.md": mp=("工单本体","见本文件打勾行")
    else: mp=mapping.get(n,("未核实","未核实（见原文）"))
    idx.append(f"| {n} | {i['size']} | {mp[0]} | {mp[1]} |")
idx+=["",f"共 {sum(1 for i in research if i['type']=='file')} 个根目录文件；research/helper/ 下共 {len(helper)} 个条目（目录+文件），各编号目录即对应工单交付，不在此重复列。"]
(base/"00_index.md").write_text("\n".join(idx)+"\n")

# --- 122 SUMMARY_2: checked lines 62-120 verbatim conclusions after ✅ ---
sel=[(n,l) for n,l in checked if 62<=n<=120]
kw={"证伪":0,"观察":0,"卡点":0}
for n,l in sel:
    for k in kw:
        if k in l.split("✅",1)[1]: kw[k]+=1
print(f"summary2_range_checked={len(sel)} kw={kw}")
s=["# SUMMARY_2 — 第62–120项阶段总结（122项，续SUMMARY_1）","",
f"生成：2026-12-11 晚。口径：HELPER_TODO.md 打勾行原文摘录，数字不改写。62–120号已打勾 {len(sel)} 项；结论含「证伪」{kw['证伪']} 项、含「观察」{kw['观察']} 项（同一项可同时含两词）。",
"正式过达标线（扣0.5%终值中位≥2、两段都赚、滚动样本外成立）：无新增。冷门62与W4维持观察/纸面跟踪；93判别失败后88恐慌腿降级，98确认冷门/W4晚段平衡成本<1%维持观察不升级。","",
"## 逐项结论（原文）",""]
for n,l in sel:
    concl=l.split("✅",1)[1].strip()
    s.append(f"- {n} ✅ {concl}")
s+=["","## 未打勾（卡点/未来判别）",""]
for n,l in unchecked:
    s.append(f"- {n}：{l[:220]}")
s+=["","## 下一步","- 92/96/99/100为12-14起未来判别，期间禁调参；124做12-13纸面系统就绪复核，125补齐98遗留的观察条目平衡成本（只提取既有output，不跑新回测）。","- 数据卡点3/5/17/39/41/51按97截止2026-12-31，83/85已关闭；到期拿不到进DEAD_ENDS。"]
(base/"SUMMARY_2.md").write_text("\n".join(s)+"\n")
print("wrote 00_index.md SUMMARY_2.md")
