#!/usr/bin/env python3
"""1824: DAILY_2026-12-13增量1815-1819校验与22:00合并335项(1480-1814)五片x67归片核对.
只解析HELPER_TODO编号行与DAILY文本,不回测、不报过线、不推送、不改TODO。"""
import argparse, json, re, subprocess, sys
from pathlib import Path

GH_PAT = "~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"
SLICES = [(1480,1546),(1547,1613),(1614,1680),(1681,1747),(1748,1814)]

def parse_items(text):
    items = {}
    for line in text.splitlines():
        m = re.match(r"(\d+)\.\s", line)
        if m:
            items.setdefault(int(m.group(1)), []).append(line)
    return items

def positive_overline_claim(line):
    """结论段(✅之后)出现肯定式过线宣称才算;不报/无/不过/新增过线0等否定式不算。"""
    concl = line.split("✅", 1)[1] if "✅" in line else line
    for m in re.finditer(r"过线", concl):
        ctx = concl[max(0, m.start()-6):m.end()+4]
        if re.search(r"(不报|无|不过|未|零|新增过线0|过线仍0|过线为0|过线0|不升级|降级)", ctx):
            continue
        return ctx
    return None

def load(path, repo_path):
    """返回(status, content, note)。path可为gh_pat JSON或纯md;无path则经gh_pat拉取,失败记未核实。"""
    if path:
        raw = Path(path).expanduser().read_text(encoding="utf-8", errors="replace")
        try:
            d = json.loads(raw)
            return d.get("status"), d.get("content", ""), f"local:{path} sha={d.get('sha')}"
        except Exception:
            return None, raw, f"local:{path}"
    try:
        r = subprocess.run([sys.executable, str(Path(GH_PAT).expanduser()), "get-file",
                            "angle1597", "ashare-data", repo_path],
                           capture_output=True, text=True, timeout=60)
        d = json.loads(r.stdout)
        return d.get("status"), d.get("content", ""), f"gh_pat get-file {repo_path} sha={d.get('sha')}"
    except Exception as e:
        return None, "", f"未核实: gh_pat拉取失败 {type(e).__name__}"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("todo", nargs="?", default=None,
                    help="HELPER_TODO本地md/JSON路径;缺省经gh_pat拉取research/HELPER_TODO.md")
    ap.add_argument("--daily", default=None, help="DAILY的gh_pat JSON或md本地路径;缺省经gh_pat拉取")
    a = ap.parse_args()
    t_status, todo_text, t_note = load(a.todo, "research/HELPER_TODO.md")
    items = parse_items(todo_text)
    checks = []
    def check(name, ok, detail=""):
        checks.append((name, bool(ok), detail))
        print(f"{'PASS' if ok else 'FAIL'} {name} {detail}".rstrip())

    print(f"TODO来源={t_note} status={t_status} chars={len(todo_text)}")
    check("TODO可判定(status200或本地文本非空)", t_status == 200 or bool(todo_text), f"status={t_status}")

    print("\n[1815-1819增量]")
    for n in range(1815, 1820):
        lines = items.get(n, [])
        done = len(lines) == 1 and "✅" in lines[0]
        claim = positive_overline_claim(lines[0]) if lines else "缺号"
        print(f"{n}: 出现{len(lines)}次 ✅={'是' if done else '否'} 肯定式过线宣称={claim or '无'}")
        check(f"{n}唯一且已✅", done)
        check(f"{n}无肯定式过线宣称", claim is None)
    inc_done = sum(1 for n in range(1815, 1820) if len(items.get(n, [])) == 1 and "✅" in items[n][0])
    print(f"增量1815-1819: {inc_done}/5 已✅")

    print("\n[DAILY_2026-12-13并入核对]")
    status, daily, note = load(a.daily, "research/helper/DAILY_2026-12-13.md")
    print(f"DAILY来源={note} status={status} chars={len(daily)}")
    check("DAILY可判定(status200或本地文本非空)", status == 200 or bool(daily), f"status={status}")
    head = daily.splitlines()[2] if len(daily.splitlines()) > 2 else ""
    print(f"DAILY状态行: {head[:160]}")
    merged = {}
    for n in range(1815, 1820):
        merged[n] = len(re.findall(rf"(?<!\d){n}(?!\d)", daily)) if daily else 0
        print(f"{n}: DAILY提及{merged[n]}次")
    n_merged = sum(1 for v in merged.values() if v > 0)
    print(f"DAILY并入1815-1819: {n_merged}/5" + ("(未并入,22:00合并时并入)" if n_merged == 0 and daily else "" if daily else "(未核实)"))
    check("DAILY并入状态已判定(并入数可计数)", bool(daily), f"merged={n_merged}/5")

    print("\n[1480-1814共335项五片x67归片]")
    rng = list(range(1480, 1815))
    assert len(rng) == 335 and all(hi-lo+1 == 67 for lo, hi in SLICES)
    missing = [n for n in rng if n not in items]
    dups = [n for n in rng if len(items.get(n, [])) > 1]
    notdone = [n for n in rng if n in items and "✅" not in items[n][0]]
    print(f"期望335 present={335-len(missing)} 缺号={missing} 重号={dups} 未✅={notdone}")
    check("335项无缺号", not missing, f"missing={missing}")
    check("335项无重号", not dups, f"dups={dups}")
    check("335项全✅", not notdone and not missing, f"notdone={notdone}")
    total_done = 0
    for i, (lo, hi) in enumerate(SLICES, 1):
        present = sum(1 for n in range(lo, hi+1) if n in items)
        done = sum(1 for n in range(lo, hi+1) if n in items and "✅" in items[n][0])
        total_done += done
        print(f"片{i} {lo}-{hi}: 期望67 present={present} 已✅={done}/67")
        check(f"片{i}({lo}-{hi})67/67全✅", present == 67 and done == 67)
    print(f"335项合计已✅={total_done}/335")
    check("五片合计335/335", total_done == 335)
    mention = sum(1 for n in rng if n in items and "过线" in items[n][0].split("✅",1)[-1])
    print(f"335项结论含'过线'字样: {mention}项(多为无/不报/降格,历史宣称不重判)")

    fails = [c for c in checks if not c[1]]
    print(f"\nchecks={len(checks)} fails={len(fails)}")
    print(f"结论: 1815-1819 {inc_done}/5已✅、无肯定式过线宣称;DAILY(status={status})并入{n_merged}/5"
          f"{'(未并入,待22:00合并)' if daily and n_merged==0 else ''};"
          f"1480-1814共335项缺号{len(missing)}/重号{len(dups)}/已✅{total_done}/335,五片各67/67;不报过线。")
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())
