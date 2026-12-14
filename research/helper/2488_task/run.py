#!/usr/bin/env python3
"""2488 incremental index 2474-2483, continuing 2478 format
(columns: num / theme / one-line conclusion / formal pass? + key-number check).
Numbers extracted from local ~/workspace/helper2474..2483/results.json
via explicit paths and cross-checked against the TODO conclusion text.
TODO snapshot: ~/workspace/helper2488/HELPER_TODO.md (PAT get-file size
1068044 + download_url raw with cache-bust, 2026-12-14; plain raw was
CDN-stale at 1065774 bytes with 2479-2483 unchecked, cache-bust raw
matched the API size exactly).
Generates report.md + output.txt in this directory. No new backtest.
Formal passing candidates = 0 (2480 both halves 5/5 only candidate
with notes, not formal pass).
"""
import json, re, sys
from pathlib import Path

WS = Path.home() / "workspace"
HERE = WS / "helper2488"
TODO = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "HELPER_TODO.md"
NUMS = list(range(2474, 2484))

def esc(s):
    return str(s).replace("|", "｜").replace("\n", " ").strip()

def parse_todo(text):
    rows = {}
    for line in text.splitlines():
        m = re.match(r"^(\d+)\.\s*(.*)$", line)
        if not m or int(m.group(1)) not in NUMS:
            continue
        num, rest = int(m.group(1)), m.group(2)
        assert "✅" in rest, f"{num} not checked in TODO snapshot"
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

