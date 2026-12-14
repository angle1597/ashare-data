#!/usr/bin/env python3
"""2818 中盘83与合并247增量归因终版。
不重跑回测: 解析既有 results.json/report 并校验题面给定数, 做增量分解。
来源: 2772(合并/中盘/剩余) 2796(随机1000) 2741(选层置换p) 2811(嵌套校正caveat)。
单槽中位不可加总(同日竞争/占用/笔数变化), 对数差为诊断量非恒等分解。
不扫阈值、不换分半、不报过线, formal_pass=0。
"""
import hashlib, json, math, re
from pathlib import Path

H = Path.home() / "workspace"
SRC = {
 "2772": H/"helper2771_2775/2772_合并剔中盘/results.json",
 "2796": H/"helper2796_2800/2796_中盘随机对照1000/results.json",
 "2811": H/"helper2811_2815/2811_深主板多重校正/results.json",
 "2741report": H/"helper2746_2750/base/2741_中盘多重校正__report.md",
}
for k, p in SRC.items():
    print(f"SRC {k} {p} sha256={hashlib.sha256(p.read_bytes()).hexdigest()}")
r72 = json.loads(SRC["2772"].read_text())
r96 = json.loads(SRC["2796"].read_text())
r11 = json.loads(SRC["2811"].read_text())
t41 = SRC["2741report"].read_text()

def med(g): return g["costs"]["0.005"]["med"]
merged, mid, rem = r72["merged_all"], r72["mid_all"], r72["nonmid_all"]
rand = r96["rand1000"]
# 校验题面给定数
assert med(mid) == 2.583 and med(merged) == 3.7996 and med(rem) == 1.1328
assert rem["lines_pass"] == 1 and rem["cand"] == 164 and mid["cand"] == 83 and merged["cand"] == 247
assert rand["quantiles"]["q50"] == 0.9791 and rand["quantiles"]["q100"] == 2.3587
assert rand["p_value"] == 0.000999 and rand["ge"] == 0 and rand["lt"] == 1000
assert med(r96["mid_all"]) == med(mid)  # 2796复现与2772一致
m = re.search(r"标签置换max统计量校正p=(0\.0751)", t41); assert m, "2741 p not found"
p_sel = float(m.group(1))
print("ASSERT all given numbers OK; 2741 selection-permutation p =", p_sel)
print("2811 keys:", sorted(r11.keys()))

groups = {  # name: (cand, ntr_med, terminal_med, ev_mean or None)
 "merged247": (merged["cand"], merged["costs"]["0.005"]["ntr_med"], med(merged), merged["ev_mean"]),
 "mid83":     (mid["cand"],    mid["costs"]["0.005"]["ntr_med"],    med(mid),    mid["ev_mean"]),
 "rem164":    (rem["cand"],    rem["costs"]["0.005"]["ntr_med"],    med(rem),    rem["ev_mean"]),
 "rand1000":  (None,           rand["entries_n"],                   rand["quantiles"]["q50"], None),
}
print("\n== groups (cost 0.5%) ==")
for k,(n,ntr,t,ev) in groups.items():
    print(f"{k}: cand={n} ntr_med={ntr} term_med={t:.4f} ln={math.log(t):.4f} "
          f"ln_per_trade={math.log(t)/ntr:.5f} ev_mean={ev}")

print("\n== increment decomposition (log terminal diff / ratio / ev_mean diff / ln-per-trade diff) ==")
pairs = [("merged247","rem164"),("mid83","rand1000"),("mid83","rem164"),("merged247","mid83")]
out = {}
for a,b in pairs:
    la, lb = math.log(groups[a][2]), math.log(groups[b][2])
    eva, evb = groups[a][3], groups[b][3]
    evd = None if (eva is None or evb is None) else round(eva-evb,4)
    d = dict(log_diff=round(la-lb,4), ratio=round(groups[a][2]/groups[b][2],4),
             ev_mean_diff=evd,
             ln_per_trade_diff=round(la/groups[a][1]-lb/groups[b][1],5))
    out[f"{a}-{b}"] = d
    print(f"{a} - {b}: log_diff={d['log_diff']:.4f} ratio={d['ratio']:.4f} "
          f"ev_mean_diff={evd} ln_per_trade_diff={d['ln_per_trade_diff']:.5f}")

lm, lmid, lrem = (math.log(groups[k][2]) for k in ("merged247","mid83","rem164"))
print(f"\nrem ln / merged ln = {lrem:.4f}/{lm:.4f} = {lrem/lm:.4f}  (剔中盘后保留对数份额, 诊断量)")
print(f"merged-rem log share of merged ln = {(lm-lrem)/lm:.4f}")
# 事件层加总校验(用四舍五入后的ev_mean, 近似)
s_mid, s_rem = 83*mid["ev_mean"], 164*rem["ev_mean"]
print(f"event sum approx: mid83 {s_mid:.4f} + rem164 {s_rem:.4f} = {s_mid+s_rem:.4f}; "
      f"weighted mean {(s_mid+s_rem)/247:.4f} vs merged ev_mean {merged['ev_mean']}")
print(f"mid share of event sum = {s_mid/(s_mid+s_rem):.4f} from cand share {83/247:.4f}")
print(f"ev_mean ratio mid/rem = {mid['ev_mean']/rem['ev_mean']:.2f}x")
print(f"ntr_med merged/mid/rem/rand = 154/61/114/61 (frequency channel)")
print(f"rand1000: q95={rand['quantiles']['q95']} q99={rand['quantiles']['q99']} max={rand['quantiles']['q100']} "
      f"p={rand['p_value']} incr_vs_med={rand['incr_vs_rand1000med']}")
print("rand event-layer mean: 未核实 (2796只留路径终值分布, 无事件层)")
print("formal_pass=0  # 选层未校正: 2741 p=0.0751>0.05; 随机p未校正选层; 不报过线")
json.dump({"groups":{k:{"cand":v[0],"ntr_med":v[1],"term_med":v[2],"ev_mean":v[3]} for k,v in groups.items()},
           "pairs":out,"p_selection_2741":p_sel,"formal_pass":0},
          open(Path(__file__).parent/"results.json","w"), ensure_ascii=False, indent=2)
