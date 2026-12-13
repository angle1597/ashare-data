#!/usr/bin/env python3
"""1838 R1九项判定标准裁定表自检：九项齐全、字段逐字、全☐、每项有选项与证据门槛。"""
import pathlib, re, sys
p = pathlib.Path(__file__).with_name("report.md")
t = p.read_text(encoding="utf-8")
checks = []
def chk(name, ok, detail=""):
    checks.append(ok)
    print(f"{'PASS' if ok else 'FAIL'} {name} {detail}".rstrip())

rows = {}
for line in t.splitlines():
    m = re.match(r"\| (\d) \| ([^|]+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|", line)
    if m:
        rows[int(m.group(1))] = [g.strip() for g in m.groups()[1:]]
chk("nine_rows", sorted(rows) == list(range(1, 10)), f"rows={sorted(rows)}")

expected_fields = ["signal_price", "price_source", "substitute_used", "substitute_kind",
                   "dev_auction_signal_pct", "prev_close（W4分列）", "limit_price（W4分列）",
                   "recorder_signal_price", "status/missing_reason/upstream_ref"]
fields = [rows[i][0] for i in range(1, 10)] if len(rows) == 9 else []
chk("fields_exact", fields == expected_fields, " ".join(fields))

# 全☐：无已勾选/完成标记；每行裁定列为☐，选项列每个选项均以☐开头
chk("no_done_mark", "☑" not in t and "✅" not in t and "✔" not in t)
chk("ruling_col_pending", len(rows) == 9 and all(rows[i][4] == "☐" for i in range(1, 10)),
    f"boxes={[rows[i][4] for i in range(1, 10)]}" if len(rows) == 9 else "")
opt_counts = [rows[i][2].count("☐") for i in range(1, 10)] if len(rows) == 9 else []
chk("each_has_options", len(opt_counts) == 9 and all(c >= 3 for c in opt_counts), f"opt_counts={opt_counts}")
chk("options_cover_unverified", len(rows) == 9 and all("保持未核实" in rows[i][2] and "退回补证" in rows[i][2] for i in range(1, 10)))
chk("item6_ab_options", len(rows) == 9 and "随A纳入prev_close_raw" in rows[6][2] and "B下同禁" in rows[6][2])

crit_lens = [len(rows[i][1]) for i in range(1, 10)] if len(rows) == 9 else []
chk("each_has_criterion", len(crit_lens) == 9 and all(n >= 40 for n in crit_lens), f"crit_lens={crit_lens}")
thr_lens = [len(rows[i][3]) for i in range(1, 10)] if len(rows) == 9 else []
chk("each_has_threshold", len(thr_lens) == 9 and all(n >= 40 for n in thr_lens), f"thr_lens={thr_lens}")
chk("threshold_no_partial", len(rows) == 9 and all("才可勾" in rows[i][3] for i in range(1, 10)))

chk("p2_table_first", t.find("P2固定表") != -1 and t.find("P2固定表") < t.find("九项裁定表"))
chk("source_1833_shas", "49b72b4d" in t and "ff1d97c5" in t)
chk("unverified_kept", t.count("未核实") >= 20, f"unverified_count={t.count('未核实')}")
chk("no_adjudication", "不替裁定" in t and "不报过线" in t)
print(f"checks {sum(checks)}/{len(checks)}")
sys.exit(0 if all(checks) else 1)