def key_numbers(n, d, allres):
    """Return (display string with JSON paths, checks [(label, needle_in_TODO)]).
    Internal numeric assertions raise on inconsistency (marked 未核实 by caller
    only if we chose not to assert; here all asserted)."""
    if n == 2474:
        parts, checks = [], []
        for h in ("odd", "even"):
            sp = d["rolling"][h]["splice"]["0.005"]["det"]["med_prod"]
            t = d["rolling"][h]["weekly"]["det"]["t_vsEQW"]
            eqw = d["rolling"][h]["eqw_prod"]
            parts.append(f"{h} rolling.splice.0.005.det.med_prod={f4(sp)} eqw_prod={f4(eqw)} "
                         f"weekly.det.t_vsEQW={t:.3f}")
            checks += [(f"{h}_splice", f4(sp)), (f"{h}_t", f"{t:.3f}")]
        return "；".join(parts), checks
    if n == 2475:
        parts, checks = [], []
        for h in ("odd", "even"):
            ov = d["universes"][h]["overlap_det_vs_onlyamt"]["ov_det_pooled"]["med"] * 100
            ec = d["universes"][h]["corr"]["0.005"]["daily_excess_corr_det_amt"]["med"]
            parts.append(f"{h} overlap_det_vs_onlyamt.ov_det_pooled.med={ov:.2f}% "
                         f"corr.0.005.daily_excess_corr_det_amt.med={f4(ec)}")
            checks.append((f"{h}_excess_corr", f"{ec:.2f}"))
        return "；".join(parts), [("overlap_approx", "2.3%")] + checks
    if n == 2476:
        cap = d["universes"]["full"]["capacity"]
        m6250 = cap["6250"]["dist_pct"]["med"]
        m12500 = cap["12500"]["dist_pct"]["med"]
        gt1 = [d["universes"][h]["capacity"][s]["gt"]["1.0"]["k"]
               for h in ("full", "odd", "even") for s in ("6250", "12500")]
        assert all(k == 0 for k in gt1), gt1
        s = (f"full capacity.6250.dist_pct.med={m6250:.4f}% 12500.med={m12500:.4f}%；"
             f"gt.1.0.k全/奇/偶×两档={gt1}（均为0）；竞价量未核实（TODO结论）")
        return s, [("med6250", f"{m6250:.4f}%"), ("med12500", f"{m12500:.4f}%"),
                   ("gt1_zero", ">1%为0")]
    if n == 2477:
        parts, checks = [], []
        for h in ("odd", "even"):
            tail = d["universes"][h]["merged"]["0.005"]["tail"]
            eqw95 = d["universes"][h]["eqw"]["tail"]["var95"]["med"]
            parts.append(f"{h} merged.0.005.tail.var95.med={f4(tail['var95']['med'])}"
                         f"（eqw var95={f4(eqw95)}）min.med={f4(tail['min']['med'])} "
                         f"neg_share.med={f4(tail['neg_share']['med'])}")
            checks += [(f"{h}_var95", f4(tail["var95"]["med"])),
                       (f"{h}_min", f4(tail["min"]["med"]))]
        checks.append(("neg_share", f4(d["universes"]["odd"]["merged"]["0.005"]["tail"]["neg_share"]["med"])))
        return "；".join(parts), checks
    if n == 2478:
        st = d["stats"]
        assert st["index_rows"] == 10 and st["number_checks_passed"] == 27
        assert st["formal_passing"] == 0 and "403" in st["gap_2466_run_py"]
        s = (f"stats.index_rows={st['index_rows']} number_checks_passed={st['number_checks_passed']} "
             f"formal_passing={st['formal_passing']} gap_2466_run_py={st['gap_2466_run_py']}")
        return s, [("rows10", "10行"), ("checks27", "27项"), ("gap403", "403")]
    if n == 2479:
        parts, checks = [], []
        for c in ("0.0025", "0.005", "0.01"):
            cb = d["common_breakeven"][c]["det"]
            f_pct = cb["f_common_pct_per_day"]
            grid = cb["grid_both_above_eqw"]
            assert grid["0.0005"] is False and grid["0.001"] is False, (c, grid)
            parts.append(f"common_breakeven.{c}.det.f_common_pct_per_day={f_pct:.4f}%/日"
                         f"（grid_both_above_eqw f=0.0005:{grid['0.0005']}）")
            checks.append((f"be_{c}", f"{f_pct:.4f}"))
        checks.append(("f005", "0.05%/日"))
        return "；".join(parts) + "；实际换手未核实（TODO结论）", checks
    if n == 2480:
        parts, checks = [], []
        for h in ("odd", "even"):
            u = d["universes"][h]
            med05 = u["merged"]["0.005"]["med"]
            med01 = u["merged"]["0.01"]["med"]
            eqw = d["eqw"][h]["terminal"]
            assert u["five_pass"] == 5 and med01 < eqw, (h, u["five_pass"], med01, eqw)
            parts.append(f"{h} five_pass={u['five_pass']}/5 merged.0.005.med={f4(med05)} "
                         f"merged.0.01.med={f4(med01)}<eqw.terminal={f4(eqw)}")
            checks.append((f"{h}_med05", f4(med05)))
        checks.append(("five5", "5/5"))
        return "；".join(parts), checks
    if n == 2481:
        parts, dids = [], []
        for h in ("full", "odd", "even"):
            m = d["universes"][h]["marginal"]["B_r20off60"]
            did = m["did"]
            dids.append(did)
            assert m["closed"]["low_minus_high_net05"] > 0, h
            parts.append(f"{h} marginal.B_r20off60.did={did:+.4f} "
                         f"closed.low_minus_high_net05={m['closed']['low_minus_high_net05']:+.4f} "
                         f"gate_ratios.cand_rel_med_diff={d['universes'][h]['gate_ratios']['cand_rel_med_diff']:+.4f}")
        assert max(dids) <= 0.0017, dids
        s = "；".join(parts) + "（DiD为B池r20/off60口径；A池elig did约+0.0048未入TODO结论）"
        return s, [("did_max", "+0.0017")]
    if n == 2482:
        parts, checks = [], []
        for h, lab in (("odd", "奇"), ("even", "偶")):
            dd = d["universes"][h]["merged"]["0.005"]["dd"]
            eqw_dd = d["universes"][h]["eqw"]["dd"]
            uw = dd["uw_max_all"]["med"]
            parts.append(f"{h} merged.0.005.dd.uw_max_all.med={uw:.0f}日"
                         f"（eqw uw_max_all={eqw_dd['uw_max_all']['med']:.0f}）"
                         f"n_ep.med={dd['n_ep']['med']:.0f} censored.med={dd['censored']['med']:.0f}")
            checks.append((f"{h}_uw", f"{lab}{uw:.0f}"))
        return "；".join(parts), checks
    if n == 2483:
        trig = {}
        for h in ("full", "odd", "even"):
            trig[h] = sum(d["universes"][h]["by_cost"][c][nav]["mdd_trigger_curves"]
                          for c in ("0.0025", "0.005", "0.01") for nav in ("primary", "physical"))
            assert trig[h] == 0, (h, trig[h])
        assert d["data_gap_panel"]["gap_days"] == 0
        w4b = d["universes"]["full"]["by_cost"]["0.005"]["sleeve_dd"]["w4_curves_beyond_030"]
        assert w4b == 26, w4b
        slip = d["universes"]["full"]["slippage"]
        s = (f"mdd_trigger_curves合计全/奇/偶={trig['full']}/{trig['odd']}/{trig['even']}"
             f"（三档成本×主/物理NAV）；data_gap_panel.gap_days={d['data_gap_panel']['gap_days']}；"
             f"full by_cost.0.005.sleeve_dd.w4_curves_beyond_030={w4b}/30；"
             f"full slippage.evaluable_legs={slip['evaluable_legs']} trigger={slip['trigger']}")
        return s, [("trigger0", "触发0次"), ("w4_26", "26/30"), ("slip_unverified", "未核实")]
    raise ValueError(n)

