#!/usr/bin/env python3
"""162: 00_index增量核查五 — 156-160目录存在性与索引过期量核对。不跑回测。"""
import json, re, subprocess, sys, os
HELPER = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
DIRS = ["156_index_increment4","157_ledger_decision","158_daily_header_fix",
        "159_summary_weekly_increment","160_dryrun_schedule"]
def fetch(path):
    r = subprocess.run([sys.executable, HELPER, "get-file", "angle1597", "ashare-data", path],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return None, f"exit={r.returncode} stderr={r.stderr.strip()[:200]}"
    try:
        d = json.loads(r.stdout)
    except Exception as e:
        return None, f"json_parse_fail={e}"
    return d, ""
def main():
    ok = 0
    for dname in DIRS:
        path = f"research/helper/{dname}/report.md"
        d, err = fetch(path)
        if d and d.get("status") == 200 and d.get("content"):
            ok += 1
            print(f"EXIST {path} status=200 chars={len(d['content'])} sha={d.get('sha','未核实')[:12]}")
        else:
            st = d.get("status") if d else "未核实"
            print(f"MISSING_OR_UNVERIFIED {path} status={st} {err} 未核实")
            if st in (403, 429):
                print("STOP_403_429"); return 2
    print(f"DIRS_EXIST {ok}/{len(DIRS)}")
    d, err = fetch("research/helper/00_index.md")
    if not d or d.get("status") != 200:
        print(f"INDEX status={d.get('status') if d else '未核实'} {err} 未核实"); return 0
    content = d["content"]
    print(f"INDEX research/helper/00_index.md status=200 chars={len(content)} sha={d.get('sha','未核实')[:12]} lines={content.count(chr(10))+1}")
    for dname in DIRS:
        print(f"INDEX_MENTIONS {dname} count={content.count(dname)}")
    # 索引中出现的总数类数字行（原样摘录含131/helper总数的行）
    hits = [ln.strip() for ln in content.splitlines() if "131" in ln]
    print(f"INDEX_LINES_WITH_131 {len(hits)}")
    for h in hits[:5]:
        print(f"INDEX_131_LINE {h[:160]}")
    mentioned = sum(1 for dname in DIRS if dname in content)
    print(f"INDEX_COVERS_156_160 {mentioned}/{len(DIRS)}")
    print("INDEX_EXACT_CURRENT_TOTAL 未核实（未全量列目录，不猜）")
    print("CONCLUSION " + (f"156-160五目录report全存在{ok}/5" if ok==5 else f"156-160目录report存在{ok}/5，缺失标未核实")
          + f"，00_index覆盖156-160为{mentioned}/5，索引总数行131仍过期、确切总量未核实")
if __name__ == "__main__":
    sys.exit(main())
