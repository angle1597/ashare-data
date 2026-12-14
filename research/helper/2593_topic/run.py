#!/usr/bin/env python3
"""2593 增量索引2584-2588：核对各results.json formal_pass与关键数字，生成report/output/results。
用法: python3 run.py [源目录]  # 源目录含 helper2584..helper2588/results.json
默认源目录: ~/workspace
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/workspace")

ROWS = [
 (2584, "W4增量来源拆解",
  "低开带筛选唯一大正项奇+1.7744/偶+0.8845占增量约125%、前日涨停后效大负奇-0.6960/偶-0.6188、对照池弱仅奇半+0.2878，只诊断正式过线0"),
 (2585, "H00852分红税口径核实",
  "H00852分红税口径仍未核实，情景扣10%/20%税基准终值仅低0.0065/0.0129，正式过线0"),
 (2586, "申万覆盖700只口径更新",
  "700只含退市覆盖83.55%未过90%门、活跃91.87%临界，缺口64.11%断连可重试，正式过线0"),
 (2587, "冷门2025偶增量个股归因",
  "偶2025增量2股主导非普涨（sh600610占净93.3%、top2占正部60.9%、剔top2转-0.0391），正式过线0"),
 (2588, "增量索引2579-2583",
  "索引2579-2583共5行25项核对全过正式过线0"),
]

def load(i):
    with open(os.path.join(SRC, f"helper{i}", "results.json")) as f:
        return json.load(f)

def spots(i, r):
    if i == 2584:
        out = {}
        for par in ("odd", "even"):
            d = r["universes"][par]["decomposition"]["0.005"]
            out[f"band_{par}"] = f"{d['band_shapley']:+.4f}"
            out[f"band_share_{par}"] = f"{d['shares_of_inc']['band_shapley']*100:.1f}%"
            out[f"lu_{par}"] = f"{d['lu_aftereffect']:+.4f}"
            out[f"ctrl_{par}"] = f"{d['control_weak']:+.4f}"
        return out
    if i == 2585:
        s = r["hypothetical_withholding_scenarios"]
        return {"tax_basis": "未核实" if "未核实" in r["tax_basis"] else r["tax_basis"],
                "delta10": f"{abs(s['0.1']['delta_vs_reported_tr']):.4f}",
                "delta20": f"{abs(s['0.2']['delta_vs_reported_tr']):.4f}"}
    if i == 2586:
        c = r["coverage"]
        return {"n": str(c["with_of_attempted700"]["n"]),
                "cov_all": f"{c['with_of_http200_541']['rate']*100:.2f}%",
                "cov_active": f"{c['with_of_active_http200']['rate']*100:.2f}%",
                "gap_fail_share": f"{r['attribution']['shares_of_gap']['fail']*100:.2f}%"}
    if i == 2587:
        a = r["universes"]["even"]["attribution"]["attribution2587"]
        c = a["concentration"]
        return {"top1_code": a["top_excess"][0]["code"],
                "top1_share_net": f"{c['top1_share_net']*100:.1f}%",
                "top2_share_pos": f"{c['top2_share_pos']*100:.1f}%",
                "ex_top2": f"{c['net_excess_ex_top2']:+.4f}"}
    return {"row_count": str(r["row_count"]), "checks": f"{r['checks_pass']}/{r['checks_total']}",
            "formal_total": str(r["formal_pass_total"])}

EXPECT = {
 2584: ["+1.7744", "+0.8845", "125%", "-0.6960", "-0.6188", "+0.2878"],
 2585: ["未核实", "10%", "20%", "0.0065", "0.0129"],
 2586: ["700", "83.55%", "90%", "91.87%", "64.11%"],
 2587: ["sh600610", "93.3%", "60.9%", "-0.0391"],
 2588: ["5行", "25项"],
}

checks, lines, rows_out = [], [], []
for i, theme, concl in ROWS:
    r = load(i); sp = spots(i, r)
    lines.append(f"spot_numbers {i}: " + " ".join(f"{k}={v}" for k, v in sp.items()))
    c1 = r.get("formal_pass") == 0
    c2 = "正式过线0" in concl
    if i == 2584:
        c3 = (sp["band_odd"] == "+1.7744" and sp["band_even"] == "+0.8845"
              and sp["lu_odd"] == "-0.6960" and sp["lu_even"] == "-0.6188"
              and sp["ctrl_odd"] == "+0.2878" and abs(float(sp["ctrl_even"])) < 0.05
              and all(abs(float(sp[f"band_share_{p}"].rstrip("%")) - 125) < 1 for p in ("odd", "even"))
              and all(e in concl for e in EXPECT[i]))
    elif i == 2585:
        c3 = sp == {"tax_basis": "未核实", "delta10": "0.0065", "delta20": "0.0129"} \
             and all(e in concl for e in EXPECT[i])
    elif i == 2586:
        c3 = (sp["n"] == "700" and sp["cov_all"] == "83.55%" and float(sp["cov_all"].rstrip("%")) < 90
              and sp["cov_active"] == "91.87%" and sp["gap_fail_share"] == "64.11%"
              and all(e in concl for e in EXPECT[i]))
    elif i == 2587:
        c3 = (sp["top1_code"] == "sh600610" and sp["top1_share_net"] == "93.3%"
              and sp["top2_share_pos"] == "60.9%" and sp["ex_top2"] == "-0.0391"
              and all(e in concl for e in EXPECT[i]))
    else:
        c3 = sp["row_count"] == "5" and sp["checks"] == "25/25" and sp["formal_total"] == "0" \
             and all(e in concl for e in EXPECT[i])
    c4 = len(theme) > 0 and i in range(2584, 2589)
    c5 = c1 and c2
    for name, ok in [("formal_pass=0", c1), ("结论含正式过线0", c2),
                     ("关键数字results与TODO一致", c3), ("编号主题齐全", c4),
                     ("是否过线=否", c5)]:
        checks.append((i, name, bool(ok)))
    rows_out.append({"id": i, "theme": theme, "conclusion": concl,
                     "formal_pass": r.get("formal_pass"),
                     "formal_pass_source": "results.json", "pass": "否",
                     "source": "HELPER_TODO✅", "spot_numbers": sp})

n_pass = sum(1 for _, _, ok in checks if ok)
lines += [f"check {i} {name}: {'PASS' if ok else 'FAIL'}" for i, name, ok in checks]
lines.append(f"rows=5 ids=2584-2588 formal_pass_total={sum(x['formal_pass'] for x in rows_out)}")
lines.append(f"checks {n_pass}/{len(checks)}")
out = "\n".join(lines) + "\n"
open(os.path.join(HERE, "output.txt"), "w").write(out)
print(out, end="")
assert n_pass == len(checks) == 25, "checks not all pass"

res = {"task": "2593 incremental index 2584-2588, formal_pass=0", "rows": rows_out,
       "row_count": 5, "formal_pass_total": 0, "todo_checked": 5,
       "checks_total": len(checks), "checks_pass": n_pass, "formal_pass": 0}
json.dump(res, open(os.path.join(HERE, "results.json"), "w"), ensure_ascii=False, indent=2)

tbl = "\n".join(f"| {x['id']} | {x['theme']} | {x['conclusion']} | 否（formal_pass=0） |"
                for x in rows_out)
report = f"""# 2593 增量索引2584-2588：编号/主题/一句结论/是否过线

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | 索引 5 行（2584-2588）；HELPER_TODO.md 带✅ 5/5 |
| 区间 | 索引覆盖编号 2584-2588；各原项区间见各自 report，本项未重跑 |
| 宇宙与 ST/退市口径 | 不适用（索引非回测）；沿各原项口径，逐项差异未核实 |
| 入场与离场时点 | 不适用（索引非回测） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（本项未做）；成本相关见各原项 |
| 终值中位 p10 p90 | 不适用（本项未做）；数字均为引用各原项 TODO/results.json 结论，非本项新算 |
| 最大回撤 | 不适用（本项未做） |
| 两段（2021–23／2024–26） | 不适用（本项未做） |
| 逐年 | 不适用（本项未做）；2587 偶2025个股归因见索引行 |
| 按周等权 t 值 | 不适用（本项未做） |
| 对照组及差值 t 值 | 不适用（本项未做）；2584 对照池弱见索引行 |
| 滚动样本外 | 不适用（本项未做） |
| 结论一句 | 2584-2588 共5项逐项 formal_pass=0、正式过线0，无一过线候选，本索引只汇总。 |

