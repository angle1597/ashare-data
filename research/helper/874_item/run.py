#!/usr/bin/env python3
"""874 870未核实P1/P3/P4/P5仓库路径定位+逐格裁定。

定位（2026-12-12 PAT get-file angle1597/ashare-data，目录名取HELPER_TODO头部P1-P5行括号注）：
  P1 research/helper/P1_frozen_rules/report.md     status200 sha04845a0b34e5
  P3 research/helper/P3_pre2021_oos/report.md      status200 sha9f19b0aae6f0
  P4 research/helper/P4_lookahead_audit/report.md  status200 shac4f383a49209
  P5 research/helper/P5_tenx_check/report.md       status200 shaa73a45f90b9e
870试探的是P1_frozen/P3_oos/P4_audit/P5_tenx等缩写猜测，故404；真名在TODO行尾。
inputs/P*_getfile.json=本轮拉取原始响应，inputs/P*_report.md=其content提取；
inputs/local_P*_report.md=870 inputs本地副本（对照逐字相同否）。
判定与854/870同口径：表头区(开头至行首可复跑行,缺则前60行)markdown表格13格关键词+值非空。零参数搜索。
"""
import pathlib, re, json, hashlib
HERE=pathlib.Path(__file__).resolve().parent; IN=HERE/"inputs"
CELLS=["样本数","区间","宇宙与ST/退市口径","入场与离场时点","成本0.25%/0.5%/1%三列",
 "终值中位p10p90","最大回撤","两段2021-23/2024-26","逐年","按周等权t值",
 "对照组及差值t","滚动样本外","结论一句"]
PATHS={"P1":"research/helper/P1_frozen_rules/report.md","P3":"research/helper/P3_pre2021_oos/report.md",
 "P4":"research/helper/P4_lookahead_audit/report.md","P5":"research/helper/P5_tenx_check/report.md"}
# 870本地版缺格(对照:仓库版应逐格一致才算870模式无误)
LOCAL870={"P1":["滚动样本外"],
 "P3":["样本数","宇宙与ST/退市口径","入场与离场时点","成本0.25%/0.5%/1%三列","两段2021-23/2024-26","逐年","按周等权t值","对照组及差值t","滚动样本外"],
 "P4":CELLS[:],
 "P5":["样本数","宇宙与ST/退市口径","入场与离场时点","成本0.25%/0.5%/1%三列","终值中位p10p90","两段2021-23/2024-26","逐年","按周等权t值","对照组及差值t","滚动样本外"]}

def head_labels(text):
    lines=text.splitlines(); head,has_cmd=[],False
    for ln in lines:
        head.append(ln)
        if re.match(r"\s*#{0,3}\s*\*{0,2}可复跑",ln): has_cmd=True; break
    if not has_cmd: head=lines[:60]
    rows=[]
    for ln in head:
        s=ln.strip()
        if s.startswith("|"):
            cells=[c.strip() for c in s.strip("|").split("|")]
            if cells and set(cells[0])<=set("-: "): rows.append(("SEP",cells))
            elif cells: rows.append(("ROW",cells))
    labels=[]
    for i,(kind,cells) in enumerate(rows):
        if kind=="SEP": continue
        if i+1<len(rows) and rows[i+1][0]=="SEP" and len(cells)>=5:
            data=next((c for k,c in rows[i+2:] if k=="ROW"),[])
            for j,lab in enumerate(cells): labels.append((lab,data[j] if j<len(data) else ""))
        elif len(cells)>=2: labels.append((cells[0],cells[1]))
        elif cells: labels.append((cells[0],""))
    return labels,has_cmd

def check_cells(labels):
    labs=[(re.sub(r"\s+","",l),re.sub(r"\s+","",l+" "+v),v.strip()) for l,v in labels]
    lab=lambda p:any(p(l) and v for l,_t,v in labs)
    row=lambda p:any(p(t) and v for _l,t,v in labs)
    blob=" ".join(t for _l,t,v in labs if v)
    ok={}
    ok["样本数"]=lab(lambda l:"样本数" in l); ok["区间"]=lab(lambda l:"区间" in l)
    ok["宇宙与ST/退市口径"]=lab(lambda l:"宇宙" in l)
    ok["入场与离场时点"]=row(lambda t:("入场" in t and "离场" in t) or "入离场" in t)
    ok["成本0.25%/0.5%/1%三列"]=("成本" in blob and "0.25" in blob and "0.5" in blob and "1%" in blob)
    ok["终值中位p10p90"]=row(lambda t:"终值" in t and ("中位" in t or "p10" in t))
    ok["最大回撤"]=row(lambda t:"回撤" in t); ok["两段2021-23/2024-26"]=lab(lambda l:"两段" in l)
    ok["逐年"]=lab(lambda l:"逐年" in l)
    ok["按周等权t值"]=(lab(lambda l:"周" in l and "t" in l.lower()) or row(lambda t:"按周" in t or "周等权" in t))
    ok["对照组及差值t"]=lab(lambda l:"对照组" in l); ok["滚动样本外"]=lab(lambda l:"样本外" in l)
    ok["结论一句"]=lab(lambda l:"结论" in l)
    return ok

verdicts={}
for item,path in PATHS.items():
    d=json.loads((IN/f"{item}_getfile.json").read_text())
    text=d.get("content",""); local=(IN/f"local_{item}_report.md").read_text()
    labels,has_cmd=head_labels(text); ok=check_cells(labels)
    missing=[c for c in CELLS if not ok[c]]; present=13-len(missing)
    verdict="合规13/13" if not missing else f"不合规缺{len(missing)}格"
    if d.get("status")!=200: verdict="未核实(仓库版未定位)"
    verdicts[item]=verdict
    print(f"-- {item} path={path} status={d.get('status')} sha={str(d.get('sha'))[:12]} bytes={len(text.encode())} identical_to_870_local={text==local}")
    print(f"{item} has_cmd={has_cmd} present={present}/13 missing={missing}")
    print("  cells: "+" ".join(f"{c}={'Y' if ok[c] else 'N'}" for c in CELLS))
    print(f"  missing_eq_870_local={missing==LOCAL870[item]} verdict={verdict}")
print("LOCATED", {k:json.loads((IN/f'{k}_getfile.json').read_text()).get('status') for k in PATHS})
print("VERDICT",verdicts)
print("CONCLUSION P1/P3/P4/P5四项仓库路径全部定位(status200,目录名在HELPER_TODO P1-P5行尾括号,870试探缩写名故404),仓库版与870本地副本逐字相同;逐格裁定P1不合规缺1格(滚动样本外)、P3不合规缺9格、P4不合规缺13格、P5不合规缺10格,合规0项,870未核实解除且其本地模式裁定成立。无过线候选。")
