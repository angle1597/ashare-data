#!/usr/bin/env python3
"""7137: 双源验收进展+回填执行启动入账核查(只读,不回填不改数据)。
核:TODO未勾/尾部暂停门、四份2026-12-20报告关键结论、回填单写者痕迹(备份+tmp)、影子账manifest。
"""
import hashlib, json, pathlib, re
HOME = pathlib.Path.home()
todo = HOME / "workspace/goals/goal-4/hidden_files/helper-1220-1527/HELPER_TODO.md"
lines = todo.read_text().splitlines()
unchecked = [int(m.group(1)) for l in lines if (m := re.match(r"^(\d+)\.\s", l)) and "✅" not in l]
print(f"todo_lines={len(lines)} unchecked={unchecked}")
print("todo_tail_pause_isst_undecided=", any("isST源未定" in l for l in lines[-5:]))
checks = {
    "isst": ("workspace/proactivity/isst-source-hunt-2026-12-20.md",
             ["CryUshio/ashare-market-base", "99.9919%", "603778", "未下载、未回填"]),
    "tencent": ("workspace/proactivity/tencent-newfqkline-acceptance-2026-12-20.md",
                ["有条件通过", "161", "1.37e-5", "0.488pp", "未回填"]),
    "shadow": ("workspace/proactivity/paper-shadow-ledger-2026-12-20.md", []),
    "winner": ("workspace/proactivity/winner-event-timeline-2026-12-20.md", []),
}
for name, (rel, keys) in checks.items():
    p = HOME / rel
    txt = p.read_text() if p.exists() else ""
    print(f"{name}: exists={p.exists()} bytes={p.stat().st_size if p.exists() else 0} "
          f"sha256={hashlib.sha256(txt.encode()).hexdigest()[:16] if txt else '-'} "
          f"keys_ok={all(k in txt for k in keys)}")
data = HOME / "workspace/data-3y"
for pat in ["*.bak-20261220-prebackfill", "*.tmp-backfill*"]:
    for p in sorted(data.glob(pat)):
        print(f"backfill_trace: {p.name} bytes={p.stat().st_size}")
man = json.loads((HOME / "workspace/goals/goal-4/hidden_files/paper-shadow/manifest.json").read_text())
print(f"shadow_manifest: window={man['shadow_window']} legs_total={man['legs_total']} formal_touched={man['formal_legs_touched']}")
print("formal_pass=0 backfill_completion=未核实(执行中,本项不判完成不解HOLD)")
