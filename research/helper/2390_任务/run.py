#!/usr/bin/env python3
"""2390 多重检验校正: 从 HELPER_TODO 已完成项结论中正则提取可解析 t 值,
做 Bonferroni (alpha=0.05) 与 BH-FDR (q=0.05) 校正。

口径(诚实标注):
- 样本 = 本地 HELPER_TODO.md 中 2026-12-11 起标 ✅ 的行, 只取 ✅ 后的结论段
  (任务描述段的判据阈值如 t>2 不提取)。
- t 提取: t=值 / t≈值 / t约值 / 周t±值 / 配对t值 / t中位值 等点估计写法,
  含斜杠续列 (t=0.80/1.29) 与箭头续列 (t+2.932→+1.811)。
  排除: 不等式界 (t≤0.64 等, 只计数), 百分位/百分比 (周t 98.60分位, t高7.7%),
  p= 声明 (与 t 可能同检验, 避免重复计数, 只计数不纳入)。
- 去重: 同一编号(行)内完全相同 t 值只计一次; 跨编号保留(分别报告的检验,
  含后项复述前项的情形, m 偏大方向对校正偏保守); 编号重用按行区分。
- 这只是可解析子集: 真实试验总数远大于此(见文件内 252/939 项: 已试数约
  15000-17366), 覆盖率未核实, 故本校正的 m 是下界、校正强度是下界(偏宽松)。
  另给 m=15000/17366 敏感性档。
- t 转 p: 双侧正态近似 p=erfc(|t|/sqrt(2)); 自由度未核实(小样本时真 p 更大,
  正态近似偏乐观)。
"""
import math
import re
from collections import Counter
from pathlib import Path

SRC = Path.home() / "workspace/goals/goal-4/hidden_files/helper-0957-1214/HELPER_TODO.md"
OUT = Path(__file__).with_name("output.txt")
SINCE = "2026-12-11"

NUM = r"[+\-−]?\d+\.\d+"  # 必须带小数: 整数 t=2/t=0 是阈值/回绕引用, 非点估计
# t 点估计: t 后接 =/≈/约/中位/差/全期/近同/升至/保留/仅/仍/最高/降/空白/直接带号或数字
# 数后不跟数字/%/分位/版, 防 98.60分位 回溯截断、t中位1134版 编号误提取
T_PAT = re.compile(
    r"(?<![A-Za-z_])t\s*(?:=|≈|约|中位|差|全期|近同|升至|保留|仅|仍|最高|降)?\s*"
    r"(" + NUM + r")"
    r"((?:\s*(?:/|→)\s*" + NUM + r")*)"
    r"(?![\d.])(?!\s*(?:%|分位|版))"
)
BOUND_PAT = re.compile(r"(?<![A-Za-z_])t\s*(?:≤|≥|<|>|＜|＞)\s*" + NUM)
P_PAT = re.compile(r"(?<![A-Za-z_])p\s*=\s*0?\.\d+")
ITEM_PAT = re.compile(r"^\s*([A-Z]?\d+)[\.、]\s")
DONE_PAT = re.compile(r"✅\s*(2026-\d\d-\d\d)(?:\s+\d\d:\d\d)?")


def p_of(t):
    return math.erfc(abs(t) / math.sqrt(2.0))


