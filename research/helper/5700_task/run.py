#!/usr/bin/env python3
"""5700 腾讯批50首批真抓前置终检 (只终检, 不真抓/不全量/不回填).

核对三件事, 全程 socket 封禁、只读本地:
1) 首批50选样: 本地缺口宇宙确定性 symbol 排序首批, 及其6日缺口行齐全性;
2) 检查点路径: 拟用路径无陈旧 manifest 污染、父目录可写、临时目录同构演练;
3) 熔断留痕: 复用 5695 Manifest 实测 circuit_open 落盘/重载, 并查跨进程缺口.
"""
import ast, csv, gzip, hashlib, importlib.util, json, os, shutil, socket, tempfile
from collections import Counter
from pathlib import Path

HOME = Path.home()
G5695 = HOME / "workspace/5695_task"
DATA = HOME / "workspace/data-3y"
MAIN = DATA / "ashare_mainboard_daily_20231212_20261211.csv.gz"
# 拟用真抓检查点 (本项不创建; 存在非空即 fail-closed, 防陈旧续跑跳过首批)
CKPT_DIR = HOME / "workspace/tencent_gap_crawl/batch50_first"
MANIFEST_PATH = CKPT_DIR / "manifest.jsonl"
LOCK_PATH = CKPT_DIR / "crawl.lock"
GAP_DATES = ["2026-12-09", "2026-12-10", "2026-12-11",
             "2026-12-14", "2026-12-15", "2026-12-16"]
MAINBOARD_PREFIX = {"600", "601", "603", "605", "000", "001", "002", "003"}
KNOWN_PROBED = ["sh600000", "sh600519", "sz000001", "sz002594", "sh601318",
                "sh600107", "sh603557", "sz002694", "sz001279", "sh600182"]  # 5660+5665

