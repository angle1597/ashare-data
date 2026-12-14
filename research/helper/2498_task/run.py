#!/usr/bin/env python3
"""2498 incremental index 2489-2493 (continuing 2493 format).
Numbers from local ~/workspace/helper2489..2493/results.json explicit paths,
cross-checked against TODO conclusions in HELPER_TODO_new.md.
Formal passing = 0. No GitHub push. Generates report.md+output.txt+results.json.
"""
import json, re, sys
from pathlib import Path

WS = Path.home() / "workspace"
HERE = WS / "helper2498"
TODO = Path(sys.argv[1]) if len(sys.argv) > 1 else (
    WS / "goals/goal-4/hidden_files/helper-1227-1214/HELPER_TODO_new.md")
NUMS = list(range(2489, 2494))

def esc(s):
    return str(s).replace("|", "｜").replace("\n", " ").strip()

def parse_todo(text):
    rows = {}
    for line in text.splitlines():
        m = re.match(r"^(\d+)\.\s*(.*)$", line)
        if not m:
            continue
        num, rest = int(m.group(1)), m.group(2)
        if num not in NUMS:
            continue
        assert "✅" in rest, f"{num} not checked in TODO"
        topic, concl = rest.split("✅", 1)
        topic = re.sub(r"\s*交付\s*research/helper/\S+.*$", "", topic).strip()
        theme = re.split(r"。", topic)[0].strip()
        concl = re.sub(r"^\s*\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}\s*", "", concl).strip()
        rows[num] = {"num": num, "theme": theme, "conclusion": concl}
    assert sorted(rows) == NUMS, f"TODO rows missing: {sorted(set(NUMS)-set(rows))}"
    return rows

def load(n):
    p = WS / f"helper{n}" / "results.json"
    assert p.exists(), f"missing {p}"
    return json.loads(p.read_text(encoding="utf-8"))

def f4(x):
    return f"{x:.4f}"

