#!/usr/bin/env python3
"""156: 151-155 目录存在性与 00_index 过期量核对。只读 get-file，不跑回测。
目录名从仓库 research/HELPER_TODO.md 第151-155项结论括号注记提取，不猜。
403/429 停并记录。"""
import json, re, subprocess, sys
from pathlib import Path

HELPER = Path.home() / "workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"
OWNER, REPO = "angle1597", "ashare-data"
NUMS = [151, 152, 153, 154, 155]

def get_file(path):
    r = subprocess.run([sys.executable, str(HELPER), "get-file", OWNER, REPO, path],
                       capture_output=True, text=True, timeout=120)
    try:
        d = json.loads(r.stdout)
    except Exception:
        return {"status": None, "path": path, "content": "", "sha": "",
                "error": (r.stdout + r.stderr)[:500]}
    d.setdefault("content", "")
    return d

def main():
    lines = []
    def out(s=""):
        lines.append(s); print(s)
    def save():
        Path(__file__).with_name("output.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    def check_stop(d, path):
        if d.get("status") in (403, 429):
            out(f"STOP status={d.get('status')} path={path} 403/429停并记录，不重试不绕过")
            save(); sys.exit(1)

    todo = get_file("research/HELPER_TODO.md")
    check_stop(todo, "research/HELPER_TODO.md")
    todo_text = todo.get("content") or ""
    out(f"HELPER_TODO path=research/HELPER_TODO.md status={todo.get('status')} "
        f"bytes_utf8={len(todo_text.encode())} sha={todo.get('sha','')}")

    dirs = {}
    for num in NUMS:
        m = re.search(rf"^{num}\..*?（({num}_[A-Za-z0-9_]+)）", todo_text, re.M)
        dirs[num] = m.group(1) if m else None
        out(f"todo_dir {num} dirname={dirs[num]}")

    idx = get_file("research/helper/00_index.md")
    check_stop(idx, "research/helper/00_index.md")
    idx_text = idx.get("content") or ""
    out(f"00_index path=research/helper/00_index.md status={idx.get('status')} "
        f"bytes_utf8={len(idx_text.encode())} sha={idx.get('sha','')}")
    total_lines = [ln.strip() for ln in idx_text.splitlines()
                   if re.search(r"131|总数|条目|helper.*\d+|\d+.*helper", ln, re.I)]
    out(f"00_index_total_related_lines={len(total_lines)}")
    for ln in total_lines[:20]:
        out(f"  INDEX_LINE: {ln[:300]}")

    exist = 0
    for num in NUMS:
        dirname = dirs[num]
        if not dirname:
            out(f"{num} dirname=未核实 verdict=未核实（TODO括号注记未提取到，不猜）")
            continue
        path = f"research/helper/{dirname}/report.md"
        d = get_file(path)
        check_stop(d, path)
        content = d.get("content") or ""
        ok = d.get("status") == 200 and bool(content)
        exist += ok
        in_idx = dirname in idx_text
        out(f"{num} path={path} status={d.get('status')} verdict={'存在' if ok else '未核实'} "
            f"bytes_utf8={len(content.encode())} sha={d.get('sha','')} dirname_in_00_index={in_idx}")
        if not ok and d.get("error"):
            out(f"  ERROR: {d['error']}")
    out(f"summary exist={exist}/5 missing_or_unverified={5-exist}/5")
    in_idx_count = sum(1 for dname in dirs.values() if dname and dname in idx_text)
    out(f"dirname_in_00_index_count={in_idx_count}/5")
    out("00_index_exact_current_total=未核实（get-file 只能读单文件，无目录列表口径，不推算）")
    out("conclusion=151-155五目录report存在性见上，00_index总数行131已过期、当前确切总量未核实"
        if exist == 5 else
        "conclusion=151-155目录存在性未全核实（缺失标未核实），00_index过期量见上、确切总量未核实")
    save()

if __name__ == "__main__":
    main()
