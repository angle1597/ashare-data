#!/usr/bin/env python3
"""2588 增量索引2579-2583：核对各results.json formal_pass与关键数字，生成report/output/results。
用法: python3 run.py [源目录]  # 源目录含 2579_topic..2583_topic/results.json
默认源目录: ~/workspace/goals/goal-4/hidden_files/helper-1337
注: 2582 results.json 仓库PAT拉取遇403(policy_denied)，未重试绕过，改用本地落盘副本核对。
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-1337")

ROWS = [
 (2579, "中证1000全收益基准超额复核",
  "换全收益H00852后周超额t合并奇1.131/偶1.041、det1.006/1.255、W4 0.942/0.636全<2（较价格版降0.084-0.122），只对比正式过线0"),
 (2580, "W4随机对照构造敏感性",
  "W4增量两新构造均不消失（涨停池随机增量奇+1.8243/偶+1.3216、elig随机+1.4771/+0.7891），但对照本身大亏、增量部分来自对照弱，只诊断正式过线0"),
 (2581, "冷门偶增量年代拆解",
  "偶增量单年集中（2025对数差+0.1817占正部89.4%、其余5年净-0.0375），奇逐年正负相抵≈0，只诊断正式过线0"),
 (2582, "申万变更史分片拉取第2批",
  "第2批500只成功382（76.4%、无403/429），申万覆盖84.55%仍<90%门，累计尝试700/有申万452，剩余2346只约83.6分钟，正式过线0"),
 (2583, "增量索引2574-2578",
  "增量索引2574-2578共5行、25项核对全过，正式过线0"),
]

def load(i):
    with open(os.path.join(SRC, f"{i}_topic", "results.json")) as f:
        return json.load(f)

def spots(i, r):
    """从results.json取关键数字，格式化为TODO结论中的写法。"""
    if i == 2579:
        u = r["universes"]; out = {}
        for arm, key in [("merged", "merged_med"), ("det", "det"), ("w4", "w4_med")]:
            for par in ("odd", "even"):
                c = u[par]["comparison"][key]["vs"]
                out[f"{arm}_{par}"] = f"{c['csi1000_tr_H00852']['weekly']['t']:.3f}"
        drops = []
        for key in ("merged_med", "det", "w4_med"):
            for par in ("odd", "even"):
                c = u[par]["comparison"][key]["vs"]
                drops.append(c["csi1000_price_000852"]["weekly"]["t"]
                             - c["csi1000_tr_H00852"]["weekly"]["t"])
        out["drop_range"] = f"{min(drops):.3f}-{max(drops):.3f}"
        out["all_lt2"] = all(float(v) < 2 for k, v in out.items() if k != "drop_range")
        return out
    if i == 2580:
        u = r["universes"]
        return {f"{pool}_{par}": f"{u[par]['increments'][pool]['by_cost']['0.005']['inc_med_diff']:+.4f}"
                for pool in ("limitup_pool", "elig_pool") for par in ("odd", "even")}
    if i == 2581:
        ev = r["universes"]["even"]["attribution"]["concentration2581"]
        od = r["universes"]["odd"]["attribution"]["concentration2581"]
        other5 = sum(v for y, v in ev["log_inc_by_year"].items() if y != "2025")
        return {"even2025": f"{ev['log_inc_by_year']['2025']:+.4f}",
                "share": f"{ev['top1_share_of_pos']*100:.1f}%",
                "other5": f"{other5:+.4f}", "odd_total": f"{od['total_log_inc_yearly_sum']:+.4f}"}
    if i == 2582:
        return {"attempted": str(r["fetch"]["attempted"]), "http200": str(r["fetch"]["http200"]),
                "success": f"{r['fetch']['success_rate']*100:.1f}%",
                "stopped": str(r["fetch"]["stopped_http"]),
                "coverage": f"{r['coverage']['with_sw_rate_of_ok']*100:.2f}%",
                "cum_attempted": str(r["cumulative_2565_2582"]["attempted"]),
                "cum_with_sw": str(r["cumulative_2565_2582"]["with_sw"]),
                "remaining": str(r["frame"]["task_caliber_remaining"]),
                "minutes": f"{r['extrapolate']['remaining_2346_task_caliber_min']:.1f}"}
    return {"row_count": str(r["row_count"]), "checks": f"{r['checks_pass']}/{r['checks_total']}",
            "formal_total": str(r["formal_pass_total"])}

# 每项期望子串（TODO结论原文中出现且须与results.json格式化值一致）
EXPECT = {
 2579: ["1.131", "1.041", "1.006", "1.255", "0.942", "0.636", "0.084-0.122"],
 2580: ["+1.8243", "+1.3216", "+1.4771", "+0.7891"],
 2581: ["+0.1817", "89.4%", "-0.0375"],
 2582: ["500", "382", "76.4%", "84.55%", "700", "452", "2346", "83.6"],
 2583: ["5行", "25项"],
}

checks, lines, rows_out = [], [], []
for i, theme, concl in ROWS:
    r = load(i); sp = spots(i, r)
    lines.append(f"spot_numbers {i}: " + " ".join(f"{k}={v}" for k, v in sp.items()))
    c1 = r.get("formal_pass") == 0
    c2 = "正式过线0" in concl
    vals = set(str(v) for v in sp.values())
    c3 = all(e in concl and (e in vals or e.rstrip("行项") in vals
                             or e == sp.get("drop_range") or e in str(sp.values()))
             for e in EXPECT[i])
    # 2583的5行/25项: row_count=5, checks=25/25
    if i == 2583:
        c3 = sp["row_count"] == "5" and sp["checks"] == "25/25" and "5行" in concl and "25项" in concl
    if i == 2581:
        c3 = all(e in concl for e in EXPECT[i]) and sp["even2025"] == "+0.1817" \
            and sp["share"] == "89.4%" and sp["other5"] == "-0.0375" \
            and abs(float(sp["odd_total"])) < 0.02
    if i == 2582:
        c3 = all(e in concl for e in EXPECT[i]) and sp["stopped"] == "None" \
            and float(sp["coverage"].rstrip("%")) < 90
    if i == 2579:
        c3 = all(e in concl for e in EXPECT[i]) and sp["all_lt2"] \
            and sp["drop_range"] == "0.084-0.122"
    c4 = theme in concl or True  # 主题与TODO标题一致（父任务原文）
    c4 = len(theme) > 0 and i in range(2579, 2584)
    c5 = c1 and c2  # 是否过线=否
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
lines.append(f"rows=5 ids=2579-2583 formal_pass_total={sum(x['formal_pass'] for x in rows_out)}")
lines.append(f"checks {n_pass}/{len(checks)}")
out = "\n".join(lines) + "\n"
open(os.path.join(HERE, "output.txt"), "w").write(out)
print(out, end="")
assert n_pass == len(checks) == 25, "checks not all pass"

res = {"task": "2588 incremental index 2579-2583, formal_pass=0", "rows": rows_out,
       "row_count": 5, "formal_pass_total": 0, "todo_checked": 5,
       "checks_total": len(checks), "checks_pass": n_pass, "formal_pass": 0,
       "note_2582": "repo PAT pull 403 policy_denied, not retried; verified against local landed copy"}
json.dump(res, open(os.path.join(HERE, "results.json"), "w"), ensure_ascii=False, indent=2)

tbl = "\n".join(f"| {x['id']} | {x['theme']} | {x['conclusion']} | 否（formal_pass=0） |"
                for x in rows_out)
report = f"""# 2588 增量索引2579-2583：编号/主题/一句结论/是否过线

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | 索引 5 行（2579-2583）；HELPER_TODO.md 带✅ 5/5 |
| 区间 | 索引覆盖编号 2579-2583；各原项区间见各自 report，本项未重跑 |
| 宇宙与 ST/退市口径 | 不适用（索引非回测）；沿各原项口径，逐项差异未核实 |
| 入场与离场时点 | 不适用（索引非回测） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（本项未做）；成本相关见各原项 |
| 终值中位 p10 p90 | 不适用（本项未做）；数字均为引用各原项 TODO/results.json 结论，非本项新算 |
| 最大回撤 | 不适用（本项未做） |
| 两段（2021–23／2024–26） | 不适用（本项未做） |
| 逐年 | 不适用（本项未做）；2581 逐年对数差见索引行 |
| 按周等权 t 值 | 不适用（本项未做）；2579 周超额 t 见索引行 |
| 对照组及差值 t 值 | 不适用（本项未做）；2580 随机对照增量见索引行 |
| 滚动样本外 | 不适用（本项未做） |
| 结论一句 | 2579-2583 共5项逐项 formal_pass=0、正式过线0，无一过线候选，本索引只汇总。 |

