#!/usr/bin/env python3
"""2904 P2合规补齐方案: 2895不合规62项按类型分类+补齐清单(只清单不改旧报告)。

口径(写死):
- 输入: ~/workspace/helper2891_2895/2895_全部帮手报告固定/results.json 的
  noncompliant_list(62项, 2786-2885最近100项中五要素不全者)。
- 缺失类型: A=仅缺P2固定表; B=缺P2+可复跑命令; C=仅缺可复跑命令。
- 主题类(按交付目录名关键词, 顺序判定): topic汇总 / 数据口径 / 台账流程 /
  纸面流程 / 验收守卫 / 其他。关键词表见 THEME_RULES, 改表须重跑并计版本。
- 本地复核: 只读扫描 ~/workspace/helper*/**/<编号>_*/report.md(编号2786-2885,
  同号多份取路径排序第一份并报重复数), 用2895同一五要素判据复查62项中本地
  可得者现在是否仍缺同样要素; 本地不可得者标 repo-only(2895源为仓库), 本项
  不拉仓库、不改任何旧报告。
- 验收自检逻辑(补齐后验收用, 本项先在本地现存报告上试跑):
  基础五要素同2895; 严格行集=P2段含2899标准15行关键词(样本数/区间/宇宙/
  入场/事件层/成本0.25%/终值中位/最大回撤/两段/逐年/按周/对照组/滚动样本外/
  五线/结论一句)逐行命中计数, 全15行才算行集齐。
- 优先级: P0=仅缺复跑+双缺且本地可得(各加1行命令+1表, 成本最低);
  P1=双缺repo-only+数据口径类A(数字易被误读为策略结论);
  P2=其余本地可得A; P3=其余repo-only A(须先拉仓库再改再推)。
- 只写本目录 results.json; formal_pass=0。
"""
import glob, json, os, re
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.expanduser("~/workspace")
SRC2895 = os.path.join(WS, "helper2891_2895/2895_全部帮手报告固定/results.json")

THEME_RULES = [
    ("topic汇总", ["topic"]),
    ("数据口径", ["数据审计", "前视", "补数", "isST", "turnover", "基准年度"]),
    ("台账流程", ["台账", "对账", "入账", "检查单", "判据日历"]),
    ("纸面流程", ["纸面"]),
    ("验收守卫", ["验收", "BLOCKED", "首行", "守卫", "定版", "判据", "哈希",
                  "夹具", "排序", "provenance", "合并门", "证伪"]),
]
P2_ROWS = ["样本数", "区间", "宇宙", "入场", "事件层", "成本0.25%", "终值中位",
           "最大回撤", "两段", "逐年", "按周", "对照组", "滚动样本外", "五线",
           "结论一句"]


def check_report(text, output_exists):
    """2895同一五要素判据 + 严格行集计数。"""
    p2 = ("P2固定表" in text and "0.5%" in text and "五线" in text)
    seg = text.split("P2固定表", 1)[1] if "P2固定表" in text else ""
    rows_hit = [r for r in P2_ROWS if r in seg]
    return {
        "report_md": True,
        "p2_table": p2,
        "rerun_cmd": bool(re.search(r"python3[^\n]*run\.py", text)),
        "output_txt": bool(output_exists),
        "formal_pass_mark": bool(re.search(r"formal_pass\s*=\s*\d+", text)),
        "p2_rows_hit": len(rows_hit),
        "p2_rows_missing": [r for r in P2_ROWS if r not in seg],
    }


def theme_of(dirname):
    for name, kws in THEME_RULES:
        if any(k in dirname for k in kws):
            return name
    return "其他"


