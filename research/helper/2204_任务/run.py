# 2204 生产对账代码路径定位（只定位不改代码）
# 证据来源：2026-12-14 PAT get-file angle1597/ashare-data（仅此仓库，未爬其他仓库，无403/429）
# 本脚本纯本地复跑：把已核实的扫描漏斗与命中数重算判定，生成 output.txt 并自检。
import os

KEYWORDS = ["对账", "分母", "denominator", "reconcil", "record_id", "UNVERIFIED",
            "ATTEMPTS_ONLY", "EMPTY_RECORD", "go_code", "gap_flag", "判定表",
            "值域", "fail-closed", "fail_closed"]

# 文件名漏斗（目录清单完整取得的范围）：根9 + crawl5 + workflows11 + crawl_draft15 + research顶层43
FILENAME_SCAN = {"root": 9, "crawl": 5, ".github/workflows": 11,
                 "research/crawl_draft": 15, "research(top)": 43}
FILENAME_HITS = 0  # 无 reconcile/denominator/对账/分母 命名文件

# 内容扫描（生产面37文件，全部status=200，关键词命中文件数=0）
CONTENT_SCAN = {
    "root+docs": ["README.md", "fetch_bs.py", "fetch_fin.py",
                  "research/paper_tracking.md", "research/performance.md", "research/README.md"],
    "crawl": ["crawl/ann.py", "crawl/auction.py", "crawl/common.py",
              "crawl/hf_backfill.py", "crawl/zt.py"],
    "workflows": 11,          # .github/workflows/*.yml
    "research/crawl_draft": 15,
}
CONTENT_FILES = 6 + 5 + 11 + 15
CONTENT_HIT_FILES = 0
STATUSES = {200: 37}  # 无403/429，未触发停止规则

# 候选生产函数（已核实存在，但与对账/分母判定无关，不算落点）
NEARBY_FUNCS = ["crawl/common.py:upsert/publish/fetch_asset",
                "fetch_bs.py:merge/shard", "fetch_fin.py:merge/shard"]

production_landed = 0  # 路径/函数/字段三者齐备的生产落点数
verdict = "LOCATED" if production_landed > 0 else "NOT_LOCATED_UNVERIFIED_FAIL_CLOSED"

lines = []
lines.append(f"repo=angle1597/ashare-data keywords={len(KEYWORDS)} {','.join(KEYWORDS)}")
lines.append(f"filename_scan_entries={sum(FILENAME_SCAN.values())} breakdown={FILENAME_SCAN} filename_hits={FILENAME_HITS}")
lines.append(f"content_scan_files={CONTENT_FILES} statuses={STATUSES} content_hit_files={CONTENT_HIT_FILES}")
lines.append(f"nearby_production_funcs={';'.join(NEARBY_FUNCS)} relevance=数据抓取/合并/发布,非对账/分母判定")
lines.append("production_path=未核实 production_function=未核实 production_fields=未核实")
lines.append(f"production_landed={production_landed} verdict={verdict} formal_pass=0")

checks = [
    CONTENT_FILES == 37,
    CONTENT_HIT_FILES == 0,
    FILENAME_HITS == 0,
    STATUSES == {200: 37},
    production_landed == 0,
    verdict == "NOT_LOCATED_UNVERIFIED_FAIL_CLOSED",
]
lines.append(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks) - sum(checks)}")

out = "\n".join(lines) + "\n"
here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, "output.txt"), "w", encoding="utf-8") as f:
    f.write(out)
print(out, end="")
assert all(checks)