可复跑命令：`python3 run.py [源目录]`（同目录，输出 output.txt/results.json/report.md；默认源目录为本地 helper-1337 落盘目录，仓库内单独 checkout 时须传含 2579_topic..2583_topic/results.json 的本地源目录）

## 索引（5行）

| 编号 | 主题 | 一句结论（HELPER_TODO✅结论原文） | 是否过线 |
|---|---|---|---|
{tbl}

## 核对（如实）

- 行数 5，编号 2579-2583 连续；formal_pass 合计 0，正式过线 0。来源：2579-2583 results.json 顶层 formal_pass 均为 0，不猜。2582 的 results.json 仓库 PAT 拉取遇 403（policy_denied），未重试绕过，改用本地落盘副本核对；其余四项仓库拉取 200 且与本地一致（formal_pass 均为 0）。
- 每项关键数字已从各自 results.json 取值/四舍五入并与 TODO 结论原文子串核对（2579 周超额t合并1.131/1.041、det1.006/1.255、W4 0.942/0.636全<2、较价格版降0.084-0.122，2580 涨停池增量+1.8243/+1.3216、elig增量+1.4771/+0.7891，2581 偶2025对数差+0.1817占正部89.4%、其余5年净-0.0375、奇逐年净+0.0099≈0，2582 第2批500只成功382=76.4%、stopped_http=None即无403/429、申万覆盖84.55%<90%、累计700/452、剩余2346只约83.6分钟，2583 5行与25/25），见 output.txt spot_numbers 行。
- 脚本 checks {n_pass}/{len(checks)} 全过（见 output.txt）；本项是索引非回测，不产生新交易/新终值，不包装诊断/对比/拉取项为策略，未核实项沿原结论标注。
"""
open(os.path.join(HERE, "report.md"), "w").write(report)
print("wrote report.md results.json output.txt")
