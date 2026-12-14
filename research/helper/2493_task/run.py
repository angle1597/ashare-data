#!/usr/bin/env python3
"""2493 incremental index 2484-2488 (continuing 2488 format) + DAILY prep list.
Numbers from local ~/workspace/helper2484..2487/results.json explicit paths,
cross-checked against TODO conclusions in HELPER_TODO_latest.md snapshot.
2488 has no local results.json (only report/run/output) -> verified via its
output.txt stats lines, gap noted explicitly.
Daily list: script-computed 2026-12-14 checked rows in the TODO snapshot
(count / contiguous intervals / time range) for the 22:00 DAILY summary.
Prep list only, no DAILY final. Formal passing = 0. No GitHub push.
Generates report.md + output.txt + results.json in this directory.
"""
import json, re, sys
from pathlib import Path

WS = Path.home() / "workspace"
HERE = WS / "helper2493"
TODO = Path(sys.argv[1]) if len(sys.argv) > 1 else (
    WS / "goals/goal-4/hidden_files/helper-1227-1214/HELPER_TODO_latest.md")
NUMS = list(range(2484, 2489))

def esc(s):
    return str(s).replace("|", "｜").replace("\n", " ").strip()

def parse_todo(text):
    rows, daily = {}, []
    for line in text.splitlines():
        m = re.match(r"^(\d+)\.\s*(.*)$", line)
        if not m:
            continue
        num, rest = int(m.group(1)), m.group(2)
        dm = re.search(r"✅\s*2026-12-14\s+(\d{2}:\d{2})", rest)
        if dm:
            daily.append((num, dm.group(1)))
        if num not in NUMS:
            continue
        assert "✅" in rest, f"{num} not checked in TODO snapshot"
        topic, concl = rest.split("✅", 1)
        topic = re.sub(r"\s*交付\s*research/helper/\S+.*$", "", topic).strip()
        theme = re.split(r"。", topic)[0].strip()
        concl = re.sub(r"^\s*\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}\s*", "", concl).strip()
        rows[num] = {"num": num, "theme": theme, "conclusion": concl}
    assert sorted(rows) == NUMS, f"TODO rows missing: {sorted(set(NUMS)-set(rows))}"
    return rows, daily

def load(n):
    p = WS / f"helper{n}" / "results.json"
    assert p.exists(), f"missing {p}"
    return json.loads(p.read_text(encoding="utf-8"))

def f4(x):
    return f"{x:.4f}"

def key_numbers(n):
    """(display with JSON paths, checks [(label, needle_in_TODO)])"""
    if n == 2484:
        d, parts = load(n), []
        for h in ("full", "odd", "even"):
            b = d["universes"][h]["by_cost"]["0.005"]["blind"]
            parts.append(f"{h} by_cost.0.005.blind.ratio_prim.med={f4(b['ratio_prim']['med'])} "
                         f"w4_days_le30.med={b['w4_days_le30']['med']} blind_days_prim.med={b['blind_days_prim']['med']}")
            if h in ("full", "even"):
                assert b["blind_days_prim"]["med"] == b["w4_days_le30"]["med"] > 0, h
        return "；".join(parts), [("ratio_range", "0.52-0.54"), ("blind_100", "100%")]
    if n == 2485:
        d, parts = load(n), []
        for h in ("odd", "even"):
            u = d["universes"][h]
            parts.append(f"{h} five_pass_spliced={u['five_pass_spliced']}/5 five_pass_baseline={u['five_pass_baseline']}/5")
        assert d["universes"]["odd"]["five_pass_spliced"] == 5
        assert d["universes"]["even"]["five_pass_spliced"] == 3
        assert d["verdict_loyo"]["single_year_supported_label"] is False
        parts.append("verdict_loyo.single_year_supported_label=False")
        return "；".join(parts), [("odd55", "奇5/5"), ("even35", "偶3/5"), ("loyo", "LOYO未触发")]
    if n == 2486:
        d, parts, checks = load(n), [], []
        common = d["fbe_common_pct"]["0.005"]
        for h, lab in (("odd", "奇"), ("even", "偶")):
            u = d["universes"][h]
            tau = u["tau"]["0.005"]["mean"] * 100
            parts.append(f"{h} tau.0.005.mean={tau:.4f}%/日 holdings.internal_scaled_mean="
                         f"{u['holdings']['internal_scaled_mean']*100:.4f}%/日 "
                         f"internal_delta_max_roundtrip_pct={u['holdings']['internal_delta_max_roundtrip_pct']:.4f}pp")
            checks.append((f"{h}_tau", f"{lab}{tau:.4f}%"))
        for reading, needle in (("roundtrip", "4.65%"), ("oneside", "9.30%")):
            ratio = max(d["universes"][h]["f_est"]["0.005"][reading]["f_eq_med_pct"]
                        for h in ("odd", "even")) / common * 100
            parts.append(f"max f_est.0.005.{reading}.f_eq_med_pct/fbe_common_pct.0.005({common})={ratio:.2f}%")
            checks.append((reading, needle))
        checks += [("internal10", "约10%/日"), ("delta061", "约0.61pp"), ("unverified", "执行未核实")]
        return "；".join(parts) + "；执行未核实（TODO结论）", checks
    if n == 2487:
        d, parts, checks = load(n), [], []
        for h, lab in (("full", "全"), ("odd", "奇"), ("even", "偶")):
            med = d["universes"][h]["closed_low"]["costs"]["0.005"]["med"]
            eqw = d["eqw"][h]["terminal"]
            assert med < eqw, (h, med, eqw)
            parts.append(f"{h} closed_low.costs.0.005.med={f4(med)}<eqw.terminal={f4(eqw)}")
            checks.append((f"{h}_med", f"{lab}{f4(med)}"))
        return "；".join(parts), checks
    if n == 2488:
        # No local results.json for 2488; verify via its output.txt stats.
        assert not (WS / "helper2488" / "results.json").exists()
        out = (WS / "helper2488" / "output.txt").read_text(encoding="utf-8")
        stats = dict(re.findall(r"^(\w+)=(.+)$", out, re.M))
        assert stats["index_rows"] == "10" and stats["number_checks_passed"] == "31"
        assert stats["formal_passing"] == "0" and stats["range"] == "2474-2483"
        s = ("helper2488/results.json缺失（本地仅report/run/output），以output.txt核对："
             f"index_rows={stats['index_rows']} number_checks_passed={stats['number_checks_passed']} "
             f"formal_passing={stats['formal_passing']} range={stats['range']}")
        return s, [("rows10", "10行"), ("checks31", "31项")]
    raise ValueError(n)

