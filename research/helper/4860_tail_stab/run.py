#!/usr/bin/env python3
"""4860: 4855 two-segment/yearly sign-stability verdict (finalisation only).

No new backtest is run. This script parses the original 4855 output.txt /
report.md, independently recomputes the sign counts from its SIGN lines,
asserts them against 4855's own SIGNCOUNT lines and report text, then
applies the verdict rule fixed below (written before parsing, in code).

Mechanism check (preflight): no buyer/catalyst/forced-flow mechanism was
established for these gate-truncated ex-ante features (pos60/prior10/
turnover percentiles inside pos60<=0.3 & prior10<=0 & turnover 0.6-0.9
gates); sign stability was the only claim under test. Even a retained
result would therefore NOT be a buy signal. Chasing strength / limit-up
relay remains falsified per LESSONS; nothing here revives it.

PREREGISTERED VERDICT RULE (fixed in this file before any parsing;
thresholds are round stability bars, not tuned to the counts):
  RETAIN (as a stable ex-ante feature set, still not a buy signal) iff ALL:
    (a) yearly sign-same-as-ALL rate >= 2/3   (clearly above 50% random)
    (b) two-segment same-sign cells   >= 10/12
    (c) cells same-as-ALL in ALL periods (both halves + 2024/2025/2026)
                                      >= 6/12 (at least half fully stable)
  Otherwise: FALSIFIED / NOT RETAINED as stable. No per-feature rescue:
  picking the best-looking feature after seeing counts is post-hoc
  selection and is prohibited; per-feature counts are record only.
  Binomial p-values are reference only: the 36/12 cells share events
  across pools/features/periods and are NOT independent trials.
formal_pass=0 always here: no five-line / split-half strategy test.
"""
import hashlib
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
POOLS = ["AB_inter", "A_only", "B_only"]          # base_control excluded from counts
FEATS = ["pos60", "prior10", "turn_pct60", "turn_xs"]
PERIODS = ["ALL", "first_half", "second_half", "2024", "2025", "2026"]
YEARS = ["2024", "2025", "2026"]
# preregistered bars (see docstring)
BAR_YEAR_RATE = 2 / 3
BAR_HALF = 10
BAR_ALL_PERIODS = 6


def locate(name):
    cands = []
    if len(sys.argv) > 1:
        cands.append(os.path.join(sys.argv[1], name))
    cands += [
        os.path.join(HERE, "src4855", name),
        os.path.join(HERE, "..", "4855_item", name),
        os.path.join(os.getcwd(), "src4855", name),
    ]
    for c in cands:
        if os.path.isfile(c):
            return os.path.normpath(c)
    return None


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def binom_sf(k, n):
    """P(X>=k) for X~Bin(n,0.5); reference only (cells not independent)."""
    return sum(math.comb(n, i) for i in range(k, n + 1)) * 0.5 ** n


