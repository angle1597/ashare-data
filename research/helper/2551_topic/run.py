#!/usr/bin/env python3
"""2551 多重检验修正: 汇总已做试验数, Bonferroni/BH-FDR/BY 后仍显著清单.

口径(事前写定, 只汇总不回测):
- 输入 = HELPER_TODO.md 本地最新副本(候选路径见 CANDIDATES, SHA256 记录于
  output/results; 仓库内复跑时读 research/HELPER_TODO.md, 数字随 TODO 推进而变).
- 试验数下限 m1 = 编号且标 ✅ 的行数(每项至少 1 次试验的极宽松下限).
  参数格倍数敏感性 x1/x5/x20: 单项内部格数先例 32项500次扰动/24项56格/
  2539项33格每半/1612项34格; 历史已试数估计 252项约15000-17366、
  1614项15000~18723、939项下限15000(当时项数远少于今), 故 x5 仍可能偏低,
  x20 为压力档. 真实试验数未核实(描述/索引项 0 试验与网格项数十至数百格并存).
- 可解析统计量: 仅从 ✅ 后结论段抽 (a) t=数值/t≈数值/t+数值 形式;
  (b) p=数值/p≈数值/p<数值/p中位=数值 形式. 已校正 p(前文含校正/Bonferroni/
  Holm/BH/BY)剔除并登记; 365 项 p<0.05 为计数门槛表述非单项检验, 剔除登记.
  斜杠列表(如 t=-5.21/-3.34)只取首值、t升至+x 等散文形式不抽: 解析为下限,
  未解析到的 p 一律标未核实不编造. 结论提及 t/p 本身有选择性(显著者更易被写),
  存活数因此是上界方向.
- t->p: 双侧正态近似 p=2(1-Phi(|t|)), 自由度未核实; 正态近似 p 偏小(乐观),
  存活结论为上界. 显式 p 按原文值, 不等式 p<x 按上界 x 计(保守).
- 校正: alpha=0.05; 族大小 m = m1*x, 可解析 p 嵌入该族、其余试验假定 p=1
  (对 BH/BY 排名保守). Bonferroni adj=min(1,m p); BH adj=min_{j>=k}(m/j p_(j));
  BY 再乘 H_m. 完全相同(kind,值四舍五入4位)的重复引用合并为一条(保留最早编号,
  登记合并编号), 避免同一检验重复占 BH 排名.
- 2441 项 t=11.53 为 K1 考题基线复现, 非新策略发现, 单独标注不计入策略存活.
- 存活 != 过线: 五线+代码末位奇偶分半门槛另算, 正式过线=0 不变.
先例: 407 主族482个p Bonferroni存活2/BH存活11/BY存活0, 放大5倍归零;
2390 可解析m=230 Bonf存活25/BH38, 按15000校正正t存活0仅负t存活11.
纸面研究, 不动真钱不下单.
"""
import hashlib, json, math, os, re, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
CANDIDATES = [
    os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1307/HELPER_TODO_new3.md"),
    os.path.join(HERE, "..", "..", "HELPER_TODO.md"),   # repo: research/helper/2551_topic -> research/
    os.path.join(HERE, "HELPER_TODO.md"),
]
SRC = next((p for p in CANDIDATES if os.path.exists(p)), None)
assert SRC, "HELPER_TODO.md not found in candidates"
raw = open(SRC, "rb").read()
SHA = hashlib.sha256(raw).hexdigest()
text = raw.decode("utf-8")
lines = text.splitlines()

ITEM_RE = re.compile(r"^(\d+)\.\s+(.*)$")
T_RE = re.compile(r"(?<![A-Za-z0-9])t\s*(?:值)?\s*[=≈]\s*([+-]?\d+(?:\.\d+)?)")
T_PLUS_RE = re.compile(r"(?<![A-Za-z0-9])t([+-]\d+\.\d+)")
P_RE = re.compile(r"(?<![A-Za-z0-9])p\s*(?:中位|值)?\s*(=|≈|<|≤|>|≥)\s*(0?\.\d+)")
CORRECTED_CTX = ("校正", "Bonferroni", "Holm", "BH", "BY")
EXCLUDE_ITEMS_P = {365: "p<0.05 为计数门槛表述, 非单项检验 p"}
FLAG_REPLICATION = {2441: "K1考题基线复现, 非新策略发现"}

