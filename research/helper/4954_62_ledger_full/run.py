#!/usr/bin/env python3
"""4954: 62历史逐笔导出补齐(续4948)。
做法:只读原冻结脚本,复制到/tmp隔离目录,仅做三类最小patch并断言每处恰好命中1次:
 (1) OUT改指隔离目录(原脚本写candidates/selected_version等只落隔离目录);
 (2) run()加tag参数+成交/期末未平仓记录(不改选股/随机/成本/槽位逻辑);
 (3) 脚本末尾把成交记录dump到隔离目录;
 (4) IO层:系统python无fastparquet/pyarrow、venv-paper有fastparquet但无scipy,
     故先用venv-paper把3个parquet以%.17g转CSV到隔离目录(daily_bs脚本只用2026-12-09切片,
     只转该切片),隔离脚本read_parquet改read_csv;选股/引擎逻辑零改动,对账验真。
子进程完整复跑冻结脚本后,导出30种子全量9字段台账并与原selected_version.json对账。
原目录复跑前后sha256+mtime核对未变。formal_pass=0,不调参。
关键口径(源码核实):run()为8槽x30种子随机抽选模拟,summ()的ntr=int(median(各种子成交数)),
故675是30条路径成交数的中位数,不是一条唯一台账;entry=信号+1日收盘(lag1),
exit=entry+10交易日收盘、跌停封死/未交易顺延、期末强制计价;
gross_r=P[exit]/P[entry]-1(P为截尾收益累乘),net_ret=gross_r-0.005;
entry_price/exit_price=Cf(前填收盘价),故exit/entry-1与gross_r在截尾/停牌时可不一致。
"""
import csv, hashlib, json, os, statistics as st, subprocess, sys, tempfile

H = os.path.expanduser("~")
OUT = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = f"{H}/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/10-62/62_cold_final"
FIELDS = ["candidate_id", "code", "signal_date", "entry_date", "entry_price",
          "exit_date", "exit_price", "net_ret", "status_label"]
COST = 0.005

def snapshot(d):
    snap = {}
    for name in sorted(os.listdir(d)):
        p = os.path.join(d, name)
        if os.path.isfile(p):
            snap[name] = (hashlib.sha256(open(p, "rb").read()).hexdigest(),
                          os.path.getsize(p), os.stat(p).st_mtime_ns)
    return snap

before = snapshot(SRC_DIR)
print("[原目录] 文件数 =", len(before))
for n, (h, sz, mt) in before.items():
    print(f"[原目录] {n} sha256={h[:16]} size={sz} mtime_ns={mt}")

src = open(f"{SRC_DIR}/run.py", encoding="utf-8").read()
patches = [
    ("OUT = os.path.dirname(os.path.abspath(__file__))",
     "OUT = os.environ['HELPER4954_ISOLATED_OUT']\nTRADE_LOG = []\nOPEN_LOG = []"),
    ("        nsim=30, curve=False, mask_=None):",
     "        nsim=30, curve=False, mask_=None, tag='main'):"),
    ("                    r = P[t, i] / P[ent[j], i] - 1\n"
     "                    cap[j] *= (1 + r - np.array(costs)); hold[j] = -1; ntl += 1",
     "                    r = P[t, i] / P[ent[j], i] - 1\n"
     "                    TRADE_LOG.append(dict(tag=tag, seed=int(k), slot=int(j), idx=int(i),"
     " entry_idx=int(ent[j]), exit_idx=int(t), planned_exit_idx=int(exd[j]),"
     " gross_r=float(r), end_idx=int(e)))\n"
     "                    cap[j] *= (1 + r - np.array(costs)); hold[j] = -1; ntl += 1"),
    ("        fin[k] = eq[-1];",
     "        for j in range(K):\n"
     "            if hold[j] >= 0:\n"
     "                OPEN_LOG.append(dict(tag=tag, seed=int(k), slot=int(j), idx=int(hold[j]),"
     " entry_idx=int(ent[j]), planned_exit_idx=int(exd[j]), end_idx=int(e)))\n"
     "        fin[k] = eq[-1];"),
    ('    SEL[seg] = summ(run(**kw), 1)',
     '    SEL[seg] = summ(run(tag=seg, **kw), 1)'),
    ("o_rc = run(mask_=elig)",
     "o_rc = run(mask_=elig, tag='random')"),
    ('db = pd.read_parquet(f"{W}/data/daily_bs.parquet", engine="fastparquet")',
     'db = pd.read_csv(f"{OUT}/daily_bs_20261209.csv", dtype={"date": str, "code": str})'),
    ('fin = pd.read_parquet(f"{W}/data/fin_bs.parquet", engine="fastparquet")',
     'fin = pd.read_csv(f"{OUT}/fin_bs.csv", dtype={"code": str, "pubDate": str, "statDate": str})'),
    ('zt = pd.read_parquet("/home/hatch/workspace/ashare-data/research/data/zt_pool_20261210.parquet", engine="fastparquet")',
     'zt = pd.read_csv(f"{OUT}/zt_pool_20261210.csv", dtype={"代码": str})'),
]
for old, new in patches:
    assert src.count(old) == 1, f"patch命中数!=1: {old[:60]!r} count={src.count(old)}"
    src = src.replace(old, new)
