#!/usr/bin/env python3
"""4020 帮手自检: 固定种子随机抽20份 report.md, 关键数字与同目录 output.txt 核对.

抽样框: hidden_files/helper-*/<编号>_<主题>/ 下 report.md+output.txt 配对,
        3001<=编号<=4015 的最近批次 (上界4015冻结抽样框, 不含本轮并行新增的4016+; 4001-4015; 4001-4015 仅15份不足20,
        按任务说明以更早 3xxx 补足抽样框). 种子写死 SEED=4020, random.sample 可复现.

关键数字提取规则 (report 侧):
  - 带小数点且小数位>=2 的数字 (终值/t值/回撤/占比等结果数字多为此形);
  - 排除: 整数部分>=1900 的年份样数字 (如 2026.12); 日期/编号本身为整数或连字符形,
    天然不入选; 1位小数多为成本档/阈值 (0.5% 等参数) 不入选;
  - 同一数值在同一 report 内只计一次 (去重, 按数值+小数位).
核对规则 (output 侧): 提取 output.txt 全部数字 (含整数/科学计数), 报告数字 x (d位小数)
  命中 iff 存在 output 数字 y 使 round(y,d)==x (即 |x-y|<=0.5*10^-d 四舍五入容差);
  百分比另查 x/100 (output 以分数打印) 与 x 本身 (output 以百分数打印).
  未直接命中者再查派生: x 是否等于两 output 数字之差 (同容差, 如报告中的增减量),
  命中标 DERIVED (可由 output 复算, 非不一致); 其余标 UNMATCHED 并附上下文行供人工分类
  (引用前项数字/参数阈值/真不一致须人工判定, 脚本不掩盖).
"""
import glob, os, re, random, bisect

SEED = 4020
BASE = os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
NUM = re.compile(r"-?\d+\.\d+(?:[eE][-+]?\d+)?")
ANYNUM = re.compile(r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")

def frame():
    pairs = []
    for r in sorted(glob.glob(BASE + "/helper-*/[0-9]*_*/report.md")):
        d = os.path.dirname(r)
        m = re.match(r"(\d+)_", os.path.basename(d))
        if m and 3001 <= int(m.group(1)) <= 4015 and os.path.exists(os.path.join(d, "output.txt")):
            pairs.append((int(m.group(1)), d))
    # 同编号多目录时保留路径排序第一份, 避免重复入框
    seen, out = set(), []
    for n, d in sorted(pairs):
        if n not in seen:
            seen.add(n); out.append((n, d))
    return out

def report_numbers(text):
    """返回 {(value, decimals, is_pct): context_line}; Unicode负号U+2212先归一为ASCII - (否则负数被抽成正数误报)."""
    text = text.replace("\u2212", "-")
    found = {}
    for line in text.splitlines():
        for m in NUM.finditer(line):
            tok = m.group(0)
            if "e" in tok or "E" in tok:
                continue
            ip, dp = tok.lstrip("-").split(".")
            if len(dp) < 2 or int(ip) >= 1900:
                continue
            # 版本号/章节号样: 前后紧跟 .数字 (如 1.2.3)
            s, e = m.span()
            if (s > 0 and line[s-1] == ".") or (e < len(line) and line[e] == "." and e+1 < len(line) and line[e+1].isdigit()):
                continue
            is_pct = e < len(line) and line[e] == "%"
            key = (float(tok), len(dp), is_pct)
            found.setdefault(key, line.strip()[:160])
    return found

def output_numbers(text):
    vals = sorted({float(t) for t in ANYNUM.findall(text.replace("\u2212", "-"))})
    return vals

def hit(vals, x, d):
    tol = 0.5 * 10 ** (-d) + 1e-12
    i = bisect.bisect_left(vals, x - tol)
    return i < len(vals) and abs(vals[i] - x) <= tol

def derived_hit(vals, x, d):
    """x == a-b for some a,b in vals (容差同上)."""
    tol = 0.5 * 10 ** (-d) + 1e-12
    for a in vals:
        need = a - x
        i = bisect.bisect_left(vals, need - tol)
        if i < len(vals) and abs(vals[i] - need) <= tol:
            return (a, vals[i])
    return None

def main():
    fr = frame()
    print(f"FRAME n={len(fr)} range={fr[0][0]}..{fr[-1][0]} (3001<=编号<=4015, report+output配对, 同编号去重)")
    print(f"FRAME_4xxx={[n for n,_ in fr if n>=4000]}")
    rng = random.Random(SEED)
    sample = sorted(rng.sample(fr, 20))
    print(f"SEED={SEED} SAMPLE20={[n for n,_ in sample]}")
    tot = hit_n = der_n = unm_n = 0
    for n, d in sample:
        rep = open(os.path.join(d, "report.md"), encoding="utf-8", errors="replace").read()
        out = open(os.path.join(d, "output.txt"), encoding="utf-8", errors="replace").read()
        nums = report_numbers(rep)
        vals = output_numbers(out)
        hits, ders, unms = [], [], []
        for (x, dec, pct), ctx in sorted(nums.items()):
            cands = [x, x / 100.0] if pct else [x]
            if any(hit(vals, c, dec + (2 if pct and c == x / 100.0 else 0)) for c in cands):
                hits.append(x)
            else:
                dh = derived_hit(vals, x / 100.0 if pct else x, dec + (2 if pct else 0))
                if dh:
                    ders.append((x, pct, dh))
                else:
                    unms.append((x, dec, pct, ctx))
        tot += len(nums); hit_n += len(hits); der_n += len(ders); unm_n += len(unms)
        rel = os.path.relpath(d, BASE)
        print(f"\n[{n}] {rel} checked={len(nums)} hit={len(hits)} derived={len(ders)} unmatched={len(unms)}")
        for x, pct, (a, b) in ders:
            print(f"  DERIVED {x}{'%' if pct else ''} = {a} - {b}")
        for x, dec, pct, ctx in unms:
            print(f"  UNMATCHED {x}{'%' if pct else ''} | {ctx}")
    print(f"\nTOTAL reports=20 checked={tot} hit={hit_n} derived={der_n} unmatched={unm_n}")
    print(f"hit_rate={hit_n}/{tot}={hit_n/tot:.4f} hit+derived_rate={(hit_n+der_n)/tot:.4f}")
    print("formal_pass=0")

if __name__ == "__main__":
    main()