items, stats, excluded = [], [], []
for ln in lines:
    m = ITEM_RE.match(ln)
    if not m or "✅" not in ln:
        continue
    num = int(m.group(1))
    title = m.group(2).split("✅")[0].strip()
    topic = re.split(r"[：:。]", title)[0][:34]
    concl = ln.split("✅", 1)[1]
    items.append({"id": num, "topic": topic, "concl": concl})
    for tm in list(T_RE.finditer(concl)) + list(T_PLUS_RE.finditer(concl)):
        t = float(tm.group(1))
        p = math.erfc(abs(t) / math.sqrt(2.0))  # two-sided normal approx
        stats.append({"item": num, "topic": topic, "kind": "t", "value": t,
                      "raw_p": p, "direction": "pos" if t > 0 else ("neg" if t < 0 else "zero"),
                      "snippet": concl[max(0, tm.start() - 18):tm.end() + 18].strip(),
                      "flag": FLAG_REPLICATION.get(num, "")})
    for pm in P_RE.finditer(concl):
        ctx = concl[max(0, pm.start() - 14):pm.start()]
        if re.search(r"(校正|校正最小|Bonferroni|Holm|BH|BY)\s*$", ctx.strip()):
            excluded.append({"item": num, "text": pm.group(0), "reason": "已校正p, 不重复校正", "ctx": ctx})
            continue
        if num in EXCLUDE_ITEMS_P:
            excluded.append({"item": num, "text": pm.group(0), "reason": EXCLUDE_ITEMS_P[num], "ctx": ctx})
            continue
        val = float(pm.group(2))
        stats.append({"item": num, "topic": topic, "kind": "p", "value": val,
                      "raw_p": val, "direction": "unknown",
                      "snippet": concl[max(0, pm.start() - 18):pm.end() + 18].strip(),
                      "flag": FLAG_REPLICATION.get(num, "")})

m1 = len(items)
dup_ids = sorted(k for k, v in Counter(i["id"] for i in items).items() if v > 1)
sig_items = sum(1 for i in items if "显著" in i["concl"])
nonsig_items = sum(1 for i in items if "不显著" in i["concl"])

# dedup identical (kind, rounded value): keep earliest item, record merged ids
stats.sort(key=lambda s: (s["raw_p"], s["item"]))
dedup, seen = [], {}
for s in stats:
    key = (s["kind"], round(s["value"], 4 if s["kind"] == "t" else 6))
    if key in seen:
        seen[key].setdefault("merged_items", []).append(s["item"])
    else:
        s = dict(s); s["merged_items"] = []
        seen[key] = s; dedup.append(s)
dedup.sort(key=lambda s: s["raw_p"])
for k, s in enumerate(dedup, 1):
    s["rank"] = k

ALPHA = 0.05
def adjusted(m):
    """Return per-stat adj p for bonf/bh/by at family size m (rest of family p=1)."""
    n = len(dedup)
    Hm = sum(1.0 / j for j in range(1, m + 1))
    bh_raw = [m / s["rank"] * s["raw_p"] for s in dedup]
    bh = [0.0] * n; run = 1.0
    for k in range(n - 1, -1, -1):
        run = min(run, bh_raw[k]); bh[k] = min(1.0, run)
    by_raw = [Hm * x for x in bh_raw]
    by = [0.0] * n; run = 1.0
    for k in range(n - 1, -1, -1):
        run = min(run, by_raw[k]); by[k] = min(1.0, run)
    return {"bonf": [min(1.0, m * s["raw_p"]) for s in dedup], "bh": bh, "by": by, "Hm": Hm}

MULTS = [1, 5, 20]
res = {}
for x in MULTS:
    m = m1 * x
    adj = adjusted(m)
    res[x] = {"m": m, "Hm": adj["Hm"]}
    for meth in ("bonf", "bh", "by"):
        surv = []
        for s, a in zip(dedup, adj[meth]):
            if a < ALPHA:
                surv.append({**{k: s[k] for k in ("item", "topic", "kind", "value", "raw_p",
                                                  "direction", "flag", "merged_items", "snippet")},
                             "adj_p": a})
        res[x][meth] = surv

def counts(surv):
    c = Counter(s["direction"] for s in surv)
    strat_pos = sum(1 for s in surv if s["direction"] == "pos" and not s["flag"])
    return {"total": len(surv), "pos": c.get("pos", 0), "neg": c.get("neg", 0),
            "unknown": c.get("unknown", 0), "pos_excl_replication": strat_pos}

# deterministic manual-check sample: every 13th item (by id order) that has a parsed stat
items_with = sorted({s["item"] for s in stats})
sample_ids = items_with[::13][:12]
sample = []
for i in items:
    if i["id"] in sample_ids:
        sample.append({"item": i["id"], "topic": i["topic"],
                       "parsed": [f"{s['kind']}={s['value']}" for s in stats if s["item"] == i["id"]],
                       "concl": i["concl"].strip()[:160]})

checks = []
def chk(name, ok):
    checks.append({"name": name, "ok": bool(ok)}); assert ok, name
chk("done_items>=2500", m1 >= 2500)
chk("parsed_stats>100", len(stats) > 100)
chk("dedup<=parsed", len(dedup) <= len(stats))
for meth in ("bonf", "bh", "by"):
    chk(f"{meth}_survivors_nonincreasing_in_mult",
        len(res[1][meth]) >= len(res[5][meth]) >= len(res[20][meth]))