def main():
    lines = SRC.read_text(encoding="utf-8", errors="replace").splitlines()
    funnel = Counter()
    funnel["total_lines"] = len(lines)
    hyps = []  # dict(item, date, t, raw)
    by_date_items = Counter()
    by_date_hyps = Counter()
    sig_claim = Counter()
    trials_cites = []

    for ln, line in enumerate(lines, 1):
        if re.search(r"已试数约15000|trials下限15000", line):
            trials_cites.append(line.strip()[:160])
        dm = DONE_PAT.search(line)
        if not dm or dm.group(1) < SINCE:
            continue
        funnel["done_dated_since_1211"] += 1
        im = ITEM_PAT.match(line)
        if not im:
            funnel["done_no_item_id"] += 1
            continue
        item, date = im.group(1), dm.group(1)
        concl = line[dm.end():]
        by_date_items[date] += 1
        sig_claim["显著_mentions"] += concl.count("显著")
        sig_claim["不显著_mentions"] += concl.count("不显著")
        funnel["bound_excluded"] += len(BOUND_PAT.findall(concl))
        funnel["p_eq_excluded"] += len(P_PAT.findall(concl))

        seen_in_item = set()
        found = []
        for m in T_PAT.finditer(concl):
            vals = [m.group(1)]
            if m.group(2):
                vals += re.findall(NUM, m.group(2))
            for v in vals:
                t = float(v.replace("−", "-"))
                if abs(t) > 20:  # 不可信量级, 疑误提取
                    funnel["implausible_excluded"] += 1
                    continue
                funnel["t_mentions_raw"] += 1
                if t in seen_in_item:
                    funnel["dedup_within_item"] += 1
                    continue
                seen_in_item.add(t)
                found.append((t, m.group(0).strip()))
        if found:
            funnel["items_with_t"] += 1
            for t, raw in found:
                hyps.append({"item": item, "line": ln, "date": date,
                             "t": t, "raw": raw, "p": p_of(t)})
                by_date_hyps[date] += 1

    m = len(hyps)
    hyps.sort(key=lambda h: h["p"])
    # BH q-values (monotone from largest p)
    q = 1.0
    for i in range(m - 1, -1, -1):
        q = min(q, hyps[i]["p"] * m / (i + 1))
        hyps[i]["bh_q"] = min(q, 1.0)
        hyps[i]["bonf_p"] = min(hyps[i]["p"] * m, 1.0)

    unc = [h for h in hyps if h["p"] < 0.05]
    bonf = [h for h in hyps if h["bonf_p"] < 0.05]
    bh = [h for h in hyps if h["bh_q"] < 0.05]

    def split_sign(xs):
        return (sum(1 for h in xs if h["t"] > 0),
                sum(1 for h in xs if h["t"] < 0))

    out = []
    w = out.append
    w("== 2390 多重检验校正 (Bonferroni/BH) ==")
    w(f"source={SRC}")
    w(f"since={SINCE} (近两周口径: 2026-12-11起已完成项)")
    w("")
    w("-- 漏斗 --")
    for k in ["total_lines", "done_dated_since_1211", "done_no_item_id",
              "items_with_t", "t_mentions_raw", "dedup_within_item",
              "bound_excluded", "p_eq_excluded", "implausible_excluded"]:
        w(f"{k}={funnel[k]}")
    w(f"m_extracted_hypotheses={m}")
    w(f"items_done_total={sum(by_date_items.values())} "
      f"items_without_parseable_t={sum(by_date_items.values()) - funnel['items_with_t']}")
    w(f"significance_claims_in_conclusions: 显著={sig_claim['显著_mentions']} "
      f"不显著={sig_claim['不显著_mentions']} (含'不显著'中的'显著', 仅计数未纳入校正)")
    w("")
    w("-- 按完成日期分布 (已完成项 / 提取假设) --")
    for d in sorted(by_date_items):
        w(f"{d}: items={by_date_items[d]} hyps={by_date_hyps[d]}")
    w("")
    w("-- 校正结果 (双侧正态近似, 自由度未核实) --")
    w(f"m={m}  Bonferroni alpha=0.05/m={0.05/m:.3e}  BH q=0.05")
    for name, xs in [("uncorrected_p<0.05", unc), ("bonferroni_survive", bonf),
                     ("bh_survive", bh)]:
        pos, neg = split_sign(xs)
        w(f"{name}={len(xs)} (t>0:{pos} t<0:{neg})  "
          f"not_significant={m - len(xs)}")
    w(f"expected_false_positives_uncorrected_at_0.05={0.05*m:.1f}")
    for name, xs in [("bonferroni", bonf), ("bh", bh)]:
        w(f"{name}_distinct_t_values={len(set(h['t'] for h in xs))} "
          f"distinct_items={len(set(h['item'] for h in xs))} "
          f"(跨编号复述同一t会重复计数, 如t=-5.42出现4次)")
    w("")
    w("-- Bonferroni 仍显著项 (编号 日期 t p bonf_p bh_q 原文片段) --")
    for h in bonf:
        w(f"item={h['item']} date={h['date']} t={h['t']:+.4g} "
          f"p={h['p']:.3e} bonf_p={h['bonf_p']:.3e} bh_q={h['bh_q']:.3e} "
          f"raw={h['raw']}")
    w("")
    w("-- BH 仍显著但 Bonferroni 不过项 --")
    extra = [h for h in bh if h not in bonf]
    if not extra:
        w("(无)")
    for h in extra:
        w(f"item={h['item']} date={h['date']} t={h['t']:+.4g} "
          f"p={h['p']:.3e} bonf_p={h['bonf_p']:.3e} bh_q={h['bh_q']:.3e} "
          f"raw={h['raw']}")
    w("")
    w("-- 未校正显著但校正后不显著 (可能的偶然) 计数与最强10个 --")
    lost = [h for h in unc if h not in bh]
    w(f"lost_after_bh={len(lost)} lost_after_bonferroni={len(unc) - len(bonf)}")
    for h in lost[:10]:
        w(f"item={h['item']} date={h['date']} t={h['t']:+.4g} "
          f"p={h['p']:.3e} bonf_p={h['bonf_p']:.3e} bh_q={h['bh_q']:.3e}")
    w("")
    w("-- 敏感性: 真实试验数档 (文件内引用) --")
    for c in trials_cites:
        w(f"cite: {c}")
    for mm in (15000, 17366):
        surv = [h for h in hyps if h["p"] * mm < 0.05]
        pos, neg = split_sign(surv)
        w(f"m={mm}: bonferroni_alpha={0.05/mm:.3e} survive={len(surv)} "
          f"(t>0:{pos} t<0:{neg})")
        for h in surv:
            w(f"  item={h['item']} t={h['t']:+.4g} p={h['p']:.3e} "
              f"adj_p={min(h['p']*mm,1.0):.3e}")
    w("")
    w("-- 覆盖率声明 --")
    w(f"提取假设 m={m} 只是结论段可解析 t 的子集; 真实试验总数远大于此"
      f"(文件内252项: 已试数约15000-17366, 重叠未核实), 覆盖率未核实,")
    w("故 Bonferroni/BH 校正强度为下界(偏宽松); 正 t 存活不等于可交易/过线,")
    w("负 t 存活多为证伪/回避信号。正式过线0。")
    text = "\n".join(out) + "\n"
    OUT.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
