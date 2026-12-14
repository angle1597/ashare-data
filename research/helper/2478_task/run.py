#!/usr/bin/env python3
"""2478 incremental index 2464-2473, continuing 2442 format
(columns: num / theme / one-line conclusion / formal pass?).
Numbers extracted from local ~/workspace/helper2464..2473/results.json
via explicit paths and cross-checked against the TODO conclusion text.
TODO snapshot: ~/workspace/helper2478/HELPER_TODO.md (PAT get-file +
download_url raw, 2026-12-14; >1MB so Contents API content is empty).
Generates report.md + output.txt + results.json in this directory.
No new backtest. Formal passing candidates = 0.
2466 gap: its run.py push hit 403 and is still not in repo (TODO 2466
conclusion + 2469 audit results.json: GET 404 / PUT 403 policy_denied).
"""
import json, re, sys
from pathlib import Path

WS = Path.home() / "workspace"
HERE = WS / "helper2478"
TODO = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "HELPER_TODO.md"
NUMS = list(range(2464, 2474))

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
    """Return (display string with JSON paths, checks [(label, rounded_str, must_be_in_TODO_conclusion)])."""
    if n == 2464:
        o, e = d["universes"]["odd"], d["universes"]["even"]
        seg2 = e["merged_det_spliced"]["0.005"]["segs"][1]
        boot = e["bootstrap_det_spliced"]["boot_p10"]
        s = (f"奇five_pass_det_spliced={o['five_pass_det_spliced']}/5、偶={e['five_pass_det_spliced']}/5；"
             f"偶merged_det_spliced.0.005.segs[1]={f4(seg2)}、bootstrap_det_spliced.boot_p10={f4(boot)}；"
             f"拼接终值中位奇{f4(o['merged_det_spliced']['0.005']['med'])}/偶{f4(e['merged_det_spliced']['0.005']['med'])}")
        return s, [("seg2", f4(seg2), True), ("boot_p10", f4(boot), True)]
    if n == 2465:
        parts, checks = [], []
        for h in ("odd", "even"):
            lot5 = d["univ"][h]["lot"]["50000_0.005"]
            lot20 = d["univ"][h]["lot"]["200000_0.005"]
            parts.append(f"{h} 5万lot.50000_0.005.med={f4(lot5['med'])} loss_vs_frac={lot5['loss_vs_frac_med_pct']:.2f}% "
                         f"zero_frac_med={lot5['zero_frac_med']:.4f}；20万med={f4(lot20['med'])} loss={lot20['loss_vs_frac_med_pct']:.2f}%")
            checks.append((f"{h}5w_med", f4(lot5["med"]), True))
        return "；".join(parts), checks
    if n == 2466:
        fr = d["freeze"]
        audit = allres[2469]
        s = (f"freeze.total={fr['total']} cold_sub={fr['cold_sub']} w4_sub={fr['w4_sub']}；"
             f"trial_signal_day={d['trial_signal_day']} elig={d['elig']} "
             f"冷门候选{len(d['cold_cand_codes_amt_asc'])}只 W4带前{len(d['w4_preband_codes_code_asc'])}只；"
             f"缺口：本项results.json无403字段，run.py推遇403未推（TODO结论原文）；"
             f"2469复核 get_2466.status={audit['get_2466']['status']} put_2466.status={audit['put_2466']['status']} "
             f"error={audit['put_2466']['payload']['error']}，run.py仍未入仓")
        return s, [("cand3", "候选3只", True), ("w4pre55", "55只", True), ("403", "403", True)]
    if n == 2467:
        g = d["gradient"]["full"]["single_mean_net_005"]
        a1 = d["variants"]["abs1"]["full"]["single"]
        cap = a1["capacity"]["implied_total_cap_5pct_med_yuan"]
        s = (f"gradient.full.single_mean_net_005 abs1={g[0]:+.4f} abs5={g[4]:+.4f}（五档{['%+.4f'%x for x in g]}）；"
             f"abs1 single.n_events={a1['n_events']} implied_total_cap_5pct_med={cap:.0f}元（约{cap/1e4:.0f}万）")
        return s, [("abs1", f"{g[0]:+.4f}", True), ("abs5", f"{g[4]:+.4f}", True), ("n66", "n=66", True)]
    if n == 2468:
        parts, checks = [], []
        for w in ("30/70", "70/30"):
            mo = d["universes"]["odd"]["merged"][w]["0.005"]["med"]
            me = d["universes"]["even"]["merged"][w]["0.005"]["med"]
            po = d["universes"]["odd"]["five_pass"][w]
            pe = d["universes"]["even"]["five_pass"][w]
            parts.append(f"{w} merged.0.005.med奇{f4(mo)}/偶{f4(me)} five_pass奇{po}/偶{pe}")
            checks += [(f"{w}odd", f4(mo), True), (f"{w}even", f4(me), True)]
        return "；".join(parts), checks
    if n == 2469:
        p = d["put_2466"]["payload"]
        s = (f"get_2466.status={d['get_2466']['status']} put_2466_attempts={d['put_2466_attempts']} "
             f"put_2466.status={d['put_2466']['status']} error={p['error']} detail={p['detail']}；"
             f"retry={d['retry']} bypass={d['bypass']}；local_2466_run_py.bytes={d['local_2466_run_py']['bytes']}")
        return s, [("403", "403", True), ("policy", "policy_denied", True)]
    if n == 2470:
        parts, checks = [], []
        for h in ("odd", "even"):
            lo = d["loyo_det"][h]["loyo"]["0.005"]
            parts.append(f"{h} loyo_det.loyo.0.005.min_loyo={f4(lo['min_loyo'])}（剔{lo['min_loyo_year']}）"
                         f"max_excess_contrib={lo['max_excess_contrib']:.4f}（{lo['max_excess_year']}）")
            checks.append((f"{h}min", f4(lo["min_loyo"]), True))
        s = "；".join(parts) + f"；verdict_loyo_det.single_year_supported_label={d['verdict_loyo_det']['single_year_supported_label']}"
        return s, checks
    if n == 2471:
        parts, checks = [], []
        for h in ("odd", "even"):
            lo = d["loyo"][h]["loyo"]["0.005"]
            med1 = d["variants"]["only_amt"][h]["costs"]["0.01"]["med"]
            eqw = d["eqw"][h]["terminal"]
            parts.append(f"{h} loyo.0.005.min_loyo={f4(lo['min_loyo'])}（剔{lo['min_loyo_year']}）；"
                         f"only_amt 1% med={f4(med1)}<eqw{f4(eqw)}")
            checks.append((f"{h}min", f4(lo["min_loyo"]), True))
        s = "；".join(parts) + f"；verdict_loyo.single_year_supported_label={d['verdict_loyo']['single_year_supported_label']}"
        return s, checks
    if n == 2472:
        parts, checks = [], []
        for h in ("odd", "even"):
            p10 = d["universes"][h]["pressure"]["100000_0.005"]
            p20 = d["universes"][h]["pressure"]["200000_0.005"]
            parts.append(f"{h} pressure.100000_0.005.merged.med={f4(p10['merged']['med'])} "
                         f"loss_vs_base2462={p10['loss_vs_base2462_med_pct']:.2f}% pooled_zero_frac_med={p10['pooled_zero_frac_med']:.4f}；"
                         f"20万med={f4(p20['merged']['med'])} loss={p20['loss_vs_base2462_med_pct']:.2f}%")
            checks += [(f"{h}10w_med", f4(p10["merged"]["med"]), True),
                       (f"{h}loss", f"{p10['loss_vs_base2462_med_pct']:.2f}%", True)]
        return "；".join(parts), checks
    if n == 2473:
        cap = d["capacity"]["full"]["tickets"]
        m5 = cap["50000"]["participation"]["med"] * 100
        m20 = cap["200000"]["participation"]["med"] * 100
        s = (f"events={d['events']} amt_missing={d['amt_missing']}；"
             f"capacity.full.tickets.50000.participation.med={m5:.4f}% gt1_n={cap['50000']['gt1_n']}；"
             f"200000 med={m20:.4f}% gt1_n={cap['200000']['gt1_n']}/{d['events']} gt5_n={cap['200000']['gt5_n']}；竞价量未核实（TODO结论）")
        return s, [("part5", f"{m5:.4f}%", True), ("part20", f"{m20:.4f}%", True), ("gt1", "1/247", True)]
    raise ValueError(n)