def key_numbers(n):
    """(display with JSON paths, checks [(label, needle_in_TODO)])"""
    if n == 2489:
        d, parts = load(n), []
        for h in ("odd", "even"):
            u = d["universes"][h]["merged"]
            m04, m061 = u["0.009"], u["0.0111"]
            assert m04["delta_pp"] == 0.4 and m061["delta_pp"] == 0.61
            assert m04["med"] > m04["eqw_terminal"], h
            parts.append(f"{h} merged.0.009(+0.4pp).med={f4(m04['med'])}>eqw={f4(m04['eqw_terminal'])} "
                         f"merged.0.0111(+0.61pp).med={f4(m061['med'])} eqw={f4(m061['eqw_terminal'])} "
                         f"above_eqw_med={m061['above_eqw_med']}")
        assert d["universes"]["odd"]["merged"]["0.0111"]["med"] < d["eqw"]["odd"]["terminal"]
        assert abs(d["universes"]["even"]["merged"]["0.0111"]["med"] - d["eqw"]["even"]["terminal"]) < 0.01
        assert "未核实" in d["real_internal_cost"]
        parts.append("real_internal_cost=未核实")
        return "；".join(parts), [("plus04", "+0.4pp两半仍高于等权"), ("odd061", "奇1.3354"),
                                  ("even061", "偶1.3702"), ("unverified", "真实袖内成本未核实")]
    if n == 2490:
        d, parts = load(n), []
        for h in ("full", "odd", "even"):
            bc = d["universes"][h]["by_cost"]["0.005"]
            wf = bc["mon_lead"]["which_first"]
            lead50 = bc["mon_lead"]["roll50_vs_w4dd30"]["lead_med"]
            prim30 = bc["mon_dd"]["primary"]["0.3"]["crossed"]
            assert wf["roll20"] == 30 and wf["roll50"] == 0, (h, wf)
            assert prim30 == 0, h
            parts.append(f"{h} mon_lead.which_first.roll20={wf['roll20']}/30 roll50={wf['roll50']} "
                         f"roll50_vs_w4dd30.lead_med={lead50} mon_dd.primary.0.3.crossed={prim30}")
        return "；".join(parts), [("roll20", "roll20≤0恒最早"), ("roll50", "roll50与回撤越线同窗或滞后无领先"),
                                  ("merged_dd", "合并层dd-0.30恒不触")]
    if n == 2491:
        d, parts, checks = load(n), [], []
        for h, lab in (("odd", "奇"), ("even", "偶")):
            r = d["rolling"][h]
            splice = r["splice"]["0.005"]["merged"]["med_prod"]
            t = r["weekly"]["merged"]["t_vsEQW"]
            assert splice > r["eqw_prod"] and abs(t) < 1.96, h
            assert splice < r["prior_constants"]["det_merge_2474"], h
            parts.append(f"{h} rolling.splice.0.005.merged.med_prod={f4(splice)}>eqw_prod={f4(r['eqw_prod'])} "
                         f"weekly.merged.t_vsEQW={f4(t)} prior_constants.det_merge_2474={r['prior_constants']['det_merge_2474']}")
            checks.append((f"{h}_splice", f"{lab}{f4(splice)}"))
        y2026 = [y for y in d["rolling"]["even"]["years"] if y["test_year"] == 2026][0]
        med2026 = y2026["costs"]["0.005"]["merged"]["med"]
        assert med2026 < 1, med2026
        parts.append(f"even years[2026].costs.0.005.merged.med={f4(med2026)}<1")
        checks += [("weekly_t", "周t不显著"), ("even2026", "偶2026<1"),
                   ("below_det", "低于确定性合并滚动")]
        return "；".join(parts), checks
    if n == 2492:
        d, parts, checks = load(n), [], []
        for h in ("odd", "even"):
            v = d["variants"]["open_low"][h]
            med = v["costs"]["0.005"]["med"]
            t = v["costs"]["0.005"]["wk_t_vsEQW_med"]
            assert v["five_pass"] == 5 and abs(t) < 1.96, h
            parts.append(f"{h} variants.open_low.five_pass={v['five_pass']}/5 costs.0.005.med={f4(med)} "
                         f"wk_t_vsEQW_med={f4(t)}")
            checks.append((f"{h}_med", f4(med)))
        odd1 = d["variants"]["open_low"]["odd"]["costs"]["0.01"]["med"]
        assert odd1 < d["eqw"]["odd"]["terminal"] and d["formal_pass"] == 0
        parts.append(f"odd costs.0.01.med={f4(odd1)}<eqw.odd.terminal={f4(d['eqw']['odd']['terminal'])} formal_pass=0")
        checks += [("five55", "两半五线5/5"), ("bias", "带选择偏差注记"),
                   ("weekly_t", "周t不显著"), ("odd1pct", "1%奇低于等权")]
        return "；".join(parts), checks
    if n == 2493:
        d = load(n)
        s = d["stats"]
        assert s["index_rows"] == 5 and s["number_checks_passed"] == 17
        assert s["formal_passing"] == 0 and s["range"] == "2484-2488"
        dp = s["daily_prep"]
        assert dp["checked_count"] == 444 and dp["min_num"] == 2045 and dp["max_num"] == 2488
        assert dp["contiguous"] is True
        txt = (f"stats.index_rows={s['index_rows']} number_checks_passed={s['number_checks_passed']} "
               f"range={s['range']} formal_passing={s['formal_passing']} "
               f"daily_prep.checked_count={dp['checked_count']} min_num={dp['min_num']} max_num={dp['max_num']} "
               f"contiguous={dp['contiguous']}")
        return txt, [("rows5", "共5行"), ("checks17", "17项数字核对全过"),
                     ("daily444", "当日已交444项编号2045-2488连续")]
    raise ValueError(n)

PASS_NOTE = {
    2489: "否（成本压力，真实袖内成本未核实不升级；正式过线0）",
    2490: "否（只给监控读数不改判停不立新规则；正式过线0）",
    2491: "否（滚动周t不显著、年代依赖证据弱不升级；正式过线0）",
    2492: "否（两半五线5/5只称带选择偏差注记，非独立确认；正式过线0）",
    2493: "否（索引项；正式过线0）",
}

