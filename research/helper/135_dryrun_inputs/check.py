#!/usr/bin/env python3
"""135: 12-13 执行124 dry-run 前输入盘点。只读核对仓库文件存在性+本地数据依赖，不跑回测、不改规则、不推GitHub。"""
import json, os, subprocess, sys

GH = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
REPO_PATHS = [
    # 63/64/120 记录器目录（目录名由 research/helper 列表核实，非猜测）
    "research/helper/63_paper_track", "research/helper/64_auction_paper",
    "research/helper/120_w4_paper",
    "research/helper/63_paper_track/report.md", "research/helper/63_paper_track/paper_track.py",
    "research/helper/64_auction_paper/report.md", "research/helper/64_auction_paper/auction_paper.py",
    "research/helper/120_w4_paper/report.md", "research/helper/120_w4_paper/run.py",
    # paper 正式记录
    "research/helper/paper",
    "research/helper/paper/cold_2026-12-09.json", "research/helper/paper/w4_2026-12-09.json",
    "research/helper/paper/cold_auction_2026-12-09.json", "research/helper/paper/2026-12-09.json",
    # 种子/统一入口/预注册/竞价流
    "research/helper/62_cold_final/candidates.csv",
    "research/helper/60_paper_system/report.md",
    "research/helper/129_dryrun_prereg/report.md", "research/helper/129_dryrun_prereg/checklist.csv",
    "research/helper/02_auction-0930/collect_auction_0930.py",
    ".github/workflows/auction-0930.yml", ".github/workflows/crawl-auction.yml",
    "crawl/auction.py",
    # 预期缺失（12-14 首个真实快照前）
    "research/data/auction",
]
LOCAL = [  # 脚本默认路径（63 paper_track.py / 120 run.py / 64 auction_paper.py 源码核实）
    "~/workspace/18w-work/data/cache_full5_v2.npz", "~/workspace/18w-work/bs_aligned_v2.npz",
    "~/workspace/18w-work/data/daily_bs.parquet", "~/workspace/18w-work/data/fin_bs.parquet",
    "~/workspace/18w-work/data/meta.csv",
]

def get(path):
    r = subprocess.run([sys.executable, GH, "get-file", "angle1597", "ashare-data", path],
                       capture_output=True, text=True, timeout=60)
    try:
        return json.loads(r.stdout)
    except Exception:
        return {"status": None, "err": (r.stdout + r.stderr)[:200]}

def main():
    ok = miss = 0
    print("== repo (angle1597/ashare-data, PAT get-file) ==")
    for p in REPO_PATHS:
        d = get(p); st = d.get("status")
        if st == 200:
            ok += 1
            pl = d.get("payload")
            extra = f"dir_entries={len(pl)}" if isinstance(pl, list) else f"sha={str(d.get('sha'))[:12]}"
            print(f"OK   {p} status=200 {extra}")
        else:
            miss += 1
            print(f"MISS {p} status={st}")
    print(f"repo funnel: checked={len(REPO_PATHS)} ok={ok} miss={miss}")
    print("== local data deps (script defaults) ==")
    lok = 0
    for p in LOCAL:
        e = os.path.exists(os.path.expanduser(p)); lok += e
        print(f"{'OK  ' if e else 'MISS'} {p}")
    print(f"local funnel: checked={len(LOCAL)} ok={lok} miss={len(LOCAL)-lok}")
    print("note: research/data/auction MISS 为预期（首个真实快照2026-12-14起，见TODO第2项）；真实9:25 auc parquet 未核实")

if __name__ == "__main__":
    main()