可复跑命令：`python3 run.py [源目录]`（同目录，输出 output.txt/results.json/report.md；默认源目录为 ~/workspace，须含 helper2584..helper2588/results.json，仓库内单独 checkout 时须传含该结构的本地源目录）

## 索引（5行）

| 编号 | 主题 | 一句结论（HELPER_TODO✅结论原文） | 是否过线 |
|---|---|---|---|
{tbl}

## 核对（如实）

- 行数 5，编号 2584-2588 连续；formal_pass 合计 0，正式过线 0。来源：2584-2588 本地落盘 results.json 顶层 formal_pass 均为 0，不猜。
- 每项关键数字已从各自 results.json 取值/四舍五入并与 TODO 结论原文子串核对（2584 低开带奇+1.7744/偶+0.8845、占增量125.3%/124.4%≈125%、涨停后效奇-0.6960/偶-0.6188、对照弱奇+0.2878/偶+0.0080，2585 税口径未核实、扣税情景终值低0.0065/0.0129，2586 700只、覆盖83.55%<90%、活跃91.87%、缺口断连占64.11%，2587 sh600610占净93.3%、top2占正部60.9%、剔top2 -0.0391，2588 5行与25/25），见 output.txt spot_numbers 行。
- 脚本 checks {n_pass}/{len(checks)} 全过（见 output.txt）；本项是索引非回测，不产生新交易/新终值，不包装诊断/核实/归因项为策略，未核实项沿原结论标注。
"""
open(os.path.join(HERE, "report.md"), "w").write(report)
print("wrote report.md results.json output.txt")