PASS_NOTE = {
    2464: "否（偶拼接3/5，2025依赖降级注记；正式过线0）",
    2465: "否（整手压力只标注不升级；正式过线0）",
    2466: "否（纸面预注册，run.py 403未入仓缺口；正式过线0）",
    2467: "否（只诊断容量不选档；正式过线0）",
    2468: "否（两格两半5/5只称合并候选、日再平衡成本未核实，不选权重不升级；正式过线0）",
    2469: "否（非策略核查项，2466 run.py仍未入仓；正式过线0）",
    2470: "否（LOYO未触发单年撑起只标注不升级；正式过线0）",
    2471: "否（候选带注记背景复算，1%档两半低于等权，不升级；正式过线0）",
    2472: "否（整手压力只标注不升级；正式过线0）",
    2473: "否（只诊断容量，竞价量未核实，降级观察；正式过线0）",
}

def main():
    text = TODO.read_text(encoding="utf-8", errors="replace")
    rows = parse_todo(text)
    allres = {n: load(n) for n in NUMS}
    out_lines, results_rows, n_checks = [], [], 0
    for n in NUMS:
        r = rows[n]
        key, checks = key_numbers(n, allres[n], allres)
        for label, needle, must in checks:
            ok = needle in r["conclusion"]
            n_checks += 1
            out_lines.append(f"check {n} {label}: {needle} in TODO conclusion = {ok}")
            assert ok or not must, f"{n} {label}: {needle} not in TODO conclusion: {r['conclusion']}"
        r["key_numbers"] = key
        r["pass"] = PASS_NOTE[n]
        r["results_file"] = f"helper{n}/results.json"
        results_rows.append(r)
    stats = {
        "todo_bytes": len(text.encode()),
        "index_rows": len(results_rows),
        "range": "2464-2473",
        "local_results_json_files": len(allres),
        "number_checks_passed": n_checks,
        "formal_passing": 0,
        "gap_2466_run_py": "push 403 policy_denied, still not in repo (2469 audit GET404/PUT403)",
    }
    # index table (2442 columns + key-number source column)
    idx = ["| 编号 | 主题 | 一句结论（✅原文） | 关键数字核对（results.json） | 是否过线 |",
           "|---|---|---|---|---|"]
    for r in results_rows:
        idx.append(f"| {r['num']} | {esc(r['theme'])} | {esc(r['conclusion'])} | {esc(r['key_numbers'])} | {r['pass']} |")
    # output.txt
    out = [f"2478 incremental index 2464-2473 (continuing 2442 format)"]
    out += [f"{k}={v}" for k, v in stats.items()]
    out += out_lines
    out += ["", "INDEX_TABLE"] + idx
    (HERE / "output.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    (HERE / "results.json").write_text(
        json.dumps({"stats": stats, "rows": results_rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    # report.md (P2 fixed table + index table)
    rep = []
    rep.append("# 2478 增量索引 2464–2473（续 2442 格式）")
    rep.append("")
    rep.append("**结论：2464–2473 共10项增量索引已生成，正式过线0——2468/2470/2471 虽有两半5/5或LOYO未触发单年撑起，均只称候选/只标注不升级（日再平衡成本未核实、1%档低于等权等注记见各行）；2464 偶半剔2025拼接3/5带2025依赖降级注记；2466 run.py 推遇403仍未入仓为如实标注的缺口（2469复核 GET 404/PUT 403 policy_denied，非GitHub限流，内容是否触发policy未核实）。** 数字取各本地 results.json 显式路径并与 TODO ✅结论逐项核对（核对项数见 output.txt），主题与一句结论取 TODO 原文。未改 HELPER_TODO，未动真钱、不下单。")
    rep.append("")
    rep.append("可复跑命令：`cd ~/workspace/helper2478 && python3 run.py`（读本地 HELPER_TODO.md 快照与 ~/workspace/helper2464..2473/results.json，生成 report.md+output.txt+results.json；断言10行均已打勾、关键数字与TODO结论一致）")
    rep.append("")
    rep.append("## P2固定表 — 2478 索引项（非策略回测，成本列不适用）")
    rep.append("")
    rep.append("| 项目 | 0.25% | 0.5% | 1% | 说明 |")
    rep.append("|---|---|---|---|---|")
    p2 = [
        ("样本数（笔数/独立周数）", "非回测；索引10行（2464–2473），本地 results.json 10个"),
        ("区间", "TODO 快照 2026-12-14 拉取（1063706字节，PAT get-file+download_url raw）；各行区间见其原报告，未核实不重算"),
        ("宇宙与ST/退市口径", "不适用（索引项）；各行口径见其原报告"),
        ("入场与离场时点", "不适用（索引项）"),
        ("终值中位（p10/p90）", "不适用；各行关键终值见下表关键数字列（results.json路径标注）"),
        ("最大回撤中位（最差）", "不适用"),
        ("两段2021-23/2024-26", "不适用"),
        ("逐年", "不适用"),
        ("按周t（vs0）", "不适用"),
        ("对照：等权及差值t", "不适用"),
        ("对照：随机及差值t", "不适用"),
        ("五线判定（0.5%主判）", "不适用；正式过线0（见下表是否过线列，含降级/候选注记）"),
        ("滚动样本外", "未核实（本项未做）"),
        ("结论一句", "2464–2473增量索引10行已生成、关键数字与TODO结论核对一致，2466 run.py 403缺口如实标注，正式过线0"),
    ]
    for item, note in p2:
        if item == "结论一句":
            rep.append(f"| {item} | — | {note} | — | — |")
        else:
            rep.append(f"| {item} | — | — | — | {note} |")
    rep.append("")
    rep.append("## 增量索引表（续2442：编号/主题/一句结论/是否过线＋关键数字核对列）")
    rep.append("")
    rep += idx
    rep.append("")
    rep.append("## 方法与缺口")
    rep.append("")
    rep.append("- 数据源：PAT 拉 research/HELPER_TODO.md 最新版（文件1063706字节、>1MB 故 Contents API content为空，改用 download_url raw 拉取，200）；本地 ~/workspace/helper2464..2473/results.json（10个）。")
    rep.append("- 解析：编号2464–2473行，主题取 ✅前首句（去交付路径），一句结论取 ✅后原文（去时间戳）；10行均已打勾，断言通过。")
    rep.append("- 关键数字：run.py 内按项显式 JSON 路径提取（路径写在表中），并断言其四舍五入值出现在 TODO 结论原文中；核对明细见 output.txt。")
    rep.append("- 缺口如实标注：2466 的 results.json 本身无403字段，其 run.py 推遇403未推取自 TODO 2466 结论原文，2469 results.json 复核为 GET 404 / PUT 403 policy_denied/destination_unavailable（本地policy层非GitHub限流，内容是否触发未核实），run.py 仍未入仓，待policy放行后补推；本项不重试、不绕过。")
    rep.append("- 是否过线：按 TODO/各报告口径正式过线0；两半5/5者（2468/2471等）只称候选带注记，不报过线候选（报告门槛：未满足正式过线口径）。")
    rep.append("- 交付：research/helper/2478_task/（report.md、run.py、output.txt、results.json）。未改 HELPER_TODO，未动真钱。")
    (HERE / "report.md").write_text("\n".join(rep) + "\n", encoding="utf-8")
    for k, v in stats.items():
        print(f"{k}={v}")
    print(f"index_rows={len(idx)-2} report_bytes={(HERE/'report.md').stat().st_size}")
    print("DONE")

if __name__ == "__main__":
    main()
