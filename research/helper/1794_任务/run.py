#!/usr/bin/env python3
"""1794: DAILY_2026-12-13 increment 1765-1789 check + 22:00 merge prep.
Reads HELPER_TODO snapshot + pulled DAILY copy; prints checks/fails/gaps.
No strategy claim; positive pass-claim detection per 292 gate."""
import argparse, re, sys
from pathlib import Path

def find(cands):
    for c in cands:
        if c and Path(c).exists():
            return Path(c)
    return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--todo", default=None)
    ap.add_argument("--daily", default=None)
    ap.add_argument("--lo", type=int, default=1765)
    ap.add_argument("--hi", type=int, default=1789)
    a = ap.parse_args()
    here = Path(__file__).resolve().parent
    todo = find([a.todo, here.parent / "HELPER_TODO.md", here / "HELPER_TODO.md",
                 Path.home() / "workspace/goals/goal-4/hidden_files/helper-1807-1213/HELPER_TODO.md"])
    daily = find([a.daily, here / "DAILY_copy.md", here.parent / "DAILY_copy.md"])
    print(f"todo={todo}")
    print(f"daily={daily}")
    checks = fails = gaps = 0
    def chk(name, ok, gap=False):
        nonlocal checks, fails, gaps
        checks += 1
        if not ok:
            if gap: gaps += 1
            else: fails += 1
        print(f"CHECK {name} {'OK' if ok else ('GAP' if gap else 'FAIL')}")
    chk("todo_exists", todo is not None)
    chk("daily_exists", daily is not None, gap=True)
    if todo is None:
        print(f"checks={checks} fails={fails} gaps={gaps}"); return 1
    lines = todo.read_text(encoding="utf-8", errors="replace").splitlines()
    daily_text = daily.read_text(encoding="utf-8", errors="replace") if daily else ""
    print(f"daily_chars={len(daily_text)} daily_lines={daily_text.count(chr(10))+1 if daily_text else 0}")
    title = daily_text.splitlines()[0] if daily_text else ""
    print(f"daily_title={title}")
    print(f"daily_is_prewrite={'预写版' in title} daily_is_final={'终版' in title and '预写' not in title}")
    # positive pass claim: 过线 not in negation context
    neg = ["不报过线", "无过线", "无新过线", "不过线", "未过线", "不升级", "降级观察", "正式过线仍为 0", "正式过线仍0", "正式过线为零", "正式过线候选：0", "正式过线候选仍为 0", "≠过线", "不构成过线", "维持不等于过线", "新增过线宣称0", "过线宣称0", "过线计数"]
    items = []
    for n in range(a.lo, a.hi + 1):
        pat = re.compile(rf"^{n}\.\s")
        hits = [l for l in lines if pat.match(l)]
        chk(f"item{n}_found", len(hits) == 1)
        if not hits:
            continue
        line = hits[0]
        checked = "✅" in line
        chk(f"item{n}_checked", checked)
        m = re.search(r"✅\s*(\d{4}-\d{2}-\d{2}\s*\d{2}:\d{2})\s*(.*)$", line)
        ts = m.group(1) if m else "未核实"
        concl = m.group(2).strip() if m else "未核实"
        dm = re.search(r"research/helper/([^\s/（(]+)/", line)
        dirname = dm.group(1) if dm else "未核实"
        chk(f"item{n}_dir", dm is not None)
        in_daily = bool(re.search(rf"\*\*{n}\b|^- \*\*{n}|^## .*?\b{n}\b|\b{n}–|\b{n}-", daily_text, re.M)) and (f"**{n}" in daily_text or f"{n}：" in daily_text or f"{n}:" in daily_text)
        # stricter: explicit bullet for this number
        in_daily = f"**{n}" in daily_text or f"- **{n}" in daily_text
        chk(f"item{n}_in_daily", in_daily, gap=True)
        # claim scan on conclusion: strip negated phrases, then look for 过线/五线全过/候选
        stripped = concl
        for ph in neg:
            stripped = stripped.replace(ph, "")
        claim = ("过线" in stripped) or ("五线全过" in stripped) or ("过线候选" in stripped)
        items.append((n, checked, ts, dirname, in_daily, claim, concl))
        print(f"ITEM {n} checked={int(checked)} ts={ts} dir={dirname} in_daily={int(in_daily)} claim={int(claim)} concl={concl}")
    n_items = len(items)
    n_checked = sum(1 for i in items if i[1])
    n_in_daily = sum(1 for i in items if i[4])
    claims = [i for i in items if i[5]]
    print(f"range={a.lo}-{a.hi} items={n_items} checked={n_checked} in_daily={n_in_daily} not_in_daily={n_items-n_in_daily}")
    print(f"new_pass_claims={len(claims)}")
    for c in claims:
        print(f"CLAIM {c[0]} concl={c[6]} split_half_evidence_in_line={'分半' in c[6]} verdict={'降级观察' if '分半' not in c[6] else '未核实'}")
    chk("all_checked", n_checked == a.hi - a.lo + 1)
    chk("claims_zero", len(claims) == 0)
    # DAILY max explicit item number (bullet form)
    nums = [int(x) for x in re.findall(r"\*\*(\d{3,4})[\s：:]", daily_text)]
    print(f"daily_bullet_max_item={max(nums) if nums else '未核实'} daily_bullet_count={len(nums)}")
    print(f"checks={checks} fails={fails} gaps={gaps}")
    print("verdict=校验完成;DAILY未含1765-1789记缺口待22:00终版并入;新增过线宣称见上;非终版不报过线" if n_in_daily == 0 else "verdict=部分已并入;非终版不报过线")
    return 0 if fails == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