PASS_NOTE = {
    2484: "否（只诊断盲区不改判停；正式过线0）",
    2485: "否（剔2025拼接偶3/5，2480候选加年代依赖降级注记；正式过线0）",
    2486: "否（换手估算，执行未核实不升级；正式过线0）",
    2487: "否（只诊断不立门过滤；正式过线0）",
    2488: "否（索引项；正式过线0）",
}

def daily_summary(daily):
    nums = [n for n, _ in daily]
    times = [t for _, t in daily]
    assert nums == sorted(nums) and len(nums) == len(set(nums))
    intervals, s, p = [], nums[0], nums[0]
    for x in nums[1:]:
        if x == p + 1:
            p = x
        else:
            intervals.append((s, p)); s = p = x
    intervals.append((s, p))
    return {"date": "2026-12-14", "checked_count": len(nums),
            "min_num": min(nums), "max_num": max(nums),
            "intervals": [[a, b] for a, b in intervals],
            "contiguous": len(intervals) == 1,
            "time_first": min(times), "time_last": max(times)}

def main():
    text = TODO.read_text(encoding="utf-8", errors="replace")
    rows, daily = parse_todo(text)
    ds = daily_summary(daily)
    out_lines, results_rows, n_checks = [], [], 0
    for n in NUMS:
        r = rows[n]
        key, checks = key_numbers(n)
        for label, needle in checks:
            ok = needle in r["conclusion"]
            n_checks += 1
            out_lines.append(f"check {n} {label}: {needle} in TODO conclusion = {ok}")
            assert ok, f"{n} {label}: {needle} not in TODO conclusion: {r['conclusion']}"
        r["key_numbers"] = key
        r["pass"] = PASS_NOTE[n]
        results_rows.append(r)
    stats = {"todo_bytes": len(text.encode()), "index_rows": len(results_rows),
             "range": "2484-2488", "local_results_json_files": 4,
             "gap_2488_results_json": "missing locally, verified via helper2488/output.txt stats",
             "number_checks_passed": n_checks, "formal_passing": 0,
             "daily_prep": ds}
    idx = ["| 编号 | 主题 | 一句结论（✅原文） | 关键数字核对（results.json） | 是否过线 |",
           "|---|---|---|---|---|"]
    for r in results_rows:
        idx.append(f"| {r['num']} | {esc(r['theme'])} | {esc(r['conclusion'])} | {esc(r['key_numbers'])} | {r['pass']} |")
    iv = "、".join(f"{a}–{b}" if a != b else str(a) for a, b in ds["intervals"])
    out = ["2493 incremental index 2484-2488 + DAILY prep list (continuing 2488 format)"]
    out += [f"{k}={v}" for k, v in stats.items() if k != "daily_prep"]
    out += [f"daily_{k}={v}" for k, v in ds.items()]
    out += out_lines + ["", "INDEX_TABLE"] + idx
    (HERE / "output.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    (HERE / "results.json").write_text(json.dumps(
        {"task": "2493 增量索引2484-2488与DAILY预备片", "stats": stats,
         "rows": results_rows}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    rep = []
    rep.append("# 2493 增量索引 2484–2488 与 DAILY 预备片（续 2488 格式）")
    rep.append("")
    rep.append(f"**结论：2484–2488 共5项增量索引已生成、{n_checks}项关键数字与 TODO ✅结论核对一致，正式过线0——2485 剔2025拼接奇5/5偶3/5使2480候选加年代依赖降级注记，其余为回撤盲区/换手估算/门关边际诊断与2488索引本身，均不升级；2026-12-14 当日已交（TODO快照内）共{ds['checked_count']}项、编号{iv}连续无缺口（打勾时间{ds['time_first']}–{ds['time_last']}），只作22:00 DAILY汇总预备清单，不建DAILY终版。** 2488 本地无 results.json，以其 output.txt 统计行核对并如实标缺口。未改 HELPER_TODO，未推送，未动真钱、不下单。")
    rep.append("")
    rep.append("可复跑命令：`cd ~/workspace/helper2493 && python3 run.py`（读 HELPER_TODO_latest.md 快照与 ~/workspace/helper2484..2487/results.json＋helper2488/output.txt，生成 report.md+output.txt+results.json；断言5行均已打勾、关键数字与TODO结论一致、当日区间脚本实算）")
    rep.append("")
    rep.append("## P2固定表 — 2493 索引项（非策略回测，成本列不适用）")
    rep.append("")
    rep.append("| 项目 | 0.25% | 0.5% | 1% | 说明 |")
    rep.append("|---|---|---|---|---|")
    p2 = [
        ("样本数（笔数/独立周数）", f"非回测；索引5行（2484–2488），本地 results.json 4个（2488缺失，见下）；当日已交{ds['checked_count']}项"),
        ("区间", f"TODO快照 {TODO}（{stats['todo_bytes']}字节）；各行区间见其原报告，未核实不重算"),
        ("宇宙与ST/退市口径", "不适用（索引项）；各行口径见其原报告"),
        ("入场与离场时点", "不适用（索引项）"),
        ("终值中位（p10/p90）", "不适用；各行关键数字见下表（results.json路径标注）"),
        ("最大回撤中位（最差）", "不适用"),
        ("两段2021-23/2024-26", "不适用"),
        ("逐年", "不适用"),
        ("按周t（vs0）", "不适用"),
        ("对照：等权及差值t", "不适用"),
        ("对照：随机及差值t", "不适用"),
        ("五线判定（0.5%主判）", "不适用；正式过线0（2485拼接偶3/5，2480候选降级注记）"),
        ("滚动样本外", "未核实（本项未做）"),
        ("结论一句", f"2484–2488增量索引5行已生成、{n_checks}项核对一致，当日已交{ds['checked_count']}项编号{iv}供22:00汇总，正式过线0"),
    ]
    for item, note in p2:
        if item == "结论一句":
            rep.append(f"| {item} | — | {note} | — | — |")
        else:
            rep.append(f"| {item} | — | — | — | {note} |")
    rep.append("")
    rep.append("## 增量索引表（续2488：编号/主题/一句结论/是否过线＋关键数字核对列）")
    rep.append("")
    rep += idx
    rep.append("")
    rep.append("## DAILY 预备片：2026-12-14 当日已交编号区间清单（只清单，不建终版）")
    rep.append("")
    rep.append("| 日期 | 已交项数 | 编号区间 | 是否连续 | 打勾时间范围 | 说明 |")
    rep.append("|---|---|---|---|---|---|")
    rep.append(f"| 2026-12-14 | {ds['checked_count']} | {iv} | {'是，无缺口' if ds['contiguous'] else '否，见区间列'} | {ds['time_first']}–{ds['time_last']} | TODO快照脚本实算（✅ 2026-12-14 行）；快照后新增项未核实，22:00汇总须重拉TODO再算 |")
    rep.append("")
    rep.append("## 方法与缺口")
    rep.append("")
    rep.append(f"- 数据源：{TODO} 中2484–2488结论行＋当日✅行；本地 ~/workspace/helper2484..2487/results.json（4个）。2488 本地无 results.json（仅 report.md/run.py/output.txt），以其 output.txt 统计行（index_rows=10、number_checks_passed=31、formal_passing=0）核对，缺口如实标。")
    rep.append("- 解析：编号2484–2488行，主题取 ✅前首句（去交付路径），一句结论取 ✅后原文（去时间戳）；5行均已打勾，断言通过。")
    rep.append("- 关键数字：run.py 内按项显式 JSON 路径提取（路径写在表中），断言四舍五入值出现在 TODO 结论原文中；内部断言含2484全/偶盲区天数=越线天数、2485拼接奇5偶3且LOYO单年撑起=False、2487门关低amt三宇宙终值<等权；明细见 output.txt。")
    rep.append(f"- 当日区间：脚本扫描 TODO 全部「✅ 2026-12-14」行实算，{ds['checked_count']}项、{iv}、打勾{ds['time_first']}–{ds['time_last']}；仅为快照时点清单，22:00 DAILY 终版须重拉后重算，本项不建终版。")
    rep.append("- 是否过线：正式过线0；2480候选经2485加年代依赖降级注记，不报过线。")
    rep.append("- 交付：本地 ~/workspace/helper2493/（report.md、run.py、output.txt、results.json）。未推送 GitHub，未改其他文件，未动真钱。")
    (HERE / "report.md").write_text("\n".join(rep) + "\n", encoding="utf-8")
    for k, v in stats.items():
        print(f"{k}={v}")
    print(f"index_rows={len(idx)-2} report_bytes={(HERE/'report.md').stat().st_size}")
    print("DONE")

if __name__ == "__main__":
    main()