def main():
    text = TODO.read_text(encoding="utf-8", errors="replace")
    rows = parse_todo(text)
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
             "range": "2489-2493", "local_results_json_files": 5,
             "number_checks_passed": n_checks, "formal_passing": 0}
    idx = ["| 编号 | 主题 | 一句结论（✅原文） | 关键数字核对（results.json） | 是否过线 |",
           "|---|---|---|---|---|"]
    for r in results_rows:
        idx.append(f"| {r['num']} | {esc(r['theme'])} | {esc(r['conclusion'])} | {esc(r['key_numbers'])} | {r['pass']} |")
    out = ["2498 incremental index 2489-2493 (continuing 2493 format)"]
    out += [f"{k}={v}" for k, v in stats.items()]
    out += out_lines + ["", "INDEX_TABLE"] + idx
    HERE.mkdir(parents=True, exist_ok=True)
    (HERE / "output.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    (HERE / "results.json").write_text(json.dumps(
        {"task": "2498 增量索引2489-2493", "stats": stats, "rows": results_rows},
        ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    rep = []
    rep.append("# 2498 增量索引 2489–2493（续 2493 格式）")
    rep.append("")
    rep.append(f"**结论：2489–2493 共5项增量索引已生成、{n_checks}项关键数字与 TODO ✅结论核对一致，正式过线0——2492 门开低amt两半五线5/5只称带选择偏差注记（看过2487后挑出非独立确认、周t不显著、1%奇低于等权），2491 只amt+W4滚动拼接奇1.3767/偶1.2125周t不显著证据弱，2489 袖内成本+0.61pp奇1.3354已低于等权，2490 监控roll20恒最早但噪声型，2493 为索引本身，均不升级。** 未改 HELPER_TODO，未推送，未动真钱、不下单。")
    rep.append("")
    rep.append("可复跑命令：`cd ~/workspace/helper2498 && python3 run.py`（读 HELPER_TODO_new.md 与 ~/workspace/helper2489..2493/results.json，生成 report.md+output.txt+results.json；断言5行均已打勾、关键数字与TODO结论一致）")
    rep.append("")
    rep.append("## P2固定表 — 2498 索引项（非策略回测，成本列不适用）")
    rep.append("")
    rep.append("| 项目 | 0.25% | 0.5% | 1% | 说明 |")
    rep.append("|---|---|---|---|---|")
    p2 = [
        ("样本数（笔数/独立周数）", "非回测；索引5行（2489–2493），本地 results.json 5个"),
        ("区间", f"TODO {TODO}（{stats['todo_bytes']}字节）；各行区间见其原报告，未核实不重算"),
        ("宇宙与ST/退市口径", "不适用（索引项）；各行口径见其原报告"),
        ("入场与离场时点", "不适用（索引项）"),
        ("终值中位（p10/p90）", "不适用；各行关键数字见下表（results.json路径标注）"),
        ("最大回撤中位（最差）", "不适用"),
        ("两段2021-23/2024-26", "不适用"),
        ("逐年", "不适用"),
        ("按周t（vs0）", "不适用"),
        ("对照：等权及差值t", "不适用"),
        ("对照：随机及差值t", "不适用"),
        ("五线判定（0.5%主判）", "不适用；正式过线0（2492两半5/5只称带选择偏差注记）"),
        ("滚动样本外", "未核实（本项未做）"),
        ("结论一句", f"2489–2493增量索引5行已生成、{n_checks}项核对一致，正式过线0"),
    ]
    for item, note in p2:
        if item == "结论一句":
            rep.append(f"| {item} | — | {note} | — | — |")
        else:
            rep.append(f"| {item} | — | — | — | {note} |")
    rep.append("")
    rep.append("## 增量索引表（续2493：编号/主题/一句结论/是否过线＋关键数字核对列）")
    rep.append("")
    rep += idx
    rep.append("")
    rep.append("## 方法与缺口")
    rep.append("")
    rep.append(f"- 数据源：{TODO} 中2489–2493结论行；本地 ~/workspace/helper2489..2493/results.json（5个）。")
    rep.append("- 解析：编号2489–2493行，主题取 ✅前首句（去交付路径），一句结论取 ✅后原文（去时间戳）；5行均已打勾，断言通过。")
    rep.append("- 关键数字：run.py 内按项显式 JSON 路径提取（路径写在表中），断言四舍五入值出现在 TODO 结论原文中；内部断言含2489 +0.4pp两半>等权且+0.61pp奇<等权偶贴线、2490 三宇宙roll20首触发30/30且合并dd-0.30触发0、2491 拼接>等权但周t不显著且偶2026<1、2492 两半5/5且1%奇<等权；明细见 output.txt。")
    rep.append("- 是否过线：正式过线0；2492两半五线5/5因选择偏差只称注记，不报过线候选。")
    rep.append("- 交付：本地 ~/workspace/helper2498/（report.md、run.py、output.txt、results.json）。未推送 GitHub，未改其他文件，未动真钱。")
    (HERE / "report.md").write_text("\n".join(rep) + "\n", encoding="utf-8")
    for k, v in stats.items():
        print(f"{k}={v}")
    print(f"index_rows={len(idx)-2} report_bytes={(HERE/'report.md').stat().st_size}")
    print("DONE")

if __name__ == "__main__":
    main()
