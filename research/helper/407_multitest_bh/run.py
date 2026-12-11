#!/usr/bin/env python3
"""407 多重检验校正汇总。

口径冻结:
- 来源: 本地 ~/workspace/goals/goal-4/hidden_files/**/report.md 与 **/output.txt
  (只读提取已报告 p/t, 不重跑任何策略; 提取不到写未核实, 不编)。
- 主族 A: report.md 表格行中含「按周」或「对照组」的行内 p= 值 (P2 固定表的
  周t/对照组差t 两行), 同文件同行同 p 只计一次; t 取同行 p 之前最近的 t=。
- 全量族 B: output.txt 中全部 p= 值 (含诊断臂/事后臂/重复臂, 试验数上界近似)。
- 每报告最小族 C: 每份 report.md 全部表格行 p 的最小值 (选择后口径, 族大小下界)。
- p 的舍入处理: 报告 p 按其小数位保守上界 p_use = p + 0.5*10^-decimals
  (p=0.0000 -> 0.00005); p<0.05 类不等式不计入数值族, 只计数。
- 校正: Bonferroni (任意相依), Benjamini-Hochberg FDR q, Benjamini-Yekutieli
  (任意相依 FDR, 谐波因子) 三者, alpha=0.05。
- 真实试验数 > 提取数 (参数搜索/未报告臂/同题多轮未全计), 故校正后仍偏乐观。
"""
import glob, hashlib, os, re
import numpy as np

ROOT = os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
P_PAT = re.compile(r"\bp\s*=\s*([0-9]*\.?[0-9]+(?:[eE][-+]?\d+)?)")
P_LT = re.compile(r"\bp\s*<\s*(0\.[0-9]+)")
T_PAT = re.compile(r"\bt\s*=\s*([-+]?[0-9]*\.?[0-9]+)")

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()

def p_use(tok):
    v = float(tok)
    if "e" in tok or "E" in tok:
        return v
    dec = len(tok.split(".")[1]) if "." in tok else 0
    return min(1.0, v + 0.5 * 10 ** (-dec)) if v == 0 else v

def bh_q(p):
    p = np.asarray(p, float); m = len(p); o = np.argsort(p)
    q = p[o] * m / (np.arange(m) + 1)
    q = np.minimum.accumulate(q[::-1])[::-1]
    out = np.empty(m); out[o] = np.minimum(q, 1.0); return out

def summarize(name, recs):
    """recs: list of (p_use, p_raw_tok, t_or_nan, source_rel)"""
    p = np.array([r[0] for r in recs]); m = len(p)
    q = bh_q(p); harm = np.sum(1.0 / np.arange(1, m + 1)); qby = np.minimum(q * harm, 1.0)
    bonf = np.minimum(p * m, 1.0)
    print(f"\n== 族{name}: m={m} ==")
    print(f"raw p<0.05: {(p<0.05).sum()}  p<0.01: {(p<0.01).sum()}  p<0.001: {(p<0.001).sum()}")
    print(f"Bonferroni alpha/m={0.05/m:.3e}  存活(p_adj<0.05): {(bonf<0.05).sum()}")
    print(f"BH q<0.05 存活: {(q<0.05).sum()}   BY q<0.05 存活: {(qby<0.05).sum()}  (谐波因子={harm:.3f})")
    print(f"期望假阳性(raw alpha=0.05, 全零假设): {0.05*m:.1f} 个; 观测 raw 显著 {(p<0.05).sum()} 个")
    order = np.argsort(p)
    print("-- 最小 25 个 p (p_use/p_raw/t/来源) --")
    for i in order[:25]:
        pu, tok, t, src = recs[i]
        print(f"p_use={pu:.3e} p_raw={tok} q_BH={q[i]:.3e} q_BY={qby[i]:.3e} "
              f"p_Bonf={bonf[i]:.3e} t={t if t==t else '未核实'} src={src}")
    # BH 存活中 t 的方向/量级分布 (有 t 者)
    surv = [recs[i] for i in range(m) if q[i] < 0.05 and recs[i][2] == recs[i][2]]
    if surv:
        ts = np.array([r[2] for r in surv])
        print(f"BH存活且有t: n={len(surv)} t>0占比={(ts>0).mean():.3f} |t|中位={np.median(np.abs(ts)):.2f}")
    return m, int((p<0.05).sum()), int((bonf<0.05).sum()), int((q<0.05).sum()), int((qby<0.05).sum())