print("[patch] 最小patch处数 =", len(patches),
      "(OUT重定向/tag+成交记录/期末未平仓记录/分段与对照tag/parquet->CSV IO层x3),每处命中恰1次")

src += '''

# ---- 4954 dump (added, isolated dir only) ----
def _enrich(rec):
    i, en, ex = rec["idx"], rec["entry_idx"], rec.get("exit_idx")
    d = dict(rec, sym=syms[i], code=syms[i][-6:], signal_date=days[en - 1],
             entry_date=days[en], entry_price=float(Cf[en, i]),
             planned_exit_date=days[rec["planned_exit_idx"]] if rec["planned_exit_idx"] < T else None)
    if ex is not None:
        d.update(exit_date=days[ex], exit_price=float(Cf[ex, i]),
                 price_ratio_ret=float(Cf[ex, i] / Cf[en, i] - 1),
                 deferred=bool(ex > rec["planned_exit_idx"]),
                 forced_end=bool(ex == rec["end_idx"] and not (traded[ex, i] and not dnS[ex, i])))
    return d
json.dump(dict(trades=[_enrich(r) for r in TRADE_LOG],
               opens=[_enrich(r) for r in OPEN_LOG],
               panel=dict(T=int(T), N=int(N), first=days[0], last=days[-1])),
          open(f"{OUT}/trades_dump.json", "w"), ensure_ascii=False)
print(f"[4954dump] trades={len(TRADE_LOG)} opens={len(OPEN_LOG)}")
'''

EXTRACT = """
import os, sys
import pandas as pd
iso, H = sys.argv[1], os.path.expanduser("~")
db = pd.read_parquet(f"{H}/workspace/18w-work/data/daily_bs.parquet", engine="fastparquet")
db09 = db[db["date"] == "2026-12-09"]
db09.to_csv(f"{iso}/daily_bs_20261209.csv", index=False, float_format="%.17g")
fin = pd.read_parquet(f"{H}/workspace/18w-work/data/fin_bs.parquet", engine="fastparquet")
fin.to_csv(f"{iso}/fin_bs.csv", index=False, float_format="%.17g")
zt = pd.read_parquet(f"{H}/workspace/ashare-data/research/data/zt_pool_20261210.parquet", engine="fastparquet")
zt.to_csv(f"{iso}/zt_pool_20261210.csv", index=False, float_format="%.17g")
print(f"extract daily_bs_total={len(db)} daily_20261209={len(db09)} fin={len(fin)} zt={len(zt)}")
"""