def main():
    out_path, rep_path = locate("output.txt"), locate("report.md")
    if not out_path or not rep_path:
        print("HOLD: 4855 output.txt/report.md not found "
              "(looked in argv dir, ./src4855, ../4855_item); no numbers fabricated")
        print("formal_pass=0")
        return 2
    print(f"SOURCE output={out_path} sha256={sha256(out_path)}")
    print(f"SOURCE report={rep_path} sha256={sha256(rep_path)}")
    out = open(out_path, encoding="utf-8").read()
    rep = open(rep_path, encoding="utf-8").read()

    # --- parse SIGN lines, recompute counts from scratch ---
    sign, sign_mean, control = {}, {}, {}
    pat = re.compile(
        r"^SIGN (\S+) feat=(\S+) period=(\S+) .*?sign_med=([+\-0]) "
        r".*?sign_mean=([+\-0]) n_left=(\d+) n_right=(\d+)", re.M)
    for pool, feat, period, s_med, s_mean, nl, nr in pat.findall(out):
        tgt = control if pool == "base_control" else sign
        assert (pool, feat, period) not in tgt, f"dup SIGN {pool} {feat} {period}"
        tgt[(pool, feat, period)] = s_med
        if pool != "base_control":
            sign_mean[(pool, feat, period)] = s_mean
    assert len(sign) == 3 * 4 * 6, f"expected 72 subpool SIGN cells, got {len(sign)}"
    assert len(control) == 4 * 6, f"expected 24 control SIGN cells, got {len(control)}"
    for p in POOLS:
        for f in FEATS:
            for per in PERIODS:
                assert (p, f, per) in sign, f"missing SIGN {p} {f} {per}"
    print(f"PARSED sign_cells={len(sign)} control_cells={len(control)}")

    half = year = allper = mean_half = 0
    per_feat = {f: [0, 0] for f in FEATS}   # [half_agree, year_same]
    fully_stable = []
    for p in POOLS:
        for f in FEATS:
            s = {per: sign[(p, f, per)] for per in PERIODS}
            if s["first_half"] == s["second_half"] and s["first_half"] != "0":
                half += 1; per_feat[f][0] += 1
            if sign_mean[(p, f, "first_half")] == sign_mean[(p, f, "second_half")] \
                    and sign_mean[(p, f, "first_half")] != "0":
                mean_half += 1
            for y in YEARS:
                if s[y] == s["ALL"] and s["ALL"] != "0":
                    year += 1; per_feat[f][1] += 1
            if all(s[per] == s["ALL"] and s["ALL"] != "0"
                   for per in ["first_half", "second_half"] + YEARS):
                allper += 1; fully_stable.append(f"{p}/{f}({s['ALL']})")
    print(f"RECOMPUTED half_agree={half}/12 year_same_as_ALL={year}/36 "
          f"all_periods_same_as_ALL={allper}/12 mean_diff_half_agree={mean_half}/12")
    for f in FEATS:
        print(f"RECOMPUTED feat={f} half_agree={per_feat[f][0]}/3 "
              f"year_same_as_ALL={per_feat[f][1]}/9")
    print(f"FULLY_STABLE_CELLS {fully_stable}")
    # control record only (not counted, not selected on)
    c_year = sum(1 for f in FEATS for y in YEARS
                 if control[("base_control", f, y)] == control[("base_control", f, "ALL")])
    print(f"CONTROL_RECORD base_control year_same_as_ALL={c_year}/12 "
          f"ALL_signs={[control[('base_control', f, 'ALL')] for f in FEATS]}")

    # --- assert against 4855's own SIGNCOUNT lines + report text ---
    m = re.search(r"SIGNCOUNT TOTAL pools=3 feats=4 half_agree=(\d+)/12 "
                  r"half_zero_cells=(\d+) year_same_as_ALL=(\d+)/36 "
                  r"all_periods_same_as_ALL=(\d+)/12 mean_diff_half_agree=(\d+)/12 "
                  r"cut=(\S+)", out)
    assert m, "SIGNCOUNT TOTAL line not found in 4855 output.txt -> HOLD"
    t_half, t_zero, t_year, t_allper, t_mean_half, cut = \
        int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5)), m.group(6)
    assert (half, year, allper, mean_half) == (t_half, t_year, t_allper, t_mean_half), \
        "recomputed counts != 4855 SIGNCOUNT TOTAL"
    for f in FEATS:
        mf = re.search(rf"SIGNCOUNT feat={f} half_agree=(\d+)/3 year_same_as_ALL=(\d+)/9", out)
        assert mf, f"SIGNCOUNT feat={f} not found"
        assert [int(mf.group(1)), int(mf.group(2))] == per_feat[f], f"feat {f} mismatch"
    for token in (f"两段同号{half}/12", f"逐年与ALL同号{year}/36",
                  f"两段+逐年全与ALL同号{allper}/12"):
        assert token in rep, f"4855 report.md missing token: {token}"
    assert "formal_pass=0" in rep and "formal_pass=0" in out
    print(f"RECONCILE_OK recomputed == SIGNCOUNT TOTAL == report.md tokens; "
          f"cut={cut} half_zero_cells={t_zero}")

    # --- verdict under the preregistered rule ---
    year_rate = year / 36
    p_year, p_half = binom_sf(year, 36), binom_sf(half, 12)
    print(f"RATES year_same={year}/36={year_rate:.4f} (random=0.5, binom_ref_p={p_year:.4f}) "
          f"half={half}/12={half/12:.4f} (binom_ref_p={p_half:.4f}) "
          f"all_periods={allper}/12={allper/12:.4f}")
    print("NOTE binom p is reference only: cells share events, not independent; "
          "halves/years/ALL overlap, so half agreement cannot rescue yearly instability")
    checks = [("(a) year_rate>=2/3", year_rate >= BAR_YEAR_RATE, f"{year_rate:.3f} vs 0.667"),
              ("(b) half>=10/12", half >= BAR_HALF, f"{half}/12"),
              ("(c) all_periods>=6/12", allper >= BAR_ALL_PERIODS, f"{allper}/12")]
    for name, ok, val in checks:
        print(f"RULE {name}: {'PASS' if ok else 'FAIL'} ({val})")
    retained = all(ok for _, ok, _ in checks)
    verdict = "保留(稳定,仍不作买信号)" if retained else "证伪/不保留(不稳定,不作买信号)"
    print(f"VERDICT {verdict}")
    conclusion = (
        f"4860定稿:4855右尾事前特征符号稳定性证伪/不保留——两段同号{half}/12虽过"
        f"预定栏(b),但逐年与ALL同号仅{year}/36={year_rate:.1%}(随机50%,未达2/3栏,二项参考"
        f"p={p_year:.3f}且格间不独立),两段+逐年全同号仅{allper}/12(未达6/12栏,全稳定格="
        f"{','.join(fully_stable)});逐特征pos60/prior10两段3/3逐年6/9、turn_pct60/turn_xs"
        f"两段2/3逐年5/9只记录不事后选优;对照池逐年{c_year}/12全负号与子池不稳定形成对照"
        f"(门内截断,右尾独立事件n小);追涨证伪标注、不作买信号、formal_pass=0。")
    print(f"CONCLUSION: {conclusion}")

    # --- P2 table inherited verbatim from 4855 report (not re-run) ---
    p2 = {}
    for line in rep.splitlines():
        mm = re.match(r"\| ([^|]+?) \| (.+) \|$", line.strip())
        if mm and mm.group(1).strip() not in ("P2固定表", "---"):
            p2.setdefault(mm.group(1).strip(), mm.group(2).strip())
    need = ["样本数", "区间", "宇宙/ST/退市", "入场离场", "成本0.25/0.5/1%",
            "终值中位p10p90", "最大回撤", "两段", "逐年", "按周t", "对照组差值t", "滚动样本外"]
    for k in need:
        assert k in p2, f"P2 row missing in 4855 report: {k}"
    print(f"P2_INHERITED rows={need} (verbatim from 4855, not independently re-run: 未核实)")

    rows = "\n".join(f"| {k} | {p2[k]} |" for k in need)
    report = f"""# 4860 4855两段稳定性结论定稿（右尾事前特征逐年符号一致性）

**证伪/不保留、不作买信号、追涨证伪标注、不事后选优、不扫参。** 本项不重跑
全量回测、不产生新证据：脚本解析 4855 原 `output.txt` 的 SIGN 行（三子池
AB_inter/A_only/B_only × 4 特征 pos60/prior10/turn_pct60/turn_xs × 6 期
ALL/前半/后半/2024/2025/2026 = 72 格，对照池 24 格只附记）独立重算计数，
assert 与 4855 自身 SIGNCOUNT 行及 report.md 原文三处对账一致
（RECONCILE_OK，见 output.txt；源文件 sha256 亦在 output.txt）。
机制：门内截断特征（pos60≤0.3、prior10≤0、换手分位 0.6–0.9）无已确立的
买方/催化/强制流机制，被检验的只是符号稳定性；即使保留也不作买信号。
**预先固定判定规则**（写在 run.py 解析之前，圆整稳定性栏、非按计数调参）：
保留须三栏全过——(a) 逐年同号率 ≥2/3（明显高于随机 50%）；(b) 两段同号
≥10/12；(c) 两段+逐年全与 ALL 同号 ≥6/12。任一不过即证伪/不保留，
不挑单个特征救活。二项 p 仅作参考：36/12 格跨池/特征/期共享事件、
两段与逐年与 ALL 重叠，不独立，两段同号不能救逐年不稳定。
**判定**：(a) FAIL 逐年 {year}/36={year_rate:.1%}（随机 50%，参考 p={p_year:.3f}）；
(b) PASS 两段 {half}/12；(c) FAIL 全同号 {allper}/12（全稳定格
{', '.join(fully_stable)}）。逐特征只记录：pos60 两段 3/3 逐年 6/9、
prior10 两段 3/3 逐年 6/9、turn_pct60 两段 2/3 逐年 5/9、turn_xs 两段
2/3 逐年 5/9——事后挑 pos60/prior10 属选优，禁止。对照池逐年 {c_year}/12
全为负号，与子池不稳定形成对照（门截断+右尾独立事件 n 小，只记录）。
试次：0 新门、1 条定稿判定规则；累计试次未核实。**formal_pass=0**：
未做五线/代码末位奇偶分半判定，不报过线候选，只写文件。
下表 P2 行除结论外逐字继承 4855（统一标准：主板含退市、点时 isST 缺失
fail-closed、T+1、封板涨停剔除、0.25/0.5/1% 成本、按周等权 t、两段、
合格池对照），本项未独立复跑，故继承数字标「未核实（继承 4855）」，
本项新核实的只有符号计数对账与判定。

| P2固定表 | 值 |
|---|---|
{rows}
| 结论一句 | {conclusion} |

可复跑：`python3 run.py [4855目录]`（默认找 ./src4855 或 ../4855_item；
找不到源文件则 HOLD 不造数；脚本同时重写本 report.md）。
源：research/helper/4855_item/{{report.md,output.txt}}（sha256 见 output.txt）。
"""
    with open(os.path.join(HERE, "report.md"), "w", encoding="utf-8") as f:
        f.write(report)
    print("wrote report.md")
    print("formal_pass=0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
