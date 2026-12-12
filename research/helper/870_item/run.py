#!/usr/bin/env python3
"""870 854矛盾7特殊项复核：K1/K2/P1-P5 正文称合规 vs 模式表矛盾，逐项裁定。

以仓库版 report 为准。inputs/ 来源（2026-12-12 PAT get-file angle1597/ashare-data）：
  854_report.md  research/helper/854_item/report.md  sha73ee5922 status200
  862_report.md  research/helper/862_item/report.md  sha54a47905 status200
  K1_report.md   research/helper/K1_10d50_hit_rate/report.md sha958a3c8e status200
  K2_report.md   research/helper/K2_benchmark/report.md sha749bcde7 status200
  P2_report.md   research/helper/P2_replay/report.md status200（与本地P2逐字相同）
  P1/P3/P4/P5 仓库版试探路径全404（P_replay/report_Pi.md、Pi_item/report.md、
    Pi/report.md、P_replay_item/report_Pi.md、Pi_replay/report.md、preplay/report_Pi.md、
    Pi_P_replay/report_Pi.md 及 P1_frozen/P3_oos/P4_audit/P5_tenx）→ 仓库版未核实，
    inputs/local_Pi_report.md 为本地 helper-20261212-0917/P_replay/report_Pi.md 副本，
    仅作模式表来源对照，不作仓库版裁定依据。
判定逻辑与854 run.py head_labels/check_cells 逐字同口径：表头区=开头至行首
「可复跑」行（缺则前60行）内markdown表格，13格关键词+值非空。零参数搜索。
"""
import pathlib, re
HERE = pathlib.Path(__file__).resolve().parent
IN = HERE / "inputs"
CELLS = ["样本数","区间","宇宙与ST/退市口径","入场与离场时点","成本0.25%/0.5%/1%三列",
         "终值中位p10p90","最大回撤","两段2021-23/2024-26","逐年","按周等权t值",
         "对照组及差值t","滚动样本外","结论一句"]

def head_labels(text):
    lines = text.splitlines(); head, has_cmd = [], False
    for ln in lines:
        head.append(ln)
        if re.match(r"\s*#{0,3}\s*\*{0,2}可复跑", ln):
            has_cmd = True; break
    if not has_cmd: head = lines[:60]
    rows = []
    for ln in head:
        s = ln.strip()
        if s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if cells and set(cells[0]) <= set("-: "): rows.append(("SEP", cells))
            elif cells: rows.append(("ROW", cells))
    labels = []
    for i, (kind, cells) in enumerate(rows):
        if kind == "SEP": continue
        if i+1 < len(rows) and rows[i+1][0] == "SEP" and len(cells) >= 5:
            data = next((c for k, c in rows[i+2:] if k == "ROW"), [])
            for j, lab in enumerate(cells):
                labels.append((lab, data[j] if j < len(data) else ""))
        elif len(cells) >= 2: labels.append((cells[0], cells[1]))
        elif cells: labels.append((cells[0], ""))
    return labels, has_cmd

def check_cells(labels):
    labs = [(re.sub(r"\s+","",l), re.sub(r"\s+","",l+" "+v), v.strip()) for l,v in labels]
    lab = lambda p: any(p(l) and v for l,_t,v in labs)
    row = lambda p: any(p(t) and v for _l,t,v in labs)
    blob = " ".join(t for _l,t,v in labs if v)
    ok = {}
    ok["样本数"] = lab(lambda l: "样本数" in l)
    ok["区间"] = lab(lambda l: "区间" in l)
    ok["宇宙与ST/退市口径"] = lab(lambda l: "宇宙" in l)
    ok["入场与离场时点"] = row(lambda t: ("入场" in t and "离场" in t) or "入离场" in t)
    ok["成本0.25%/0.5%/1%三列"] = ("成本" in blob and "0.25" in blob and "0.5" in blob and "1%" in blob)
    ok["终值中位p10p90"] = row(lambda t: "终值" in t and ("中位" in t or "p10" in t))
    ok["最大回撤"] = row(lambda t: "回撤" in t)
    ok["两段2021-23/2024-26"] = lab(lambda l: "两段" in l)
    ok["逐年"] = lab(lambda l: "逐年" in l)
    ok["按周等权t值"] = (lab(lambda l: "周" in l and "t" in l.lower())
                          or row(lambda t: "按周" in t or "周等权" in t))
    ok["对照组及差值t"] = lab(lambda l: "对照组" in l)
    ok["滚动样本外"] = lab(lambda l: "样本外" in l)
    ok["结论一句"] = lab(lambda l: "结论" in l)
    return ok

