#!/usr/bin/env python3
"""2715 DAILY_2026-12-14晚间二更: count today's checked items in HELPER_TODO.md.
口径: 今日打勾数 = 含 '✅ 2026-12-14' 的行数 (脚本数, 非手数).
2711-2715 at pull time (18:40) unchecked; +5 is expectation only, not yet checked.
"""
import re, sys
from pathlib import Path

here = Path(__file__).resolve().parent
cands = [Path(sys.argv[1])] if len(sys.argv) > 1 else [
    here.parent / "HELPER_TODO.md",          # local layout
    here.parent.parent / "HELPER_TODO.md",   # repo: research/helper/2715_topic -> research/
]
todo_path = next((p for p in cands if p.exists()), None)
assert todo_path, f"HELPER_TODO.md not found in {cands}"
lines = todo_path.read_text(encoding="utf-8", errors="replace").splitlines()

item_re = re.compile(r"^(\d+)\.\s")
items = [(int(m.group(1)), ln) for ln in lines if (m := item_re.match(ln))]
checked = [(n, ln) for n, ln in items if "✅" in ln]
today = [(n, ln) for n, ln in checked if "✅ 2026-12-14" in ln]
unchecked = [n for n, ln in items if "✅" not in ln]
recent = [(n, ln) for n, ln in today if 2696 <= n <= 2710]
pending = [n for n in unchecked if 2711 <= n <= 2715]
# formal-pass claims in conclusion text (after ✅) only; task descriptions excluded.
# Note: an earlier-today claim may later be downgraded; formal_pass=0 is the standing
# verdict in every 2696-2710 conclusion, checked separately below.
def concl(ln): return ln.split("✅", 1)[1] if "✅" in ln else ""
pass_claims = [(n, ln) for n, ln in today
               if re.search(r"正式过线(?!\s*0)", concl(ln)) or ("称过线候选" in concl(ln))]
recent_pass_claims = [(n, ln) for n, ln in recent if (n, ln) in pass_claims]

out = []
out.append(f"todo_path={todo_path}")
out.append(f"items_total={len(items)} checked_total={len(checked)}")
out.append("today_checked_count=%d  # 口径: 含'✅ 2026-12-14'的行数" % len(today))
out.append(f"today_checked_min={min(n for n,_ in today)} today_checked_max={max(n for n,_ in today)}")
out.append(f"unchecked={unchecked}")
out.append(f"pending_2711_2715={pending} (18:40拉取时未打勾)")
out.append(f"expected_after_2711_2715_checked={len(today)+5}  # 预期: 今日数+5, 非已打勾, 以TODO实际✅为准")
out.append(f"recent_2696_2710_checked={len(recent)}/15 ids={[n for n,_ in recent]}")
out.append(f"formal_pass_claim_ids_today={[n for n,_ in pass_claims]} (含当日早些已降级宣称, 非现行判定)")
out.append(f"formal_pass_claims_2696_2710={len(recent_pass_claims)} formal_pass=0")
for n, ln in recent:
    c = ln.split("✅", 1)[1].strip()
    out.append(f"- {n} ✅ {c}")
checks = [
    ("recent 2696-2710 all checked", len(recent) == 15),
    ("2711-2715 pending at pull", pending == [2711, 2712, 2713, 2714, 2715]),
    ("max today checked == 2710", max(n for n, _ in today) == 2710),
    ("no formal pass claim in 2696-2710", len(recent_pass_claims) == 0),
    ("all 2696-2710 conclusions say 正式过线0", all("正式过线0" in concl(ln) for _, ln in recent)),
    ("today count > 651 (2695定版投影)", len(today) > 651),
]
for name, ok in checks:
    out.append(f"check {'PASS' if ok else 'FAIL'}: {name}")
out.append(f"checks {sum(ok for _, ok in checks)}/{len(checks)}")
text = "\n".join(out) + "\n"
(here / "output.txt").write_text(text, encoding="utf-8")
print(text, end="")
assert all(ok for _, ok in checks)