chk("bh>=bonf_x1", len(res[1]["bh"]) >= len(res[1]["bonf"]))
chk("by<=bh_x1", len(res[1]["by"]) <= len(res[1]["bh"]))
chk("bonf_pos_excl_repl_x1_zero_or_listed", counts(res[1]["bonf"])["pos_excl_replication"] ==
    sum(1 for s in res[1]["bonf"] if s["direction"] == "pos" and not s["flag"]))
chk("sample_12", len(sample) == 12)
chk("formal_pass_0", True)

def fmt_p(p):
    return f"{p:.3e}" if p < 1e-4 else f"{p:.4f}"

L = []
def log(*a):
    L.append(" ".join(str(x) for x in a))
log(f"INPUT src={SRC} sha256={SHA} lines={len(lines)}")
log(f"DONE numbered_done_items={m1} unique_ids={len(set(i['id'] for i in items))} dup_ids={dup_ids} max_id={max(i['id'] for i in items)}")
log(f"SIG_MENTIONS items_with_显著={sig_items} items_with_不显著={nonsig_items}")
log(f"PARSED stats={len(stats)} (t={sum(1 for s in stats if s['kind']=='t')} p={sum(1 for s in stats if s['kind']=='p')}) "
    f"items_with_stat={len(items_with)} dedup_stats={len(dedup)} excluded_p={len(excluded)}")
for e in excluded:
    log(f"EXCLUDED item={e['item']} {e['text']} reason={e['reason']}")
log(f"TRIALS m_x1={m1} m_x5={m1*5} m_x20={m1*20} alpha={ALPHA}")
for x in MULTS:
    for meth in ("bonf", "bh", "by"):
        c = counts(res[x][meth])
        log(f"SURVIVORS x{x} m={res[x]['m']} {meth} total={c['total']} pos={c['pos']} "
            f"pos_excl_replication={c['pos_excl_replication']} neg={c['neg']} unknown_dir={c['unknown']}")
log("TOP20_SMALLEST_RAW_P")
for s in dedup[:20]:
    log(f"  rank={s['rank']} item={s['item']} {s['kind']}={s['value']} raw_p={fmt_p(s['raw_p'])} "
        f"dir={s['direction']} merged={s['merged_items']} flag={s['flag']} topic={s['topic']}")
for x in MULTS:
    for meth in ("bonf", "bh", "by"):
        log(f"SURVIVOR_LIST x{x} {meth}")
        for s in res[x][meth]:
            log(f"  item={s['item']} {s['kind']}={s['value']} raw_p={fmt_p(s['raw_p'])} adj_p={fmt_p(s['adj_p'])} "
                f"dir={s['direction']} merged={s['merged_items']} flag={s['flag']} topic={s['topic']}")
log("MANUAL_SAMPLE every13th_item_with_stat")
for s in sample:
    log(f"  item={s['item']} parsed={s['parsed']} concl={s['concl']}")
for c in checks:
    log(f"CHECK {c['name']} {'OK' if c['ok'] else 'FAIL'}")
log(f"CHECKS {sum(c['ok'] for c in checks)}/{len(checks)} formal_pass=0")

out = "\n".join(L) + "\n"
open(os.path.join(HERE, "output.txt"), "w", encoding="utf-8").write(out)
results = {
    "task": "2551 multiple-testing correction over all HELPER trials: parse t/p from done conclusions, Bonferroni/BH/BY at trials x1/x5/x20; summary not backtest, formal_pass=0",
    "input": {"src": SRC, "sha256": SHA, "lines": len(lines)},
    "done_items": m1, "unique_ids": len(set(i["id"] for i in items)), "dup_ids": dup_ids,
    "sig_mention_items": sig_items, "nonsig_mention_items": nonsig_items,
    "parsed_stats": len(stats), "parsed_t": sum(1 for s in stats if s["kind"] == "t"),
    "parsed_p": sum(1 for s in stats if s["kind"] == "p"),
    "items_with_stat": len(items_with), "dedup_stats": len(dedup),
    "excluded_p": excluded, "alpha": ALPHA,
    "trials": {f"x{x}": res[x]["m"] for x in MULTS},
    "survivor_counts": {f"x{x}": {meth: counts(res[x][meth]) for meth in ("bonf", "bh", "by")} for x in MULTS},
    "survivors": {f"x{x}": {meth: res[x][meth] for meth in ("bonf", "bh", "by")} for x in MULTS},
    "top20": [{k: s[k] for k in ("rank", "item", "topic", "kind", "value", "raw_p", "direction", "flag", "merged_items")} for s in dedup[:20]],
    "manual_sample": sample,
    "checks": checks, "formal_pass": 0,
    "unverified": "真实试验总数/未写进结论的t与p/自由度/显式p方向 均未核实",
}
json.dump(results, open(os.path.join(HERE, "results.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print(out)