PASS_NOTE = {
    2474: "否（滚动周t不显著不升级；正式过线0）",
    2475: "否（同一因子赌注不可互作独立确认；正式过线0）",
    2476: "否（只诊断容量，竞价量未核实；正式过线0）",
    2477: "否（只描述尾部不升级；正式过线0）",
    2478: "否（索引项，2466 run.py 403缺口如实标；正式过线0）",
    2479: "否（成本压力只量化余量，实际换手未核实不升级；正式过线0）",
    2480: "否（两半五线5/5只称候选带注记：非独立确认、日再平衡成本未核实、1%档低于等权；正式过线0）",
    2481: "否（只诊断不改规则；正式过线0）",
    2482: "否（只描述回撤持续期不升级；正式过线0）",
    2483: "否（只诊断判停不改规则，滑点停未核实；正式过线0）",
}

def main():
    text = TODO.read_text(encoding="utf-8", errors="replace")
    rows = parse_todo(text)
    allres = {n: load(n) for n in NUMS}
    out_lines, results_rows, n_checks = [], [], 0
    for n in NUMS:
        r = rows[n]
        key, checks = key_numbers(n, allres[n], allres)
        for label, needle in checks:
            ok = needle in r["conclusion"]
            n_checks += 1
            out_lines.append(f"check {n} {label}: {needle} in TODO conclusion = {ok}")
            assert ok, f"{n} {label}: {needle} not in TODO conclusion: {r['conclusion']}"
        r["key_numbers"] = key
        r["pass"] = PASS_NOTE[n]
        results_rows.append(r)
    stats = {
        "todo_bytes": len(text.encode()),
        "index_rows": len(results_rows),
        "range": "2474-2483",
        "local_results_json_files": len(allres),
        "number_checks_passed": n_checks,
        "formal_passing": 0,
        "candidate_note": "2480 both halves five_pass=5/5 candidate-with-notes only, not formal pass",
    }
    idx = ["| 编号 | 主题 | 一句结论（✅原文） | 关键数字核对（results.json） | 是否过线 |",
           "|---|---|---|---|---|"]
    for r in results_rows:
        idx.append(f"| {r['num']} | {esc(r['theme'])} | {esc(r['conclusion'])} | {esc(r['key_numbers'])} | {r['pass']} |")
    out = ["2488 incremental index 2474-2483 (continuing 2478 format)"]
    out += [f"{k}={v}" for k, v in stats.items()]
    out += out_lines
    out += ["", "INDEX_TABLE"] + idx
    (HERE / "output.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    rep = []
    rep.append("# 2488 增量索引 2474–2483（续 2478 格式）")
    rep.append("")
    rep.append(f"**结论：2474–2483 共10项增量索引已生成，正式过线0——2480 只amt+W4合并奇偶两半五线5/5只称候选带注记（非独立确认、日再平衡成本未核实、1%档两半低于等权），不报正式过线；其余为滚动/重叠/容量/尾部/成本压力/门环境/回撤持续期/判停回放等诊断与2478索引本身，均不升级。** 数字取各本地 results.json 显式路径并与 TODO ✅结论逐项核对（{n_checks}项，见 output.txt），主题与一句结论取 TODO 原文。未改 HELPER_TODO，未动真钱、不下单。")
    rep.append("")
    rep.append("可复跑命令：`cd ~/workspace/helper2488 && python3 run.py`（读本地 HELPER_TODO.md 快照与 ~/workspace/helper2474..2483/results.json，生成 report.md+output.txt；断言10行均已打勾、关键数字与TODO结论一致）")
    rep.append("")
    rep.append("## P2固定表 — 2488 索引项（非策略回测，成本列不适用）")
    rep.append("")
    rep.append("| 项目 | 0.25% | 0.5% | 1% | 说明 |")
    rep.append("|---|---|---|---|---|")
    p2 = [
        ("样本数（笔数/独立周数）", "非回测；索引10行（2474–2483），本地 results.json 10个"),
        ("区间", f"TODO 快照 2026-12-14 拉取（{stats['todo_bytes']}字节，PAT get-file size核对+download_url raw带cache-bust；无cache-bust的raw为CDN旧版1065774字节、2479–2483未打勾，已弃用）；各行区间见其原报告，未核实不重算"),
        ("宇宙与ST/退市口径", "不适用（索引项）；各行口径见其原报告"),
        ("入场与离场时点", "不适用（索引项）"),
        ("终值中位（p10/p90）", "不适用；各行关键终值见下表关键数字列（results.json路径标注）"),
        ("最大回撤中位（最差）", "不适用"),
        ("两段2021-23/2024-26", "不适用"),
        ("逐年", "不适用"),
        ("按周t（vs0）", "不适用"),
        ("对照：等权及差值t", "不适用"),
        ("对照：随机及差值t", "不适用"),
        ("五线判定（0.5%主判）", "不适用；正式过线0（2480两半5/5只称候选带注记，见下表是否过线列）"),
        ("滚动样本外", "未核实（本项未做；2474滚动结果见其行）"),
        ("结论一句", f"2474–2483增量索引10行已生成、{n_checks}项关键数字与TODO结论核对一致，2480两半5/5只称候选带注记，正式过线0"),
    ]
    for item, note in p2:
        if item == "结论一句":
            rep.append(f"| {item} | — | {note} | — | — |")
        else:
            rep.append(f"| {item} | — | — | — | {note} |")
    rep.append("")
    rep.append("## 增量索引表（续2478：编号/主题/一句结论/是否过线＋关键数字核对列）")
    rep.append("")
    rep += idx
    rep.append("")
    rep.append("## 方法与缺口")
    rep.append("")
    rep.append(f"- 数据源：PAT get-file 拉 research/HELPER_TODO.md 元数据（size={stats['todo_bytes']}、>1MB 故 Contents API content为空），download_url raw 带 cache-bust 拉取正文并与 API size 逐字节核对一致；无 cache-bust 的 raw 首拉为 CDN 旧版（1065774字节，2479–2483 未打勾）已弃用不入表。本地 ~/workspace/helper2474..2483/results.json（10个）。")
    rep.append("- 解析：编号2474–2483行，主题取 ✅前首句（去交付路径），一句结论取 ✅后原文（去时间戳）；10行均已打勾，断言通过。")
    rep.append("- 关键数字：run.py 内按项显式 JSON 路径提取（路径写在表中），并断言其四舍五入值出现在 TODO 结论原文中；另有内部断言（2476 >1%全为0、2479 f=0.05%/日起两半不高于等权、2480 1%档两半低于等权、2481 B池DiD≤+0.0017且门关低amt优势>0、2483 判停触发合计0与W4越-0.30为26/30）；核对明细见 output.txt。")
    rep.append("- 口径注记：2481 TODO结论 DiD≤+0.0017 为 B池（r20/off60条件池）口径，A池（elig全池）did约+0.0048 未入 TODO 结论，表中已注明；2483 的26/30 为全宇宙0.5%成本档 W4袖越-0.30曲线数。")
    rep.append("- 是否过线：按 TODO/各报告口径正式过线0；2480 两半五线5/5只称候选带注记（只amt看过消融后挑出非独立确认、日再平衡成本未核实），不报过线候选升级。")
    rep.append("- 交付：research/helper/2488_task/（report.md、run.py、output.txt）。未改 HELPER_TODO，未动真钱。")
    (HERE / "report.md").write_text("\n".join(rep) + "\n", encoding="utf-8")
    for k, v in stats.items():
        print(f"{k}={v}")
    print(f"index_rows={len(idx)-2} report_bytes={(HERE/'report.md').stat().st_size}")
    print("DONE")

if __name__ == "__main__":
    main()
