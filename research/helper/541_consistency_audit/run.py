#!/usr/bin/env python3
"""541 帮手结论自洽性抽查: report.md 关键数字 vs 同目录 output.txt。

样本池: helper-0907/522..536 各 report.md (15) + helper-20261212-0917/P_replay/report_P1..P5.md (5, 共用一份 output.txt) = 20 份。
固定种子 541 随机抽 10 份。

关键数字提取与排除规则 (非结果数字不计入分母):
  纳入: 带小数点且 >=2 位小数; 或 1 位小数但带 % / x / 倍 后缀 (如回撤 -21.6%)。
  排除:
   1) 日期 (YYYY-MM-DD / YYYY/MM/DD / YYYY.MM.DD)、版本号 (a.b.c)、长 hex/sha 片段、URL/路径中的数字;
   2) 整数 (编号/股票代码/年份/计数/种子号) 一律不纳入 —— 本审计只查带小数结果数, 整数一致性未核实;
   3) 1 位小数且无 %/x/倍 后缀 (多为分位阈值 0.6/0.2、约数);
   4) 紧跟比较符 <= >= > < = ~ 之后的数 (阈值/门槛定义, 如 rp60<=0.50);
   5) 后跟"分位"或前 12 字含 阈值/门槛/档位 的数 (参数定义);
   6) 成本档位标签: 带 % 且前 30 字内含"成本" (0.25%/0.50% 等是参数不是结果);
   7) 前 4 字含 编号/第..项/# 的编号型小数。
  百分比结果数保留 (回撤/收益 %), 匹配时允许与 output 中的小数形式互换 (-21.6% <-> -0.216)。

匹配分级:
  A 原样: report 数字串 (统一负号) 在 output 数字 token 中原样出现;
  B 四舍五入: output 中存在带小数点的数 v, round(v, report小数位)==report值;
     或百分比换算 round(v*100,dp)==x (report为x%) / round(v/100,dp)==x (output为v%);
  C 仅符号相反的 B 级匹配 (如回撤符号约定差异) —— 单列, 不计入一致率;
  X 未匹配。
一致率 = (A+B)/纳入总数。分别按"出现次数"与"每份内去重值"两种口径报。
局限: output 数字多, 2 位小数靠四舍五入偶然命中的概率不低, 一致率是上限;
      作者在 report 中二次计算的差值/比值、引用他项报告的数字, 本方法会判 X, 需人工看上下文区分。
"""
import random, re, os, collections

BASE = os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
pool = []
d0907 = os.path.join(BASE, "helper-0907")
for name in sorted(os.listdir(d0907)):
    p = os.path.join(d0907, name, "report.md")
    if re.match(r"5\d\d_", name) and os.path.exists(p):
        pool.append((name, p, os.path.join(d0907, name, "output.txt")))
prep = os.path.join(BASE, "helper-20261212-0917/P_replay")
for i in range(1, 6):
    pool.append((f"P_replay/report_P{i}", os.path.join(prep, f"report_P{i}.md"),
                 os.path.join(prep, "output.txt")))

SEED = 541
sample = random.Random(SEED).sample(pool, 10)
print(f"POOL n={len(pool)}: {[p[0] for p in pool]}")
print(f"SEED={SEED} SAMPLE n=10 (抽样顺序): {[p[0] for p in sample]}")
print()

NUM = re.compile(r"(?<![0-9A-Za-z_])([-−–+]?)([0-9]+\.[0-9]+)(%|x|倍)?(?![0-9])")
MASK = [
    re.compile(r"\d{4}[-/.]\d{1,2}[-/.]\d{1,2}"),          # 日期
    re.compile(r"\d+\.\d+\.\d+"),                            # 版本号
    re.compile(r"[0-9a-fA-F]{16,}"),                         # sha/hex
    re.compile(r"https?://\S+"),                              # URL
    re.compile(r"[\w./~-]*\.(?:md|txt|py|parquet|npz|csv|json)\b"),  # 文件名/路径
]

def mask(text):
    for pat in MASK:
        text = pat.sub(lambda m: " " * len(m.group()), text)
    return text