# 854正文称合规 / 854 output.txt PATTERN缺格（仓库版854 report与本地逐字相同；
# 注：854 report模式表转录P2多区间+结论、P3/P5多结论，与其output.txt不符，以output为准）
PROSE = {"K1":"合规","K2":"合规","P1":"缺滚动样本外","P2":"合规","P3":"合规","P4":"13格全缺","P5":"合规"}
PATTERN_MISSING = {
 "K1":["成本0.25%/0.5%/1%三列"], "K2":["成本0.25%/0.5%/1%三列"],
 "P1":["滚动样本外"],
 "P2":["样本数","成本0.25%/0.5%/1%三列","两段2021-23/2024-26","逐年","按周等权t值","对照组及差值t","滚动样本外"],
 "P3":["样本数","宇宙与ST/退市口径","入场与离场时点","成本0.25%/0.5%/1%三列","两段2021-23/2024-26","逐年","按周等权t值","对照组及差值t","滚动样本外"],
 "P4":CELLS[:],
 "P5":["样本数","宇宙与ST/退市口径","入场与离场时点","成本0.25%/0.5%/1%三列","终值中位p10p90","两段2021-23/2024-26","逐年","按周等权t值","对照组及差值t","滚动样本外"],
}
REPO = {"K1":"K1_report.md","K2":"K2_report.md","P2":"P2_report.md"}  # 其余仓库版404未核实

def audit(name, fname, source):
    text = (IN/fname).read_text(errors="ignore")
    labels, has_cmd = head_labels(text)
    ok = check_cells(labels)
    missing = [c for c in CELLS if not ok[c]]
    print(f"{name} source={source} file=inputs/{fname} has_cmd={has_cmd} "
          f"present={13-len(missing)}/13 missing={missing}")
    print(f"  cells: " + " ".join(f"{c}={'Y' if ok[c] else 'N'}" for c in CELLS))
    return missing

def main():
    t854 = (IN/"854_report.md").read_text(errors="ignore")
    t862 = (IN/"862_report.md").read_text(errors="ignore")
    print("854_prose_special:", [l for l in t854.splitlines() if l.startswith("- 特殊项")])
    print("862_contradiction:", [l[:120] for l in t862.splitlines() if "矛盾标记" in l])
    verdict = {}
    for k in ["K1","K2","P1","P2","P3","P4","P5"]:
        print(f"-- {k} 854正文={PROSE[k]} 854模式表缺{len(PATTERN_MISSING[k])}格={PATTERN_MISSING[k]}")
        if k in REPO:
            m = audit(k, REPO[k], "repo")
            verdict[k] = ("合规" if not m else f"不合规缺{len(m)}格")
            print(f"  repo_missing_eq_pattern={m==PATTERN_MISSING[k]} verdict={verdict[k]}")
        else:
            m = audit(k, f"local_{k}_report.md", "local_only_repo_404")
            verdict[k] = "未核实(仓库版404)"
            print(f"  local_missing_eq_pattern={m==PATTERN_MISSING[k]} verdict={verdict[k]}")
    from collections import Counter
    print("VERDICT_COUNT", dict(Counter(v.split('缺')[0] for v in verdict.values())))
    print("VERDICT", verdict)
    print("CONCLUSION 854正文称合规的K1/K2/P2仓库版复核均不合规、P3/P5仓库版未核实；"
          "854 output.txt模式与可查仓库版/本地版逐格一致（report模式表P2/P3/P5另有转录多格），正文该句错误、以模式/output为准（与862处置一致）。无过线候选。")

if __name__ == "__main__":
    main()