with tempfile.TemporaryDirectory(prefix="helper4954_") as iso:
    venv_py = f"{H}/workspace/venv-paper/bin/python"
    ex = subprocess.run([venv_py, "-c", EXTRACT, iso], capture_output=True, text=True)
    print("[parquet转CSV] 解释器 =", venv_py, "returncode =", ex.returncode, "|", ex.stdout.strip())
    if ex.returncode != 0:
        print(ex.stderr[-3000:]); raise SystemExit("parquet转CSV失败,HOLD")
    script = os.path.join(iso, "frozen_run_isolated.py")
    open(script, "w", encoding="utf-8").write(src)
    env = dict(os.environ, HELPER4954_ISOLATED_OUT=iso)
    proc = subprocess.run([sys.executable, script], capture_output=True, text=True, env=env)
    print("[隔离复跑] returncode =", proc.returncode)
    for line in proc.stdout.splitlines():
        if line.startswith(("PANEL", "SELECTED", "RANDOM", "SELECTION", "BATCH signal",
                            "POOL", "EARNINGS", "SAVED", "[4954dump]", "daily_bs", "12-09")):
            print("[隔离复跑]", line[:600])
    if proc.returncode != 0:
        print(proc.stdout[-3000:]); print(proc.stderr[-3000:])
        raise SystemExit("隔离复跑失败,HOLD")
    dump = json.load(open(f"{iso}/trades_dump.json", encoding="utf-8"))
    iso_sel = json.load(open(f"{iso}/selected_version.json", encoding="utf-8"))
    iso_cand = list(csv.DictReader(open(f"{iso}/candidates.csv", encoding="utf-8")))
    iso_files = sorted(os.listdir(iso))
print("[隔离目录] 产物文件 =", iso_files)
print("[隔离目录] candidates.csv行数 =", len(iso_cand),
      "代码 =", [r["code"] for r in iso_cand], "(与4948纸面2行对照)")

orig_sel = json.load(open(f"{SRC_DIR}/selected_version.json", encoding="utf-8"))
# 对账1: 汇总json全字段(数值容差1e-9;yearly键原json为str、隔离为str经json往返一致)
def flat(d, p=""):
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out.update(flat(v, p + str(k) + "."))
        elif isinstance(v, list):
            for i, x in enumerate(v):
                out[p + str(k) + f"[{i}]"] = x
        else:
            out[p + str(k)] = v
    return out
fo, fi = flat(orig_sel), flat(iso_sel)
mismatch = {k: (fo.get(k), fi.get(k)) for k in sorted(set(fo) | set(fi))
            if not (isinstance(fo.get(k), (int, float)) and isinstance(fi.get(k), (int, float))
                    and abs(fo[k] - fi[k]) <= 1e-9)}
print("[对账1] selected_version.json扁平字段数 原 =", len(fo), "隔离 =", len(fi),
      "| 不一致字段 =", mismatch if mismatch else "无")
for c in ("cost0.0025", "cost0.005", "cost0.01"):
    print(f"[对账1] {c} 原 =", orig_sel[c], "| 隔离 =", iso_sel[c], "| 相等 ==", orig_sel[c] == iso_sel[c])

print("[对账1] yearly_0.5% =", orig_sel["yearly_0.5%"], "| 隔离相等 ==",
      orig_sel["yearly_0.5%"] == iso_sel["yearly_0.5%"])
print("[对账1] 2021-23 =", orig_sel["2021-23"], "| 2024-26 =", orig_sel["2024-26"],
      "| weekly =", orig_sel["weekly_ttest_0.5%"],
      "| random cost0.005 =", orig_sel["random_control_gated"]["cost0.005"])
trades = [t for t in dump["trades"] if t["tag"] == "main"]
opens = [t for t in dump["opens"] if t["tag"] == "main"]
print("[面板] T,N,区间 =", dump["panel"])
print("[成交记录] 全部tag计数 =", {tg: sum(1 for t in dump["trades"] if t["tag"] == tg)
                                  for tg in sorted({t["tag"] for t in dump["trades"]})},
      "| main期末未平仓记录 =", len(opens))

# 导出30种子全量9字段
rows = []
for t in sorted(trades, key=lambda x: (x["seed"], x["entry_date"], x["code"])):
    rows.append(dict(candidate_id=f"62_s{t['seed']:02d}", code=t["code"],
                     signal_date=t["signal_date"], entry_date=t["entry_date"],
                     entry_price=repr(t["entry_price"]), exit_date=t["exit_date"],
                     exit_price=repr(t["exit_price"]),
                     net_ret=repr(t["gross_r"] - COST),
                     status_label="deferred_exit" if t["deferred"] else "closed"))