def extract_report(text):
    """返回 (纳入列表[(值串, float, 小数位, 后缀, 上下文)], 排除计数 Counter)"""
    t = mask(text)
    kept, excl = [], collections.Counter()
    for m in NUM.finditer(t):
        sign, num, suf = m.group(1), m.group(2), m.group(3) or ""
        dp = len(num.split(".")[1])
        before = t[max(0, m.start() - 30):m.start()]
        after = t[m.end():m.end() + 4]
        ctx = text[max(0, m.start() - 28):m.end() + 18].replace("\n", " ")
        if dp == 1 and suf not in ("%", "x", "倍"):
            excl["1位小数无%/x/倍(阈值/约数)"] += 1; continue
        if re.search(r"[≤≥><=~～]\s*$", before):
            excl["比较符后阈值"] += 1; continue
        if after.startswith("分位") or re.search(r"(阈值|门槛|档位).{0,10}$", before):
            excl["分位/阈值参数"] += 1; continue
        if suf == "%" and "成本" in before:
            excl["成本档位标签"] += 1; continue
        if suf == "" and float(num) in (0.25, 0.5) and re.match(r"/[0-9.]+/[0-9.]+%", after + t[m.end()+4:m.end()+10]):
            excl["成本档位标签(0.25/0.5/1%串)"] += 1; continue
        if re.search(r"(编号|#)\s*$", before[-5:]):
            excl["编号"] += 1; continue
        val = float(num) * (-1 if sign in ("-","−","–") else 1)
        kept.append((("-" if sign in ("-","−","–") else "") + num + suf, val, dp, suf, ctx))
    return kept, excl

def output_numbers(text):
    """output 中全部数字 token: (原样串集合, [(值, 是否带小数点, 是否%)])"""
    t = mask(text)
    exact, vals = set(), []
    for m in re.finditer(r"(?<![0-9A-Za-z_])([-−–+]?)([0-9]+(?:\.[0-9]+)?(?:[eE][-+]?[0-9]+)?)(%?)(?![0-9])", t):
        sign, num, pct = m.group(1), m.group(2), m.group(3)
        exact.add(("-" if sign in ("-","−","–") else "") + num + pct)
        try:
            v = float(num) * (-1 if sign in ("-","−","–") else 1)
        except ValueError:
            continue
        vals.append((v, "." in num or "e" in num.lower(), pct == "%"))
    return exact, vals

def classify(item, exact, vals):
    s, val, dp, suf, ctx = item
    if s in exact or s.rstrip("%x倍") in exact:
        return "A"
    def hit(target):
        for v, has_dp, pct in vals:
            if not has_dp:
                continue
            if round(v, dp) == target: return True          # 原值/四舍五入(%号省略的列表写法亦算)
            if suf == "%" and not pct and round(v * 100, dp) == target: return True
            if suf != "%" and pct and round(v / 100, dp) == target: return True
        return False
    if hit(val):
        return "B"
    if val != 0 and hit(-val):
        return "C"
    return "X"

tot_occ, tot_uniq = collections.Counter(), collections.Counter()
all_unmatched = []
for name, rpath, opath in sample:
    rtext = open(rpath, encoding="utf-8").read()
    otext = open(opath, encoding="utf-8", errors="replace").read()
    kept, excl = extract_report(rtext)
    exact, vals = output_numbers(otext)
    grades = [classify(k, exact, vals) for k in kept]
    occ = collections.Counter(grades)
    seen, uniq = {}, collections.Counter()
    for k, g in zip(kept, grades):
        seen.setdefault(k[0], g)
    uniq.update(seen.values())
    tot_occ.update(occ); tot_uniq.update(uniq)
    n, nu = len(kept), len(seen)
    rate = (occ["A"] + occ["B"]) / n if n else float("nan")
    rate_u = (uniq["A"] + uniq["B"]) / nu if nu else float("nan")
    print(f"== {name}")
    print(f"   report={rpath}")
    print(f"   纳入出现={n} 去重值={nu} 排除={dict(excl)} output数字token={len(vals)}")
    print(f"   出现口径 A={occ['A']} B={occ['B']} C(仅符号反)={occ['C']} X={occ['X']} 一致率={rate:.4f}")
    print(f"   去重口径 A={uniq['A']} B={uniq['B']} C={uniq['C']} X={uniq['X']} 一致率={rate_u:.4f}")
    by_dp = collections.defaultdict(collections.Counter)
    for k, g in zip(kept, grades):
        by_dp[k[2]][g] += 1
    print(f"   按小数位(出现): " + "; ".join(
        f"{dp}dp n={sum(c.values())} A={c['A']} B={c['B']} C={c['C']} X={c['X']}"
        for dp, c in sorted(by_dp.items())))
    un = [(k, g) for k, g in zip(kept, grades) if g in ("C", "X")]
    # 去重展示未匹配
    shown = set()
    for k, g in un:
        if k[0] in shown: continue
        shown.add(k[0])
        print(f"   [{g}] {k[0]}  上下文: ...{k[4]}...")
        all_unmatched.append((name, g, k[0], k[4]))
    print()

for label, tot in [("出现口径", tot_occ), ("去重口径", tot_uniq)]:
    n = sum(tot.values())
    print(f"TOTAL {label}: n={n} A={tot['A']} B={tot['B']} C={tot['C']} X={tot['X']} "
          f"一致率(A+B)={ (tot['A']+tot['B'])/n:.4f}" if n else f"TOTAL {label}: n=0")
print(f"未匹配去重条目总数(C+X)={len(all_unmatched)}")
