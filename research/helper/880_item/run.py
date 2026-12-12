#!/usr/bin/env python3
"""880 数据落地复查五十一: 12-10/11完整日线落地则真复跑, 未落地抽查871-875前提.

落地口径(复查口径, 非策略参数): 2026-12-10与2026-12-11两日各自
amount/isST/turnover 非空数均 >= 当日行数99% 才算完整落地(基线日
2026-12-08亦有少量缺失, 故不用100%). 未落地则不真复跑、不重复空跑,
只抽查871-875报告关键前提数字与各自output.txt一致性:
  - 871/872: 关键数字须同时出现在report.md与output.txt; 输入文件sha须与
    本次实算sha一致(证明前提数据未变).
  - 873: output的TOTAL/BY_CELL计数须自洽且与report结论计数一致.
  - 874: output的VERDICT缺格数须与report结论逐项一致, LOCATED全200.
  - 875: 哈希须同时出现在report与output; 核查6项/不一致2项两处一致.
只读本地文件, 不push, 不下单, 零新参零参数搜索, 试次=1次复查.
Data: ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
(可用环境变量DATA_3Y覆盖; 871-875目录默认取本目录上级, 可用HELPER_BASE覆盖)
"""
import hashlib, os, re
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
BASE = Path(os.environ.get("HELPER_BASE", HERE.parent))
DATA = Path(os.path.expanduser(os.environ.get(
    "DATA_3Y", "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")))

h = hashlib.sha256()
with open(DATA, "rb") as f:
    for chunk in iter(lambda: f.read(1 << 20), b""):
        h.update(chunk)
sha = h.hexdigest()
print(f"MANIFEST880 file={DATA.name} sha256={sha} bytes={DATA.stat().st_size}")

df = pd.read_csv(DATA, usecols=["date", "close", "amount", "isST", "turnover", "source"],
                 dtype={"date": str, "source": str})
print(f"ROWS880 rows={len(df)} dates={df.date.min()}..{df.date.max()} "
      f"trading_days={df.date.nunique()}")

landed = True
for d in ["2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11"]:
    g = df[df.date == d]
    nn = {c: int(g[c].notna().sum()) for c in ["close", "amount", "isST", "turnover"]}
    src = ",".join(f"{k}:{v}" for k, v in g.source.value_counts(dropna=False).items())
    print(f"DAY880 date={d} rows={len(g)} close_nonnull={nn['close']} "
          f"amount_nonnull={nn['amount']} isST_nonnull={nn['isST']} "
          f"turnover_nonnull={nn['turnover']} source={src}")
    if d in ("2026-12-10", "2026-12-11"):
        ok = len(g) > 0 and all(nn[c] >= 0.99 * len(g)
                                 for c in ["amount", "isST", "turnover"])
        landed = landed and ok
print(f"LANDED880 complete_1210_1211={int(landed)} "
      f"criterion=amount/isST/turnover_nonnull>=99%_of_rows_each_day")
if landed:
    print("ACTION880 落地: 应真复跑(本脚本只做落地判定与前提抽查, 复跑另行执行)")
else:
    print("ACTION880 未完整落地: 不真复跑, 不重复空跑, 只抽查871-875前提")

# ---- 871-875 前提抽查 ----
def load(i):
    d = BASE / f"{i}_item"
    r = (d / "report.md").read_text(encoding="utf-8", errors="replace")
    o = (d / "output.txt").read_text(encoding="utf-8", errors="replace")
    print(f"FILES880 item={i} report_bytes={len(r.encode())} output_bytes={len(o.encode())} "
          f"run_py_exists={int((d / 'run.py').exists())}")
    return r, o

results = []
def check(item, label, ok, detail=""):
    results.append(ok)
    print(f"CHECK880 item={item} {label}={'MATCH' if ok else 'MISMATCH'} {detail}".rstrip())

def tokens_both(item, r, o, toks):
    for t in toks:
        check(item, f"token[{t}]_in_report_and_output", t in r and t in o)

r, o = load(871)
tokens_both(871, r, o, ["22.3077", "14.1043", "1.581624", "0.380378",
                        "0.302540", "2313238", "9575", "1450", "2299"])
check(871, "input_sha_eq_current", sha in r and sha in o, f"sha={sha[:16]}...")

r, o = load(872)
tokens_both(872, r, o, ["-0.0735", "-0.0214", "51.90", "63.36", "0.9538",
                        "1.1880", "2313238"])
check(872, "input_sha_eq_current", sha in o, f"sha={sha[:16]}...")
check(872, "worst10_share_0.4203_eq_report_42.03pct",
      "share=0.4203" in o and "42.03%" in r)
check(872, "covered7_uncovered3",
      "covered_segs=7" in o and "uncovered_segs=3" in o and "覆盖7段" in r and "未覆盖3段" in r)

r, o = load(873)
m = re.search(r"TOTAL items=(\d+) 二次提取成功=(\d+) 未核实=(\d+)", o)
by = re.findall(r"BY_CELL .* 成功=(\d+) 未核实=(\d+)", o)
ok = bool(m) and (int(m.group(1)), int(m.group(2)), int(m.group(3))) == (21, 1, 20)
check(873, "output_TOTAL_21_1_20", ok, m.group(0) if m else "TOTAL行缺失")
check(873, "by_cell_sums_eq_total",
      sum(int(a) for a, _ in by) == 1 and sum(int(b) for _, b in by) == 20,
      f"by_cell={by}")
check(873, "report_counts_eq_output",
      "二次提取成功1项" in r and "其余20项" in r and "314" in r and "314" in o)

r, o = load(874)
check(874, "located_all_200",
      "LOCATED {'P1': 200, 'P3': 200, 'P4': 200, 'P5': 200}" in o and "定位4/4" in r)
for p, n in [("P1", 1), ("P3", 9), ("P4", 13), ("P5", 10)]:
    check(874, f"{p}_missing_{n}",
          f"'{p}': '不合规缺{n}格'" in o and f"{p}缺{n}格" in r)
tokens_both(874, r, o, ["04845a0b34e5", "9f19b0aae6f0", "c4f383a49209", "a73a45f90b9e"])

r, o = load(875)
tokens_both(875, r, o, [
    "33bd037bffda0600d3331beb42b642c68d3ed25e3fdc74c3de4362643d41da31",
    "301ed582f05d7157a70d01583ce079d3ea26e6336a7d726d0a8c5293bb15b2e6",
    "26694303e4182312543ac38f8d6ff2b299144454e891053770537bfecd926529"])
check(875, "checks6_mismatches2",
      "consistency_checks=6 mismatches=2" in o
      and "一致性核查6项" in r and "不一致2项" in r)
check(875, "gate_eps_mismatch_both",
      o.count("-> MISMATCH") == 2 and "门时点" in r and "eps" in r)

print(f"SUMMARY880 checks={len(results)} match={sum(results)} mismatch={len(results)-sum(results)}")
print("TRIALS880 零新参零参数搜索; 落地判定+前提抽查, 试次=1; 未落地不真复跑")
print("DONE880")
