#!/usr/bin/env python3
"""1833 checks: 九项齐全、全☐、每项有定位路径+判定标准。只读同目录 report.md。"""
import pathlib, re, sys

text = (pathlib.Path(__file__).parent / "report.md").read_text(encoding="utf-8")
FIELDS = ["signal_price", "price_source", "substitute_used", "substitute_kind",
          "dev_auction_signal_pct", "prev_close", "limit_price",
          "recorder_signal_price", "status/missing_reason/upstream_ref"]

rows = {}
for line in text.splitlines():
    m = re.match(r"\| (\d) \| ([^|]+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|", line)
    if m:
        rows[int(m.group(1))] = [g.strip() for g in m.groups()[1:]]

checks = []
def chk(name, ok, detail=""):
    checks.append(ok)
    print(f"{'PASS' if ok else 'FAIL'} {name} {detail}".rstrip())

chk("nine_rows", sorted(rows) == list(range(1, 10)), f"rows={sorted(rows)}")
chk("fields_exact", all(FIELDS[i] in rows[i + 1][0] for i in range(9)),
    " ".join(rows[i + 1][0] for i in range(9) if i + 1 in rows))
chk("all_pending_box", all(rows[i][4] == "☐" for i in rows) and len(rows) == 9,
    f"boxes={[rows[i][4] for i in sorted(rows)]}")
chk("no_done_mark", "✅" not in text)
chk("each_has_location", all(len(rows[i][2]) >= 20 and ("research/helper/" in rows[i][2] or "本表#" in rows[i][2]) for i in rows),
    f"loc_lens={[len(rows[i][2]) for i in sorted(rows)]}")
chk("each_has_criterion", all(len(rows[i][3]) >= 20 and ("未核实" in rows[i][3] or "☐" in rows[i][3]) for i in rows),
    f"crit_lens={[len(rows[i][3]) for i in sorted(rows)]}")
chk("source_status_present", all(rows[i][1] for i in rows),
    " | ".join(rows[i][1] for i in sorted(rows)))
chk("p2_table_first", text.index("P2固定表") < text.index("九项来源取证清单（全☐")
    and "成本0.25%/0.5%/1%三列" in text and "可复跑命令" in text)
chk("unverified_kept", text.count("未核实") >= 9 and "不替裁定" in text,
    f"unverified_count={text.count('未核实')}")

print(f"checks {sum(checks)}/{len(checks)}")
sys.exit(0 if all(checks) else 1)
