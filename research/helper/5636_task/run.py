#!/usr/bin/env python3
"""5636: 548新鲜披露源接通核查. 本地fin_bs最新pubDate + 仓库pushed_at小查(只读,不全量拉).
不推仓库、不改HELPER_TODO、不回填信号. formal_pass=0."""
import collections, csv, gzip, json, pathlib, subprocess, sys
WS = pathlib.Path.home() / "workspace"
print("5636 548新鲜披露源接通核查 (formal_pass=0, 不新扫阈值)")
# 1) 本地 fin_bs (限合理范围: 已知两处, 不grep venv)
cands = [WS/"18w-work/data/fin_bs.csv.gz", WS/"18w-work/data/fin_bs.parquet",
         WS/"ashare-data/research/data/cache_fin_bs.parquet"]
for p in cands:
    print(f"local_file {p} exists={p.exists()} size={p.stat().st_size if p.exists() else 'n/a'}")
src = cands[0]
with gzip.open(src, "rt") as f:
    rows = list(csv.DictReader(f))
pubs = sorted(r["pubDate"] for r in rows if r["pubDate"])
stats = sorted(r["statDate"] for r in rows if r["statDate"])
print(f"fin_bs_csv rows={len(rows)} pubDate_min={pubs[0]} pubDate_max={pubs[-1]} statDate_max={stats[-1]}")
print(f"rows_pubDate_gt_2026-11-02={sum(1 for r in rows if r['pubDate']>'2026-11-02')}")
print("pubDate_by_month_2026-08..:", sorted(collections.Counter(r['pubDate'][:7] for r in rows if r['pubDate']>='2026-08').items()))
print(f"rows_statDate_2026-09-30={sum(1 for r in rows if r['statDate']=='2026-09-30')}")
# parquet 与 csv.gz 同源性: 仅比大小/mtime, 无pyarrow不读内容 -> 未核实
print("parquet_content_check=未核实(本地无pyarrow;仅文件存在/大小见上,不宣称与csv.gz逐行一致)")
# 2) 仓库小查: 只 get-repo 元数据, 不拉提交内容
try:
    out = subprocess.run([sys.executable, str(WS/"custom-connectors/custom.github-pat/bin/gh_pat.py"),
                          "get-repo", "angle1597", "ashare-data"],
                         capture_output=True, text=True, timeout=60)
    d = json.loads(out.stdout); p = d.get("payload", {})
    print(f"repo_status={d.get('status')} full_name={p.get('full_name')} pushed_at={p.get('pushed_at')} "
          f"default_branch={p.get('default_branch')} size_kb={p.get('size')}")
    print("repo_new_commit_content=未核实(本项只做get-repo小查,未拉提交/文件内容;pushed_at新不等于含2026-11-02后fin_bs披露)")
except Exception as e:
    print(f"repo_check=未核实({type(e).__name__})")
# 3) 账本冻结条件逐项
print("freeze_1: 548纸面HOLD 0/30 (5631账本counted=0, 本项不改账本)")
print("freeze_2: 本地fin_bs pubDate_max=2026-11-02, 其后0行 -> 无新鲜披露可生成新信号, 不以旧披露补信号/不回填")
print("freeze_3: 信号statDate月份∈{3,6,9}(冻结口径), 下一合格窗2027Q1(既有记录5626§5/5631); 具体披露日未核实")
print("freeze_4: 解冻条件=新鲜披露源接通且出现pubDate>2026-11-02的合格季报披露, 再按协议向前append; 此前fail-closed HOLD")
print("结论: 本地新鲜披露源未接通(最新2026-11-02), 远程新推送内容未核实, 548维持HOLD 0/30至2027Q1窗; formal_pass=0")