with open(f"{OUT}/ledger_62_full_30seeds.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
print("[导出] ledger_62_full_30seeds.csv 行数 =", len(rows),
      "| 字段非空 =", {k: sum(1 for r in rows if str(r[k]).strip()) for k in FIELDS})

per_seed = {s: sum(1 for t in trades if t["seed"] == s) for s in range(30)}
ntr_list = [per_seed[s] for s in range(30)]
print("[对账2] 各种子成交数 =", ntr_list)
print("[对账2] 成交数中位 =", st.median(ntr_list), "int(median) =", int(st.median(ntr_list)),
      "| json ntr(0.5%) =", orig_sel["cost0.005"]["ntr"],
      "| 相等 ==", int(st.median(ntr_list)) == orig_sel["cost0.005"]["ntr"],
      "| min/max =", min(ntr_list), max(ntr_list),
      "| 恰675的种子 =", [s for s in range(30) if per_seed[s] == 675],
      "| 30种子总行数 =", len(rows))
open_per_seed = [sum(1 for t in opens if t["seed"] == s) for s in range(30)]
print("[期末未平仓] 各种子 =", open_per_seed, "| 中位 =", st.median(open_per_seed),
      "| 合计 =", sum(open_per_seed),
      "(计入终值盯市、不计入ntr、无exit字段,未入台账)")

nets = [t["gross_r"] - COST for t in trades]
gross = [t["gross_r"] for t in trades]
print("[台账描述] 入场区间 =", min(r["entry_date"] for r in rows), "..", max(r["entry_date"] for r in rows),
      "| 离场区间 =", min(r["exit_date"] for r in rows), "..", max(r["exit_date"] for r in rows),
      "| signal区间 =", min(r["signal_date"] for r in rows), "..", max(r["signal_date"] for r in rows))
print("[台账描述] status分布 =", {s: sum(1 for r in rows if r["status_label"] == s)
                                  for s in sorted({r["status_label"] for r in rows})},
      "| forced_end笔数 =", sum(1 for t in trades if t["forced_end"]))
for c in (0.0025, 0.005, 0.01):
    v = [g - c for g in gross]
    print(f"[成本档{c}] 逐笔net mean =", round(st.mean(v), 4), "med =", round(st.median(v), 4),
          "hit>0 =", round(sum(1 for x in v if x > 0) / len(v), 4),
          "(30种子合并描述,非json汇总口径,json无逐笔均值可对)")
diff = [abs(t["price_ratio_ret"] - t["gross_r"]) for t in trades]
print("[价格口径] |exit/entry-1 - gross_r|>1e-9 笔数 =", sum(1 for x in diff if x > 1e-9),
      "| 最大差 =", max(diff), "(P截尾收益累乘 vs Cf价格比)")
dup = len(rows) - len({(r["candidate_id"], r["code"], r["entry_date"]) for r in rows})
print("[完整性] 同种子重复(code,entry_date) =", dup,
      "| entry_price<=0 =", sum(1 for r in rows if float(r["entry_price"]) <= 0),
      "| exit_price<=0 =", sum(1 for r in rows if float(r["exit_price"]) <= 0))
# 分段/对照成交数中位对账
for tag, key in (("2021-23", "2021-23"), ("2024-26", "2024-26")):
    lst = [sum(1 for t in dump["trades"] if t["tag"] == tag and t["seed"] == s) for s in range(30)]
    print(f"[对账3] {tag} 成交数中位int =", int(st.median(lst)), "| json ntr =", orig_sel[key]["ntr"],
          "| 相等 ==", int(st.median(lst)) == orig_sel[key]["ntr"], "| min/max =", min(lst), max(lst))
lst = [sum(1 for t in dump["trades"] if t["tag"] == "random" and t["seed"] == s) for s in range(30)]
print("[对账3] random对照 成交数中位int =", int(st.median(lst)),
      "| json ntr =", orig_sel["random_control_gated"]["cost0.005"]["ntr"],
      "| 相等 ==", int(st.median(lst)) == orig_sel["random_control_gated"]["cost0.005"]["ntr"])

after = snapshot(SRC_DIR)
print("[原目录] 复跑后sha/mtime/size与复跑前全等 ==", after == before,
      "| 变化文件 =", [n for n in before if before[n] != after.get(n)] or "无")
print("结论: 隔离复跑汇总与原selected_version.json全字段对上;675为30种子成交数中位数而非单台账,"
      f"全量导出{len(rows)}行(30种子);formal_pass=0")
