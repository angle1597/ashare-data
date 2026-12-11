#!/usr/bin/env python3
"""133: 核对 research/helper/00_index.md 引用的条目在仓库是否真实存在。

口径:
- 用 PAT helper 的 get-file 拉索引; get-file 对目录路径走 Contents API,
  返回条目列表(payload 为 list), 即目录列举, 不是抽查。
  Contents API 目录列举上限 1000 条, 本次 research/ 与 research/helper/
  条目数远低于上限, 列举视为完整。
- 明名引用层: 索引表格逐行列名的 37 个 research/ 根目录文件,
  加索引正文以工单号引用的 helper 目录(115、K1; 索引未给目录名,
  按编号前缀匹配, 匹配依据在输出中注明)。
- 总量声称层: 索引称 helper 共 131 条目但未逐条列名,
  历史 131 条的逐条身份无法由当前列举反推(删除+新增可互相掩盖),
  故逐条标未核实; 无证据者不计确认缺失。
- 编号空缺/重复只报告, 索引未引用这些编号, 不计确认缺失。
只读, 不推 GitHub。
"""
import collections
import json
import re
import subprocess
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

HELPER = "/home/hatch/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"
OWNER, REPO = "angle1597", "ashare-data"


def get_file(path):
    out = subprocess.run(
        [sys.executable, HELPER, "get-file", OWNER, REPO, path],
        capture_output=True, text=True, timeout=60,
    )
    if out.returncode != 0:
        raise SystemExit(f"get-file {path} failed rc={out.returncode}: {out.stderr[:500]}")
    return json.loads(out.stdout)


def list_dir(path):
    d = get_file(path)
    assert d.get("status") == 200 and isinstance(d.get("payload"), list), (path, d.get("status"))
    return d["payload"]


def main():
    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M %Z")
    print(f"fetched_at={now} repo={OWNER}/{REPO} branch=main (helper default)")

    idx = get_file("research/helper/00_index.md")
    assert idx.get("status") == 200, idx.get("status")
    text = idx["content"]
    print(f"index status=200 sha={idx.get('sha')} chars={len(text)}")

    rows = [(n.strip(), int(s)) for n, s in re.findall(r"^\| ([^|]+) \| (\d+) \|", text, re.M)]
    m = re.search(r"共 (\d+) 个根目录文件；research/helper/ 下共 (\d+) 个条目", text)
    claim_root, claim_helper = int(m.group(1)), int(m.group(2))
    print(f"index_claim root_files={claim_root} helper_entries={claim_helper} table_rows={len(rows)}")

    # 明名引用: 工单号 115 / K1 出现在索引表格中
    ticket_refs = sorted(set(re.findall(r"\b(115|K1)\b", text)))
    print(f"index_ticket_refs={ticket_refs}")

    research = list_dir("research")
    root_files = {e["name"]: e for e in research if e["type"] == "file"}
    root_dirs = [e["name"] for e in research if e["type"] == "dir"]
    print(f"research entries={len(research)} files={len(root_files)} dirs={root_dirs}")

    helper = list_dir("research/helper")
    helper_by_name = {e["name"]: e for e in helper}
    print(f"helper entries_now={len(helper)} "
          f"types={dict(collections.Counter(e['type'] for e in helper))} "
          f"delta_vs_claim={len(helper) - claim_helper:+d}")

    # --- 明名引用层核对 ---
    confirmed, unverified, missing = [], [], []
    size_drift = []
    for name, size in rows:
        if name in root_files:
            confirmed.append(f"research/{name}")
            if root_files[name].get("size") != size:
                size_drift.append((name, size, root_files[name].get("size")))
        else:
            missing.append(f"research/{name}")
    extra_root = sorted(set(root_files) - {n for n, _ in rows})
    print(f"root_named confirmed={len(rows) - len(missing)}/{len(rows)} missing={missing} "
          f"extra_not_in_index={extra_root} size_drift={size_drift}")

    for ref in ticket_refs:
        hits = [e["name"] for e in helper
                if e["type"] == "dir" and re.match(rf"^{ref}[_-]", e["name"])]
        print(f"ticket_ref {ref}: prefix_match_dirs={hits}")
        if hits:
            confirmed.append(f"research/helper/{hits[0]} (ref {ref}, prefix match)")
            inner = list_dir(f"research/helper/{hits[0]}")
            print(f"  contents={[(e['name'], e['type'], e.get('size')) for e in inner]}")
        else:
            missing.append(f"helper dir for ref {ref}")

    print(f"NAMED_LAYER total={len(confirmed) + len(unverified) + len(missing)} "
          f"确认存在={len(confirmed)} 未核实={len(unverified)} 确认缺失={len(missing)}")

    # --- 总量声称层 / 编号结构 ---
    numbered = sorted(
        (int(m.group(1)), e["name"]) for e in helper
        if e["type"] == "dir" and (m := re.match(r"^(\d+)[_-]", e["name"]))
    )
    present = {n for n, _ in numbered}
    gaps = [i for i in range(1, max(present) + 1) if i not in present]
    dups = sorted(n for n, c in collections.Counter(n for n, _ in numbered).items() if c > 1)
    non_numbered = [f"{e['name']}:{e['type']}" for e in helper
                    if not re.match(r"^\d+[_-]", e["name"])]
    print(f"numbered_dirs={len(numbered)} range={numbered[0]}..{numbered[-1]}")
    print(f"number_gaps_1_to_max={gaps} (索引未引用, 是否应有目录未核实, 不计确认缺失)")
    print(f"duplicate_numbers={[(n, [name for k, name in numbered if k == n]) for n in dups]}")
    print(f"numbered_gt_121={[x for x in numbered if x[0] > 121]}")
    print(f"non_numbered_entries={non_numbered}")
    print(f"AGGREGATE_LAYER claim={claim_helper} now={len(helper)} "
          f"历史{claim_helper}条逐条身份=未核实(索引未列名) 确认缺失=0(无证据)")
    print("helper_all_entries=" + json.dumps(sorted(helper_by_name), ensure_ascii=False))


if __name__ == "__main__":
    main()