def main():
    reports = sorted(glob.glob(ROOT + "/**/report.md", recursive=True))
    outputs = sorted(glob.glob(ROOT + "/**/output.txt", recursive=True))
    print(f"漏斗: report.md={len(reports)} output.txt={len(outputs)}")
    # 语料指纹: 文件清单+大小的哈希 (内容逐文件哈希太慢且清单可复核)
    h = hashlib.sha256()
    for f in reports + outputs:
        h.update(f"{os.path.relpath(f, ROOT)}:{os.path.getsize(f)}\n".encode())
    print(f"语料清单sha256(路径:字节数)={h.hexdigest()}")
    for f in [os.path.expanduser("~/workspace/18w-work/data/cache_full5_v2.npz"),
              os.path.expanduser("~/workspace/18w-work/bs_aligned_v2.npz")]:
        print(f"数据sha256 {f}={sha(f)}")

    famA, famC, lt_count, rep_with_p = [], [], 0, 0
    for f in reports:
        rel = os.path.relpath(f, ROOT)
        seen, allp = set(), []
        for line in open(f, errors="ignore"):
            lt_count += len(P_LT.findall(line))
            if "|" not in line:
                continue
            for mo in P_PAT.finditer(line):
                tok = mo.group(1); v = float(tok)
                if v > 1: continue
                ts = T_PAT.findall(line[:mo.start()])
                t = float(ts[-1]) if ts else float("nan")
                allp.append((p_use(tok), tok, t, rel))
                if ("按周" in line or "对照组" in line):
                    key = (line.strip()[:80], tok)
                    if key not in seen:
                        seen.add(key); famA.append((p_use(tok), tok, t, rel))
        if allp:
            rep_with_p += 1
            famC.append(min(allp, key=lambda r: r[0]))
    print(f"report含表格p的份数={rep_with_p}/{len(reports)}; p<不等式出现次数={lt_count}(未计入数值族)")

    famB, out_with_p = [], 0
    for f in outputs:
        rel = os.path.relpath(f, ROOT); got = 0
        for line in open(f, errors="ignore"):
            for mo in P_PAT.finditer(line):
                tok = mo.group(1); v = float(tok)
                if v > 1: continue
                ts = T_PAT.findall(line[:mo.start()])
                t = float(ts[-1]) if ts else float("nan")
                famB.append((p_use(tok), tok, t, rel)); got += 1
        out_with_p += got > 0
    print(f"output含p的份数={out_with_p}/{len(outputs)}")

    res = {}
    res["A主族(report周t/对照组行)"] = summarize("A主族(report周t/对照组行)", famA)
    res["B全量族(output全部p)"] = summarize("B全量族(output全部p)", famB)
    res["C每报告最小p"] = summarize("C每报告最小p", famC)

    # 敏感性: 真实试验数若为提取数 k 倍, Bonferroni 门槛与 BH 近似 (p 不变, m 放大)
    print("\n== 试验数放大敏感性 (主族A, 假设未报告试验全为零假设且p不小于已报告最小值) ==")
    pA = np.array([r[0] for r in famA])
    for k in [1, 2, 5, 10, 50]:
        m = len(pA) * k
        bonf_surv = int((pA * m < 0.05).sum())
        # BH: 补 (k-1)m0 个 p=1 再算 q
        p_ext = np.concatenate([pA, np.ones(m - len(pA))])
        q_ext = bh_q(p_ext)[:len(pA)]
        print(f"k={k} m={m} Bonferroni存活={bonf_surv} BH存活={int((q_ext<0.05).sum())}")
    print("\n汇总表 m/raw<.05/Bonf存活/BH存活/BY存活:")
    for k, v in res.items():
        print(k, v)
    print("注: 同一策略多臂/多轮的p高度相依且重复计数; 诊断/事后臂混在B族; "
          "未报告的参数搜索未计入m, 真实校正只会更严。提取不到t处写未核实。")

if __name__ == "__main__":
    main()