def main():
    src = json.load(open(SRC2895, encoding="utf-8"))
    bad = src["noncompliant_list"]
    print(f"漏斗: 2895不合规={len(bad)} (2895合规={src['compliant']}/"
          f"{src['verifiable']} P2通过={src['element_pass']['p2_table']}/100)")

    # 本地只读扫描 2786-2885
    local, dup = {}, 0
    for p in sorted(glob.glob(os.path.join(WS, "helper*/**/report.md"),
                              recursive=True)):
        d = os.path.basename(os.path.dirname(p))
        m = re.match(r"^(\d{3,4})[_\-]", d)
        if not m or not (2786 <= int(m.group(1)) <= 2885):
            continue
        n = int(m.group(1))
        if n in local:
            dup += 1
            continue
        local[n] = p
    print(f"漏斗: 本地2786-2885可得={len(local)} 同号重复副本={dup}(取排序第一份)")

    items = []
    for r in bad:
        n, missing = r["num"], r["missing"]
        typ = ("C仅缺复跑" if missing == ["rerun_cmd"] else
                "B双缺" if set(missing) == {"p2_table", "rerun_cmd"} else
                "A仅缺P2")
        dirname = r["source"].split("/")[-2] if "/" in r["source"] else ""
        # repo源格式 research/helper/<目录> report_status=.. 取目录名
        m = re.search(r"helper/(\d+_[^\s/]+)", r["source"])
        if m:
            dirname = m.group(1)
        src_kind = "local" if r["source"].startswith("local:") else "repo"
        theme = theme_of(dirname)
        now = None
        if n in local:
            text = open(local[n], encoding="utf-8", errors="replace").read()
            chk = check_report(text, os.path.exists(
                os.path.join(os.path.dirname(local[n]), "output.txt")))
            now_missing = [k for k in
                           ["report_md", "p2_table", "rerun_cmd",
                            "output_txt", "formal_pass_mark"] if not chk[k]]
            now = {"path": os.path.relpath(local[n], WS),
                   "missing_now": now_missing,
                   "still_same": now_missing == missing}
        if typ == "C仅缺复跑" or (typ == "B双缺" and src_kind == "local"):
            prio = "P0"
        elif typ == "B双缺" or theme == "数据口径":
            prio = "P1"
        elif src_kind == "local":
            prio = "P2"
        else:
            prio = "P3"
        items.append({"num": n, "dirname": dirname, "type": typ,
                      "missing_2895": missing, "source_kind_2895": src_kind,
                      "theme": theme, "priority": prio, "local_now": now})

    print("按缺失类型:", dict(Counter(i["type"] for i in items)))
    print("按主题类:", dict(Counter(i["theme"] for i in items)))
    print("按2895核查源:", dict(Counter(i["source_kind_2895"] for i in items)))
    print("类型x主题:")
    for t in ["A仅缺P2", "B双缺", "C仅缺复跑"]:
        sub = [i for i in items if i["type"] == t]
        print(f"  {t} n={len(sub)}", dict(Counter(i["theme"] for i in sub)))
    print("按优先级:", dict(Counter(i["priority"] for i in items)))
    for p in ["P0", "P1", "P2", "P3"]:
        sub = [i for i in items if i["priority"] == p]
        print(f"  {p} n={len(sub)} 编号={[i['num'] for i in sub]}")
    loc_now = [i for i in items if i["local_now"]]
    print(f"漏斗: 62项本地现可得={len(loc_now)} 本地不可得(repo-only)="
          f"{len(items)-len(loc_now)}")
    print(f"本地复核仍缺同样要素={sum(1 for i in loc_now if i['local_now']['still_same'])}"
          f"/{len(loc_now)} 已变化="
          f"{[i['num'] for i in loc_now if not i['local_now']['still_same']]}")

    # 验收自检逻辑试跑: 本地2786-2885全部报告的五要素+严格行集
    scan = []
    for n, p in sorted(local.items()):
        text = open(p, encoding="utf-8", errors="replace").read()
        chk = check_report(text, os.path.exists(
            os.path.join(os.path.dirname(p), "output.txt")))
        five = all(chk[k] for k in ["report_md", "p2_table", "rerun_cmd",
                                     "output_txt", "formal_pass_mark"])
        scan.append({"num": n, "five_ok": five, "p2": chk["p2_table"],
                     "rows_hit": chk["p2_rows_hit"]})
    p2have = [s for s in scan if s["p2"]]
    print(f"验收试跑(本地{len(scan)}项): 五要素全过="
          f"{sum(1 for s in scan if s['five_ok'])} 有P2={len(p2have)} "
          f"P2中严格15行全齐={sum(1 for s in p2have if s['rows_hit']==15)} "
          f"行数分布={dict(sorted(Counter(s['rows_hit'] for s in p2have).items()))}")

    print("补齐清单(优先级序):")
    for i in sorted(items, key=lambda x: (x["priority"], x["num"])):
        print(f"  {i['priority']} {i['num']} {i['type']} {i['theme']} "
              f"{i['source_kind_2895']} {i['dirname']}")

    out = {"item": 2904, "formal_pass": 0,
           "source": "2895 results.json noncompliant_list(62项)",
           "counts": {
               "by_type": dict(Counter(i["type"] for i in items)),
               "by_theme": dict(Counter(i["theme"] for i in items)),
               "by_source_kind": dict(Counter(i["source_kind_2895"]
                                              for i in items)),
               "by_priority": dict(Counter(i["priority"] for i in items)),
               "local_now_found": len(loc_now),
               "local_still_same": sum(1 for i in loc_now
                                       if i["local_now"]["still_same"]),
           },
           "acceptance_trial_local_2786_2885": {
               "scanned": len(scan),
               "five_ok": sum(1 for s in scan if s["five_ok"]),
               "p2_have": len(p2have),
               "p2_rows15_full": sum(1 for s in p2have
                                     if s["rows_hit"] == 15),
               "p2_rows_dist": {str(k): v for k, v in sorted(
                   Counter(s["rows_hit"] for s in p2have).items())},
           },
           "items": items}
    with open(os.path.join(HERE, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("写 results.json 完成 formal_pass=0 (未改任何旧报告)")


if __name__ == "__main__":
    main()