checks = []
def check(name, ok, detail=""):
    checks.append((name, bool(ok), detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name} {detail}")

def read_gap_symbols(fname):
    with open(DATA / fname, newline="") as f:
        return [r["symbol"] for r in csv.DictReader(f)]

def main():
    orig_socket = socket.socket
    socket.socket = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("network forbidden: 5700 pre-check only"))
    print("== 5700 腾讯批50首批真抓前置终检 (不真抓) ==")

    print("-- 5695 定版守卫参数复核 --")
    tree = ast.parse((G5695 / "run.py").read_text())
    consts = {n.targets[0].id: ast.literal_eval(n.value) for n in tree.body
              if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
              and isinstance(n.value, ast.Constant)}
    print(f"  5695 consts batch={consts.get('BATCH')} cooldown={consts.get('COOLDOWN')} "
          f"bucket_cap={consts.get('BUCKET_CAP')} refill_s={consts.get('BUCKET_REFILL_S')}")
    check("5695 batch=50/cooldown=120/bucket cap=1 refill=1.2s",
          (consts.get("BATCH"), consts.get("COOLDOWN"), consts.get("BUCKET_CAP"),
           consts.get("BUCKET_REFILL_S")) == (50, 120.0, 1, 1.2))
    check("5695 output 30/30 PASS on disk", "checks 30/30 PASS" in (G5695 / "output.txt").read_text())
    src5695 = (G5695 / "run.py").read_text()
    gaps = {k: (k in src5695) for k in ("run_start", "fsync", "flock", "kill_switch", "wall")}
    print(f"  5695 source trace features present={gaps} (False=留痕缺口, 见报告)")

    print("-- 首批50选样 (本地缺口宇宙, symbol排序) --")
    universe = sorted(read_gap_symbols("gap_20261216.csv"))
    check("gap universe 2026-12-16 unique", len(universe) == len(set(universe)), f"n={len(universe)}")
    check("universe all mainboard prefix",
          all(s[2:5] in MAINBOARD_PREFIX for s in universe),
          f"prefix={dict(sorted(Counter(s[:5] for s in universe).items()))}")
    batches = [universe[i:i + 50] for i in range(0, len(universe), 50)]
    first50 = batches[0]
    sel_hash = hashlib.sha256("\n".join(first50).encode()).hexdigest()
    print(f"  funnel universe={len(universe)} -> batches={len(batches)} "
          f"(63x50+{len(batches[-1])}) -> first50={first50[0]}..{first50[-1]}")
    print(f"  first50={','.join(first50)}")
    print(f"  selection_sha256={sel_hash}")
    check("first50 = 50 unique sorted", len(first50) == 50 and len(set(first50)) == 50
          and first50 == sorted(first50))
    check("partition covers universe exactly once",
          sorted(s for b in batches for s in b) == universe and len(batches) == 64
          and len(batches[-1]) == 39)
    check("selection deterministic (re-sort identical)",
          sorted(read_gap_symbols("gap_20261216.csv"))[:50] == first50)
    print(f"  first50 prefix={dict(Counter(s[:5] for s in first50))} "
          f"exchange={dict(Counter(s[:2] for s in first50))} "
          f"known_probed_overlap={[s for s in KNOWN_PROBED if s in first50]} "
          f"(5680/5685两批构成未核实, 重叠未知)")

    print("-- 首批50缺口行齐全性 (本地 gap 文件) --")
    per_symbol_dates = {s: [] for s in first50}
    with open(DATA / "gap_sina.csv", newline="") as f:
        for r in csv.DictReader(f):
            if r["symbol"] in per_symbol_dates:
                per_symbol_dates[r["symbol"]].append(r["date"])
    for fname, date in [("gap_20261214.csv", "2026-12-14"), ("gap_20261215.csv", "2026-12-15"),
                        ("gap_20261216.csv", "2026-12-16")]:
        present = set(read_gap_symbols(fname))
        for s in first50:
            if s in present:
                per_symbol_dates[s].append(date)
    complete = sum(1 for s in first50 if sorted(per_symbol_dates[s]) == GAP_DATES)
    check("first50 each has all 6 gap dates in gap files", complete == 50,
          f"{complete}/50 rows={sum(len(v) for v in per_symbol_dates.values())}/300")

    print("-- 首批50主表缺口实况 (扫主表, 只读) --")
    sel = set(first50)
    base_rows, gap_rows = [], []
    with gzip.open(MAIN, "rt", newline="") as f:
        for r in csv.DictReader(f):
            if r["symbol"] in sel and r["date"] >= "2026-12-08":
                (base_rows if r["date"] == "2026-12-08" else gap_rows).append(r)
    def nonempty(rows, col): return sum(1 for r in rows if r[col] != "")
    print(f"  main table: 2026-12-08 rows={len(base_rows)} amount_nonempty={nonempty(base_rows,'amount')} "
          f"turnover_nonempty={nonempty(base_rows,'turnover')} isST_nonempty={nonempty(base_rows,'isST')} "
          f"isST1={sum(1 for r in base_rows if r['isST']=='1')}")
    print(f"  main table: gap rows={len(gap_rows)} dates={dict(sorted(Counter(r['date'] for r in gap_rows).items()))} "
          f"amount_nonempty={nonempty(gap_rows,'amount')} turnover_nonempty={nonempty(gap_rows,'turnover')} "
          f"isST_nonempty={nonempty(gap_rows,'isST')}")
    check("12-08 baseline 50 rows, amount/turnover/isST all present",
          len(base_rows) == 50 and nonempty(base_rows, "amount") == 50
          and nonempty(base_rows, "turnover") == 50 and nonempty(base_rows, "isST") == 50)
    check("gap 300 rows, amount/turnover/isST all empty (待补实况)",
          len(gap_rows) == 300 and nonempty(gap_rows, "amount") == 0
          and nonempty(gap_rows, "turnover") == 0 and nonempty(gap_rows, "isST") == 0)

    print("-- 检查点路径前置核对 (不创建真抓目录) --")
    print(f"  proposed manifest={MANIFEST_PATH}")
    print(f"  proposed lock={LOCK_PATH}")
    stale = MANIFEST_PATH.exists() and MANIFEST_PATH.stat().st_size > 0
    check("no stale non-empty manifest at proposed path (else fail-closed)",
          not stale, f"exists={MANIFEST_PATH.exists()}")
    check("no stale lock file", not LOCK_PATH.exists(), f"exists={LOCK_PATH.exists()}")
    check("workspace parent writable", os.access(HOME / "workspace", os.W_OK))
    free_gb = shutil.disk_usage(HOME / "workspace").free / 1e9
    check("disk free > 1GB", free_gb > 1, f"free={free_gb:.1f}GB")

    print("-- 熔断留痕演练 (5695 Manifest 实代码, 临时目录) --")
    spec = importlib.util.spec_from_file_location("g5695", G5695 / "run.py")
    g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
    with tempfile.TemporaryDirectory() as td:
        m = g.Manifest(Path(td) / "manifest.jsonl")
        m.append({"event": "success", "run": 1, "symbol": first50[0], "status": 200,
                  "batch": 0, "t": 22.8, "hash": hashlib.sha256(first50[0].encode()).hexdigest()[:12]})
        m.append({"event": "circuit_open", "run": 1, "symbol": first50[1], "status": 403, "t": 23.7})
        done, events = m.load()
        check("circuit_open persisted & reloadable", [e["event"] for e in events] == ["success", "circuit_open"]
              and events[1]["status"] == 403 and events[1]["symbol"] == first50[1])
        check("faulted symbol not in done after reload", first50[1] not in done and len(done) == 1)
        # 跨进程缺口实证: load() 只重建 success 集, 不重建 circuit 状态/冷却起点
        check("GAP: load() returns no circuit state (restart loses cooldown)",
              "circuit" not in str(type(done)) and all("opened_at" not in e for e in events))
        # success 记录字段缺口: 无 payload 行数/非空计数/内容哈希 (hash 仅 symbol 哈希)
        succ_keys = sorted(events[0].keys())
        print(f"  success record keys={succ_keys} (无 rows/amount_nonempty/payload_hash)")
        check("GAP: success record lacks payload binding fields",
              not {"rows", "amount_nonempty", "turnover_nonempty", "payload_hash"} & set(succ_keys))
        dup = g.Manifest(Path(td) / "dup.jsonl")
        dup.append({"event": "success", "symbol": "x"}); dup.append({"event": "success", "symbol": "x"})
        try: dup.load(); check("duplicate success fail-closed", False)
        except ValueError: check("duplicate success fail-closed", True)
        bad = Path(td) / "bad.jsonl"; bad.write_text("{not json\n")
        try: g.Manifest(bad).load(); check("corrupt manifest fail-closed", False)
        except ValueError: check("corrupt manifest fail-closed", True)

    print("-- 首批真抓量级估算 (估算, 非实测) --")
    est_s = 50 * 22.8
    print(f"  est serial time=50x22.8={est_s:.0f}s={est_s/60:.1f}min (批后冷却120s另计, 首批内无批间冷却)")
    print(f"  est HTTP requests=50x2=100 (5670: start_year+kline各1); target gap rows=300 "
          f"amount/turnover各300, isST源仍无=0")
    check("estimate arithmetic", est_s == 1140.0)

    socket.socket = orig_socket
    n_pass = sum(1 for _, ok, _ in checks if ok)
    print(f"== checks {n_pass}/{len(checks)} PASS ==")
    print("终检结论: 选样/路径就绪; 熔断留痕3缺口(跨进程冷却不重建/无run_start选样绑定/"
          "success无payload绑定+无fsync/锁)须真抓前补; 未核实: 真实限流阈值/令牌桶定版速率/"
          "5680-5685重叠; 不真抓不全量不回填 formal_pass=0")
    assert n_pass == len(checks), [c for c in checks if not c[1]]

if __name__ == "__main__":
    main()
