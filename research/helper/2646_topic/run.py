"""2646 冷门源2024队列熄火量级拆解(只诊断, 正式过线=0): 2641示
全正层熄火跨队列但爆发量级集中源2024队列(爆发可观测权重奇0.7485/
偶0.5829, 奇19槽爆发+0.3893再下一年2026残-0.0380比-0.0976正3/19;
偶15槽+0.1685/-0.0013比-0.0080正0/15); 本项只拆该队列正槽构成与
再下一年贡献集中度奇偶, 判量级单槽还是普遍, 只诊断不立规则. 同冷门
池随机袖/奇偶分半(代码末位, 不换)/30种子/税后@0.5%/T+1次日开盘入
持10日收盘出, 2641引擎原样重跑, 先assert复现2641源2024队列权重
奇0.7485/偶0.5829与比奇-0.0976/偶-0.0080及2636全层比, 再深化.
明示: 正槽由爆发年2025全样本贡献事后选出, 再下一年2026残年(219日)
贡献是同一样本内时点后验分解, 非事前可选组合/非样本外/非独立证据;
本队列为2641同一批槽的子集再切分, 非新增样本; 再下一年贡献=0只
表示该年未被池持有/不在归因并集, 不等于股价收益为零(未核实).
口径事前写定: 对象=源2024队列全部正槽(奇19/偶15, distinct同数待
核), 构成记源非正层分母与正槽占比(2641原样)、全局rank带(1-5/
6-10/11-20/21+)槽数与爆发份额、源年贡献合计/均值/中位/最小、
爆发贡献合计/均值/中位/p10/p90/最大/最小、与其它源队列同代码
重现槽数. 集中度事前写定: 爆发按槽降序top1/3/5/10合计与占队列
爆发份额+HHI/有效槽数; 再下一年记毛正/毛负/绝对额合计, 按绝对值
降序top1/3/5绝对额份额, 最负槽占毛负份额, 正/零/负/活跃数与率,
正槽爆发份额. 剔除账面(非重跑反事实): 逐档剔爆发top1/3/5/10后
剩余队列n/爆发/占全层爆发可观测权重/再下一年/比/正率/零率/判读,
及剔最负槽后同读数, 及剔爆发top档后全层(全正层可观测)比/正率.
判读事前写定(沿2621/2626/2631/2636/2641自然界不扫): 爆发量级
少数槽集中=top5爆发份额>=0.5, 分散=top5份额<0.25, 余中等;
单槽主导=队列熄火且(剔爆发top1后判读不再熄火 或 剔最负槽后比
>0.25)——即量级/判读由一槽决定; 普遍熄火=剔爆发top1/3/5/10四档
与剔最负槽后仍全熄火(比<=0.25且正率<=0.5)且队列零率>=0.5;
余=混合. 每半两读数并报(爆发集中度档+熄火普遍性), 总判两半同
普遍才报普遍熄火, 同单槽主导才报单槽主导, 否则混合/不一致逐半
明示; 爆发集中与熄火普遍可并存, 不混同. 不换分半、不扫阈值、
不挑槽/档(四档全报)、不立新规则; 只诊断不判五线不报过线候选,
formal_pass=0; 0.25%/1%成本下本矩阵/滚动样本外/执行/真实滑点
未核实. 需pyarrow.
"""
import hashlib, itertools, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1 = f"{W}/data/cache_full5_v2.npz"; F2 = f"{W}/bs_aligned_v2.npz"
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s, flush=True)

for f, exp in ((F1, "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"),
               (F2, "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf")):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
    log(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}")
    assert h.hexdigest() == exp, "SHA mismatch STOP"

d = np.load(F1, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(F2, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
parity = np.array([int(s[-1]) % 2 for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad; LU = valid & (R >= 0.095)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0025, 0.005, 0.01); CI = 1
UNIV = [("odd", 1), ("even", 0)]
ND = e0 - s0 + 1
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={ND}")
log("PARAMS_DET_COLD Hd=10d K=8 price_RAW>=3 amt_pct<=0.2 r20_pct>0.6 off60_pct<=0.2 gate=MA20above nhist>=120 (基线原样不扰动)")
log("DIV daily_bs preclose=除息/除权参考价; div=prevclose_raw-preclose*J(J=面板ratio跳变,送转倍数); y=div/prevclose_raw; 事件y>0.0005; 现金闲置至离场; 主报税前附20%红利税敏感性")
log("NOTE 2626只诊断: 先assert复现2621池化top5_sum奇+0.3011偶+0.2249及top5/top10毛正份额奇0.5625/0.7797偶0.5232/0.6638, 再拆top5/top10正槽再下一年(源+2)贡献奇偶; 源2025槽再下一年2027不可观测记NA剔分母不记0, 源2024槽再下一年2026残年明示; 判读事前写定(熄火合计比<=0.25且正率<=0.5; 延续>=0.5且正率>0.5; 余混合), 两档全报不挑档; 事后选槽只作时点后验分解非事前规则; 不换分半不扫阈值不立规则, formal_pass=0")
log("NOTE 2636只诊断: 先assert复现2626 top四格比(top5奇-0.0906偶-0.0527, top10奇-0.0654偶-0.1082)+2631非top四格比(非top5奇-0.0400偶-0.0381, 非top10奇-0.0853偶+0.0529)+2631全正层比奇-0.0693偶-0.0453, 再把top与非top合并全正层(奇33槽偶41槽)报再下一年(源+2)合计比奇偶/熄火强度(衰减=1-比, 距0.25/0.5界差, 逐槽比中位, 零率)/正槽占比三口径(爆发正槽占源非正层槽比, 再下一年正率及正占活跃比, top/非top构成与加权贡献), 两套划分(top5+非top5/top10+非top10)全报; 源2025槽再下一年2027不可观测记NA剔分母不记0, 源2024槽再下一年2026残年明示; 判读事前写定(熄火合计比<=0.25且正率<=0.5; 延续>=0.5且正率>0.5; 余混合; 两半同熄火才报全层熄火), 强度只描述不新设分档; 事后选槽只作时点后验分解非事前规则, 全层为同一批槽合并非独立证据; 不换分半不扫阈值不立规则, formal_pass=0")
log("NOTE 2646只诊断: 先assert复现2641源2024队列权重奇0.7485偶0.5829比奇-0.0976偶-0.0080(+2636全层比奇-0.0693偶-0.0453), 再拆该队列正槽(奇19偶15,爆发2025再下一年2026残)构成(rank带/源贡献/爆发分布/跨队列重现)与再下一年贡献集中度(爆发top1/3/5/10份额+HHI, 毛正/毛负/绝对额top份额, 剔top档与剔最负槽后量级)奇偶, 判量级单槽还是普遍; 判读事前写定(爆发少数槽集中top5份额>=0.5分散<0.25余中等; 单槽主导=剔爆发top1不再熄火或剔最负槽比>0.25; 普遍熄火=剔top1/3/5/10与剔最负槽仍全熄火且零率>=0.5; 余混合); 事后选槽只作时点后验分解非事前规则, 同一批槽子集非独立证据; 不换分半不扫阈值不挑槽不立规则, formal_pass=0")
log("NOTE 2641只诊断: 先assert复现2636全层比奇-0.0693偶-0.0453(+2626/2631四格比), 再按源年队列2021-2025逐队列拆全正层(奇33槽偶41槽)再下一年(源+2)比奇偶/正率/爆发权重/加权贡献+逐一剔队列LOCO+权重与贡献HHI, 判熄火跨队列还是单队列主导; 源2025队列再下一年2027不可观测记NA剔分母不记0, 源2024队列再下一年2026残年明示; 判读事前写定(队列熄火比<=0.25且正率<=0.5, 延续>=0.5且正率>0.5, 余混合; 强跨队列=可观测队列全熄火且LOCO全熄火, 跨队列多数=熄火队列>半数且LOCO全熄火, 单队列主导=全层熄火但某LOCO不再熄火, 余混合); 事后选槽只作时点后验分解非事前规则, 逐队列为同一批槽再切分非独立证据; 不换分半不扫阈值不挑队列不立规则, formal_pass=0")
log("NOTE 2631只诊断: 先assert复现2626四格再下一年合计比(top5奇-0.0906偶-0.0527, top10奇-0.0654偶-0.1082)及2621池化top, 再拆非top正槽互补集(非top5=rank6起/非top10=rank11起, 两档全报)再下一年(源+2)贡献奇偶, 判熄火top特有还是正槽普遍; 源2025槽再下一年2027不可观测记NA剔分母不记0, 源2024槽再下一年2026残年明示; 判读事前写定(熄火合计比<=0.25且正率<=0.5; 延续>=0.5且正率>0.5; 余混合; 两半两档同熄火=普遍, 同延续=top特有, 余混合); 事后选槽只作时点后验分解非事前规则; 不换分半不扫阈值不立规则, formal_pass=0")
log("NOTE 2621只诊断: 先assert复现2616源年非正池化奇258槽次年+0.3687正33活跃75再进7偶242槽+0.3120正41活跃63再进4, 再拆该层逐年/奇偶次年贡献集中度(逐队列净/毛正份额+top1/3/5/10正槽份额+HHI/有效数+剔top账面净+逐代码聚合); 判读事前写定(高度集中:最大队列毛正份额>=0.5或top5正槽份额>=0.5; 分散:两者<0.25; 余中等/混合), 2025队列次年2026残年明示并附剔残年; 事后划分只作时点后验分解非事前规则; 不换分半不扫阈值不立规则, formal_pass=0")
log("NOTE 2616基线只诊断: 先assert复现2611池化ratio奇+0.0028偶-0.0603正槽各2/25, 再同源年非top5活跃股次年贡献对照(主对照全非top5活跃, 次分层源年正/非正与rank6-20只描述); 主判据事前写定(池普遍:对照活跃率<=0.5且正率<=0.5且合计比<=0.25; top5特有:活跃率>0.5且正率>0.5且合计比>=0.5; 余混合), 2025队列次年2026残年明示并附剔残年; 事后划分只作时点后验分解非事前规则; 不换分半不扫阈值, formal_pass=0")
log("NOTE 2611基线只诊断: 先assert复现2606轮换重合奇7/30偶5/30 distinct奇28/30偶30/30, 再逐年top5(源年2021-2025,25槽/半)次年池贡献; 主判据事前写定(延续:池化次年/源年合计比>=0.5且正槽>=13/25; 熄火:合计比<=0.25且正槽<=12/25; 余混合), 2025队列次年2026残年明示并附剔残年读数; 逐年top5事后选出只作时点后验分解非事前规则; 不换分半不扫阈值, formal_pass=0")
log("NOTE 2606基线只诊断: 先assert复现2601 fixed_share_pos逐年奇0.1007/0.2215/0/0.1420/0.3147/0.2003 偶0/0.1331/0/0.1942/0.1320/0.3966, 再固定top5逐股x逐年矩阵+活跃年/年代HHI+逐年top5重合与轮换指标; 主判据事前写定(持续:重合率>=0.5且distinct<=15; 轮换:重合率<=0.25且distinct>=24; 余混合), 固定组含未来信息只作时点分解非独立证据; 不换分半不扫阈值, formal_pass=0")
log("NOTE 2601基线只诊断: 先assert复现2596全样本top5 share_net奇0.5819/偶0.4716, 再逐年(2021-2026残年标注)拆池top5占比奇偶; 主判据=段池化share_pos 2024-26减2021-23奇偶同向, share_net次判据, 2024-25附报; 逐年净对数<=0时share_net=NA; 不换分半不扫阈值不挑年, formal_pass=0")
log("NOTE 2596只诊断: 池本身=同池随机袖30种子期望贡献排序剔top1/top2/top5, 期望对数+逐种子两读法同报; 2592段保留作基线对照. 2592只诊断: 2587引擎原样+奇偶全样本个股归因剔top1/top2/top5复核, 基线assert后拆det对同池随机期望; 剔除=归因账面扣除excess非重跑反事实; 不换分半不扫阈值不挑剔除档, 不判五线不报过线候选, 正式过线=0; 执行/真实滑点/滚动样本外未核实")
log("NOTE 2581基线只诊断: 2574引擎原样, 基线assert(det/同池随机袖终值奇1.9249/1.9079 偶2.3037/2.0872)后逐年拆冷门det对同池随机增量奇偶; 不换分半不扫阈值, 不判五线不报过线候选, 正式过线=0; 执行/真实滑点/滚动样本外未核实")

def pmask(par):
    return np.ones(N, bool) if par is None else (parity == par)

def eqw_mret(par):
    m = main & pmask(par)[None, :] & traded & ~bad
    return np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
mret_g_mask = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mr_g = np.array([Rc[t, mret_g_mask[t]].mean() if mret_g_mask[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mr_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
EQW = {}
for uname, par in UNIV:
    mr = eqw_mret(par); ec = np.cumprod(1+mr[s0:e0+1])
    ext = np.concatenate([[1.0], ec])
    EQW[uname] = dict(mret=mr, curve=ec, terminal=float(ec[-1]),
                      mdd=float((ext/np.maximum.accumulate(ext)-1).min()))
    log(f"EQW {uname} terminal={ec[-1]:.4f} mdd={EQW[uname]['mdd']:.4f}")

Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
def make_elig_base(price):
    return (traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60)
            & main & (~ISST) & np.isfinite(RAW) & (RAW >= price) & (amt_raw > 0))
def pct_within(x, elig_):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig_[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
P = np.cumprod(1+Rc, axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    open_gap = np.full_like(C, np.nan); open_gap[1:] = O[1:]/Cf[:-1]-1
tradable_entry = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gap) & (open_gap < 0.095)

def cands_by_entry(mask_):
    cands = [None]*T
    for t in range(1, T):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask_[s] & tradable_entry[t])[0]
        if len(idx): cands[t] = idx
    return cands

def run_cold_det(cands_, a, b, K=8, Hd=10, div_factor=0.0):  # 2587: 附带记录逐槽逐日价值/持仓(不改逻辑)
    nc = len(COSTS)
    cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
    enday = [-1]*K; div_acc = [np.zeros(nc) for _ in range(K)]; div_ev = [0]*K
    eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0; ntr_div = 0; div_frac_sum = 0.0
    slot_fac = [[] for _ in range(K)]
    slot_val = np.zeros((b-a+1, K)); slot_stock = np.full((b-a+1, K), -1, int)
    slot_entry = np.full((b-a+1, K), -1, int); entries_rec = []; exits_rec = []
    cap_entry = [0.0]*K
    for t in range(a, b+1):
        entered_today = [-1]*K; exited_today = [-1]*K
        if t < b and cands_[t] is not None:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [int(i) for i in cands_[t] if int(i) not in held]
                if cl:
                    cl.sort(key=lambda i: (amt_raw[t-1, i], syms[i]))
                    for j, i in zip(free, cl):
                        hold[j] = i; exd[j] = t+Hd; nent += 1; enday[j] = t
                        div_acc[j] = np.zeros(nc); div_ev[j] = 0
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
                        entered_today[j] = i; cap_entry[j] = float(cap[j][CI])
                        entries_rec.append(dict(t=int(t), i=int(i), slot=int(j), cap_entry=float(cap[j][CI])))
        for j in range(K):
            i = hold[j]
            if i >= 0 and t > enday[j] and YDIV[t, i] > 0:
                div_acc[j] = div_acc[j] + cap[j]*(div_factor*YDIV[t, i]*P[t-1, i]/ent_adj[j])
                div_ev[j] += 1
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == b):
                r = P[t, i]/ent_adj[j]-1
                if div_ev[j] > 0:
                    ntr_div += 1; div_frac_sum += float(div_acc[j][CI]/cap[j][CI]) if cap[j][CI] else 0.0
                slot_fac[j].append(float((1+r-COSTS[CI]) + (div_acc[j][CI]/cap[j][CI] if cap[j][CI] else 0.0)))
                cap[j] = cap[j]*(1+r-np.array(COSTS)) + div_acc[j]
                exits_rec.append(dict(entry_t=int(enday[j]), exit_t=int(t), i=int(i), slot=int(j),
                    cap_entry=float(cap_entry[j]),
                    factor=float((1+r-COSTS[CI]) + (div_acc[j][CI]/cap_entry[j] if cap_entry[j] else 0.0)),
                    div_ev=int(div_ev[j])))
                exited_today[j] = i
                ntr += 1; hold[j] = -1; div_acc[j] = np.zeros(nc); div_ev[j] = 0
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j] + div_acc[j]
        eq[t-a] = v.sum(0)
        for j in range(K):
            slot_val[t-a, j] = v[j][CI]
            act = entered_today[j] if entered_today[j] >= 0 else (exited_today[j] if exited_today[j] >= 0 else hold[j])
            slot_stock[t-a, j] = act
            slot_entry[t-a, j] = enday[j] if act >= 0 else -1
    open_fac = [float(P[b, hold[j]]/ent_adj[j] + (div_acc[j][CI]/cap[j][CI] if cap[j][CI] else 0.0)) if hold[j] >= 0 else 1.0 for j in range(K)]
    return eq, dict(ntr=ntr, nent=nent, ntr_div=ntr_div, div_frac_sum=div_frac_sum,
                    slot_fac=slot_fac, open_fac=open_fac, slot_val=slot_val,
                    slot_stock=slot_stock, slot_entry=slot_entry,
                    entries=entries_rec, exits=exits_rec,
                    open_hold=[int(h) for h in hold], open_entry=[int(x) for x in enday])

def run_cold_random(cands_, a, b, seed, K=8, Hd=10, div_factor=0.8, record=False):
    """随机冷门袖@0.5%单档: 同门同槽同持仓期, 候选均匀无放回抽填空槽(2534 elig随机/2546同池随机同分布)."""
    cost = COSTS[CI]
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
    enday = [-1]*K; div_acc = [0.0]*K
    eq = np.zeros(b-a+1); ntr = 0
    slot_val = np.zeros((b-a+1, K)); slot_stock = np.full((b-a+1, K), -1, int)
    slot_entry = np.full((b-a+1, K), -1, int); entries_rec = []; exits_rec = []
    cap_entry = [0.0]*K
    for t in range(a, b+1):
        entered_today = [-1]*K; exited_today = [-1]*K
        if t < b and cands_[t] is not None:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [int(i) for i in cands_[t] if int(i) not in held]
                if cl:
                    rng = np.random.default_rng((seed, t))
                    pick = rng.choice(cl, size=min(len(free), len(cl)), replace=False)
                    for j, i in zip(free, pick):
                        i = int(i); hold[j] = i; exd[j] = t+Hd; enday[j] = t
                        div_acc[j] = 0.0
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
                        entered_today[j] = i; cap_entry[j] = float(cap[j])
                        entries_rec.append(dict(t=int(t), i=int(i), slot=int(j), cap_entry=float(cap[j])))
        for j in range(K):
            i = hold[j]
            if i >= 0 and t > enday[j] and YDIV[t, i] > 0:
                div_acc[j] += cap[j]*(div_factor*YDIV[t, i]*P[t-1, i]/ent_adj[j])
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == b):
                r = P[t, i]/ent_adj[j]-1
                exits_rec.append(dict(entry_t=int(enday[j]), exit_t=int(t), i=int(i), slot=int(j),
                    cap_entry=float(cap_entry[j]),
                    factor=float((1+r-cost) + (div_acc[j]/cap_entry[j] if cap_entry[j] else 0.0))))
                exited_today[j] = i
                cap[j] = cap[j]*(1+r-cost) + div_acc[j]
                ntr += 1; hold[j] = -1; div_acc[j] = 0.0
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j] + div_acc[j]
        eq[t-a] = v.sum()
        if record:
            for j in range(K):
                slot_val[t-a, j] = v[j]
                act = entered_today[j] if entered_today[j] >= 0 else (exited_today[j] if exited_today[j] >= 0 else hold[j])
                slot_stock[t-a, j] = act
                slot_entry[t-a, j] = enday[j] if act >= 0 else -1
    if record:
        return eq, ntr, dict(slot_val=slot_val, slot_stock=slot_stock, slot_entry=slot_entry,
                             entries=entries_rec, exits=exits_rec,
                             open_hold=[int(h) for h in hold], open_entry=[int(x) for x in enday])
    return eq, ntr


H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)

def exit_defer(en, i, x):
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_f(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000 // (p*100))*100
    return sh*p/10000 if sh > 0 else 0.0

def w4_signals(par=None, band=(0.96, 0.97)):
    sig = {}; pm = pmask(par)
    for en in range(s0, e0):
        t = en-1
        cand = np.where(LU[t] & ~LU[t-1] & main & valid[t] & ~ISST[t] & (Cf[t] >= 3)
                        & np.isfinite(rp60[t]) & (rp60[t] <= 0.5) & pm)[0]
        if len(cand) == 0: continue
        op = O[en, cand]/Cf[t, cand]
        keep = cand[(op >= band[0]) & (op <= band[1])]
        if len(keep): sig[en] = keep
    return sig

def run_w4_segment(sig, a, b, cost=0.005, seeds=range(30), div_factor=0.0):
    ens = sorted(en for en in sig if a <= en < b); runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd); tl, free = [], a
        for en in ens:
            if en < free: continue
            idx = sig[en][np.isfinite(O[en, sig[en]])]
            if len(idx) == 0: continue
            i = int(idx[rng.integers(len(idx))]); x = exit_defer(en, i, en+1)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        taken, free2 = [], a
        for en, x, i in tl:
            if en < free2: continue
            f = lot_f(O[en, i])
            if f <= 0: continue
            ent_adj_w = P[en-1, i]*O[en, i]/Cf[en-1, i]
            div_cum = {}
            if div_factor:
                acc = 0.0
                for tt in range(en+1, min(x, b)+1):
                    if YDIV[tt, i] > 0:
                        acc += div_factor*YDIV[tt, i]*P[tt-1, i]/ent_adj_w
                    div_cum[tt] = acc
            taken.append(dict(en=en, ex=x, i=i, f=f,
                              r=(C[x, i]/O[en, i]-1) if x <= b else (Cf[b, i]/O[en, i]-1),
                              realized=bool(x <= b), cost=cost, yr=int(yrs[en]),
                              div_frac=(div_cum.get(min(x, b), 0.0) if div_factor else 0.0),
                              div_cum=div_cum,
                              div_ev=int(sum(1 for tt in range(en+1, min(x, b)+1) if YDIV[tt, i] > 0))))
            free2 = x+1
        eq = np.ones(b-a+1); cap = 1.0; ti = 0
        tr = sorted(taken, key=lambda z: z["en"]); cur = None
        for tt in range(a, b+1):
            while ti < len(tr) and tr[ti]["en"] == tt:
                cur = (tr[ti], cap); ti += 1
            if cur is not None:
                z, base = cur
                if tt < min(z["ex"], b+1) and tt < b or (tt == b and not z["realized"]):
                    eq[tt-a] = base*(1-z["f"]+z["f"]*Cf[tt, z["i"]]/O[z["en"], z["i"]]
                                     + z["f"]*z["div_cum"].get(tt, 0.0))
                elif tt == z["ex"] and z["realized"]:
                    cap = base*(1+z["f"]*(z["r"]-z["cost"]+z["div_frac"])); eq[tt-a] = cap; cur = None
                else:
                    eq[tt-a] = cap
            else:
                eq[tt-a] = cap
        runs.append(dict(seed=sd, terminal=float(eq[-1]), trades=taken, curve=eq))
    return runs

dts = days[s0:e0+1]
def wk_groups_for(a, b):
    dd = days[a:b+1]
    iso = pd.Series(pd.to_datetime(dd)).dt.isocalendar()
    wk = iso.year.astype(str) + "-" + iso.week.astype(str).str.zfill(2)
    return list(wk.groupby(wk, sort=False).indices.values())
GROUPS = wk_groups_for(s0, e0)
def weekly_curves(curves, groups=GROUPS):
    curves = np.atleast_2d(curves)
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in groups]
                     for k in range(len(curves))])
def daily_ret(curves):
    curves = np.atleast_2d(curves)
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return ext[:, 1:]/ext[:, :-1]-1
def seg_year_curve(cur):
    segs, yrs_out = [], []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        segs.append(float(np.median(cur[:, idx[-1]]/base)))
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        yrs_out.append(float(np.median(cur[:, idx[-1]]/base)))
    return segs, yrs_out
def wk_t(x):
    x = np.asarray(x, float)
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if x.std(ddof=1) > 0 else float("nan")

EXP_MERGE_MED = {"odd": 2.1381, "even": 2.0583}
EXP_DET_COLD05 = {"odd": 1.8854, "even": 2.2684}
EXP_EQW = {"odd": 1.3569, "even": 1.3691}

# ---- 除息识别: daily_bs preclose 参考价 ----
F3 = f"{W}/data/daily_bs.parquet"
h = hashlib.sha256()
with open(F3, "rb") as fh:
    for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
log(f"INPUT {F3} sha256={h.hexdigest()} bytes={os.path.getsize(F3)}")
assert h.hexdigest() == "4d6797284bb9cd15b0b4044c6f996a88a2e5af87bc4ee23774bc174cb2cc2fbc", "SHA mismatch STOP"
try:
    import pyarrow.parquet as pq
except ImportError:
    raise SystemExit("需要 pyarrow 读 daily_bs.parquet: python3 -m venv --system-site-packages /tmp/v2564 && "
                     "/tmp/v2564/bin/pip install -q pyarrow==16.1.0 && /tmp/v2564/bin/python run.py")
df = pq.read_table(F3, columns=["date", "code", "preclose", "close"]).to_pandas()
dayidx = {x: i for i, x in enumerate(days)}; symidx = {s: i for i, s in enumerate(syms)}
ti = df["date"].astype(str).str[:10].map(dayidx); ii = df["code"].str.replace(".", "", regex=False).map(symidx)
ok = ti.notna() & ii.notna()
PRE = np.full((T, N), np.nan); CL = np.full((T, N), np.nan)
PRE[ti[ok].astype(int), ii[ok].astype(int)] = df.loc[ok, "preclose"].astype(float)
CL[ti[ok].astype(int), ii[ok].astype(int)] = df.loc[ok, "close"].astype(float)
log(f"DIV_ALIGN parquet_rows={len(df)} matched_panel={int(ok.sum())} PRE_finite={int(np.isfinite(PRE).sum())} "
    f"RAW_finite={int(np.isfinite(RAW).sum())}")
ratio = np.where(np.isfinite(C) & np.isfinite(RAW) & (RAW > 0), C/np.where(RAW > 0, RAW, np.nan), np.nan)
prev_raw = pd.DataFrame(CL).ffill().shift(1).values
prev_ratio = pd.DataFrame(ratio).ffill().shift(1).values
with np.errstate(invalid="ignore", divide="ignore"):
    Jm = np.where(np.isfinite(ratio) & np.isfinite(prev_ratio) & (prev_ratio > 0), ratio/prev_ratio, 1.0)
    DIV = prev_raw - PRE*Jm
    Yall = DIV/prev_raw
    GAP = PRE/prev_raw - 1
YDIV = np.where(np.isfinite(Yall) & (Yall > 0.0005), Yall, 0.0)
win = np.zeros(T, bool); win[s0:e0+1] = True
sel = win[:, None] & main[None, :] & np.isfinite(GAP)
ev = sel & (Yall > 0.0005); cash = ev & (Jm <= 1.001); split_ev = ev & (Jm > 1.001)
neg = sel & (Yall < -0.0005)
log(f"DIV_FUNNEL window_main_stockdays_with_preclose={int(sel.sum())} events_y_gt_0.0005={int(ev.sum())} "
    f"cash_only={int(cash.sum())} split_plus_cash={int(split_ev.sum())} neg_y_lt_-0.0005={int(neg.sum())} "
    f"payer_stocks={int((ev.sum(0) > 0).sum())} of main={int(main.sum())}")
for th in (0.0001, 0.001):
    log(f"DIV_THRESH_SENS y>{th} events={int((sel & (Yall > th)).sum())} (只报计数, 不挑阈值)")
for nm, mk in (("cash", cash), ("split_cash", split_ev), ("all", ev)):
    y = Yall[mk]
    log(f"DIV_YIELD {nm} n={len(y)} mean={y.mean():.4f} quantiles=" +
        ",".join(f"{q}:{np.quantile(y, q):.4f}" for q in (0, .1, .25, .5, .75, .9, .99, 1)))
div_cash = DIV[cash]
log(f"DIV_AMOUNT cash_only div_per_share quantiles=" +
    ",".join(f"{q}:{np.quantile(div_cash, q):.4f}" for q in (0, .25, .5, .75, .99, 1)) +
    f" frac_multiple_0.01={np.mean(np.abs(div_cash*100-np.round(div_cash*100)) < 0.01):.4f}")
# 验证: 除息日收盘RAW/面板收益(含市场) vs -y; 加回y后应近0
Rraw = np.full_like(C, np.nan); Rraw[1:] = Cf[1:]/Cf[:-1]-1
mon = np.array([int(x[5:7]) for x in days])
jj = sel & np.isin(mon, [6, 7])[:, None] & ~ev & np.isfinite(Rraw)
log(f"DIV_VALIDATE cash_exdiv_close_ret mean={np.nanmean(Rraw[cash]):.4f} median={np.nanmedian(Rraw[cash]):.4f} "
    f"mean_y={Yall[cash].mean():.4f} ret_plus_y_mean={np.nanmean(Rraw[cash]+Yall[cash]):.4f} "
    f"split_cash ret_mean={np.nanmean(Rraw[split_ev]):.4f} ret_plus_y_mean={np.nanmean(Rraw[split_ev]+Yall[split_ev]):.4f} "
    f"JunJul_nonevent_ret_mean={np.nanmean(Rraw[jj]):.4f} n={int(jj.sum())}")
assert np.mean(np.abs(div_cash*100-np.round(div_cash*100)) < 0.01) > 0.99
assert abs(np.nanmean(Rraw[cash]+Yall[cash])) < 0.002, "exdiv validation fail STOP"
div_by_year = {}
for y in range(2021, 2027):
    mk = ev & (yrs == y)[:, None]
    div_by_year[str(y)] = dict(events=int(mk.sum()), cash=int((cash & (yrs == y)[:, None]).sum()),
        stocks=int((mk.sum(0) > 0).sum()), mean_y=float(Yall[mk].mean()) if mk.sum() else None)
    log(f"DIV_YEAR {y} events={div_by_year[str(y)]['events']} cash={div_by_year[str(y)]['cash']} "
        f"stocks={div_by_year[str(y)]['stocks']} mean_y={div_by_year[str(y)]['mean_y']:.4f}")
log(f"DIV_MONTH events_by_month=" + ",".join(
    f"{m:02d}:{int((ev & (mon == m)[:, None]).sum())}" for m in range(1, 13)))

def yearly_mult(curve):
    out = {}
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = curve[idx[0]-1] if idx[0] > 0 else 1.0
        out[str(y)] = float(curve[idx[-1]]/base)
    return out
def mdd_of(curve):
    ext = np.concatenate([[1.0], curve])
    return float((ext/np.maximum.accumulate(ext)-1).min())
def ann_uplift(ratio_):
    return float(ratio_**(252.0/ND)-1)

results = dict(
    task="2646 cold source-2024 cohort fade magnitude decomposition (diagnostic only, formal_pass=0): assert-reproduce 2641 source-2024 cohort burst weight odd0.7485/even0.5829 and ratio odd-0.0976/even-0.0080, then split that cohort (odd19/even15 positive slots, burst2025, nextnext2026 partial) composition and nextnext contribution concentration by parity; pre-registered: burst few-slot concentration=top5 burst share>=0.5, dispersed<0.25, else medium; single-slot-dominated=fade but ex-burst-top1 not fade or ex-worst-slot ratio>0.25; general fade=ex-burst-top1/3/5/10 and ex-worst all still fade (ratio<=0.25 & pos_rate<=0.5) and zero_rate>=0.5; else mixed; ex-post slot selection, same slots subset, not OOS, no new rule",
    panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
               main_odd=int((main & (parity == 1)).sum()), main_even=int((main & (parity == 0)).sum()),
               nav_start=days[s0], nav_end=days[e0], ndays=ND, nweeks=len(GROUPS)),
    costs=list(COSTS),
    div_method="div=prevclose_raw-preclose*J, J=panel ratio(C/RAW) jump (split factor), y=div/prevclose_raw, event y>0.0005; holdings crossing ex-div (en<t<=ex) credited y*prev-day position value, cash idle to exit then compounded; gross main, 20% dividend-tax sensitivity for cold/W4 (holding<=1m), EW gross only (tax 未核实)",
    div_events=dict(window_main_stockdays=int(sel.sum()), events=int(ev.sum()), cash_only=int(cash.sum()),
        split_plus_cash=int(split_ev.sum()), neg_anomaly=int(neg.sum()),
        payer_stocks=int((ev.sum(0) > 0).sum()),
        cash_y_mean=float(Yall[cash].mean()), cash_y_median=float(np.median(Yall[cash])),
        cash_exdiv_close_ret_mean=float(np.nanmean(Rraw[cash])),
        cash_ret_plus_y_mean=float(np.nanmean(Rraw[cash]+Yall[cash])),
        by_year=div_by_year),
    trials="2646: 2641 engine rerun for baseline asserts (incl 2636/2641) + source-2024 cohort decomposition x2 parities (composition rank bands, burst top1/3/5/10 concentration+HHI, nextnext gross pos/neg/abs concentration, ex-top1/3/5/10 and ex-worst bookkeeping); pre-registered natural thresholds only, no threshold scan, no slot/tier selection, no new rule, split=code_last_digit_only; matrix at 0.25%/1% costs not done",
    execution="未核实", rolling_oos="未核实（本项未做滚动样本外）",
    random_control="冷门同池随机30+elig随机30(背景); W4同入场日随机主板30; 均税后分红调整@0.5%", formal_pass=0, universes={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s_ in sig_days if above[s_]))
log(f"GATE gate_open_days={gate_open}/{len(sig_days)} nweeks={len(GROUPS)}")

for uname, par in UNIV:
    pm = pmask(par)
    ev_h = ev & pm[None, :]
    log(f"DIV_HALF {uname} events={int(ev_h.sum())} cash={int((cash & pm[None, :]).sum())} "
        f"mean_y={Yall[ev_h].mean():.4f} payer_stocks={int((ev_h.sum(0) > 0).sum())}")
    elig = make_elig_base(3.0) & pm[None, :]
    mask0 = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.20) \
            & (pct_within(off60, elig) <= 0.2)
    elig_sd = int(sum(elig[s_].sum() for s_ in sig_days))
    cand_sd = int(sum(mask0[s_].sum() for s_ in sig_days))
    trad_sd = int(sum((mask0[s_] & tradable_entry[s_+1]).sum() for s_ in sig_days if above[s_]))
    log(f"FUNNEL COLD {uname} univ_main={int((main & pm).sum())} elig_stockdays={elig_sd} cand_stockdays={cand_sd} "
        f"gate_open_days={gate_open}/{len(sig_days)} tradable_stockdays={trad_sd}")
    sig_all = w4_signals(par=par); sig = {en: v for en, v in sig_all.items() if en > s0}
    log(f"FUNNEL W4 {uname} signals={sum(len(v) for v in sig.values())} signal_entry_days={len(sig)} band=[0.96,0.97] rp60<=0.5 price>=3")
    cands = cands_by_entry(mask0)
    # EW baseline + gross adjusted
    assert round(EQW[uname]["terminal"], 4) == EXP_EQW[uname]
    m_ew = main & pm[None, :] & traded & ~bad
    mr_adj = np.array([ (Rc[t, m_ew[t]] + YDIV[t, m_ew[t]]).mean() if m_ew[t].any() else 0 for t in range(T)])
    ew_adj_curve = np.cumprod(1+mr_adj[s0:e0+1])
    ew_events_in = int((m_ew[s0:e0+1] & (YDIV[s0:e0+1] > 0)).sum())
    log(f"EQW_ADJ {uname} baseline={EQW[uname]['terminal']:.4f} gross_adj={ew_adj_curve[-1]:.4f} "
        f"uplift_ratio={ew_adj_curve[-1]/EQW[uname]['terminal']:.4f} ann_uplift={ann_uplift(ew_adj_curve[-1]/EQW[uname]['terminal']):.4f} "
        f"mdd_adj={mdd_of(ew_adj_curve):.4f} events_in_ew={ew_events_in} yearly_adj=" +
        ",".join(f"{y}:{v:.4f}" for y, v in yearly_mult(ew_adj_curve).items()))
    # sleeves by div_factor: 0 baseline, 1 gross, 0.8 tax20
    sleeve = {}
    for label, factor in (("baseline", 0.0), ("tax20", 0.8)):
        det_eq, det_st = run_cold_det(cands, s0, e0, Hd=10, div_factor=factor)
        if label == "tax20":
            tax20_det_st = det_st
            det_rec_cur = det_st
        w4_r = {}; w4_fin = {}; w4_trades_med = None; w4_div_med = None; w4_divfrac_med = None
        for cost in COSTS:
            runs = run_w4_segment(sig, s0, e0, cost=cost, seeds=range(30), div_factor=factor)
            if cost == 0.005: w4_runs_keep = runs
            cur = np.array([r["curve"] for r in runs])
            w4_r[cost] = daily_ret(cur); w4_fin[cost] = cur[:, -1]
            if cost == 0.005:
                w4_trades_med = float(np.median([len(r["trades"]) for r in runs]))
                w4_div_med = float(np.median([sum(1 for z in r["trades"] if z["div_ev"] > 0) for r in runs]))
                w4_divfrac_med = float(np.median([sum(z["f"]*z["div_frac"] for z in r["trades"]) for r in runs]))
        by_cost = {}
        for c, cost in enumerate(COSTS):
            r_cold = daily_ret(det_eq[:, c][None, :])[0]
            merged = np.cumprod(1 + 0.5*r_cold[None, :] + 0.5*w4_r[cost], axis=1)
            fin = merged[:, -1]
            ext = np.hstack([np.ones((len(merged), 1)), merged])
            mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
            segs_m, yrs_m = seg_year_curve(merged)
            med_curve = np.median(merged, axis=0)
            wk_m = weekly_curves(med_curve[None, :])[0]
            wk_e = weekly_curves(EQW[uname]["curve"][None, :])[0]
            wk_ea = weekly_curves(ew_adj_curve[None, :])[0]
            if label == "tax20" and cost == 0.005:
                tax20_merged_curves = merged; tax20_det_curve = det_eq[:, c].copy()
                tax20_w4_runs = w4_runs_keep
            by_cost[str(cost)] = dict(cost=cost, merge_med=float(np.median(fin)),
                p10=float(np.percentile(fin, 10)), p90=float(np.percentile(fin, 90)),
                mdd_seed_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                segs=segs_m, yearly=yrs_m, det_cold=float(det_eq[-1, c]),
                det_mdd=mdd_of(det_eq[:, c]), det_yearly=yearly_mult(det_eq[:, c]),
                w4_med=float(np.median(w4_fin[cost])),
                wk_t_vs0=wk_t(wk_m), wk_t_diff_vs_eqw=wk_t(wk_m-wk_e),
                wk_t_diff_vs_eqw_adj=wk_t(wk_m-wk_ea))
            log(f"SLEEVE {uname} {label} cost={cost} merge_med={np.median(fin):.4f} p10={np.percentile(fin, 10):.4f} "
                f"p90={np.percentile(fin, 90):.4f} mdd_seed_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} "
                f"seg21-23={segs_m[0]:.4f} seg24-26={segs_m[1]:.4f} yrs=" +
                ",".join(f"{y}:{v:.4f}" for y, v in zip(range(2021, 2027), yrs_m)) +
                f" det_cold={det_eq[-1, c]:.4f} w4_med={np.median(w4_fin[cost]):.4f} "
                f"wk_t_vs0={wk_t(wk_m):.3f} wk_t_diff_vs_eqw={wk_t(wk_m-wk_e):.3f} wk_t_diff_vs_eqw_adj={wk_t(wk_m-wk_ea):.3f}")
        sleeve[label] = dict(by_cost=by_cost, cold_trades=int(det_st["ntr"]),
            cold_entries=int(det_st["nent"]), cold_trades_with_div=int(det_st["ntr_div"]),
            cold_div_frac_sum=float(det_st["div_frac_sum"]),
            w4_trades_med=w4_trades_med, w4_trades_with_div_med=w4_div_med,
            w4_div_frac_sum_med=w4_divfrac_med, w4_fin05=[float(x) for x in w4_fin[0.005]])
        log(f"DIV_CAPTURE {uname} {label} cold_trades={det_st['ntr']} cold_with_div={det_st['ntr_div']} "
            f"cold_div_frac_sum@0.5={det_st['div_frac_sum']:.4f} w4_trades_med={w4_trades_med:.0f} "
            f"w4_with_div_med={w4_div_med:.0f} w4_div_frac_sum_med={w4_divfrac_med:.4f}")
    base05 = sleeve["baseline"]["by_cost"]["0.005"]
    assert round(base05["merge_med"], 4) == EXP_MERGE_MED[uname], f"merge med mismatch {uname} STOP"
    assert round(base05["det_cold"], 4) == EXP_DET_COLD05[uname], "det cold mismatch STOP"
    log(f"REPRO_ASSERT {uname} merge_med05={base05['merge_med']:.4f} expect={EXP_MERGE_MED[uname]} "
        f"det05={base05['det_cold']:.4f} expect={EXP_DET_COLD05[uname]} eqw={EQW[uname]['terminal']:.4f} "
        f"expect={EXP_EQW[uname]} OK")
    for label in ("tax20",):
        sr = np.array(sleeve[label]["w4_fin05"])/np.array(sleeve["baseline"]["w4_fin05"])
        log(f"W4_SEED_UPLIFT {uname} {label} @0.5 ratio med={np.median(sr):.4f} p10={np.percentile(sr, 10):.4f} "
            f"p90={np.percentile(sr, 90):.4f} frac_gt1={np.mean(sr > 1.0001):.4f} max={sr.max():.4f}")
    uplift = {}
    for label in ("tax20",):
        u = {}
        for cost in COSTS:
            b = sleeve["baseline"]["by_cost"][str(cost)]; a = sleeve[label]["by_cost"][str(cost)]
            u[str(cost)] = dict(
                merge_ratio=a["merge_med"]/b["merge_med"], merge_ann=ann_uplift(a["merge_med"]/b["merge_med"]),
                det_ratio=a["det_cold"]/b["det_cold"], det_ann=ann_uplift(a["det_cold"]/b["det_cold"]),
                w4_ratio=a["w4_med"]/b["w4_med"], w4_ann=ann_uplift(a["w4_med"]/b["w4_med"]))
            log(f"UPLIFT {uname} {label} cost={cost} merge {b['merge_med']:.4f}->{a['merge_med']:.4f} "
                f"ratio={u[str(cost)]['merge_ratio']:.4f} ann={u[str(cost)]['merge_ann']:.4f} "
                f"det {b['det_cold']:.4f}->{a['det_cold']:.4f} ratio={u[str(cost)]['det_ratio']:.4f} ann={u[str(cost)]['det_ann']:.4f} "
                f"w4 {b['w4_med']:.4f}->{a['w4_med']:.4f} ratio={u[str(cost)]['w4_ratio']:.4f} ann={u[str(cost)]['w4_ann']:.4f}")
        uplift[label] = u

    # ---- 2574 归因 @0.5% 税后分红调整 (构造事前写定见docstring) ----
    EXP_TAX20_MED = {"odd": 2.1604, "even": 2.0890}
    EXP_SAMEPOOL_MED = {"odd": 2.1685, "even": 1.9928}
    EXP_ELIG_MED = {"odd": 1.5578, "even": 1.4358}
    t05 = sleeve["tax20"]["by_cost"]["0.005"]
    assert round(t05["merge_med"], 4) == EXP_TAX20_MED[uname], "tax20 merge med vs 2570 mismatch STOP"
    log(f"REPRO2570 {uname} tax20_merge_med05={t05['merge_med']:.4f} expect={EXP_TAX20_MED[uname]} OK")
    ew_adj_term = float(ew_adj_curve[-1])
    det_term = float(t05["det_cold"]); r_det = daily_ret(tax20_det_curve[None, :])[0]
    w4_terms = np.array([r["terminal"] for r in tax20_w4_runs])
    w4_r = daily_ret(np.array([r["curve"] for r in tax20_w4_runs]))
    assert round(float(np.median(w4_terms)), 4) == round(t05["w4_med"], 4)
    # 冷门随机袖: 同池(主) + elig(背景), 与2570同种子同抽样; 存日收益供四组合
    cold_rand = {}; rand_recs_cur = []
    for rname, rcands in (("samepool", cands), ("elig", cands_by_entry(elig))):
        curves, terms, ntrs = [], [], []
        for sd in range(30):
            if rname == "samepool":
                req, rntr, rrec = run_cold_random(rcands, s0, e0, seed=sd, div_factor=0.8, record=True)
                rand_recs_cur.append(rrec)
            else:
                req, rntr = run_cold_random(rcands, s0, e0, seed=sd, div_factor=0.8)
            curves.append(req); terms.append(float(req[-1])); ntrs.append(rntr)
        terms = np.array(terms); r_rand = daily_ret(np.array(curves))
        merged_terms = np.array([float(np.cumprod(1 + 0.5*r_rand[sd] + 0.5*w4_r[sd])[-1])
                                 for sd in range(30)])
        med_curve_r = np.median(np.array(curves), axis=0)
        wk_det = weekly_curves(tax20_det_curve[None, :])[0]
        wk_r = weekly_curves(med_curve_r[None, :])[0]
        cold_rand[rname] = dict(terms=terms, r=r_rand, merged_terms=merged_terms,
            med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
            p90=float(np.percentile(terms, 90)), mean=float(terms.mean()),
            det_inc_vs_med=float(det_term - np.median(terms)),
            det_pctile=float((np.sum(terms < det_term) + 0.5*np.sum(terms == det_term))/30*100),
            frac_rand_ge_det=float(np.mean(terms >= det_term)),
            trades_med=float(np.median(ntrs)),
            merged_med=float(np.median(merged_terms)),
            merged_p10=float(np.percentile(merged_terms, 10)),
            merged_p90=float(np.percentile(merged_terms, 90)),
            rand_inc_merged=float(t05["merge_med"] - np.median(merged_terms)),
            wk_t_det_vs_randmed=float(wk_t(wk_det - wk_r)))
        cr = cold_rand[rname]
        log(f"COLD_RAND {uname} {rname} det_term={det_term:.4f} rand_med={cr['med']:.4f} "
            f"p10={cr['p10']:.4f} p90={cr['p90']:.4f} mean={cr['mean']:.4f} "
            f"det_inc_vs_med={cr['det_inc_vs_med']:+.4f} det_pctile30={cr['det_pctile']:.1f} "
            f"frac_rand_ge_det={cr['frac_rand_ge_det']:.4f} trades_med={cr['trades_med']:.0f} "
            f"merged_rand_med={cr['merged_med']:.4f} rand_inc_merged={cr['rand_inc_merged']:+.4f} "
            f"wk_t_det_vs_randmed={cr['wk_t_det_vs_randmed']:.3f} seeds=30 tax20@0.5")
    assert round(cold_rand["samepool"]["merged_med"], 4) == EXP_SAMEPOOL_MED[uname], "samepool merged med vs 2570 STOP"
    assert round(cold_rand["elig"]["merged_med"], 4) == EXP_ELIG_MED[uname], "elig merged med vs 2570 STOP"
    log(f"REPRO2570_RAND {uname} samepool_merged_med={cold_rand['samepool']['merged_med']:.4f} "
        f"expect={EXP_SAMEPOOL_MED[uname]} elig_merged_med={cold_rand['elig']['merged_med']:.4f} "
        f"expect={EXP_ELIG_MED[uname]} OK")
    # W4 对照: 同入场日随机主板 (事前写定); W4本身=候选池随机, 无det选票
    sig_rand = {}
    for en in sig:
        t_ = en - 1
        idx = np.where(main & pm & valid[t_] & ~ISST[t_] & (Cf[t_] >= 3) & tradable_entry[en])[0]
        if len(idx): sig_rand[en] = idx
    pool_sz = np.array([len(v) for v in sig_rand.values()], float)
    runs_rw = run_w4_segment(sig_rand, s0, e0, cost=0.005, seeds=range(30), div_factor=0.8)
    rw_terms = np.array([r["terminal"] for r in runs_rw])
    rw_r = daily_ret(np.array([r["curve"] for r in runs_rw]))
    w4_tr_med = float(np.median([len(r["trades"]) for r in tax20_w4_runs]))
    rw_tr_med = float(np.median([len(r["trades"]) for r in runs_rw]))
    w4_f_med = float(np.median([z["f"] for r in tax20_w4_runs for z in r["trades"]]))
    rw_f_med = float(np.median([z["f"] for r in runs_rw for z in r["trades"]]))
    pair_frac = float(np.mean(w4_terms[:, None] > rw_terms[None, :]))
    wk_w4 = weekly_curves(np.median(np.array([r["curve"] for r in tax20_w4_runs]), axis=0)[None, :])[0]
    wk_rw = weekly_curves(np.median(np.array([r["curve"] for r in runs_rw]), axis=0)[None, :])[0]
    log(f"W4_RAND {uname} w4_med={np.median(w4_terms):.4f} p10={np.percentile(w4_terms,10):.4f} "
        f"p90={np.percentile(w4_terms,90):.4f} trades_med={w4_tr_med:.0f} lot_f_med={w4_f_med:.4f} "
        f"randmain_med={np.median(rw_terms):.4f} p10={np.percentile(rw_terms,10):.4f} "
        f"p90={np.percentile(rw_terms,90):.4f} mean={rw_terms.mean():.4f} trades_med={rw_tr_med:.0f} "
        f"lot_f_med={rw_f_med:.4f} pool_days={len(sig_rand)} pool_sz_med={np.median(pool_sz):.0f} "
        f"w4_inc_vs_randmain_med={np.median(w4_terms)-np.median(rw_terms):+.4f} "
        f"pair_frac_w4_gt_rand={pair_frac:.4f} wk_t_w4med_vs_randmed={wk_t(wk_w4-wk_rw):.3f} seeds=30 tax20@0.5")
    # 四组合逐种子 + Shapley (同池随机冷门 x 随机主板W4对照)
    M_dw = tax20_merged_curves[:, -1].copy()
    M_rw4 = cold_rand["samepool"]["merged_terms"].copy()
    r_rc = cold_rand["samepool"]["r"]
    M_drw = np.array([float(np.cumprod(1 + 0.5*r_det + 0.5*rw_r[sd])[-1]) for sd in range(30)])
    M_rr = np.array([float(np.cumprod(1 + 0.5*r_rc[sd] + 0.5*rw_r[sd])[-1]) for sd in range(30)])
    shap_cold = 0.5*((M_dw - M_rw4) + (M_drw - M_rr))
    shap_w4 = 0.5*((M_dw - M_drw) + (M_rw4 - M_rr))
    total_inc = M_dw - M_rr
    assert np.allclose(shap_cold + shap_w4, total_inc), "Shapley additivity fail STOP"
    log(f"COMBO {uname} M_det_w4_med={np.median(M_dw):.4f} M_randcold_w4_med={np.median(M_rw4):.4f} "
        f"M_det_randw4_med={np.median(M_drw):.4f} M_randcold_randw4_med={np.median(M_rr):.4f} "
        f"(中位差非加性, 逐种子Shapley才精确加总)")
    log(f"SHAPLEY {uname} total_inc_vs_double_random mean={total_inc.mean():+.4f} med={np.median(total_inc):+.4f} "
        f"cold mean={shap_cold.mean():+.4f} med={np.median(shap_cold):+.4f} "
        f"p10={np.percentile(shap_cold,10):+.4f} p90={np.percentile(shap_cold,90):+.4f} "
        f"frac_pos={np.mean(shap_cold>0):.4f} share_of_mean_total={shap_cold.mean()/total_inc.mean():.4f} | "
        f"w4 mean={shap_w4.mean():+.4f} med={np.median(shap_w4):+.4f} "
        f"p10={np.percentile(shap_w4,10):+.4f} p90={np.percentile(shap_w4,90):+.4f} "
        f"frac_pos={np.mean(shap_w4>0):.4f} share_of_mean_total={shap_w4.mean()/total_inc.mean():.4f}")
    # 同池口径对数恒等式: log(M_dw/M_rw4)=0.5*log(det/randcold)+log(再平衡红利比), 逐种子精确
    log_inc = np.log(M_dw/M_rw4)
    log_cold_half = 0.5*np.log(det_term/cold_rand["samepool"]["terms"])
    log_bonus = log_inc - log_cold_half
    log(f"LOGDECOMP {uname} samepool merged log_inc med={np.median(log_inc):+.4f} mean={log_inc.mean():+.4f} "
        f"= 0.5*log(det/randcold) med={np.median(log_cold_half):+.4f} mean={log_cold_half.mean():+.4f} "
        f"+ rebal_bonus_log_ratio med={np.median(log_bonus):+.4f} mean={log_bonus.mean():+.4f} "
        f"(逐种子恒等式; 中位分量和与中位总和差={np.median(log_cold_half)+np.median(log_bonus)-np.median(log_inc):+.4f} 非加性残差)")
    log(f"PAIRED_SAMEPOOL {uname} merged_inc_paired_seed med={np.median(M_dw-M_rw4):+.4f} "
        f"mean={np.mean(M_dw-M_rw4):+.4f} frac_pos={np.mean(M_dw>M_rw4):.4f} "
        f"vs median_diff_rand_inc={t05['merge_med']-np.median(M_rw4):+.4f} (2570口径)")

    # ---- 2581 逐年拆解: det冷门袖 vs 同池随机冷门袖 (税后@0.5%, 构造同2574) ----
    EXP_DET_TAX20 = {"odd": 1.9249, "even": 2.3037}
    EXP_RAND_MED = {"odd": 1.9079, "even": 2.0872}
    EXP_INC = {"odd": 0.0170, "even": 0.2164}
    sp = cold_rand["samepool"]
    assert round(det_term, 4) == EXP_DET_TAX20[uname], "det cold tax20 term vs 2574 STOP"
    assert round(sp["med"], 4) == EXP_RAND_MED[uname], "samepool rand med vs 2574 STOP"
    assert round(sp["det_inc_vs_med"], 4) == EXP_INC[uname], "det inc vs 2574 STOP"
    log(f"REPRO2574_SLEEVE {uname} det_term={det_term:.4f} expect={EXP_DET_TAX20[uname]} "
        f"samepool_rand_med={sp['med']:.4f} expect={EXP_RAND_MED[uname]} "
        f"inc={sp['det_inc_vs_med']:+.4f} expect={EXP_INC[uname]:+.4f} OK")
    rand_curves = np.cumprod(1 + sp["r"], axis=1)
    assert np.allclose(rand_curves[:, -1], sp["terms"]), "rand curve reconstruction STOP"
    def year_mult_curve(curve, y):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = curve[idx[0]-1] if idx[0] > 0 else 1.0
        return float(curve[idx[-1]]/base), len(idx)
    yearly2581 = {}
    for y in range(2021, 2027):
        det_y, nd_y = year_mult_curve(tax20_det_curve, y)
        rand_y = np.array([year_mult_curve(rand_curves[k], y)[0] for k in range(30)])
        log_inc_y = float(np.log(det_y/np.median(rand_y)))
        log_inc_seed_med = float(np.median(np.log(det_y/rand_y)))
        yearly2581[str(y)] = dict(ndays=nd_y, partial=bool(y == 2026),
            det_mult=det_y, rand_med=float(np.median(rand_y)),
            rand_p10=float(np.percentile(rand_y, 10)), rand_p90=float(np.percentile(rand_y, 90)),
            rand_mean=float(rand_y.mean()), inc_mult_diff=float(det_y-np.median(rand_y)),
            log_inc=log_inc_y, log_inc_per_seed_med=log_inc_seed_med,
            det_pctile30=float((np.sum(rand_y < det_y) + 0.5*np.sum(rand_y == det_y))/30*100),
            frac_rand_ge_det=float(np.mean(rand_y >= det_y)),
            rand_year_mults=[float(x) for x in rand_y])
        yy = yearly2581[str(y)]
        log(f"YEAR2581 {uname} {y}{'残年' if y==2026 else ''} ndays={nd_y} det_mult={det_y:.4f} "
            f"rand_med={yy['rand_med']:.4f} p10={yy['rand_p10']:.4f} p90={yy['rand_p90']:.4f} "
            f"inc_diff={yy['inc_mult_diff']:+.4f} log_inc={log_inc_y:+.4f} "
            f"log_inc_seed_med={log_inc_seed_med:+.4f} det_pctile30={yy['det_pctile30']:.1f} "
            f"frac_rand_ge_det={yy['frac_rand_ge_det']:.4f}")
    log_incs = {y: yearly2581[str(y)]["log_inc"] for y in range(2021, 2027)}
    pos = {y: v for y, v in log_incs.items() if v > 0}
    neg = {y: v for y, v in log_incs.items() if v < 0}
    pos_sum = float(sum(pos.values())); neg_sum = float(sum(neg.values()))
    total_log_inc = float(sum(log_incs.values()))
    full_log_inc = float(np.log(det_term/sp["med"]))
    ranked = sorted(pos.items(), key=lambda kv: -kv[1])
    top1 = ranked[0] if ranked else (None, 0.0)
    top2_sum = float(sum(v for _, v in ranked[:2]))
    conc2581 = dict(log_inc_by_year={str(y): log_incs[y] for y in log_incs},
        pos_years=[int(y) for y in pos], neg_years=[int(y) for y in neg],
        pos_sum=pos_sum, neg_sum=neg_sum, total_log_inc_yearly_sum=total_log_inc,
        full_period_log_inc=full_log_inc, median_nonadditivity_residual=float(total_log_inc-full_log_inc),
        top1_year=(int(top1[0]) if top1[0] else None), top1_log_inc=float(top1[1]),
        top1_share_of_pos=float(top1[1]/pos_sum) if pos_sum > 0 else None,
        top2_years=[int(y) for y, _ in ranked[:2]], top2_share_of_pos=float(top2_sum/pos_sum) if pos_sum > 0 else None,
        n_pos_years=len(pos), n_years=6)
    # 两段对数增量 (段倍数中位口径, 与逐年和对照)
    seg2581 = {}
    for sname, (y0, y1) in (("2021-23", (2021, 2023)), ("2024-26", (2024, 2026)), ("2024-25", (2024, 2025))):
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base_i = idx[0]-1
        det_seg = float(tax20_det_curve[idx[-1]]/(tax20_det_curve[base_i] if base_i >= 0 else 1.0))
        rand_seg = np.array([rand_curves[k, idx[-1]]/(rand_curves[k, base_i] if base_i >= 0 else 1.0) for k in range(30)])
        seg2581[sname] = dict(det_mult=det_seg, rand_med=float(np.median(rand_seg)),
                              log_inc=float(np.log(det_seg/np.median(rand_seg))))
        log(f"SEG2581 {uname} {sname} det_mult={det_seg:.4f} rand_med={np.median(rand_seg):.4f} "
            f"log_inc={seg2581[sname]['log_inc']:+.4f}")
    log(f"CONC2581 {uname} pos_years={conc2581['pos_years']} neg_years={conc2581['neg_years']} "
        f"pos_sum={pos_sum:+.4f} neg_sum={neg_sum:+.4f} yearly_log_inc_sum={total_log_inc:+.4f} "
        f"full_log_inc={full_log_inc:+.4f} resid={total_log_inc-full_log_inc:+.4f} "
        f"top1={conc2581['top1_year']}:{top1[1]:+.4f} share_pos={conc2581['top1_share_of_pos']:.4f} "
        f"top2={conc2581['top2_years']} share_pos={conc2581['top2_share_of_pos']:.4f} "
        f"n_pos={len(pos)}/6")

    # ---- 2592 全样本个股归因剔top1/top2/top5: det vs 同池随机期望 (奇偶, 只诊断) ----
    def daily_log_attr_full(curve, rec):
        """全样本逐槽增量归当日股票, log(1+R)/R缩放; 首日前日净值=1.0/槽初值1/8."""
        sv, ss = rec["slot_val"], rec["slot_stock"]
        assert np.allclose(sv.sum(1), curve), "slot_val sum != curve STOP"
        by_stock, hold_days = {}, {}
        for k in range(len(curve)):
            prev_nav = curve[k-1] if k > 0 else 1.0
            R_t = curve[k]/prev_nav - 1
            scale = float(np.log1p(R_t)/R_t) if abs(R_t) > 1e-12 else 1.0
            for j in range(sv.shape[1]):
                i = int(ss[k, j])
                prev_slot = sv[k-1, j] if k > 0 else 1.0/sv.shape[1]
                if i < 0:
                    assert abs(sv[k, j] - prev_slot) < 1e-12, "cash slot moved STOP"
                    continue
                c = float((sv[k, j] - prev_slot)/prev_nav*scale)
                by_stock[i] = by_stock.get(i, 0.0) + c
                hold_days[i] = hold_days.get(i, 0) + 1
        total = float(sum(by_stock.values()))
        expect = float(np.log(curve[-1]))
        assert abs(total - expect) < 1e-9, f"log attr add-up fail {total} vs {expect} STOP"
        return by_stock, hold_days, total
    det_by, det_hold, det_log = daily_log_attr_full(tax20_det_curve, det_rec_cur)
    rand_bys, rand_holds, rand_logs = [], [], []
    for sd in range(30):
        rb, rh, rl = daily_log_attr_full(rand_curves[sd], rand_recs_cur[sd])
        rand_bys.append(rb); rand_holds.append(rh); rand_logs.append(rl)
    rand_logs = np.array(rand_logs)
    assert np.allclose(np.exp(rand_logs), sp["terms"]), "rand term mismatch STOP"
    det_entry_cnt = {}
    for e in det_rec_cur["entries"]: det_entry_cnt[e["i"]] = det_entry_cnt.get(e["i"], 0) + 1
    rand_entry_cnts = []
    for rec in rand_recs_cur:
        cnt = {}
        for e in rec["entries"]: cnt[e["i"]] = cnt.get(e["i"], 0) + 1
        rand_entry_cnts.append(cnt)
    union = sorted(set(det_by) | set().union(*[set(x) for x in rand_bys]))
    rows = []
    for i in union:
        dc = det_by.get(i, 0.0)
        rc = float(np.mean([rb.get(i, 0.0) for rb in rand_bys]))
        rows.append(dict(i=int(i), code=syms[i], det_contrib=float(dc), rand_exp_contrib=rc,
            excess=float(dc - rc), det_hold_days=int(det_hold.get(i, 0)),
            rand_exp_hold_days=float(np.mean([rh.get(i, 0) for rh in rand_holds])),
            det_entries=int(det_entry_cnt.get(i, 0)),
            rand_exp_entries=float(np.mean([c.get(i, 0) for c in rand_entry_cnts]))))
    net_excess = float(sum(r["excess"] for r in rows))
    mean_log_inc = float(det_log - rand_logs.mean())
    assert abs(net_excess - mean_log_inc) < 1e-9
    headline_log_inc = float(np.log(det_term/sp["med"]))
    bridge = float(headline_log_inc - mean_log_inc)
    scale_head = headline_log_inc/net_excess if (net_excess and headline_log_inc/net_excess > 0) else None  # 净excess与头条异号时缩放翻号失效, 记None不报
    for r in rows: r["excess_scaled_to_headline"] = float(r["excess"]*scale_head) if scale_head is not None else None
    rows_sorted = sorted(rows, key=lambda r: -r["excess"])
    pos_rows = [r for r in rows_sorted if r["excess"] > 0]
    neg_rows = sorted([r for r in rows if r["excess"] < 0], key=lambda r: r["excess"])
    pos_sum = float(sum(r["excess"] for r in pos_rows)); neg_sum = float(sum(r["excess"] for r in neg_rows))
    removals = {}
    for k in (1, 2, 5):
        topk = rows_sorted[:k]; topk_sum = float(sum(r["excess"] for r in topk))
        removals[f"ex_top{k}"] = dict(k=k, codes=[r["code"] for r in topk],
            topk_excess_sum=topk_sum,
            topk_share_pos=float(topk_sum/pos_sum) if pos_sum > 0 else None,
            topk_share_net=float(topk_sum/net_excess) if net_excess > 0 else None,
            remaining_net_excess=float(net_excess - topk_sum),
            remaining_scaled_to_headline=float(headline_log_inc - topk_sum*scale_head) if scale_head is not None else None)
    det_held = [r for r in rows if r["det_hold_days"] > 0]
    conc2592 = dict(net_excess_vs_meanlog=net_excess, headline_log_inc_vs_median=headline_log_inc,
        bridge_median_minus_meanlog=bridge, scale_to_headline=(float(scale_head) if scale_head is not None else None),
        det_log_term=float(det_log), det_term=float(det_term),
        rand_mean_log_term=float(rand_logs.mean()), rand_geomean_term=float(np.exp(rand_logs.mean())),
        rand_median_term=float(sp["med"]), rand_mean_term=float(sp["mean"]),
        n_union_stocks=len(rows), n_pos_excess=len(pos_rows), n_neg_excess=len(neg_rows),
        pos_excess_sum=pos_sum, neg_excess_sum=neg_sum,
        n_det_held=len(det_held),
        n_det_held_pos_excess=int(sum(1 for r in det_held if r["excess"] > 0)),
        frac_det_held_pos_excess=float(np.mean([r["excess"] > 0 for r in det_held])) if det_held else None,
        median_excess_det_held=float(np.median([r["excess"] for r in det_held])) if det_held else None,
        median_excess_union=float(np.median([r["excess"] for r in rows])),
        det_contrib_pos_sum=float(sum(max(r["det_contrib"], 0) for r in rows)),
        det_contrib_neg_sum=float(sum(min(r["det_contrib"], 0) for r in rows)),
        rand_exp_contrib_pos_sum=float(sum(max(r["rand_exp_contrib"], 0) for r in rows)),
        rand_exp_contrib_neg_sum=float(sum(min(r["rand_exp_contrib"], 0) for r in rows)),
        removals=removals)
    log(f"ATTR2592 {uname} det_term={det_term:.4f} rand_med={sp['med']:.4f} "
        f"headline_log_inc={headline_log_inc:+.4f} det_log={det_log:+.4f} "
        f"rand_mean_log={rand_logs.mean():+.4f} rand_geomean_term={np.exp(rand_logs.mean()):.4f} "
        f"net_excess_vs_meanlog={net_excess:+.4f} bridge_median_minus_meanlog={bridge:+.4f} "
        f"scale_to_headline={scale_head if scale_head is None else round(scale_head,4)} addup_assert=OK")
    log(f"CONC2592 {uname} union={len(rows)} pos_excess_n={len(pos_rows)} neg_excess_n={len(neg_rows)} "
        f"pos_sum={pos_sum:+.4f} neg_sum={neg_sum:+.4f} det_held={len(det_held)} "
        f"det_held_pos_excess={conc2592['n_det_held_pos_excess']} frac={conc2592['frac_det_held_pos_excess']:.4f} "
        f"median_excess_det_held={conc2592['median_excess_det_held']:+.4f} median_excess_union={conc2592['median_excess_union']:+.4f}")
    for rank, r in enumerate(rows_sorted[:10], 1):
        log(f"TOP2592 {uname} rank={rank} code={r['code']} excess={r['excess']:+.4f} "
            f"excess_scaled_headline={r['excess_scaled_to_headline']} det_contrib={r['det_contrib']:+.4f} "
            f"rand_exp={r['rand_exp_contrib']:+.4f} det_entries={r['det_entries']} "
            f"rand_exp_entries={r['rand_exp_entries']:.2f} det_hold_days={r['det_hold_days']} "
            f"rand_exp_hold_days={r['rand_exp_hold_days']:.1f}")
    for rank, r in enumerate(neg_rows[:5], 1):
        log(f"BOTTOM2592 {uname} rank={rank} code={r['code']} excess={r['excess']:+.4f} "
            f"det_contrib={r['det_contrib']:+.4f} rand_exp={r['rand_exp_contrib']:+.4f} "
            f"det_entries={r['det_entries']} det_hold_days={r['det_hold_days']}")
    for k in (1, 2, 5):
        rm = removals[f"ex_top{k}"]
        log(f"REMOVE2592 {uname} ex_top{k} codes={','.join(rm['codes'])} topk_excess_sum={rm['topk_excess_sum']:+.4f} "
            f"share_pos={rm['topk_share_pos']:.4f} share_net={rm['topk_share_net']} "
            f"net_excess={net_excess:+.4f} remaining={rm['remaining_net_excess']:+.4f} "
            f"remaining_scaled_headline={rm['remaining_scaled_to_headline']} headline_log_inc={headline_log_inc:+.4f}")
    attr2592 = dict(concentration=conc2592, removals=removals,
        top_excess=rows_sorted[:20], bottom_excess=neg_rows[:10], all_stocks=rows_sorted)
    log(f"VERDICT2592 {uname} net_excess={net_excess:+.4f} ex_top1={removals['ex_top1']['remaining_net_excess']:+.4f} "
        f"ex_top2={removals['ex_top2']['remaining_net_excess']:+.4f} ex_top5={removals['ex_top5']['remaining_net_excess']:+.4f} "
        f"formal_pass=0 diagnostic_only_no_tier_selection")


    # ---- 2596 池本身剔top: 同池随机袖期望贡献排序, 固定top1/2/5账面扣除 (只诊断) ----
    pool_rows = sorted(rows, key=lambda r: -r["rand_exp_contrib"])
    pool_pos_sum = float(sum(max(r["rand_exp_contrib"], 0) for r in pool_rows))
    pool_neg_sum = float(sum(min(r["rand_exp_contrib"], 0) for r in pool_rows))
    mean_log = float(rand_logs.mean()); geomean_term = float(np.exp(mean_log))
    assert abs(sum(r["rand_exp_contrib"] for r in pool_rows) - mean_log) < 1e-9, "pool contrib addup STOP"
    assert all(pool_rows[k]["rand_exp_contrib"] >= pool_rows[k+1]["rand_exp_contrib"] for k in range(4))
    pool_removals = {}
    checks2596 = []
    for k in (1, 2, 5):
        topk = pool_rows[:k]; topk_sum = float(sum(r["rand_exp_contrib"] for r in topk))
        rem_log = float(mean_log - topk_sum); rem_geo = float(np.exp(rem_log))
        # 逐种子扣除同一组固定top股实际贡献
        rem_terms = []
        for sd in range(30):
            ded = float(sum(rand_bys[sd].get(r["i"], 0.0) for r in topk))
            rem_terms.append(float(np.exp(rand_logs[sd] - ded)))
        rem_terms = np.array(rem_terms)
        checks2596.append(bool(topk_sum > 0 and rem_log < mean_log))
        checks2596.append(bool(np.all(rem_terms > 0)))
        pool_removals[f"ex_top{k}"] = dict(k=k, codes=[r["code"] for r in topk],
            topk_pool_contrib_sum=topk_sum,
            topk_share_net_log=float(topk_sum/mean_log) if mean_log > 0 else None,
            topk_share_pos=float(topk_sum/pool_pos_sum) if pool_pos_sum > 0 else None,
            remaining_mean_log=rem_log, remaining_geomean_term=rem_geo,
            per_seed_remaining_terms=[float(x) for x in rem_terms],
            per_seed_med=float(np.median(rem_terms)), per_seed_p10=float(np.percentile(rem_terms, 10)),
            per_seed_p90=float(np.percentile(rem_terms, 90)), per_seed_mean=float(rem_terms.mean()),
            per_seed_frac_gt1=float(np.mean(rem_terms > 1)),
            per_seed_med_ratio_to_orig_med=float(np.median(rem_terms)/sp["med"]))
        pr = pool_removals[f"ex_top{k}"]
        log(f"POOLREMOVE2596 {uname} ex_top{k} codes={','.join(pr['codes'])} "
            f"topk_contrib_sum={topk_sum:+.4f} share_net_log={pr['topk_share_net_log']:.4f} "
            f"share_pos={pr['topk_share_pos']:.4f} mean_log={mean_log:+.4f} remaining_log={rem_log:+.4f} "
            f"remaining_geomean={rem_geo:.4f} orig_geomean={geomean_term:.4f} orig_med={sp['med']:.4f} "
            f"per_seed_rem_med={pr['per_seed_med']:.4f} p10={pr['per_seed_p10']:.4f} p90={pr['per_seed_p90']:.4f} "
            f"mean={pr['per_seed_mean']:.4f} frac_gt1={pr['per_seed_frac_gt1']:.4f} "
            f"med_ratio_orig={pr['per_seed_med_ratio_to_orig_med']:.4f}")
    for rank, r in enumerate(pool_rows[:10], 1):
        log(f"POOLTOP2596 {uname} rank={rank} code={r['code']} pool_contrib={r['rand_exp_contrib']:+.4f} "
            f"share_net_log={r['rand_exp_contrib']/mean_log:.4f} det_contrib={r['det_contrib']:+.4f} "
            f"excess2592={r['excess']:+.4f} rand_exp_entries={r['rand_exp_entries']:.2f} "
            f"rand_exp_hold_days={r['rand_exp_hold_days']:.1f} det_entries={r['det_entries']}")
    pool_bot = sorted(rows, key=lambda r: r["rand_exp_contrib"])[:5]
    for rank, r in enumerate(pool_bot, 1):
        log(f"POOLBOTTOM2596 {uname} rank={rank} code={r['code']} pool_contrib={r['rand_exp_contrib']:+.4f} "
            f"rand_exp_entries={r['rand_exp_entries']:.2f}")
    n_pool_pos = int(sum(1 for r in pool_rows if r["rand_exp_contrib"] > 0))
    checks2596.append(bool(abs(pool_pos_sum + pool_neg_sum - mean_log) < 1e-9))
    checks2596.append(bool(pool_removals["ex_top1"]["remaining_mean_log"] >
                           pool_removals["ex_top2"]["remaining_mean_log"] >
                           pool_removals["ex_top5"]["remaining_mean_log"]))
    pool_mdds = np.array([mdd_of(rand_curves[sd]) for sd in range(30)])
    wk_pool = weekly_curves(np.median(rand_curves, axis=0)[None, :])[0]
    wk_ewa = weekly_curves(ew_adj_curve[None, :])[0]
    pool_wk_t_vs0 = float(wk_t(wk_pool)); pool_wk_t_vs_ewa = float(wk_t(wk_pool - wk_ewa))
    log(f"POOLRISK2596 {uname} mdd_seed_med={np.median(pool_mdds):.4f} mdd_worst={pool_mdds.min():.4f} "
        f"mdd_best={pool_mdds.max():.4f} wk_t_medcurve_vs0={pool_wk_t_vs0:.3f} "
        f"wk_t_medcurve_vs_eqw_adj={pool_wk_t_vs_ewa:.3f} nweeks={len(GROUPS)}")
    pool2596 = dict(mean_log_term=mean_log, geomean_term=geomean_term,
        mdd_seed_med=float(np.median(pool_mdds)), mdd_worst=float(pool_mdds.min()),
        wk_t_medcurve_vs0=pool_wk_t_vs0, wk_t_medcurve_vs_eqw_adj=pool_wk_t_vs_ewa,
        median_term=float(sp["med"]), p10_term=float(sp["p10"]), p90_term=float(sp["p90"]),
        mean_term=float(sp["mean"]), det_term=float(det_term),
        n_union_stocks=len(pool_rows), n_pos_pool_contrib=n_pool_pos,
        n_neg_pool_contrib=int(sum(1 for r in pool_rows if r["rand_exp_contrib"] < 0)),
        pos_contrib_sum=pool_pos_sum, neg_contrib_sum=pool_neg_sum,
        top_pool=pool_rows[:20], bottom_pool=pool_bot, removals=pool_removals,
        checks_pass=int(sum(checks2596)), checks_total=len(checks2596))
    log(f"POOL2596 {uname} mean_log={mean_log:+.4f} geomean={geomean_term:.4f} med={sp['med']:.4f} "
        f"p10={sp['p10']:.4f} p90={sp['p90']:.4f} mean_term={sp['mean']:.4f} det_term={det_term:.4f} "
        f"union={len(pool_rows)} pos_contrib_n={n_pool_pos} pos_sum={pool_pos_sum:+.4f} neg_sum={pool_neg_sum:+.4f} "
        f"ex_top1_geo={pool_removals['ex_top1']['remaining_geomean_term']:.4f} "
        f"ex_top2_geo={pool_removals['ex_top2']['remaining_geomean_term']:.4f} "
        f"ex_top5_geo={pool_removals['ex_top5']['remaining_geomean_term']:.4f} "
        f"ex_top1_seedmed={pool_removals['ex_top1']['per_seed_med']:.4f} "
        f"ex_top2_seedmed={pool_removals['ex_top2']['per_seed_med']:.4f} "
        f"ex_top5_seedmed={pool_removals['ex_top5']['per_seed_med']:.4f}")
    log(f"CHECKS2596 {uname} {sum(checks2596)}/{len(checks2596)} formal_pass=0 diagnostic_only_no_tier_selection")


    # ---- 2601 逐年集中度: 先assert 2596全样本top5占比, 再逐年/段池化拆 ----
    EXP_TOP5_SHARE2601 = {"odd": 0.5819, "even": 0.4716}
    EXP_TOP5_CODES2601 = {"odd": ["sh605169", "sh603895", "sz002871", "sh600463", "sz000553"],
                          "even": ["sh603958", "sh603192", "sh605058", "sh603822", "sz002868"]}
    assert round(pool_removals["ex_top5"]["topk_share_net_log"], 4) == EXP_TOP5_SHARE2601[uname], "2596 top5 share repro STOP"
    assert pool_removals["ex_top5"]["codes"] == EXP_TOP5_CODES2601[uname], "2596 top5 codes repro STOP"
    log(f"REPRO2596_TOP5 {uname} share_net_log={pool_removals['ex_top5']['topk_share_net_log']:.4f} "
        f"expect={EXP_TOP5_SHARE2601[uname]} codes={','.join(pool_removals['ex_top5']['codes'])} OK")
    fixed_top5_idx = [r["i"] for r in pool_rows[:5]]
    year_stock = {y: {} for y in range(2021, 2027)}
    for sd in range(30):
        curve_sd = rand_curves[sd]; rec_sd = rand_recs_cur[sd]
        sv_sd, ss_sd = rec_sd["slot_val"], rec_sd["slot_stock"]
        assert np.allclose(sv_sd.sum(1), curve_sd), "slot_val sum != curve STOP"
        for k in range(len(curve_sd)):
            yk = int(dts[k][:4])
            prev_nav = curve_sd[k-1] if k > 0 else 1.0
            R_t = curve_sd[k]/prev_nav - 1
            scale = float(np.log1p(R_t)/R_t) if abs(R_t) > 1e-12 else 1.0
            for j in range(sv_sd.shape[1]):
                i = int(ss_sd[k, j])
                prev_slot = sv_sd[k-1, j] if k > 0 else 1.0/sv_sd.shape[1]
                if i < 0:
                    assert abs(sv_sd[k, j] - prev_slot) < 1e-12, "cash slot moved STOP"
                    continue
                c = float((sv_sd[k, j] - prev_slot)/prev_nav*scale)/30.0
                year_stock[yk][i] = year_stock[yk].get(i, 0.0) + c
    checks2601 = []
    tot_year_net = float(sum(sum(d.values()) for d in year_stock.values()))
    checks2601.append(bool(abs(tot_year_net - mean_log) < 1e-9))
    max_stock_dev = 0.0
    for r in rows:
        ssum = float(sum(year_stock[y].get(r["i"], 0.0) for y in range(2021, 2027)))
        max_stock_dev = max(max_stock_dev, abs(ssum - r["rand_exp_contrib"]))
    checks2601.append(bool(max_stock_dev < 1e-9))
    log(f"ATTR2601_ADDUP {uname} sum_year_net={tot_year_net:+.4f} mean_log={mean_log:+.4f} "
        f"max_per_stock_yearsum_dev_vs_2596={max_stock_dev:.2e} assert=OK")
    def conc2601(stock_dict):
        items = sorted(stock_dict.items(), key=lambda kv: -kv[1])
        net = float(sum(v for _, v in items))
        pos = float(sum(v for _, v in items if v > 0))
        neg = float(sum(v for _, v in items if v < 0))
        def topk(k):
            return float(sum(v for _, v in items[:k]))
        fx = float(sum(stock_dict.get(i, 0.0) for i in fixed_top5_idx))
        return dict(net_log=net, pos_sum=pos, neg_sum=neg,
            n_union=len(items), n_pos=int(sum(1 for _, v in items if v > 0)),
            top1_sum=topk(1), top2_sum=topk(2), top5_sum=topk(5),
            top5_codes=[syms[i] for i, _ in items[:5]],
            top5_contribs=[float(v) for _, v in items[:5]],
            top1_share_pos=float(topk(1)/pos) if pos > 0 else None,
            top5_share_pos=float(topk(5)/pos) if pos > 0 else None,
            top5_share_net=float(topk(5)/net) if net > 0 else None,
            fixed_top5_sum=fx,
            fixed_top5_share_pos=float(fx/pos) if pos > 0 else None,
            fixed_top5_share_net=float(fx/net) if net > 0 else None)
    def fmt_share(x):
        return f"{x:.4f}" if x is not None else "NA(net<=0)"
    yearly2601 = {}
    for y in range(2021, 2027):
        cc = conc2601(year_stock[y])
        cc["ndays"] = int(yearly2581[str(y)]["ndays"]); cc["partial"] = bool(y == 2026)
        cc["rand_med_mult"] = float(yearly2581[str(y)]["rand_med"])
        cc["geomean_mult"] = float(np.exp(cc["net_log"]))
        yearly2601[str(y)] = cc
        checks2601.append(bool(abs(cc["pos_sum"] + cc["neg_sum"] - cc["net_log"]) < 1e-9))
        log(f"YEAR2601 {uname} {y}{'残年' if y==2026 else ''} ndays={cc['ndays']} net_log={cc['net_log']:+.4f} "
            f"geomean_mult={cc['geomean_mult']:.4f} rand_med_mult={cc['rand_med_mult']:.4f} "
            f"pos_sum={cc['pos_sum']:+.4f} neg_sum={cc['neg_sum']:+.4f} union={cc['n_union']} pos_n={cc['n_pos']} "
            f"top5_sum={cc['top5_sum']:+.4f} top5_share_net={fmt_share(cc['top5_share_net'])} "
            f"top5_share_pos={cc['top5_share_pos']:.4f} top1_share_pos={cc['top1_share_pos']:.4f} "
            f"fixed_top5_sum={cc['fixed_top5_sum']:+.4f} fixed_share_net={fmt_share(cc['fixed_top5_share_net'])} "
            f"fixed_share_pos={cc['fixed_top5_share_pos']:.4f} top5={','.join(cc['top5_codes'])} "
            f"top5_contribs={','.join(f'{v:+.4f}' for v in cc['top5_contribs'])}")
    seg2601 = {}
    for sname, ys in (("2021-23", (2021, 2022, 2023)), ("2024-26", (2024, 2025, 2026)), ("2024-25", (2024, 2025))):
        pooled = {}
        for y in ys:
            for i, v in year_stock[y].items():
                pooled[i] = pooled.get(i, 0.0) + v
        cc = conc2601(pooled); cc["years"] = list(ys)
        seg2601[sname] = cc
        log(f"SEG2601 {uname} {sname} net_log={cc['net_log']:+.4f} pos_sum={cc['pos_sum']:+.4f} "
            f"neg_sum={cc['neg_sum']:+.4f} union={cc['n_union']} pos_n={cc['n_pos']} "
            f"top5_sum={cc['top5_sum']:+.4f} top5_share_net={fmt_share(cc['top5_share_net'])} "
            f"top5_share_pos={cc['top5_share_pos']:.4f} top1_share_pos={cc['top1_share_pos']:.4f} "
            f"fixed_top5_sum={cc['fixed_top5_sum']:+.4f} fixed_share_net={fmt_share(cc['fixed_top5_share_net'])} "
            f"fixed_share_pos={cc['fixed_top5_share_pos']:.4f} top5={','.join(cc['top5_codes'])} "
            f"top5_contribs={','.join(f'{v:+.4f}' for v in cc['top5_contribs'])}")
    def contrast2601(recent, early):
        a, b = seg2601[recent], seg2601[early]
        return dict(recent=recent, early=early,
            share_pos_recent=a["top5_share_pos"], share_pos_early=b["top5_share_pos"],
            share_pos_diff=float(a["top5_share_pos"] - b["top5_share_pos"]),
            share_net_recent=a["top5_share_net"], share_net_early=b["top5_share_net"],
            share_net_diff=(float(a["top5_share_net"] - b["top5_share_net"])
                            if a["top5_share_net"] is not None and b["top5_share_net"] is not None else None),
            fixed_share_pos_diff=float(a["fixed_top5_share_pos"] - b["fixed_top5_share_pos"]))
    con_main = contrast2601("2024-26", "2021-23")
    con_rob = contrast2601("2024-25", "2021-23")
    for cname, cc2 in (("2024-26_vs_2021-23", con_main), ("2024-25_vs_2021-23", con_rob)):
        log(f"CONTRAST2601 {uname} {cname} share_pos {cc2['share_pos_early']:.4f}->{cc2['share_pos_recent']:.4f} "
            f"diff={cc2['share_pos_diff']:+.4f} share_net {fmt_share(cc2['share_net_early'])}->{fmt_share(cc2['share_net_recent'])} "
            f"diff={('%+.4f' % cc2['share_net_diff']) if cc2['share_net_diff'] is not None else 'NA'} "
            f"fixed_share_pos_diff={cc2['fixed_share_pos_diff']:+.4f}")
    checks2601.append(bool(abs(seg2601["2021-23"]["net_log"] + seg2601["2024-26"]["net_log"] - mean_log) < 1e-9))
    conc2601_rec = dict(yearly=yearly2601, segments=seg2601,
        contrast_2024_26_vs_2021_23=con_main, contrast_2024_25_vs_2021_23=con_rob,
        fixed_top5_codes=[syms[i] for i in fixed_top5_idx],
        full_top5_share_net=float(pool_removals["ex_top5"]["topk_share_net_log"]),
        checks_pass=int(sum(checks2601)), checks_total=len(checks2601))
    log(f"CHECKS2601 {uname} {sum(checks2601)}/{len(checks2601)} formal_pass=0 diagnostic_only")


    # ---- 2606 固定top5逐股x逐年贡献: 先assert 2601 fixed_share_pos逐年 ----
    EXP_FIXED2606 = {"odd": [0.1007, 0.2215, 0.0, 0.1420, 0.3147, 0.2003],
                     "even": [0.0, 0.1331, 0.0, 0.1942, 0.1320, 0.3966]}
    years2606 = list(range(2021, 2027))
    got_fixed = [round(yearly2601[str(y)]["fixed_top5_share_pos"], 4) for y in years2606]
    assert got_fixed == EXP_FIXED2606[uname], f"2601 fixed_share_pos repro STOP {got_fixed}"
    log(f"REPRO2601_FIXED {uname} fixed_share_pos_by_year={','.join(f'{v:.4f}' for v in got_fixed)} "
        f"expect={','.join(f'{v:.4f}' for v in EXP_FIXED2606[uname])} "
        f"fixed_codes={','.join(syms[i] for i in fixed_top5_idx)} OK note=fixed_group_full_sample_selected_incl_future_timing_decomp_only")
    checks2606 = []
    def era2606(vals):
        # vals: list aligned years2606
        tot = float(sum(vals)); early = float(sum(vals[:3])); recent = float(sum(vals[3:]))
        pos_vals = [v for v in vals if v > 0]; pos_tot = float(sum(pos_vals))
        hhi = float(sum((v/pos_tot)**2 for v in pos_vals)) if pos_tot > 0 else None
        srt = sorted(pos_vals, reverse=True)
        return dict(total=tot, early_2021_23=early, recent_2024_26=recent,
            early_share_of_total=float(early/tot) if tot != 0 else None,
            recent_share_of_total=float(recent/tot) if tot != 0 else None,
            pos_years_total=pos_tot, n_active=int(sum(1 for v in vals if v != 0)),
            n_pos=int(sum(1 for v in vals if v > 0)), n_neg=int(sum(1 for v in vals if v < 0)),
            n_zero=int(sum(1 for v in vals if v == 0)),
            pos_hhi=hhi, eff_years=float(1.0/hhi) if hhi else None,
            max_pos_year_share=float(srt[0]/pos_tot) if pos_tot > 0 else None,
            top2_pos_years_share=float(sum(srt[:2])/pos_tot) if pos_tot > 0 else None,
            peak_year=int(years2606[int(np.argmax(vals))]))
    matrix2606 = {}
    for i in fixed_top5_idx:
        vals = [float(year_stock[y].get(i, 0.0)) for y in years2606]
        shares = [float(vals[k]/yearly2601[str(years2606[k])]["pos_sum"]) for k in range(6)]
        ranks = []
        for k, y in enumerate(years2606):
            items_y = sorted(year_stock[y].items(), key=lambda kv: -kv[1])
            rk = next((r+1 for r, (j, _) in enumerate(items_y) if j == i), None)
            ranks.append(rk)
        er = era2606(vals)
        matrix2606[syms[i]] = dict(contrib_by_year=dict(zip([str(y) for y in years2606], vals)),
            share_pos_by_year=dict(zip([str(y) for y in years2606], shares)),
            rank_by_year=dict(zip([str(y) for y in years2606], ranks)),
            in_yearly_top5=[bool(r is not None and r <= 5) for r in ranks], **er)
        log(f"MATRIX2606 {uname} code={syms[i]} contrib=" + ",".join(f"{y}:{v:+.4f}" for y, v in zip(years2606, vals))
            + " share_pos=" + ",".join(f"{v:.4f}" for v in shares)
            + " rank=" + ",".join(str(r) if r is not None else "NA" for r in ranks)
            + f" total={er['total']:+.4f} early={er['early_2021_23']:+.4f} recent={er['recent_2024_26']:+.4f}"
            + f" recent_share_total={er['recent_share_of_total']:.4f} n_active={er['n_active']}/6 n_pos={er['n_pos']} n_neg={er['n_neg']} n_zero={er['n_zero']}"
            + f" pos_hhi={er['pos_hhi']:.4f} eff_years={er['eff_years']:.4f} max_pos_year_share={er['max_pos_year_share']:.4f}"
            + f" top2_pos_share={er['top2_pos_years_share']:.4f} peak_year={er['peak_year']}")
    # matrix addup checks
    for k, y in enumerate(years2606):
        col = float(sum(matrix2606[syms[i]]["contrib_by_year"][str(y)] for i in fixed_top5_idx))
        checks2606.append(bool(abs(col - yearly2601[str(y)]["fixed_top5_sum"]) < 1e-9))
    for i in fixed_top5_idx:
        r_full = next(r for r in rows if r["i"] == i)
        checks2606.append(bool(abs(matrix2606[syms[i]]["total"] - r_full["rand_exp_contrib"]) < 1e-9))
    group_vals = [float(yearly2601[str(y)]["fixed_top5_sum"]) for y in years2606]
    group_era = era2606(group_vals)
    log(f"GROUP2606 {uname} contrib_by_year=" + ",".join(f"{y}:{v:+.4f}" for y, v in zip(years2606, group_vals))
        + f" total={group_era['total']:+.4f} early={group_era['early_2021_23']:+.4f} recent={group_era['recent_2024_26']:+.4f}"
        + f" recent_share_total={group_era['recent_share_of_total']:.4f} n_pos_years={group_era['n_pos']}/6 n_zero_years={group_era['n_zero']}"
        + f" pos_hhi={group_era['pos_hhi']:.4f} eff_years={group_era['eff_years']:.4f}"
        + f" max_pos_year_share={group_era['max_pos_year_share']:.4f} top2_pos_share={group_era['top2_pos_years_share']:.4f} peak_year={group_era['peak_year']}")
    # rotation indicators
    fixed_set = set(syms[i] for i in fixed_top5_idx)
    yearly_top5 = {y: list(yearly2601[str(y)]["top5_codes"]) for y in years2606}
    overlap_by_year = {y: int(len(set(yearly_top5[y]) & fixed_set)) for y in years2606}
    overlap_slots = int(sum(overlap_by_year.values())); overlap_rate = overlap_slots/30.0
    from collections import Counter as _Counter
    appear = _Counter(c for y in years2606 for c in yearly_top5[y])
    distinct_top5 = len(appear)
    appear_dist = dict(sorted(_Counter(appear.values()).items()))
    repeat_stocks = {c: int(n) for c, n in sorted(appear.items(), key=lambda kv: (-kv[1], kv[0])) if n >= 2}
    adj_overlap = [int(len(set(yearly_top5[years2606[k]]) & set(yearly_top5[years2606[k+1]]))) for k in range(5)]
    seg_top5_early = list(seg2601["2021-23"]["top5_codes"]); seg_top5_recent = list(seg2601["2024-26"]["top5_codes"])
    seg_overlap = int(len(set(seg_top5_early) & set(seg_top5_recent)))
    seg_early_fixed = int(len(set(seg_top5_early) & fixed_set)); seg_recent_fixed = int(len(set(seg_top5_recent) & fixed_set))
    for y in years2606:
        log(f"OVERLAP2606 {uname} {y}{'残年' if y==2026 else ''} overlap_with_fixed={overlap_by_year[y]}/5 "
            f"fixed_in_top5={','.join([c for c in yearly_top5[y] if c in fixed_set]) or 'none'} top5={','.join(yearly_top5[y])}")
    med_pos_years = float(np.median([matrix2606[syms[i]]["n_pos"] for i in fixed_top5_idx]))
    med_active = float(np.median([matrix2606[syms[i]]["n_active"] for i in fixed_top5_idx]))
    med_eff = float(np.median([matrix2606[syms[i]]["eff_years"] for i in fixed_top5_idx]))
    med_max_share = float(np.median([matrix2606[syms[i]]["max_pos_year_share"] for i in fixed_top5_idx]))
    if overlap_rate >= 0.5 and distinct_top5 <= 15:
        verdict2606_half = "持续(主判据:重合率>=0.5且distinct<=15)"
    elif overlap_rate <= 0.25 and distinct_top5 >= 24:
        verdict2606_half = "轮换(主判据:重合率<=0.25且distinct>=24)"
    else:
        verdict2606_half = "混合/部分轮换(主判据两强条件均未满足)"
    log(f"ROTATION2606 {uname} overlap_slots={overlap_slots}/30 overlap_rate={overlap_rate:.4f} "
        f"distinct_yearly_top5={distinct_top5}/30 appear_dist={appear_dist} repeat_stocks={repeat_stocks} "
        f"adj_overlap={adj_overlap} adj_mean={float(np.mean(adj_overlap)):.4f} "
        f"seg_top5_overlap_early_recent={seg_overlap}/5 seg_early_in_fixed={seg_early_fixed}/5 seg_recent_in_fixed={seg_recent_fixed}/5 "
        f"med_pos_years_fixed={med_pos_years:.4f}/6 med_active_years_fixed={med_active:.4f}/6 "
        f"med_eff_years_fixed={med_eff:.4f} med_max_pos_year_share={med_max_share:.4f} "
        f"group_eff_years={group_era['eff_years']:.4f} verdict_half={verdict2606_half}")
    checks2606.append(bool(overlap_slots == int(sum(sum(matrix2606[syms[i]]["in_yearly_top5"]) for i in fixed_top5_idx))))
    checks2606.append(bool(sum(appear.values()) == 30 and distinct_top5 <= 30))
    rec2606 = dict(fixed_codes=[syms[i] for i in fixed_top5_idx],
        fixed_share_pos_by_year=dict(zip([str(y) for y in years2606], got_fixed)),
        matrix=matrix2606, group=dict(contrib_by_year=dict(zip([str(y) for y in years2606], group_vals)), **group_era),
        overlap_by_year={str(y): overlap_by_year[y] for y in years2606},
        overlap_slots=overlap_slots, overlap_rate=float(overlap_rate),
        distinct_yearly_top5=int(distinct_top5),
        appear_dist={str(k): int(v) for k, v in appear_dist.items()},
        repeat_stocks=repeat_stocks, adj_overlap=adj_overlap,
        adj_mean=float(np.mean(adj_overlap)),
        seg_top5_early=seg_top5_early, seg_top5_recent=seg_top5_recent,
        seg_overlap_early_recent=seg_overlap, seg_early_in_fixed=seg_early_fixed,
        seg_recent_in_fixed=seg_recent_fixed,
        med_pos_years_fixed=med_pos_years, med_active_years_fixed=med_active,
        med_eff_years_fixed=med_eff, med_max_pos_year_share=med_max_share,
        verdict_half=verdict2606_half,
        checks_pass=int(sum(checks2606)), checks_total=len(checks2606))
    log(f"CHECKS2606 {uname} {sum(checks2606)}/{len(checks2606)} formal_pass=0 diagnostic_only")


    # ---- 2611 逐年top5次年贡献: 先assert 2606轮换指标 ----
    EXP_ROT2611 = {"odd": (7, 28, [1,0,0,0,0]), "even": (5, 30, [0,0,0,0,0])}
    assert (overlap_slots, distinct_top5, adj_overlap) == EXP_ROT2611[uname], f"2606 rotation repro STOP {(overlap_slots, distinct_top5, adj_overlap)}"
    log(f"REPRO2606_ROT {uname} overlap_slots={overlap_slots}/30 distinct={distinct_top5}/30 adj_overlap={adj_overlap} expect={EXP_ROT2611[uname]} OK")
    checks2611 = []
    sym_to_i = {syms[i]: i for i in range(len(syms))}
    cohorts2611 = {}; slots2611 = []
    for y in range(2021, 2026):
        ny = y + 1
        codes_y = list(yearly2601[str(y)]["top5_codes"])
        contribs_y = list(yearly2601[str(y)]["top5_contribs"])
        items_ny = sorted(year_stock[ny].items(), key=lambda kv: -kv[1])
        rank_ny = {j: r+1 for r, (j, _) in enumerate(items_ny)}
        pos_sum_ny = float(yearly2601[str(ny)]["pos_sum"])
        rows_y = []
        for code, src_c in zip(codes_y, contribs_y):
            i = sym_to_i[code]
            # source contrib cross-check vs year_stock
            assert abs(float(year_stock[y].get(i, 0.0)) - float(src_c)) < 1e-12, "2611 source contrib mismatch STOP"
            nxt = float(year_stock[ny].get(i, 0.0))
            rk = rank_ny.get(i)
            row = dict(source_year=y, next_year=ny, next_partial=bool(ny==2026), code=code,
                source_contrib=float(src_c), next_contrib=nxt,
                next_share_pos=float(nxt/pos_sum_ny) if pos_sum_ny>0 else None,
                next_rank=(int(rk) if rk is not None else None),
                in_next_top5=bool(rk is not None and rk <= 5),
                active_next=bool(nxt != 0.0), pos_next=bool(nxt > 0.0),
                zero_next=bool(nxt == 0.0), neg_next=bool(nxt < 0.0),
                ratio_next_source=float(nxt/src_c) if src_c != 0 else None)
            rows_y.append(row); slots2611.append(row)
            log(f"NEXT2611 {uname} {y}->{ny}{'残年' if ny==2026 else ''} code={code} source={src_c:+.4f} next={nxt:+.4f} "
                f"next_share_pos={row['next_share_pos']:.4f} next_rank={rk if rk is not None else 'NA'} "
                f"in_next_top5={int(row['in_next_top5'])} active={int(row['active_next'])} pos={int(row['pos_next'])} ratio={row['ratio_next_source']:+.4f}")
        src_sum = float(sum(r["source_contrib"] for r in rows_y)); nxt_sum = float(sum(r["next_contrib"] for r in rows_y))
        own_top5_ny = float(yearly2601[str(ny)]["top5_sum"])
        bench5_ny = float(5.0*yearly2601[str(ny)]["net_log"]/yearly2601[str(ny)]["n_union"]) if yearly2601[str(ny)]["n_union"] else None
        coh = dict(source_year=y, next_year=ny, next_partial=bool(ny==2026), codes=codes_y, rows=rows_y,
            source_sum=src_sum, next_sum=nxt_sum,
            ratio_sum=float(nxt_sum/src_sum) if src_sum!=0 else None,
            next_share_pos_sum=float(nxt_sum/pos_sum_ny) if pos_sum_ny>0 else None,
            next_pos_sum=pos_sum_ny, next_own_top5_sum=own_top5_ny,
            next_vs_own_top5=float(nxt_sum/own_top5_ny) if own_top5_ny!=0 else None,
            bench5_union_mean=bench5_ny,
            n_pos=int(sum(r["pos_next"] for r in rows_y)), n_active=int(sum(r["active_next"] for r in rows_y)),
            n_zero=int(sum(r["zero_next"] for r in rows_y)), n_neg=int(sum(r["neg_next"] for r in rows_y)),
            n_in_next_top5=int(sum(r["in_next_top5"] for r in rows_y)),
            med_ratio=float(np.median([r["ratio_next_source"] for r in rows_y])),
            med_next=float(np.median([r["next_contrib"] for r in rows_y])))
        cohorts2611[str(y)] = coh
        checks2611.append(bool(abs(src_sum - float(yearly2601[str(y)]["top5_sum"])) < 1e-12))
        checks2611.append(bool(coh["n_pos"]+coh["n_zero"]+coh["n_neg"] == 5))
        log(f"COHORT2611 {uname} {y}->{ny}{'残年' if ny==2026 else ''} codes={','.join(codes_y)} source_sum={src_sum:+.4f} next_sum={nxt_sum:+.4f} "
            f"ratio_sum={coh['ratio_sum']:+.4f} next_share_pos_sum={coh['next_share_pos_sum']:.4f} next_vs_own_top5={coh['next_vs_own_top5']:+.4f} "
            f"bench5_union_mean={bench5_ny:+.4f} pos={coh['n_pos']}/5 active={coh['n_active']}/5 zero={coh['n_zero']}/5 neg={coh['n_neg']}/5 "
            f"in_next_top5={coh['n_in_next_top5']}/5 med_ratio={coh['med_ratio']:+.4f} med_next={coh['med_next']:+.4f}")
    def pool2611(years):
        rows_p = [r for r in slots2611 if r["source_year"] in years]
        src_sum = float(sum(r["source_contrib"] for r in rows_p)); nxt_sum = float(sum(r["next_contrib"] for r in rows_p))
        pos_den = float(sum(cohorts2611[str(y)]["next_pos_sum"] for y in years))
        own_den = float(sum(cohorts2611[str(y)]["next_own_top5_sum"] for y in years))
        bench = float(sum(cohorts2611[str(y)]["bench5_union_mean"] for y in years))
        return dict(years=list(years), n_slots=len(rows_p),
            distinct_codes=len(set(r["code"] for r in rows_p)),
            source_sum=src_sum, next_sum=nxt_sum,
            ratio_sum=float(nxt_sum/src_sum) if src_sum!=0 else None,
            next_share_pos_pooled=float(nxt_sum/pos_den) if pos_den>0 else None,
            next_vs_own_top5_pooled=float(nxt_sum/own_den) if own_den!=0 else None,
            bench5_union_mean_sum=bench,
            n_pos=int(sum(r["pos_next"] for r in rows_p)), n_active=int(sum(r["active_next"] for r in rows_p)),
            n_zero=int(sum(r["zero_next"] for r in rows_p)), n_neg=int(sum(r["neg_next"] for r in rows_p)),
            n_in_next_top5=int(sum(r["in_next_top5"] for r in rows_p)),
            med_ratio=float(np.median([r["ratio_next_source"] for r in rows_p])),
            mean_ratio=float(np.mean([r["ratio_next_source"] for r in rows_p])),
            med_next=float(np.median([r["next_contrib"] for r in rows_p])),
            mean_next=float(np.mean([r["next_contrib"] for r in rows_p])),
            mean_source=float(np.mean([r["source_contrib"] for r in rows_p])),
            max_next=float(max(r["next_contrib"] for r in rows_p)),
            min_next=float(min(r["next_contrib"] for r in rows_p)))
    pooled2611 = pool2611(list(range(2021,2026)))
    pooled_ex2611 = pool2611(list(range(2021,2025)))
    pooled_early2611 = pool2611(list(range(2021,2024)))
    pooled_recent2611 = pool2611(list(range(2024,2026)))
    for tag, pp in (("POOLED2611", pooled2611), ("POOLED_EXPARTIAL2611", pooled_ex2611), ("SEG_EARLY2611", pooled_early2611), ("SEG_RECENT2611", pooled_recent2611)):
        log(f"{tag} {uname} years={pp['years'][0]}-{pp['years'][-1]} slots={pp['n_slots']} distinct={pp['distinct_codes']} "
            f"source_sum={pp['source_sum']:+.4f} next_sum={pp['next_sum']:+.4f} ratio_sum={pp['ratio_sum']:+.4f} "
            f"next_share_pos_pooled={pp['next_share_pos_pooled']:.4f} next_vs_own_top5={pp['next_vs_own_top5_pooled']:+.4f} "
            f"bench5_union_mean_sum={pp['bench5_union_mean_sum']:+.4f} pos={pp['n_pos']}/{pp['n_slots']} active={pp['n_active']}/{pp['n_slots']} "
            f"zero={pp['n_zero']}/{pp['n_slots']} neg={pp['n_neg']}/{pp['n_slots']} in_next_top5={pp['n_in_next_top5']}/{pp['n_slots']} "
            f"med_ratio={pp['med_ratio']:+.4f} mean_ratio={pp['mean_ratio']:+.4f} med_next={pp['med_next']:+.4f} mean_next={pp['mean_next']:+.4f} "
            f"mean_source={pp['mean_source']:+.4f} max_next={pp['max_next']:+.4f} min_next={pp['min_next']:+.4f}")
    checks2611.append(bool(pooled2611["n_slots"]==25 and pooled_ex2611["n_slots"]==20))
    checks2611.append(bool(pooled2611["n_in_next_top5"]==int(sum(adj_overlap))))
    checks2611.append(bool(pooled2611["n_pos"]+pooled2611["n_zero"]+pooled2611["n_neg"]==25))
    checks2611.append(bool(abs(pooled2611["source_sum"]-float(sum(cohorts2611[str(y)]["source_sum"] for y in range(2021,2026))))<1e-12))
    checks2611.append(bool(abs(pooled2611["next_sum"]-float(sum(cohorts2611[str(y)]["next_sum"] for y in range(2021,2026))))<1e-12))
    if pooled2611["ratio_sum"] >= 0.5 and pooled2611["n_pos"] >= 13:
        verdict2611_half = "延续(主判据:合计比>=0.5且正槽>=13/25)"
    elif pooled2611["ratio_sum"] <= 0.25 and pooled2611["n_pos"] <= 12:
        verdict2611_half = "熄火(主判据:合计比<=0.25且正槽<=12/25)"
    else:
        verdict2611_half = "混合/部分延续(主判据两强条件均未满足)"
    log(f"VERDICT2611_HALF {uname} ratio_sum={pooled2611['ratio_sum']:+.4f} pos={pooled2611['n_pos']}/25 active={pooled2611['n_active']}/25 "
        f"in_next_top5={pooled2611['n_in_next_top5']}/25 med_ratio={pooled2611['med_ratio']:+.4f} verdict_half={verdict2611_half}")
    rec2611 = dict(cohorts=cohorts2611, pooled=pooled2611, pooled_ex_partial=pooled_ex2611, pooled_early_2021_23=pooled_early2611, pooled_recent_2024_25=pooled_recent2611,
        verdict_half=verdict2611_half, checks_pass=int(sum(checks2611)), checks_total=len(checks2611))
    log(f"CHECKS2611 {uname} {sum(checks2611)}/{len(checks2611)} formal_pass=0 diagnostic_only")


    # ---- 2616 top5次年熄火对照组: 先assert 2611池化指标 ----
    EXP2616 = {"odd": (0.0028, 2, 5, 1), "even": (-0.0603, 2, 7, 0)}
    _exp = EXP2616[uname]
    assert round(pooled2611["ratio_sum"], 4) == _exp[0] and pooled2611["n_pos"] == _exp[1] and pooled2611["n_active"] == _exp[2] and pooled2611["n_in_next_top5"] == _exp[3], f"2611 pooled repro STOP {pooled2611}"
    log(f"REPRO2611 {uname} ratio_sum={pooled2611['ratio_sum']:+.4f} pos={pooled2611['n_pos']}/25 active={pooled2611['n_active']}/25 in_next_top5={pooled2611['n_in_next_top5']}/25 expect={_exp} OK")
    checks2616 = []
    def grp2616(rows_g, pos_den=None):
        n = len(rows_g)
        src = float(sum(r["source_contrib"] for r in rows_g)); nxt = float(sum(r["next_contrib"] for r in rows_g))
        ratios = [r["ratio_next_source"] for r in rows_g if r["source_contrib"] > 0]
        return dict(n_slots=n, distinct_codes=len(set(r["code"] for r in rows_g)),
            source_sum=src, next_sum=nxt,
            ratio_sum=float(nxt/src) if src != 0 else None,
            mean_source=float(src/n) if n else None, mean_next=float(nxt/n) if n else None,
            med_next=float(np.median([r["next_contrib"] for r in rows_g])) if n else None,
            med_source=float(np.median([r["source_contrib"] for r in rows_g])) if n else None,
            next_share_pos_pooled=float(nxt/pos_den) if pos_den else None,
            n_pos=int(sum(r["pos_next"] for r in rows_g)), n_active=int(sum(r["active_next"] for r in rows_g)),
            n_zero=int(sum(r["zero_next"] for r in rows_g)), n_neg=int(sum(r["neg_next"] for r in rows_g)),
            n_in_next_top5=int(sum(r["in_next_top5"] for r in rows_g)),
            pos_rate=float(sum(r["pos_next"] for r in rows_g)/n) if n else None,
            active_rate=float(sum(r["active_next"] for r in rows_g)/n) if n else None,
            zero_rate=float(sum(r["zero_next"] for r in rows_g)/n) if n else None,
            in_next_top5_rate=float(sum(r["in_next_top5"] for r in rows_g)/n) if n else None,
            med_ratio_srcpos=float(np.median(ratios)) if ratios else None,
            n_srcpos=len(ratios),
            max_next=float(max(r["next_contrib"] for r in rows_g)) if n else None,
            min_next=float(min(r["next_contrib"] for r in rows_g)) if n else None)
    cohorts2616 = {}; ctrl_slots = []
    for y in range(2021, 2026):
        ny = y + 1
        top5_idx = set(sym_to_i[c] for c in yearly2601[str(y)]["top5_codes"])
        items_y = sorted(year_stock[y].items(), key=lambda kv: -kv[1])
        rank_y = {j: r+1 for r, (j, _) in enumerate(items_y)}
        items_ny = sorted(year_stock[ny].items(), key=lambda kv: -kv[1])
        rank_ny = {j: r+1 for r, (j, _) in enumerate(items_ny)}
        pos_sum_ny = float(yearly2601[str(ny)]["pos_sum"])
        rows_c = []
        for i, src_c in items_y:
            if i in top5_idx: continue
            nxt = float(year_stock[ny].get(i, 0.0)); rk = rank_ny.get(i)
            row = dict(source_year=y, next_year=ny, next_partial=bool(ny==2026), code=syms[i],
                source_rank=int(rank_y[i]), source_contrib=float(src_c), next_contrib=nxt,
                next_share_pos=float(nxt/pos_sum_ny) if pos_sum_ny>0 else None,
                next_rank=(int(rk) if rk is not None else None),
                in_next_top5=bool(rk is not None and rk <= 5),
                active_next=bool(nxt != 0.0), pos_next=bool(nxt > 0.0),
                zero_next=bool(nxt == 0.0), neg_next=bool(nxt < 0.0),
                ratio_next_source=float(nxt/src_c) if src_c != 0 else None)
            rows_c.append(row); ctrl_slots.append(row)
        # addup: control + top5 = source-year net; control next + top5 next + next-year newcomers = next net (checked pooled below per cohort via newcomers)
        src_net_y = float(yearly2601[str(y)]["net_log"]); top5_src = float(yearly2601[str(y)]["top5_sum"])
        checks2616.append(bool(abs(sum(r["source_contrib"] for r in rows_c) + top5_src - src_net_y) < 1e-9))
        checks2616.append(bool(len(rows_c) + 5 == int(yearly2601[str(y)]["n_union"])))
        strata = dict(all=grp2616(rows_c, pos_sum_ny),
            srcpos=grp2616([r for r in rows_c if r["source_contrib"] > 0], pos_sum_ny),
            srcnonpos=grp2616([r for r in rows_c if r["source_contrib"] <= 0], pos_sum_ny),
            rank6_20=grp2616([r for r in rows_c if 6 <= r["source_rank"] <= 20], pos_sum_ny))
        cohorts2616[str(y)] = dict(source_year=y, next_year=ny, next_partial=bool(ny==2026),
            n_union_source=int(yearly2601[str(y)]["n_union"]), strata=strata, rows=rows_c)
        for sname, gg in strata.items():
            log(f"CTRL2616 {uname} {y}->{ny}{'残年' if ny==2026 else ''} stratum={sname} slots={gg['n_slots']} distinct={gg['distinct_codes']} "
                f"source_sum={gg['source_sum']:+.4f} mean_source={gg['mean_source']:+.4f} next_sum={gg['next_sum']:+.4f} mean_next={gg['mean_next']:+.4f} med_next={gg['med_next']:+.4f} "
                f"ratio_sum={gg['ratio_sum']:+.4f} next_share_pos={gg['next_share_pos_pooled']:.4f} pos={gg['n_pos']}/{gg['n_slots']} pos_rate={gg['pos_rate']:.4f} "
                f"active={gg['n_active']}/{gg['n_slots']} active_rate={gg['active_rate']:.4f} zero={gg['n_zero']} neg={gg['n_neg']} "
                f"in_next_top5={gg['n_in_next_top5']} med_ratio_srcpos={('%+.4f'%gg['med_ratio_srcpos']) if gg['med_ratio_srcpos'] is not None else 'NA'}")
    def pool2616(years):
        rows_p = [r for r in ctrl_slots if r["source_year"] in years]
        pos_den = float(sum(float(yearly2601[str(y+1)]["pos_sum"]) for y in years))
        out = dict(years=list(years),
            all=grp2616(rows_p, pos_den),
            srcpos=grp2616([r for r in rows_p if r["source_contrib"] > 0], pos_den),
            srcnonpos=grp2616([r for r in rows_p if r["source_contrib"] <= 0], pos_den),
            rank6_20=grp2616([r for r in rows_p if 6 <= r["source_rank"] <= 20], pos_den))
        # top5 same years for diff
        trows = [r for r in slots2611 if r["source_year"] in years]
        tg = grp2616(trows, pos_den); out["top5"] = tg
        cg = out["all"]
        out["diff_ctrl_minus_top5"] = dict(
            active_rate=float(cg["active_rate"]-tg["active_rate"]),
            pos_rate=float(cg["pos_rate"]-tg["pos_rate"]),
            mean_next=float(cg["mean_next"]-tg["mean_next"]),
            mean_source=float(cg["mean_source"]-tg["mean_source"]),
            ratio_sum=(float(cg["ratio_sum"]-tg["ratio_sum"]) if cg["ratio_sum"] is not None and tg["ratio_sum"] is not None else None),
            in_next_top5_rate=float(cg["in_next_top5_rate"]-tg["in_next_top5_rate"]))
        return out
    pooled2616 = pool2616(list(range(2021,2026)))
    pooled_ex2616 = pool2616(list(range(2021,2025)))
    pooled_early2616 = pool2616(list(range(2021,2024)))
    pooled_recent2616 = pool2616(list(range(2024,2026)))
    for tag, pp in (("POOLED2616", pooled2616), ("POOLED_EXPARTIAL2616", pooled_ex2616), ("SEG_EARLY2616", pooled_early2616), ("SEG_RECENT2616", pooled_recent2616)):
        for sname in ("all", "srcpos", "srcnonpos", "rank6_20", "top5"):
            gg = pp[sname]
            log(f"{tag} {uname} years={pp['years'][0]}-{pp['years'][-1]} stratum={sname} slots={gg['n_slots']} distinct={gg['distinct_codes']} "
                f"source_sum={gg['source_sum']:+.4f} mean_source={gg['mean_source']:+.4f} med_source={gg['med_source']:+.4f} next_sum={gg['next_sum']:+.4f} mean_next={gg['mean_next']:+.4f} med_next={gg['med_next']:+.4f} "
                f"ratio_sum={gg['ratio_sum']:+.4f} next_share_pos_pooled={gg['next_share_pos_pooled']:.4f} pos={gg['n_pos']}/{gg['n_slots']} pos_rate={gg['pos_rate']:.4f} "
                f"active={gg['n_active']}/{gg['n_slots']} active_rate={gg['active_rate']:.4f} zero={gg['n_zero']} zero_rate={gg['zero_rate']:.4f} neg={gg['n_neg']} "
                f"in_next_top5={gg['n_in_next_top5']} in_next_top5_rate={gg['in_next_top5_rate']:.4f} med_ratio_srcpos={('%+.4f'%gg['med_ratio_srcpos']) if gg['med_ratio_srcpos'] is not None else 'NA'} max_next={gg['max_next']:+.4f} min_next={gg['min_next']:+.4f}")
        dd = pp["diff_ctrl_minus_top5"]
        log(f"DIFF2616 {uname} tag={tag} ctrl_minus_top5 active_rate={dd['active_rate']:+.4f} pos_rate={dd['pos_rate']:+.4f} mean_next={dd['mean_next']:+.4f} mean_source={dd['mean_source']:+.4f} ratio_sum={dd['ratio_sum']:+.4f} in_next_top5_rate={dd['in_next_top5_rate']:+.4f}")
    checks2616.append(bool(pooled2616["all"]["n_pos"]+pooled2616["all"]["n_zero"]+pooled2616["all"]["n_neg"]==pooled2616["all"]["n_slots"]))
    checks2616.append(bool(pooled2616["srcpos"]["n_slots"]+pooled2616["srcnonpos"]["n_slots"]==pooled2616["all"]["n_slots"]))
    checks2616.append(bool(abs(pooled2616["srcpos"]["next_sum"]+pooled2616["srcnonpos"]["next_sum"]-pooled2616["all"]["next_sum"])<1e-9))
    checks2616.append(bool(abs(pooled2616["top5"]["ratio_sum"]-pooled2611["ratio_sum"])<1e-12 and pooled2616["top5"]["n_slots"]==25))
    checks2616.append(bool(pooled_ex2616["top5"]["n_slots"]==20))
    cg = pooled2616["all"]
    ratio_ok_fade = (cg["ratio_sum"] <= 0.25) if cg["source_sum"] > 0 else (cg["next_sum"] <= 0)
    ratio_ok_spec = (cg["ratio_sum"] >= 0.5) if cg["source_sum"] > 0 else False
    if cg["active_rate"] <= 0.5 and cg["pos_rate"] <= 0.5 and ratio_ok_fade:
        verdict2616_half = "池普遍熄火(主判据:对照活跃率<=0.5且正率<=0.5且合计比<=0.25)"
    elif cg["active_rate"] > 0.5 and cg["pos_rate"] > 0.5 and ratio_ok_spec:
        verdict2616_half = "top5特有熄火(主判据:对照活跃率>0.5且正率>0.5且合计比>=0.5)"
    else:
        verdict2616_half = "混合(主判据两强条件均未满足:明示活跃率/正率/合计比哪几项同熄火)"
    log(f"VERDICT2616_HALF {uname} ctrl_active_rate={cg['active_rate']:.4f} ctrl_pos_rate={cg['pos_rate']:.4f} ctrl_ratio_sum={cg['ratio_sum']:+.4f} ctrl_source_sum={cg['source_sum']:+.4f} ctrl_mean_next={cg['mean_next']:+.4f} top5_active_rate={pooled2616['top5']['active_rate']:.4f} top5_pos_rate={pooled2616['top5']['pos_rate']:.4f} top5_ratio_sum={pooled2616['top5']['ratio_sum']:+.4f} top5_mean_next={pooled2616['top5']['mean_next']:+.4f} verdict_half={verdict2616_half}")
    rec2616 = dict(cohorts={k: {kk: vv for kk, vv in v.items() if kk != "rows"} | {"rows": v["rows"]} for k, v in cohorts2616.items()},
        pooled=pooled2616, pooled_ex_partial=pooled_ex2616, pooled_early_2021_23=pooled_early2616, pooled_recent_2024_25=pooled_recent2616,
        verdict_half=verdict2616_half, checks_pass=int(sum(checks2616)), checks_total=len(checks2616))
    log(f"CHECKS2616 {uname} {sum(checks2616)}/{len(checks2616)} formal_pass=0 diagnostic_only")


    # ---- 2621 源年非正层次年转正拆解: 先assert 2616该层池化 ----
    EXP2621 = {"odd": (258, 0.3687, -1.0471, 33, 75, 7), "even": (242, 0.3120, -1.2215, 41, 63, 4)}
    _np16 = pooled2616["srcnonpos"]; _e21 = EXP2621[uname]
    assert _np16["n_slots"] == _e21[0] and round(_np16["next_sum"],4) == _e21[1] and round(_np16["source_sum"],4) == _e21[2] and _np16["n_pos"] == _e21[3] and _np16["n_active"] == _e21[4] and _np16["n_in_next_top5"] == _e21[5], f"2616 srcnonpos repro STOP {_np16}"
    log(f"REPRO2616_SRCNONPOS {uname} slots={_np16['n_slots']} source_sum={_np16['source_sum']:+.4f} next_sum={_np16['next_sum']:+.4f} pos={_np16['n_pos']} active={_np16['n_active']} in_next_top5={_np16['n_in_next_top5']} expect={_e21} OK")
    checks2621 = []
    def conc2621(rows_g):
        n = len(rows_g)
        nxts = sorted([r["next_contrib"] for r in rows_g], reverse=True)
        pos = [x for x in nxts if x > 0]; neg = [x for x in nxts if x < 0]
        gross_pos = float(sum(pos)); gross_neg = float(sum(neg)); net = float(sum(nxts))
        def topk(k):
            v = float(sum(pos[:k]))
            return dict(sum=v, share_gross_pos=float(v/gross_pos) if gross_pos>0 else None,
                        share_net=float(v/net) if net!=0 else None)
        hhi = float(sum((x/gross_pos)**2 for x in pos)) if gross_pos>0 else None
        top_rows = sorted(rows_g, key=lambda r: -r["next_contrib"])[:10]
        return dict(n_slots=n, distinct_codes=len(set(r["code"] for r in rows_g)),
            source_sum=float(sum(r["source_contrib"] for r in rows_g)), next_sum=net,
            mean_next=float(net/n) if n else None,
            med_next=float(np.median([r["next_contrib"] for r in rows_g])) if n else None,
            mean_source=float(sum(r["source_contrib"] for r in rows_g)/n) if n else None,
            gross_pos=gross_pos, gross_neg=gross_neg,
            n_pos=len(pos), n_neg=len(neg), n_zero=int(sum(1 for x in nxts if x==0.0)),
            n_active=int(sum(1 for x in nxts if x!=0.0)),
            pos_rate=float(len(pos)/n) if n else None,
            active_rate=float(sum(1 for x in nxts if x!=0.0)/n) if n else None,
            zero_rate=float(sum(1 for x in nxts if x==0.0)/n) if n else None,
            n_in_next_top5=int(sum(r["in_next_top5"] for r in rows_g)),
            in_next_top5_next_sum=float(sum(r["next_contrib"] for r in rows_g if r["in_next_top5"])),
            in_next_top5_share_gross_pos=float(sum(r["next_contrib"] for r in rows_g if r["in_next_top5"])/gross_pos) if gross_pos>0 else None,
            top1=topk(1), top3=topk(3), top5=topk(5), top10=topk(10),
            hhi_pos=hhi, eff_n_pos=float(1.0/hhi) if hhi else None,
            net_ex_top1=float(net-topk(1)["sum"]), net_ex_top5=float(net-topk(5)["sum"]),
            max_next=float(nxts[0]) if nxts else None, min_next=float(nxts[-1]) if nxts else None,
            top10_rows=[dict(code=r["code"], source_year=r["source_year"], source_contrib=r["source_contrib"],
                             next_contrib=r["next_contrib"], next_rank=r["next_rank"],
                             in_next_top5=r["in_next_top5"]) for r in top_rows])
    np_rows = [r for r in ctrl_slots if r["source_contrib"] <= 0]
    cohorts2621 = {}
    for y in range(2021, 2026):
        rows_y = [r for r in np_rows if r["source_year"] == y]
        g = conc2621(rows_y); cohorts2621[str(y)] = g
        # 对2616逐队列srcnonpos加总核对
        g16 = cohorts2616[str(y)]["strata"]["srcnonpos"]
        checks2621.append(bool(g["n_slots"]==g16["n_slots"] and abs(g["next_sum"]-g16["next_sum"])<1e-9 and abs(g["source_sum"]-g16["source_sum"])<1e-9))
        checks2621.append(bool(abs(g["gross_pos"]+g["gross_neg"]-g["next_sum"])<1e-9 and g["n_pos"]+g["n_zero"]+g["n_neg"]==g["n_slots"]))
        log(f"COHORT2621 {uname} {y}->{y+1}{'残年' if y+1==2026 else ''} slots={g['n_slots']} source_sum={g['source_sum']:+.4f} next_sum={g['next_sum']:+.4f} mean_next={g['mean_next']:+.4f} med_next={g['med_next']:+.4f} gross_pos={g['gross_pos']:+.4f} gross_neg={g['gross_neg']:+.4f} pos={g['n_pos']}/{g['n_slots']} pos_rate={g['pos_rate']:.4f} active={g['n_active']}/{g['n_slots']} active_rate={g['active_rate']:.4f} zero={g['n_zero']} neg={g['n_neg']} in_next_top5={g['n_in_next_top5']} in_top5_share_gross_pos={g['in_next_top5_share_gross_pos']:.4f} top1_share_gross_pos={g['top1']['share_gross_pos']:.4f} top3_share_gross_pos={g['top3']['share_gross_pos']:.4f} top5_share_gross_pos={g['top5']['share_gross_pos']:.4f} top10_share_gross_pos={g['top10']['share_gross_pos']:.4f} hhi_pos={g['hhi_pos']:.4f} eff_n_pos={g['eff_n_pos']:.4f} net_ex_top1={g['net_ex_top1']:+.4f} net_ex_top5={g['net_ex_top5']:+.4f} max_next={g['max_next']:+.4f}")
    def pool2621(years):
        rows_p = [r for r in np_rows if r["source_year"] in years]
        g = conc2621(rows_p); g["years"] = list(years)
        # 逐队列份额(对本池化)
        shares = {}
        for y in years:
            gy = cohorts2621[str(y)]
            shares[str(y)] = dict(next_sum=gy["next_sum"], gross_pos=gy["gross_pos"],
                share_net=float(gy["next_sum"]/g["next_sum"]) if g["next_sum"]!=0 else None,
                share_gross_pos=float(gy["gross_pos"]/g["gross_pos"]) if g["gross_pos"]>0 else None,
                n_slots=gy["n_slots"], n_pos=gy["n_pos"])
        g["cohort_shares"] = shares
        gp_sh = [v["share_gross_pos"] for v in shares.values() if v["share_gross_pos"] is not None]
        g["max_cohort_share_gross_pos"] = float(max(gp_sh)) if gp_sh else None
        g["max_cohort_year"] = int(max(shares, key=lambda k: shares[k]["share_gross_pos"])) if shares else None
        g["max_cohort_share_net"] = float(max(v["share_net"] for v in shares.values())) if shares and g["next_sum"]!=0 else None
        hhi_y = float(sum(x*x for x in gp_sh)) if gp_sh else None
        g["hhi_cohort_gross_pos"] = hhi_y; g["eff_n_cohorts"] = float(1.0/hhi_y) if hhi_y else None
        # 逐代码聚合
        by_code = {}
        for r in rows_p: by_code[r["code"]] = by_code.get(r["code"], 0.0) + r["next_contrib"]
        code_pos = sorted([v for v in by_code.values() if v > 0], reverse=True)
        g["by_code"] = dict(n_codes=len(by_code), n_codes_pos=len(code_pos),
            n_codes_neg=int(sum(1 for v in by_code.values() if v<0)),
            top1_code_sum=float(code_pos[0]) if code_pos else None,
            top1_code_share_gross_pos=float(code_pos[0]/g["gross_pos"]) if code_pos and g["gross_pos"]>0 else None,
            top5_code_sum=float(sum(code_pos[:5])),
            top5_code_share_gross_pos=float(sum(code_pos[:5])/g["gross_pos"]) if g["gross_pos"]>0 else None,
            top_codes=[dict(code=c, next_sum=float(v)) for c, v in sorted(by_code.items(), key=lambda kv: -kv[1])[:5]])
        return g
    pooled2621 = pool2621(list(range(2021,2026)))
    pooled_ex2621 = pool2621(list(range(2021,2025)))
    pooled_early2621 = pool2621(list(range(2021,2024)))
    pooled_recent2621 = pool2621(list(range(2024,2026)))
    for tag, g in (("POOLED2621", pooled2621), ("POOLED_EXPARTIAL2621", pooled_ex2621), ("SEG_EARLY2621", pooled_early2621), ("SEG_RECENT2621", pooled_recent2621)):
        log(f"{tag} {uname} years={g['years'][0]}-{g['years'][-1]} slots={g['n_slots']} distinct={g['distinct_codes']} source_sum={g['source_sum']:+.4f} next_sum={g['next_sum']:+.4f} mean_next={g['mean_next']:+.4f} med_next={g['med_next']:+.4f} gross_pos={g['gross_pos']:+.4f} gross_neg={g['gross_neg']:+.4f} pos={g['n_pos']}/{g['n_slots']} pos_rate={g['pos_rate']:.4f} active={g['n_active']}/{g['n_slots']} active_rate={g['active_rate']:.4f} zero={g['n_zero']} zero_rate={g['zero_rate']:.4f} neg={g['n_neg']} in_next_top5={g['n_in_next_top5']} in_top5_next_sum={g['in_next_top5_next_sum']:+.4f} in_top5_share_gross_pos={g['in_next_top5_share_gross_pos']:.4f} top1_sum={g['top1']['sum']:+.4f} top1_share_gross_pos={g['top1']['share_gross_pos']:.4f} top1_share_net={g['top1']['share_net']:.4f} top3_share_gross_pos={g['top3']['share_gross_pos']:.4f} top5_sum={g['top5']['sum']:+.4f} top5_share_gross_pos={g['top5']['share_gross_pos']:.4f} top5_share_net={g['top5']['share_net']:.4f} top10_share_gross_pos={g['top10']['share_gross_pos']:.4f} hhi_pos={g['hhi_pos']:.4f} eff_n_pos={g['eff_n_pos']:.4f} net_ex_top1={g['net_ex_top1']:+.4f} net_ex_top5={g['net_ex_top5']:+.4f} max_cohort_year={g['max_cohort_year']} max_cohort_share_gross_pos={g['max_cohort_share_gross_pos']:.4f} max_cohort_share_net={g['max_cohort_share_net']:.4f} hhi_cohort={g['hhi_cohort_gross_pos']:.4f} eff_n_cohorts={g['eff_n_cohorts']:.4f} codes={g['by_code']['n_codes']} codes_pos={g['by_code']['n_codes_pos']} top1_code_share_gross_pos={g['by_code']['top1_code_share_gross_pos']:.4f} top5_code_share_gross_pos={g['by_code']['top5_code_share_gross_pos']:.4f} max_next={g['max_next']:+.4f} min_next={g['min_next']:+.4f}")
        for y in g["years"]:
            sh = g["cohort_shares"][str(y)]
            log(f"SHARE2621 {uname} tag={tag} cohort={y}->{y+1} slots={sh['n_slots']} pos={sh['n_pos']} next_sum={sh['next_sum']:+.4f} share_net={sh['share_net']:.4f} gross_pos={sh['gross_pos']:+.4f} share_gross_pos={sh['share_gross_pos']:.4f}")
    checks2621.append(bool(pooled2621["n_slots"]==_np16["n_slots"] and abs(pooled2621["next_sum"]-_np16["next_sum"])<1e-9))
    checks2621.append(bool(abs(sum(cohorts2621[str(y)]["next_sum"] for y in range(2021,2026))-pooled2621["next_sum"])<1e-9))
    checks2621.append(bool(abs(sum(v["share_gross_pos"] for v in pooled2621["cohort_shares"].values())-1.0)<1e-9))
    checks2621.append(bool(pooled_ex2621["n_slots"]==pooled2621["n_slots"]-cohorts2621["2025"]["n_slots"]))
    checks2621.append(bool(pooled2621["top1"]["sum"]<=pooled2621["top3"]["sum"]<=pooled2621["top5"]["sum"]<=pooled2621["top10"]["sum"]<=pooled2621["gross_pos"]+1e-12))
    _mc = pooled2621["max_cohort_share_gross_pos"]; _t5 = pooled2621["top5"]["share_gross_pos"]
    if _mc >= 0.5 or _t5 >= 0.5:
        verdict2621_half = "高度集中(判读:最大队列毛正份额>=0.5或top5正槽份额>=0.5)"
    elif _mc < 0.25 and _t5 < 0.25:
        verdict2621_half = "分散(判读:最大队列与top5正槽毛正份额均<0.25)"
    else:
        verdict2621_half = "中等集中/混合(判读:两强条件均未满足,明示队列/top5份额)"
    log(f"VERDICT2621_HALF {uname} next_sum={pooled2621['next_sum']:+.4f} gross_pos={pooled2621['gross_pos']:+.4f} max_cohort_year={pooled2621['max_cohort_year']} max_cohort_share_gross_pos={_mc:.4f} max_cohort_share_net={pooled2621['max_cohort_share_net']:.4f} top1_share_gross_pos={pooled2621['top1']['share_gross_pos']:.4f} top5_share_gross_pos={_t5:.4f} top10_share_gross_pos={pooled2621['top10']['share_gross_pos']:.4f} eff_n_pos={pooled2621['eff_n_pos']:.4f} eff_n_cohorts={pooled2621['eff_n_cohorts']:.4f} net_ex_top1={pooled2621['net_ex_top1']:+.4f} net_ex_top5={pooled2621['net_ex_top5']:+.4f} verdict_half={verdict2621_half}")
    rec2621 = dict(cohorts=cohorts2621, pooled=pooled2621, pooled_ex_partial=pooled_ex2621,
        pooled_early_2021_23=pooled_early2621, pooled_recent_2024_25=pooled_recent2621,
        verdict_half=verdict2621_half, checks_pass=int(sum(checks2621)), checks_total=len(checks2621))
    log(f"CHECKS2621 {uname} {sum(checks2621)}/{len(checks2621)} formal_pass=0 diagnostic_only")


    # ---- 2626 非正层top正槽再下一年: 先assert 2621池化top ----
    EXP2626 = {"odd": (0.3011, 0.5625, 0.7797), "even": (0.2249, 0.5232, 0.6638)}
    _e26 = EXP2626[uname]
    assert round(pooled2621["top5"]["sum"],4)==_e26[0] and round(pooled2621["top5"]["share_gross_pos"],4)==_e26[1] and round(pooled2621["top10"]["share_gross_pos"],4)==_e26[2], f"2621 top repro STOP {pooled2621['top5']} {pooled2621['top10']}"
    log(f"REPRO2621_TOP {uname} top5_sum={pooled2621['top5']['sum']:+.4f} top5_share_gross_pos={pooled2621['top5']['share_gross_pos']:.4f} top10_sum={pooled2621['top10']['sum']:+.4f} top10_share_gross_pos={pooled2621['top10']['share_gross_pos']:.4f} expect={_e26} OK")
    checks2626 = []
    pos_rows2626 = sorted([r for r in np_rows if r["next_contrib"] > 0], key=lambda r: (-r["next_contrib"], r["source_year"], r["code"]))
    checks2626.append(bool(len(pos_rows2626) == pooled2621["n_pos"]))
    checks2626.append(bool(abs(sum(r["next_contrib"] for r in pos_rows2626[:5]) - pooled2621["top5"]["sum"]) < 1e-12))
    checks2626.append(bool(abs(sum(r["next_contrib"] for r in pos_rows2626[:10]) - pooled2621["top10"]["sum"]) < 1e-12))
    # 再下一年排名缓存
    rank_by_year2626 = {}
    for _y in range(2021, 2027):
        _items = sorted(year_stock[_y].items(), key=lambda kv: -kv[1])
        rank_by_year2626[_y] = {j: r+1 for r, (j, _) in enumerate(_items)}
    def slot2626(rank, r):
        sy = int(r["source_year"]); by = sy + 1; ny2 = sy + 2
        i = sym_to_i[r["code"]]
        observable = bool(ny2 <= 2026)
        nn = float(year_stock[ny2].get(i, 0.0)) if observable else None
        rk = rank_by_year2626[ny2].get(i) if observable else None
        pos_den = float(yearly2601[str(ny2)]["pos_sum"]) if observable else None
        return dict(rank=int(rank), code=r["code"], source_year=sy, burst_year=by,
            burst_partial=bool(by==2026), nextnext_year=ny2, nextnext_partial=bool(ny2==2026),
            observable=observable, source_contrib=float(r["source_contrib"]),
            burst_contrib=float(r["next_contrib"]), burst_rank=r["next_rank"],
            in_burst_top5=bool(r["in_next_top5"]), nextnext_contrib=nn,
            nextnext_rank=(int(rk) if rk is not None else None),
            in_nextnext_top5=(bool(rk is not None and rk <= 5) if observable else None),
            nextnext_share_pos=(float(nn/pos_den) if observable and pos_den else None),
            ratio_nextnext_burst=(float(nn/r["next_contrib"]) if observable else None),
            active_nextnext=(bool(nn != 0.0) if observable else None),
            pos_nextnext=(bool(nn > 0.0) if observable else None),
            zero_nextnext=(bool(nn == 0.0) if observable else None),
            neg_nextnext=(bool(nn < 0.0) if observable else None))
    def agg2626(rows):
        obs = [r for r in rows if r["observable"]]; un = [r for r in rows if not r["observable"]]
        burst_all = float(sum(r["burst_contrib"] for r in rows))
        burst_obs = float(sum(r["burst_contrib"] for r in obs))
        burst_un = float(sum(r["burst_contrib"] for r in un))
        nn_sum = float(sum(r["nextnext_contrib"] for r in obs)) if obs else None
        n_obs = len(obs)
        def cnt(k): return int(sum(1 for r in obs if r[k]))
        return dict(n_top=len(rows), n_observable=n_obs, n_unavailable=len(un),
            distinct_codes=len(set(r["code"] for r in rows)),
            distinct_observable=len(set(r["code"] for r in obs)),
            burst_sum_all=burst_all, burst_sum_observable=burst_obs, burst_sum_unavailable=burst_un,
            unavailable_share_burst_all=float(burst_un/burst_all) if burst_all else None,
            nextnext_sum=nn_sum,
            ratio_sum=float(nn_sum/burst_obs) if obs and burst_obs else None,
            mean_nextnext=float(nn_sum/n_obs) if n_obs else None,
            med_nextnext=float(np.median([r["nextnext_contrib"] for r in obs])) if n_obs else None,
            med_ratio=float(np.median([r["ratio_nextnext_burst"] for r in obs])) if n_obs else None,
            mean_burst_observable=float(burst_obs/n_obs) if n_obs else None,
            n_pos=cnt("pos_nextnext"), n_active=cnt("active_nextnext"),
            n_zero=cnt("zero_nextnext"), n_neg=cnt("neg_nextnext"),
            pos_rate=float(cnt("pos_nextnext")/n_obs) if n_obs else None,
            active_rate=float(cnt("active_nextnext")/n_obs) if n_obs else None,
            zero_rate=float(cnt("zero_nextnext")/n_obs) if n_obs else None,
            n_in_nextnext_top5=int(sum(1 for r in obs if r["in_nextnext_top5"])),
            max_nextnext=float(max(r["nextnext_contrib"] for r in obs)) if n_obs else None,
            min_nextnext=float(min(r["nextnext_contrib"] for r in obs)) if n_obs else None,
            burst_year_counts={str(y): int(sum(1 for r in rows if r["burst_year"]==y)) for y in sorted(set(r["burst_year"] for r in rows))})
    tiers2626 = {}
    for tname, lo, hi in (("top5",0,5),("top10",0,10),("rank6_10",5,10)):
        rows = [slot2626(rank, r) for rank, r in enumerate(pos_rows2626[lo:hi], start=lo+1)]
        for r in rows:
            if r["observable"]:
                log(f"SLOT2626 {uname} tier={tname} rank={r['rank']} code={r['code']} source={r['source_year']}({r['source_contrib']:+.4f}) burst={r['burst_year']}{'残年' if r['burst_partial'] else ''} burst_contrib={r['burst_contrib']:+.4f} burst_rank={r['burst_rank']} in_burst_top5={int(r['in_burst_top5'])} nextnext={r['nextnext_year']}{'残年' if r['nextnext_partial'] else ''} nextnext_contrib={r['nextnext_contrib']:+.4f} ratio={r['ratio_nextnext_burst']:+.4f} nextnext_rank={r['nextnext_rank'] if r['nextnext_rank'] is not None else 'NA'} in_nextnext_top5={int(r['in_nextnext_top5'])} nextnext_share_pos={r['nextnext_share_pos']:.4f} pos={int(r['pos_nextnext'])} active={int(r['active_nextnext'])}")
            else:
                log(f"SLOT2626 {uname} tier={tname} rank={r['rank']} code={r['code']} source={r['source_year']}({r['source_contrib']:+.4f}) burst={r['burst_year']}残年 burst_contrib={r['burst_contrib']:+.4f} burst_rank={r['burst_rank']} in_burst_top5={int(r['in_burst_top5'])} nextnext={r['nextnext_year']}不可观测 nextnext_contrib=NA ratio=NA")
        agg = agg2626(rows)
        # 剔2026残年再下一年(只源<=2023)描述
        agg_expartial = agg2626([r for r in rows if r["nextnext_year"] <= 2025])
        # 逐爆发队列描述
        by_burst = {}
        for by in sorted(set(r["burst_year"] for r in rows)):
            by_burst[str(by)] = agg2626([r for r in rows if r["burst_year"]==by])
        if agg["ratio_sum"] is not None and agg["ratio_sum"] <= 0.25 and agg["pos_rate"] <= 0.5:
            verdict_tier = "熄火(合计比<=0.25且正率<=0.5)"
        elif agg["ratio_sum"] is not None and agg["ratio_sum"] >= 0.5 and agg["pos_rate"] > 0.5:
            verdict_tier = "延续(合计比>=0.5且正率>0.5)"
        else:
            verdict_tier = "混合(两强条件均未满足)"
        tiers2626[tname] = dict(rows=rows, agg=agg, agg_ex_partial_nextnext=agg_expartial,
            by_burst_year=by_burst, verdict_tier=verdict_tier)
        log(f"TIER2626 {uname} tier={tname} n_top={agg['n_top']} n_observable={agg['n_observable']} n_unavailable={agg['n_unavailable']} distinct={agg['distinct_codes']} burst_all={agg['burst_sum_all']:+.4f} burst_obs={agg['burst_sum_observable']:+.4f} burst_unavail={agg['burst_sum_unavailable']:+.4f} unavail_share_burst={agg['unavailable_share_burst_all']:.4f} nextnext_sum={agg['nextnext_sum']:+.4f} ratio_sum={agg['ratio_sum']:+.4f} med_ratio={agg['med_ratio']:+.4f} mean_nextnext={agg['mean_nextnext']:+.4f} med_nextnext={agg['med_nextnext']:+.4f} pos={agg['n_pos']}/{agg['n_observable']} pos_rate={agg['pos_rate']:.4f} active={agg['n_active']}/{agg['n_observable']} active_rate={agg['active_rate']:.4f} zero={agg['n_zero']} neg={agg['n_neg']} in_nextnext_top5={agg['n_in_nextnext_top5']}/{agg['n_observable']} burst_year_counts={agg['burst_year_counts']} verdict_tier={verdict_tier}")
        ea = agg_expartial
        if ea["n_observable"]:
            log(f"TIER2626_EXPARTIAL {uname} tier={tname} note=只源<=2023再下一年<=2025全年度 n_observable={ea['n_observable']} burst_obs={ea['burst_sum_observable']:+.4f} nextnext_sum={ea['nextnext_sum']:+.4f} ratio_sum={ea['ratio_sum']:+.4f} pos={ea['n_pos']}/{ea['n_observable']} pos_rate={ea['pos_rate']:.4f} active_rate={ea['active_rate']:.4f}")
        else:
            log(f"TIER2626_EXPARTIAL {uname} tier={tname} note=只源<=2023 n_observable=0 ratio=NA")
        for by, ba in by_burst.items():
            if ba["n_observable"]:
                log(f"BURST2626 {uname} tier={tname} burst_year={by} n_top={ba['n_top']} n_observable={ba['n_observable']} burst_obs={ba['burst_sum_observable']:+.4f} nextnext_sum={ba['nextnext_sum']:+.4f} ratio_sum={ba['ratio_sum']:+.4f} pos={ba['n_pos']}/{ba['n_observable']}")
            else:
                log(f"BURST2626 {uname} tier={tname} burst_year={by} n_top={ba['n_top']} n_observable=0 burst_all={ba['burst_sum_all']:+.4f} nextnext=NA")
    checks2626.append(bool(tiers2626["top10"]["agg"]["n_top"]==10 and tiers2626["top5"]["agg"]["n_top"]==5))
    checks2626.append(bool(abs(tiers2626["top5"]["agg"]["burst_sum_all"]+tiers2626["rank6_10"]["agg"]["burst_sum_all"]-tiers2626["top10"]["agg"]["burst_sum_all"])<1e-12))
    checks2626.append(bool(tiers2626["top5"]["agg"]["n_observable"]+tiers2626["rank6_10"]["agg"]["n_observable"]==tiers2626["top10"]["agg"]["n_observable"]))
    checks2626.append(bool(abs((tiers2626["top5"]["agg"]["nextnext_sum"] or 0)+(tiers2626["rank6_10"]["agg"]["nextnext_sum"] or 0)-(tiers2626["top10"]["agg"]["nextnext_sum"] or 0))<1e-12))
    for _tn in ("top5","top10"):
        _a = tiers2626[_tn]["agg"]
        checks2626.append(bool(_a["n_pos"]+_a["n_zero"]+_a["n_neg"]==_a["n_observable"] and _a["n_observable"]+_a["n_unavailable"]==_a["n_top"]))
        checks2626.append(bool(abs(_a["burst_sum_observable"]+_a["burst_sum_unavailable"]-_a["burst_sum_all"])<1e-12))
    _v5 = tiers2626["top5"]["verdict_tier"]; _v10 = tiers2626["top10"]["verdict_tier"]
    if _v5.startswith("熄火") and _v10.startswith("熄火"):
        verdict2626_half = "熄火(两档同判熄火)"
    elif _v5.startswith("延续") and _v10.startswith("延续"):
        verdict2626_half = "延续(两档同判延续)"
    else:
        verdict2626_half = f"混合/两档不一致(top5:{_v5} top10:{_v10})"
    log(f"VERDICT2626_HALF {uname} top5_ratio={tiers2626['top5']['agg']['ratio_sum']:+.4f} top5_pos={tiers2626['top5']['agg']['n_pos']}/{tiers2626['top5']['agg']['n_observable']} top10_ratio={tiers2626['top10']['agg']['ratio_sum']:+.4f} top10_pos={tiers2626['top10']['agg']['n_pos']}/{tiers2626['top10']['agg']['n_observable']} verdict_half={verdict2626_half}")
    rec2626 = dict(tiers=tiers2626, verdict_half=verdict2626_half,
        checks_pass=int(sum(checks2626)), checks_total=len(checks2626))
    log(f"CHECKS2626 {uname} {sum(checks2626)}/{len(checks2626)} formal_pass=0 diagnostic_only")


    # ---- 2631 非正层非top正槽再下一年对照: 先assert 2626四格 ----
    EXP2631 = {"odd": (-0.0906, -0.0654), "even": (-0.0527, -0.1082)}
    _e31 = EXP2631[uname]
    assert round(tiers2626["top5"]["agg"]["ratio_sum"],4)==_e31[0] and round(tiers2626["top10"]["agg"]["ratio_sum"],4)==_e31[1], f"2626 ratio repro STOP {tiers2626['top5']['agg']} {tiers2626['top10']['agg']}"
    log(f"REPRO2626_RATIO {uname} top5_ratio={tiers2626['top5']['agg']['ratio_sum']:+.4f} top10_ratio={tiers2626['top10']['agg']['ratio_sum']:+.4f} expect={_e31} OK")
    checks2631 = []
    tiers2631 = {}
    for tname, lo in (("nontop5",5),("nontop10",10),("all_pos",0)):
        rows = [slot2626(rank, r) for rank, r in enumerate(pos_rows2626[lo:], start=lo+1)]
        if tname == "nontop5":
            for r in rows:
                if r["observable"]:
                    log(f"SLOT2631 {uname} tier={tname} rank={r['rank']} code={r['code']} source={r['source_year']}({r['source_contrib']:+.4f}) burst={r['burst_year']}{'残年' if r['burst_partial'] else ''} burst_contrib={r['burst_contrib']:+.4f} burst_rank={r['burst_rank']} in_burst_top5={int(r['in_burst_top5'])} nextnext={r['nextnext_year']}{'残年' if r['nextnext_partial'] else ''} nextnext_contrib={r['nextnext_contrib']:+.4f} ratio={r['ratio_nextnext_burst']:+.4f} nextnext_rank={r['nextnext_rank'] if r['nextnext_rank'] is not None else 'NA'} in_nextnext_top5={int(r['in_nextnext_top5'])} nextnext_share_pos={r['nextnext_share_pos']:.4f} pos={int(r['pos_nextnext'])} active={int(r['active_nextnext'])}")
                else:
                    log(f"SLOT2631 {uname} tier={tname} rank={r['rank']} code={r['code']} source={r['source_year']}({r['source_contrib']:+.4f}) burst={r['burst_year']}残年 burst_contrib={r['burst_contrib']:+.4f} burst_rank={r['burst_rank']} in_burst_top5={int(r['in_burst_top5'])} nextnext={r['nextnext_year']}不可观测 nextnext_contrib=NA ratio=NA")
        agg = agg2626(rows)
        agg_expartial = agg2626([r for r in rows if r["nextnext_year"] <= 2025])
        by_burst = {}
        for by in sorted(set(r["burst_year"] for r in rows)):
            by_burst[str(by)] = agg2626([r for r in rows if r["burst_year"]==by])
        if agg["ratio_sum"] is not None and agg["ratio_sum"] <= 0.25 and agg["pos_rate"] <= 0.5:
            verdict_tier = "熄火(合计比<=0.25且正率<=0.5)"
        elif agg["ratio_sum"] is not None and agg["ratio_sum"] >= 0.5 and agg["pos_rate"] > 0.5:
            verdict_tier = "延续(合计比>=0.5且正率>0.5)"
        else:
            verdict_tier = "混合(两强条件均未满足)"
        tiers2631[tname] = dict(rows=rows, agg=agg, agg_ex_partial_nextnext=agg_expartial,
            by_burst_year=by_burst, verdict_tier=verdict_tier)
        log(f"TIER2631 {uname} tier={tname} n={agg['n_top']} n_observable={agg['n_observable']} n_unavailable={agg['n_unavailable']} distinct={agg['distinct_codes']} burst_all={agg['burst_sum_all']:+.4f} burst_obs={agg['burst_sum_observable']:+.4f} burst_unavail={agg['burst_sum_unavailable']:+.4f} unavail_share_burst={agg['unavailable_share_burst_all']:.4f} nextnext_sum={agg['nextnext_sum']:+.4f} ratio_sum={agg['ratio_sum']:+.4f} med_ratio={agg['med_ratio']:+.4f} mean_nextnext={agg['mean_nextnext']:+.4f} med_nextnext={agg['med_nextnext']:+.4f} mean_burst_obs={agg['mean_burst_observable']:+.4f} pos={agg['n_pos']}/{agg['n_observable']} pos_rate={agg['pos_rate']:.4f} active={agg['n_active']}/{agg['n_observable']} active_rate={agg['active_rate']:.4f} zero={agg['n_zero']} neg={agg['n_neg']} in_nextnext_top5={agg['n_in_nextnext_top5']}/{agg['n_observable']} burst_year_counts={agg['burst_year_counts']} verdict_tier={verdict_tier}")
        ea = agg_expartial
        if ea["n_observable"]:
            log(f"TIER2631_EXPARTIAL {uname} tier={tname} note=只源<=2023再下一年<=2025全年度 n_observable={ea['n_observable']} burst_obs={ea['burst_sum_observable']:+.4f} nextnext_sum={ea['nextnext_sum']:+.4f} ratio_sum={ea['ratio_sum']:+.4f} pos={ea['n_pos']}/{ea['n_observable']} pos_rate={ea['pos_rate']:.4f} active_rate={ea['active_rate']:.4f}")
        else:
            log(f"TIER2631_EXPARTIAL {uname} tier={tname} note=只源<=2023 n_observable=0 ratio=NA")
        for by, ba in by_burst.items():
            if ba["n_observable"]:
                log(f"BURST2631 {uname} tier={tname} burst_year={by} n={ba['n_top']} n_observable={ba['n_observable']} burst_obs={ba['burst_sum_observable']:+.4f} nextnext_sum={ba['nextnext_sum']:+.4f} ratio_sum={ba['ratio_sum']:+.4f} pos={ba['n_pos']}/{ba['n_observable']}")
            else:
                log(f"BURST2631 {uname} tier={tname} burst_year={by} n={ba['n_top']} n_observable=0 burst_all={ba['burst_sum_all']:+.4f} nextnext=NA")
    _np = len(pos_rows2626)
    checks2631.append(bool(tiers2631["all_pos"]["agg"]["n_top"]==_np and tiers2631["nontop5"]["agg"]["n_top"]==_np-5 and tiers2631["nontop10"]["agg"]["n_top"]==_np-10))
    checks2631.append(bool(abs(tiers2631["all_pos"]["agg"]["burst_sum_all"]-pooled2621["gross_pos"])<1e-12))
    for _top, _non in (("top5","nontop5"),("top10","nontop10")):
        _ta, _na, _aa = tiers2626[_top]["agg"], tiers2631[_non]["agg"], tiers2631["all_pos"]["agg"]
        checks2631.append(bool(abs(_ta["burst_sum_all"]+_na["burst_sum_all"]-_aa["burst_sum_all"])<1e-12))
        checks2631.append(bool(_ta["n_observable"]+_na["n_observable"]==_aa["n_observable"] and _ta["n_unavailable"]+_na["n_unavailable"]==_aa["n_unavailable"]))
        checks2631.append(bool(abs((_ta["nextnext_sum"] or 0)+(_na["nextnext_sum"] or 0)-(_aa["nextnext_sum"] or 0))<1e-12))
    checks2631.append(bool(abs(tiers2626["rank6_10"]["agg"]["burst_sum_all"]+tiers2631["nontop10"]["agg"]["burst_sum_all"]-tiers2631["nontop5"]["agg"]["burst_sum_all"])<1e-12))
    checks2631.append(bool(abs((tiers2626["rank6_10"]["agg"]["nextnext_sum"] or 0)+(tiers2631["nontop10"]["agg"]["nextnext_sum"] or 0)-(tiers2631["nontop5"]["agg"]["nextnext_sum"] or 0))<1e-12))
    for _tn in ("nontop5","nontop10","all_pos"):
        _a = tiers2631[_tn]["agg"]
        checks2631.append(bool(_a["n_pos"]+_a["n_zero"]+_a["n_neg"]==_a["n_observable"] and _a["n_observable"]+_a["n_unavailable"]==_a["n_top"]))
        checks2631.append(bool(abs(_a["burst_sum_observable"]+_a["burst_sum_unavailable"]-_a["burst_sum_all"])<1e-12))
    _vn5 = tiers2631["nontop5"]["verdict_tier"]; _vn10 = tiers2631["nontop10"]["verdict_tier"]
    if _vn5.startswith("熄火") and _vn10.startswith("熄火"):
        verdict2631_half = "熄火(两互补档同判熄火)"
    elif _vn5.startswith("延续") and _vn10.startswith("延续"):
        verdict2631_half = "延续(两互补档同判延续)"
    else:
        verdict2631_half = f"混合/两档不一致(nontop5:{_vn5} nontop10:{_vn10})"
    log(f"VERDICT2631_HALF {uname} nontop5_ratio={tiers2631['nontop5']['agg']['ratio_sum']:+.4f} nontop5_pos={tiers2631['nontop5']['agg']['n_pos']}/{tiers2631['nontop5']['agg']['n_observable']} nontop10_ratio={tiers2631['nontop10']['agg']['ratio_sum']:+.4f} nontop10_pos={tiers2631['nontop10']['agg']['n_pos']}/{tiers2631['nontop10']['agg']['n_observable']} top5_ratio={tiers2626['top5']['agg']['ratio_sum']:+.4f} top10_ratio={tiers2626['top10']['agg']['ratio_sum']:+.4f} diff_nontop5_minus_top5={tiers2631['nontop5']['agg']['ratio_sum']-tiers2626['top5']['agg']['ratio_sum']:+.4f} diff_nontop10_minus_top10={tiers2631['nontop10']['agg']['ratio_sum']-tiers2626['top10']['agg']['ratio_sum']:+.4f} verdict_half={verdict2631_half}")
    rec2631 = dict(tiers=tiers2631, verdict_half=verdict2631_half,
        checks_pass=int(sum(checks2631)), checks_total=len(checks2631))
    log(f"CHECKS2631 {uname} {sum(checks2631)}/{len(checks2631)} formal_pass=0 diagnostic_only")


    # ---- 2636 正槽熄火全层汇总: 先assert 2626/2631四格+全层比 ----
    EXP2636 = {"odd": (-0.0906, -0.0654, -0.0400, -0.0853, -0.0693),
               "even": (-0.0527, -0.1082, -0.0381, 0.0529, -0.0453)}
    _e36 = EXP2636[uname]
    _got36 = (round(tiers2626["top5"]["agg"]["ratio_sum"],4), round(tiers2626["top10"]["agg"]["ratio_sum"],4),
              round(tiers2631["nontop5"]["agg"]["ratio_sum"],4), round(tiers2631["nontop10"]["agg"]["ratio_sum"],4),
              round(tiers2631["all_pos"]["agg"]["ratio_sum"],4))
    assert _got36 == _e36, f"2626/2631 ratio repro STOP {_got36} vs {_e36}"
    log(f"REPRO2636_RATIO {uname} top5={_got36[0]:+.4f} top10={_got36[1]:+.4f} nontop5={_got36[2]:+.4f} nontop10={_got36[3]:+.4f} all_pos={_got36[4]:+.4f} expect={_e36} OK")
    checks2636 = []
    rows2636 = [slot2626(rank, r) for rank, r in enumerate(pos_rows2626, start=1)]
    for r in rows2636:
        if r["observable"]:
            log(f"SLOT2636 {uname} rank={r['rank']} code={r['code']} source={r['source_year']}({r['source_contrib']:+.4f}) burst={r['burst_year']}{'残年' if r['burst_partial'] else ''} burst_contrib={r['burst_contrib']:+.4f} nextnext={r['nextnext_year']}{'残年' if r['nextnext_partial'] else ''} nextnext_contrib={r['nextnext_contrib']:+.4f} ratio={r['ratio_nextnext_burst']:+.4f} in_nextnext_top5={int(r['in_nextnext_top5'])} pos={int(r['pos_nextnext'])} active={int(r['active_nextnext'])}")
        else:
            log(f"SLOT2636 {uname} rank={r['rank']} code={r['code']} source={r['source_year']}({r['source_contrib']:+.4f}) burst={r['burst_year']}残年 burst_contrib={r['burst_contrib']:+.4f} nextnext={r['nextnext_year']}不可观测 nextnext_contrib=NA ratio=NA")
    full2636 = agg2626(rows2636)
    full_ex2636 = agg2626([r for r in rows2636 if r["nextnext_year"] <= 2025])
    by_burst2636 = {}
    for by in sorted(set(r["burst_year"] for r in rows2636)):
        by_burst2636[str(by)] = agg2626([r for r in rows2636 if r["burst_year"] == by])
    _fa = full2636
    if _fa["ratio_sum"] is not None and _fa["ratio_sum"] <= 0.25 and _fa["pos_rate"] <= 0.5:
        verdict2636_half = "熄火(合计比<=0.25且正率<=0.5)"
    elif _fa["ratio_sum"] is not None and _fa["ratio_sum"] >= 0.5 and _fa["pos_rate"] > 0.5:
        verdict2636_half = "延续(合计比>=0.5且正率>0.5)"
    else:
        verdict2636_half = "混合(两强条件均未满足)"
    strength2636 = dict(ratio_sum=_fa["ratio_sum"], decay=float(1.0-_fa["ratio_sum"]),
        gap_to_fade_bound=float(0.25-_fa["ratio_sum"]), gap_to_cont_bound=float(0.5-_fa["ratio_sum"]),
        med_ratio=_fa["med_ratio"], zero_rate=_fa["zero_rate"], active_rate=_fa["active_rate"],
        pos_rate=_fa["pos_rate"], nextnext_sum=_fa["nextnext_sum"], mean_nextnext=_fa["mean_nextnext"])
    posshare2636 = dict(
        burst_pos_share_srcnonpos=float(pooled2621["n_pos"]/pooled2621["n_slots"]),
        n_pos_burst=int(pooled2621["n_pos"]), n_slots_srcnonpos=int(pooled2621["n_slots"]),
        nextnext_pos_rate=_fa["pos_rate"], n_pos_nextnext=_fa["n_pos"], n_observable=_fa["n_observable"],
        nextnext_pos_share_active=float(_fa["n_pos"]/_fa["n_active"]) if _fa["n_active"] else None,
        n_active_nextnext=_fa["n_active"],
        observable_share=float(_fa["n_observable"]/_fa["n_top"]),
        unavailable_share_burst=_fa["unavailable_share_burst_all"])
    log(f"FULL2636 {uname} n={_fa['n_top']} n_observable={_fa['n_observable']} n_unavailable={_fa['n_unavailable']} distinct={_fa['distinct_codes']} burst_all={_fa['burst_sum_all']:+.4f} burst_obs={_fa['burst_sum_observable']:+.4f} burst_unavail={_fa['burst_sum_unavailable']:+.4f} unavail_share_burst={_fa['unavailable_share_burst_all']:.4f} nextnext_sum={_fa['nextnext_sum']:+.4f} ratio_sum={_fa['ratio_sum']:+.4f} decay={strength2636['decay']:.4f} gap_to_0.25={strength2636['gap_to_fade_bound']:.4f} gap_to_0.5={strength2636['gap_to_cont_bound']:.4f} med_ratio={_fa['med_ratio']:+.4f} mean_nextnext={_fa['mean_nextnext']:+.4f} med_nextnext={_fa['med_nextnext']:+.4f} pos={_fa['n_pos']}/{_fa['n_observable']} pos_rate={_fa['pos_rate']:.4f} active={_fa['n_active']}/{_fa['n_observable']} active_rate={_fa['active_rate']:.4f} zero={_fa['n_zero']} zero_rate={_fa['zero_rate']:.4f} neg={_fa['n_neg']} in_nextnext_top5={_fa['n_in_nextnext_top5']}/{_fa['n_observable']} burst_year_counts={_fa['burst_year_counts']} verdict_half={verdict2636_half}")
    log(f"POSSHARE2636 {uname} burst_pos={posshare2636['n_pos_burst']}/{posshare2636['n_slots_srcnonpos']} burst_pos_share_srcnonpos={posshare2636['burst_pos_share_srcnonpos']:.4f} nextnext_pos={_fa['n_pos']}/{_fa['n_observable']} nextnext_pos_rate={_fa['pos_rate']:.4f} pos_share_active={posshare2636['nextnext_pos_share_active']:.4f} active={_fa['n_active']}/{_fa['n_observable']} observable_share={posshare2636['observable_share']:.4f} unavail_share_burst={_fa['unavailable_share_burst_all']:.4f}")
    _ea36 = full_ex2636
    if _ea36["n_observable"]:
        log(f"FULL2636_EXPARTIAL {uname} note=只源<=2023再下一年<=2025全年度 n_observable={_ea36['n_observable']} burst_obs={_ea36['burst_sum_observable']:+.4f} nextnext_sum={_ea36['nextnext_sum']:+.4f} ratio_sum={_ea36['ratio_sum']:+.4f} pos={_ea36['n_pos']}/{_ea36['n_observable']} pos_rate={_ea36['pos_rate']:.4f} active_rate={_ea36['active_rate']:.4f} zero_rate={_ea36['zero_rate']:.4f}")
    for by, ba in by_burst2636.items():
        if ba["n_observable"]:
            log(f"BURST2636 {uname} burst_year={by} n={ba['n_top']} n_observable={ba['n_observable']} burst_obs={ba['burst_sum_observable']:+.4f} nextnext_sum={ba['nextnext_sum']:+.4f} ratio_sum={ba['ratio_sum']:+.4f} pos={ba['n_pos']}/{ba['n_observable']} pos_rate={ba['pos_rate']:.4f}")
        else:
            log(f"BURST2636 {uname} burst_year={by} n={ba['n_top']} n_observable=0 burst_all={ba['burst_sum_all']:+.4f} nextnext=NA")
    # 两套划分构成与加权贡献
    comp2636 = {}
    for part, names in (("split5", ("top5","nontop5")), ("split10", ("top10","nontop10"))):
        comp2636[part] = {}
        _aggs = {}
        for nm in names:
            _aggs[nm] = tiers2626[nm]["agg"] if nm in tiers2626 else tiers2631[nm]["agg"]
        _absden = sum(abs(_aggs[nm]["nextnext_sum"] or 0) for nm in names)
        for nm in names:
            _ca = _aggs[nm]
            _w = float(_ca["burst_sum_observable"]/_fa["burst_sum_observable"])
            _contrib = float((_ca["nextnext_sum"] or 0)/_fa["burst_sum_observable"])
            comp2636[part][nm] = dict(
                n=_ca["n_top"], n_share=float(_ca["n_top"]/_fa["n_top"]),
                n_observable=_ca["n_observable"], n_obs_share=float(_ca["n_observable"]/_fa["n_observable"]),
                n_unavailable=_ca["n_unavailable"],
                burst_obs=_ca["burst_sum_observable"], burst_obs_weight=_w,
                burst_all=_ca["burst_sum_all"], burst_all_share=float(_ca["burst_sum_all"]/_fa["burst_sum_all"]),
                nextnext_sum=_ca["nextnext_sum"], ratio_sum=_ca["ratio_sum"],
                contrib_to_full_ratio=_contrib,
                nextnext_share_signed=float((_ca["nextnext_sum"] or 0)/_fa["nextnext_sum"]) if _fa["nextnext_sum"] else None,
                nextnext_share_abs=float(abs(_ca["nextnext_sum"] or 0)/_absden) if _absden else None,
                n_pos_nextnext=_ca["n_pos"],
                pos_count_share=float(_ca["n_pos"]/_fa["n_pos"]) if _fa["n_pos"] else None,
                pos_rate=_ca["pos_rate"])
            _c = comp2636[part][nm]
            log(f"COMP2636 {uname} part={part} tier={nm} n={_c['n']} n_share={_c['n_share']:.4f} n_observable={_c['n_observable']} n_obs_share={_c['n_obs_share']:.4f} n_unavailable={_c['n_unavailable']} burst_obs={_c['burst_obs']:+.4f} burst_obs_weight={_c['burst_obs_weight']:.4f} burst_all_share={_c['burst_all_share']:.4f} nextnext_sum={_c['nextnext_sum']:+.4f} ratio_sum={_c['ratio_sum']:+.4f} contrib_to_full_ratio={_c['contrib_to_full_ratio']:+.4f} nextnext_share_signed={_c['nextnext_share_signed']:+.4f} nextnext_share_abs={_c['nextnext_share_abs']:.4f} pos_nextnext={_c['n_pos_nextnext']} pos_count_share={_c['pos_count_share']:.4f} pos_rate={_c['pos_rate']:.4f}")
    # checks
    checks2636.append(bool(_fa["n_top"] == pooled2621["n_pos"] and _fa["n_top"] == tiers2631["all_pos"]["agg"]["n_top"]))
    checks2636.append(bool(abs(_fa["burst_sum_all"] - pooled2621["gross_pos"]) < 1e-12))
    checks2636.append(bool(abs(_fa["ratio_sum"] - tiers2631["all_pos"]["agg"]["ratio_sum"]) < 1e-12 and _fa["n_pos"] == tiers2631["all_pos"]["agg"]["n_pos"]))
    checks2636.append(bool(_fa["n_pos"]+_fa["n_zero"]+_fa["n_neg"] == _fa["n_observable"] and _fa["n_observable"]+_fa["n_unavailable"] == _fa["n_top"]))
    checks2636.append(bool(abs(_fa["burst_sum_observable"]+_fa["burst_sum_unavailable"]-_fa["burst_sum_all"]) < 1e-12))
    for part, names in (("split5", ("top5","nontop5")), ("split10", ("top10","nontop10"))):
        _cs = [comp2636[part][nm] for nm in names]
        checks2636.append(bool(sum(_c["n"] for _c in _cs) == _fa["n_top"] and sum(_c["n_observable"] for _c in _cs) == _fa["n_observable"]))
        checks2636.append(bool(abs(sum(_c["burst_obs_weight"] for _c in _cs) - 1.0) < 1e-12))
        checks2636.append(bool(abs(sum(_c["contrib_to_full_ratio"] for _c in _cs) - _fa["ratio_sum"]) < 1e-12))
        checks2636.append(bool(abs(sum(_c["burst_obs_weight"]*_c["ratio_sum"] for _c in _cs) - _fa["ratio_sum"]) < 1e-12))
        checks2636.append(bool(sum(_c["n_pos_nextnext"] for _c in _cs) == _fa["n_pos"]))
        checks2636.append(bool(abs(sum(_c["nextnext_share_signed"] for _c in _cs) - 1.0) < 1e-12))
    checks2636.append(bool(abs(strength2636["decay"] - (1.0-_fa["ratio_sum"])) < 1e-12 and abs(posshare2636["burst_pos_share_srcnonpos"] - pooled2621["n_pos"]/pooled2621["n_slots"]) < 1e-12))
    rec2636 = dict(full=full2636, full_ex_partial=full_ex2636, by_burst_year=by_burst2636,
        strength=strength2636, pos_share=posshare2636, composition=comp2636,
        verdict_half=verdict2636_half, rows=rows2636,
        checks_pass=int(sum(checks2636)), checks_total=len(checks2636))
    log(f"VERDICT2636_HALF {uname} full_ratio={_fa['ratio_sum']:+.4f} decay={strength2636['decay']:.4f} pos={_fa['n_pos']}/{_fa['n_observable']} pos_rate={_fa['pos_rate']:.4f} burst_pos_share_srcnonpos={posshare2636['burst_pos_share_srcnonpos']:.4f} top5_weight={comp2636['split5']['top5']['burst_obs_weight']:.4f} top5_contrib={comp2636['split5']['top5']['contrib_to_full_ratio']:+.4f} nontop5_contrib={comp2636['split5']['nontop5']['contrib_to_full_ratio']:+.4f} top10_weight={comp2636['split10']['top10']['burst_obs_weight']:.4f} top10_contrib={comp2636['split10']['top10']['contrib_to_full_ratio']:+.4f} nontop10_contrib={comp2636['split10']['nontop10']['contrib_to_full_ratio']:+.4f} verdict_half={verdict2636_half}")
    log(f"CHECKS2636 {uname} {sum(checks2636)}/{len(checks2636)} formal_pass=0 diagnostic_only")

    # ---- 2641 全正层熄火逐源年队列拆解: 先assert 2636全层比 ----
    EXP2641 = {"odd": -0.0693, "even": -0.0453}
    assert round(full2636["ratio_sum"], 4) == EXP2641[uname], f"2636 full ratio repro STOP {full2636['ratio_sum']}"
    assert verdict2636_half.startswith("熄火"), f"2636 verdict repro STOP {verdict2636_half}"
    log(f"REPRO2641_FULL {uname} full_ratio={full2636['ratio_sum']:+.4f} expect={EXP2641[uname]:+.4f} pos={full2636['n_pos']}/{full2636['n_observable']} verdict={verdict2636_half} OK")
    def verdict2641_of(a):
        if not a["n_observable"] or a["ratio_sum"] is None: return "不可观测"
        if a["ratio_sum"] <= 0.25 and a["pos_rate"] <= 0.5: return "熄火"
        if a["ratio_sum"] >= 0.5 and a["pos_rate"] > 0.5: return "延续"
        return "混合"
    checks2641 = []
    cohorts2641 = {}
    _absden41 = sum(abs(agg2626([r for r in rows2636 if r["source_year"] == y])["nextnext_sum"] or 0) for y in range(2021, 2025))
    for sy in range(2021, 2026):
        rows_c = [r for r in rows2636 if r["source_year"] == sy]
        a = agg2626(rows_c); g21 = cohorts2621[str(sy)]
        w = float(a["burst_sum_observable"]/full2636["burst_sum_observable"]) if a["n_observable"] else 0.0
        contrib = float((a["nextnext_sum"] or 0)/full2636["burst_sum_observable"]) if a["n_observable"] else 0.0
        rec_c = dict(source_year=sy, burst_year=sy+1, nextnext_year=sy+2, agg=a,
            n_slots_srcnonpos=int(g21["n_slots"]), n_pos_burst=int(g21["n_pos"]),
            burst_pos_share_srcnonpos=float(g21["n_pos"]/g21["n_slots"]) if g21["n_slots"] else None,
            decay=float(1.0-a["ratio_sum"]) if a["ratio_sum"] is not None else None,
            burst_obs_weight=w, contrib_to_full_ratio=contrib,
            nextnext_share_signed=float((a["nextnext_sum"] or 0)/full2636["nextnext_sum"]) if a["n_observable"] and full2636["nextnext_sum"] else None,
            nextnext_share_abs=float(abs(a["nextnext_sum"] or 0)/_absden41) if a["n_observable"] and _absden41 else None,
            burst_all_share=float(a["burst_sum_all"]/full2636["burst_sum_all"]) if full2636["burst_sum_all"] else None,
            verdict_cohort=verdict2641_of(a), rows=rows_c)
        cohorts2641[str(sy)] = rec_c
        for r in rows_c:
            if r["observable"]:
                log(f"SLOT2641 {uname} cohort={sy} rank={r['rank']} code={r['code']} source_contrib={r['source_contrib']:+.4f} burst={r['burst_year']} burst_contrib={r['burst_contrib']:+.4f} nextnext={r['nextnext_year']}{'残年' if r['nextnext_partial'] else ''} nextnext_contrib={r['nextnext_contrib']:+.4f} ratio={r['ratio_nextnext_burst']:+.4f} in_nextnext_top5={int(r['in_nextnext_top5'])} pos={int(r['pos_nextnext'])} active={int(r['active_nextnext'])}")
            else:
                log(f"SLOT2641 {uname} cohort={sy} rank={r['rank']} code={r['code']} source_contrib={r['source_contrib']:+.4f} burst={r['burst_year']}残年 burst_contrib={r['burst_contrib']:+.4f} nextnext={r['nextnext_year']}不可观测 nextnext_contrib=NA ratio=NA")
        if a["n_observable"]:
            log(f"COHORT2641 {uname} source={sy} burst={sy+1} nextnext={sy+2}{'残年' if sy+2==2026 else ''} srcnonpos_slots={g21['n_slots']} burst_pos={g21['n_pos']} burst_pos_share={rec_c['burst_pos_share_srcnonpos']:.4f} n={a['n_top']} n_observable={a['n_observable']} distinct={a['distinct_codes']} burst_all={a['burst_sum_all']:+.4f} burst_obs={a['burst_sum_observable']:+.4f} burst_obs_weight={w:.4f} nextnext_sum={a['nextnext_sum']:+.4f} ratio_sum={a['ratio_sum']:+.4f} decay={rec_c['decay']:.4f} med_ratio={a['med_ratio']:+.4f} mean_nextnext={a['mean_nextnext']:+.4f} med_nextnext={a['med_nextnext']:+.4f} pos={a['n_pos']}/{a['n_observable']} pos_rate={a['pos_rate']:.4f} active={a['n_active']}/{a['n_observable']} active_rate={a['active_rate']:.4f} zero={a['n_zero']} zero_rate={a['zero_rate']:.4f} neg={a['n_neg']} in_nextnext_top5={a['n_in_nextnext_top5']}/{a['n_observable']} contrib_to_full_ratio={contrib:+.4f} nextnext_share_signed={rec_c['nextnext_share_signed']:+.4f} nextnext_share_abs={rec_c['nextnext_share_abs']:.4f} verdict_cohort={rec_c['verdict_cohort']}")
        else:
            log(f"COHORT2641 {uname} source={sy} burst={sy+1}残年 nextnext={sy+2}不可观测 srcnonpos_slots={g21['n_slots']} burst_pos={g21['n_pos']} burst_pos_share={rec_c['burst_pos_share_srcnonpos']:.4f} n={a['n_top']} n_observable=0 burst_all={a['burst_sum_all']:+.4f} burst_all_share={rec_c['burst_all_share']:.4f} nextnext=NA ratio=NA verdict_cohort=不可观测")
    # LOCO 逐一剔可观测队列
    loco2641 = {}
    for sy in range(2021, 2025):
        a = agg2626([r for r in rows2636 if r["source_year"] != sy and r["observable"]])
        loco2641[str(sy)] = dict(excluded_source_year=sy, agg=a, verdict_loco=verdict2641_of(a))
        log(f"LOCO2641 {uname} excl_source={sy} n_observable={a['n_observable']} burst_obs={a['burst_sum_observable']:+.4f} nextnext_sum={a['nextnext_sum']:+.4f} ratio_sum={a['ratio_sum']:+.4f} pos={a['n_pos']}/{a['n_observable']} pos_rate={a['pos_rate']:.4f} active_rate={a['active_rate']:.4f} zero_rate={a['zero_rate']:.4f} verdict_loco={loco2641[str(sy)]['verdict_loco']}")
    _obs_co = [cohorts2641[str(y)] for y in range(2021, 2025)]
    _fade_co = [c for c in _obs_co if c["verdict_cohort"] == "熄火"]
    _loco_fade = [loco2641[str(y)] for y in range(2021, 2025) if loco2641[str(y)]["verdict_loco"] == "熄火"]
    _flip = [y for y in range(2021, 2025) if loco2641[str(y)]["verdict_loco"] != "熄火"]
    _ws = [c["burst_obs_weight"] for c in _obs_co]; _cs = [c["contrib_to_full_ratio"] for c in _obs_co]
    _abs_cs = [abs(x) for x in _cs]; _sum_abs_c = sum(_abs_cs)
    _max_w_y = 2021 + int(max(range(4), key=lambda i: _ws[i]))
    _max_c_y = 2021 + int(max(range(4), key=lambda i: _abs_cs[i]))
    _hhi_w = float(sum(x*x for x in _ws))
    _hhi_c = float(sum((x/_sum_abs_c)**2 for x in _abs_cs)) if _sum_abs_c else None
    dom2641 = dict(n_obs_cohorts=4, n_fade_cohorts=len(_fade_co),
        fade_cohort_years=[c["source_year"] for c in _fade_co],
        fade_cohort_share=float(len(_fade_co)/4),
        n_loco_fade=len(_loco_fade), loco_flip_years=_flip,
        max_weight_year=_max_w_y, max_weight=float(max(_ws)),
        max_abs_contrib_year=_max_c_y, max_abs_contrib=float(_cs[_max_c_y-2021]),
        max_abs_contrib_share=float(max(_abs_cs)/_sum_abs_c) if _sum_abs_c else None,
        sum_abs_contrib=float(_sum_abs_c),
        hhi_weight=_hhi_w, eff_n_cohorts_weight=float(1.0/_hhi_w) if _hhi_w else None,
        hhi_abs_contrib=_hhi_c, eff_n_cohorts_abs_contrib=float(1.0/_hhi_c) if _hhi_c else None,
        full_ratio=full2636["ratio_sum"], full_pos_rate=full2636["pos_rate"])
    log(f"DOM2641 {uname} fade_cohorts={len(_fade_co)}/4 fade_years={dom2641['fade_cohort_years']} fade_share={dom2641['fade_cohort_share']:.4f} loco_fade={len(_loco_fade)}/4 loco_flip_years={_flip} max_weight_year={_max_w_y} max_weight={dom2641['max_weight']:.4f} max_abs_contrib_year={_max_c_y} max_abs_contrib={dom2641['max_abs_contrib']:+.4f} max_abs_contrib_share={dom2641['max_abs_contrib_share']:.4f} sum_abs_contrib={_sum_abs_c:.4f} hhi_weight={_hhi_w:.4f} eff_n_weight={dom2641['eff_n_cohorts_weight']:.4f} hhi_abs_contrib={_hhi_c:.4f} eff_n_abs_contrib={dom2641['eff_n_cohorts_abs_contrib']:.4f}")
    # 早段 vs 源2024 描述
    seg2641 = {}
    for tag, yrs_ in (("early_src2021_23", (2021, 2022, 2023)), ("src2024", (2024,))):
        a = agg2626([r for r in rows2636 if r["source_year"] in yrs_])
        seg2641[tag] = dict(years=list(yrs_), agg=a, verdict_seg=verdict2641_of(a),
            burst_obs_weight=float(a["burst_sum_observable"]/full2636["burst_sum_observable"]),
            contrib_to_full_ratio=float((a["nextnext_sum"] or 0)/full2636["burst_sum_observable"]))
        log(f"SEG2641 {uname} seg={tag} years={list(yrs_)} n_observable={a['n_observable']} burst_obs={a['burst_sum_observable']:+.4f} burst_obs_weight={seg2641[tag]['burst_obs_weight']:.4f} nextnext_sum={a['nextnext_sum']:+.4f} ratio_sum={a['ratio_sum']:+.4f} pos={a['n_pos']}/{a['n_observable']} pos_rate={a['pos_rate']:.4f} active_rate={a['active_rate']:.4f} zero_rate={a['zero_rate']:.4f} contrib_to_full_ratio={seg2641[tag]['contrib_to_full_ratio']:+.4f} verdict_seg={seg2641[tag]['verdict_seg']}")
    if len(_fade_co) == 4 and not _flip:
        verdict2641_half = "强跨队列熄火(可观测队列全熄火且LOCO全熄火)"
    elif len(_fade_co) > 2 and not _flip:
        verdict2641_half = "跨队列熄火多数(熄火队列过半且LOCO全熄火,非单队列决定)"
    elif verdict2636_half.startswith("熄火") and _flip:
        verdict2641_half = f"单队列主导(全层熄火但剔源{_flip}后LOCO不再熄火)"
    else:
        verdict2641_half = f"混合/不一致(熄火队列{len(_fade_co)}/4,LOCO翻判{_flip})"
    # checks
    checks2641.append(bool(sum(cohorts2641[str(y)]["agg"]["n_top"] for y in range(2021, 2026)) == full2636["n_top"]))
    checks2641.append(bool(sum(cohorts2641[str(y)]["agg"]["n_observable"] for y in range(2021, 2026)) == full2636["n_observable"]))
    checks2641.append(bool(abs(sum(cohorts2641[str(y)]["agg"]["burst_sum_all"] for y in range(2021, 2026)) - full2636["burst_sum_all"]) < 1e-12))
    checks2641.append(bool(abs(sum(_ws) - 1.0) < 1e-12))
    checks2641.append(bool(abs(sum(_cs) - full2636["ratio_sum"]) < 1e-12))
    checks2641.append(bool(abs(sum(_ws[i]*_obs_co[i]["agg"]["ratio_sum"] for i in range(4)) - full2636["ratio_sum"]) < 1e-12))
    checks2641.append(bool(sum(c["agg"]["n_pos"] for c in _obs_co) == full2636["n_pos"] and sum(c["agg"]["n_zero"] for c in _obs_co) == full2636["n_zero"] and sum(c["agg"]["n_neg"] for c in _obs_co) == full2636["n_neg"]))
    checks2641.append(bool(abs(sum(c["nextnext_share_signed"] for c in _obs_co) - 1.0) < 1e-12))
    checks2641.append(bool(abs(sum(c["nextnext_share_abs"] for c in _obs_co) - 1.0) < 1e-12))
    for sy in range(2021, 2025):
        _la = loco2641[str(sy)]["agg"]; _ca = cohorts2641[str(sy)]["agg"]
        checks2641.append(bool(_la["n_observable"] + _ca["n_observable"] == full2636["n_observable"] and abs(_la["burst_sum_observable"] + _ca["burst_sum_observable"] - full2636["burst_sum_observable"]) < 1e-12 and abs((_la["nextnext_sum"] or 0) + (_ca["nextnext_sum"] or 0) - full2636["nextnext_sum"]) < 1e-12))
    checks2641.append(bool(all(cohorts2641[str(y)]["n_pos_burst"] == cohorts2641[str(y)]["agg"]["n_top"] for y in range(2021, 2026))))
    checks2641.append(bool(cohorts2641["2025"]["agg"]["n_observable"] == 0 and cohorts2641["2025"]["verdict_cohort"] == "不可观测"))
    checks2641.append(bool(abs(seg2641["early_src2021_23"]["agg"]["burst_sum_observable"] + seg2641["src2024"]["agg"]["burst_sum_observable"] - full2636["burst_sum_observable"]) < 1e-12))
    rec2641 = dict(cohorts={k: {kk: vv for kk, vv in v.items() if kk != "rows"} | dict(rows=v["rows"]) for k, v in cohorts2641.items()},
        loco=loco2641, dominance=dom2641, segments=seg2641, verdict_half=verdict2641_half,
        checks_pass=int(sum(checks2641)), checks_total=len(checks2641))
    log(f"VERDICT2641_HALF {uname} full_ratio={full2636['ratio_sum']:+.4f} fade_cohorts={len(_fade_co)}/4 loco_fade={len(_loco_fade)}/4 loco_flip_years={_flip} max_weight_year={_max_w_y} max_weight={dom2641['max_weight']:.4f} max_abs_contrib_year={_max_c_y} max_abs_contrib_share={dom2641['max_abs_contrib_share']:.4f} verdict_half={verdict2641_half}")
    log(f"CHECKS2641 {uname} {sum(checks2641)}/{len(checks2641)} formal_pass=0 diagnostic_only")

    # ---- 2646 源2024队列熄火量级拆解: 先assert 2641源2024队列 ----
    EXP2646 = {"odd": (0.7485, -0.0976, 19), "even": (0.5829, -0.0080, 15)}
    _c24 = cohorts2641["2024"]; _a24 = _c24["agg"]
    assert round(_c24["burst_obs_weight"], 4) == EXP2646[uname][0], "2641 src2024 weight repro STOP"
    assert round(_a24["ratio_sum"], 4) == EXP2646[uname][1], "2641 src2024 ratio repro STOP"
    assert _a24["n_top"] == EXP2646[uname][2] and _c24["verdict_cohort"] == "熄火", "2641 src2024 n/verdict repro STOP"
    log(f"REPRO2646_COHORT {uname} source=2024 n={_a24['n_top']} burst_obs={_a24['burst_sum_observable']:+.4f} weight={_c24['burst_obs_weight']:.4f} expect_weight={EXP2646[uname][0]:.4f} nextnext_sum={_a24['nextnext_sum']:+.4f} ratio_sum={_a24['ratio_sum']:+.4f} expect_ratio={EXP2646[uname][1]:+.4f} pos={_a24['n_pos']}/{_a24['n_observable']} verdict=熄火 OK")
    rows46 = sorted(_c24["rows"], key=lambda r: (-r["burst_contrib"], r["code"]))
    checks2646 = []
    _burst46 = [r["burst_contrib"] for r in rows46]; _nn46 = [r["nextnext_contrib"] for r in rows46]
    _src46 = [r["source_contrib"] for r in rows46]
    _other_codes = set(r["code"] for r in rows2636 if r["source_year"] != 2024)
    _repeat46 = [r for r in rows46 if r["code"] in _other_codes]
    bands46 = {}
    for _tag, _lo, _hi in (("rank1_5",1,5),("rank6_10",6,10),("rank11_20",11,20),("rank21p",21,10**9)):
        _br = [r for r in rows46 if _lo <= r["rank"] <= _hi]
        bands46[_tag] = dict(n=len(_br), burst_sum=float(sum(r["burst_contrib"] for r in _br)),
            burst_share=float(sum(r["burst_contrib"] for r in _br)/_a24["burst_sum_observable"]),
            nextnext_sum=float(sum(r["nextnext_contrib"] for r in _br)),
            n_pos=int(sum(1 for r in _br if r["pos_nextnext"])), n_zero=int(sum(1 for r in _br if r["zero_nextnext"])),
            codes=[r["code"] for r in _br])
        _b = bands46[_tag]
        log(f"BAND2646 {uname} band={_tag} n={_b['n']} burst_sum={_b['burst_sum']:+.4f} burst_share={_b['burst_share']:.4f} nextnext_sum={_b['nextnext_sum']:+.4f} pos={_b['n_pos']} zero={_b['n_zero']} codes={','.join(_b['codes']) if _b['codes'] else 'none'}")
    comp46 = dict(n=len(rows46), distinct=_a24["distinct_codes"],
        srcnonpos_slots=_c24["n_slots_srcnonpos"], burst_pos_share_srcnonpos=_c24["burst_pos_share_srcnonpos"],
        source_sum=float(sum(_src46)), source_mean=float(np.mean(_src46)), source_med=float(np.median(_src46)),
        source_min=float(min(_src46)), source_max=float(max(_src46)),
        burst_sum=_a24["burst_sum_observable"], burst_mean=float(np.mean(_burst46)),
        burst_med=float(np.median(_burst46)), burst_p10=float(np.percentile(_burst46,10)),
        burst_p90=float(np.percentile(_burst46,90)), burst_max=float(max(_burst46)), burst_min=float(min(_burst46)),
        n_repeat_other_cohort=len(_repeat46), repeat_codes=[r["code"] for r in _repeat46],
        bands=bands46)
    log(f"COMP2646 {uname} n={comp46['n']} distinct={comp46['distinct']} srcnonpos_slots={comp46['srcnonpos_slots']} burst_pos_share={comp46['burst_pos_share_srcnonpos']:.4f} source_sum={comp46['source_sum']:+.4f} source_mean={comp46['source_mean']:+.4f} source_med={comp46['source_med']:+.4f} source_min={comp46['source_min']:+.4f} source_max={comp46['source_max']:+.4f} burst_sum={comp46['burst_sum']:+.4f} burst_mean={comp46['burst_mean']:+.4f} burst_med={comp46['burst_med']:+.4f} burst_p10={comp46['burst_p10']:+.4f} burst_p90={comp46['burst_p90']:+.4f} burst_max={comp46['burst_max']:+.4f} burst_min={comp46['burst_min']:+.4f} repeat_other_cohort={comp46['n_repeat_other_cohort']} repeat_codes={','.join(comp46['repeat_codes']) if comp46['repeat_codes'] else 'none'}")
    for _i, r in enumerate(rows46, start=1):
        log(f"SLOT2646 {uname} cohort_rank={_i} rank={r['rank']} code={r['code']} source_contrib={r['source_contrib']:+.4f} burst_contrib={r['burst_contrib']:+.4f} burst_share_cohort={r['burst_contrib']/_a24['burst_sum_observable']:.4f} nextnext_contrib={r['nextnext_contrib']:+.4f} ratio={r['ratio_nextnext_burst']:+.4f} pos={int(r['pos_nextnext'])} active={int(r['active_nextnext'])} repeat_other={int(r['code'] in _other_codes)}")
    # 爆发集中度 top1/3/5/10 + HHI
    _shares46 = [x/_a24["burst_sum_observable"] for x in _burst46]
    _hhi46 = float(sum(x*x for x in _shares46))
    burst_conc46 = dict(hhi=_hhi46, eff_n=float(1.0/_hhi46) if _hhi46 else None, tiers={})
    for _k in (1,3,5,10):
        _top = rows46[:_k]; _ts = float(sum(r["burst_contrib"] for r in _top))
        burst_conc46["tiers"][str(_k)] = dict(k=_k, codes=[r["code"] for r in _top],
            burst_sum=_ts, burst_share=float(_ts/_a24["burst_sum_observable"]),
            nextnext_sum=float(sum(r["nextnext_contrib"] for r in _top)),
            n_pos=int(sum(1 for r in _top if r["pos_nextnext"])), n_zero=int(sum(1 for r in _top if r["zero_nextnext"])),
            n_neg=int(sum(1 for r in _top if r["neg_nextnext"])))
        _t = burst_conc46["tiers"][str(_k)]
        log(f"BURSTCONC2646 {uname} top{_k} codes={','.join(_t['codes'])} burst_sum={_t['burst_sum']:+.4f} burst_share={_t['burst_share']:.4f} nextnext_sum={_t['nextnext_sum']:+.4f} pos={_t['n_pos']} zero={_t['n_zero']} neg={_t['n_neg']}")
    log(f"BURSTHHI2646 {uname} hhi={_hhi46:.4f} eff_n={burst_conc46['eff_n']:.4f} n={len(rows46)} top1_share={burst_conc46['tiers']['1']['burst_share']:.4f} top5_share={burst_conc46['tiers']['5']['burst_share']:.4f}")
    # 再下一年集中度
    _gpos46 = float(sum(x for x in _nn46 if x > 0)); _gneg46 = float(sum(x for x in _nn46 if x < 0))
    _gabs46 = float(sum(abs(x) for x in _nn46))
    _abs_rows46 = sorted(rows46, key=lambda r: (-abs(r["nextnext_contrib"]), r["code"]))
    _worst46 = min(rows46, key=lambda r: (r["nextnext_contrib"], r["code"]))
    _pos_rows46 = [r for r in rows46 if r["pos_nextnext"]]
    nn_conc46 = dict(gross_pos=_gpos46, gross_neg=_gneg46, gross_abs=_gabs46,
        net=_a24["nextnext_sum"], n_pos=_a24["n_pos"], n_zero=_a24["n_zero"], n_neg=_a24["n_neg"],
        n_active=_a24["n_active"], pos_rate=_a24["pos_rate"], zero_rate=_a24["zero_rate"],
        active_rate=_a24["active_rate"],
        pos_codes=[r["code"] for r in _pos_rows46],
        pos_burst_share=float(sum(r["burst_contrib"] for r in _pos_rows46)/_a24["burst_sum_observable"]),
        worst_code=_worst46["code"], worst_nextnext=float(_worst46["nextnext_contrib"]),
        worst_share_gross_neg=float(_worst46["nextnext_contrib"]/_gneg46) if _gneg46 else None,
        worst_share_abs=float(abs(_worst46["nextnext_contrib"])/_gabs46) if _gabs46 else None,
        abs_tiers={})
    for _k in (1,3,5):
        _top = _abs_rows46[:_k]; _ts = float(sum(abs(r["nextnext_contrib"]) for r in _top))
        nn_conc46["abs_tiers"][str(_k)] = dict(k=_k, codes=[r["code"] for r in _top],
            abs_sum=_ts, abs_share=float(_ts/_gabs46) if _gabs46 else None,
            signed_sum=float(sum(r["nextnext_contrib"] for r in _top)))
        _t = nn_conc46["abs_tiers"][str(_k)]
        log(f"NNCONC2646 {uname} abs_top{_k} codes={','.join(_t['codes'])} abs_sum={_t['abs_sum']:.4f} abs_share={_t['abs_share']:.4f} signed_sum={_t['signed_sum']:+.4f}")
    log(f"NNSUM2646 {uname} gross_pos={_gpos46:+.4f} gross_neg={_gneg46:+.4f} gross_abs={_gabs46:.4f} net={_a24['nextnext_sum']:+.4f} pos={_a24['n_pos']}/{_a24['n_observable']} pos_rate={_a24['pos_rate']:.4f} zero={_a24['n_zero']} zero_rate={_a24['zero_rate']:.4f} neg={_a24['n_neg']} active={_a24['n_active']} active_rate={_a24['active_rate']:.4f} pos_codes={','.join(nn_conc46['pos_codes']) if nn_conc46['pos_codes'] else 'none'} pos_burst_share={nn_conc46['pos_burst_share']:.4f} worst_code={_worst46['code']} worst_nextnext={_worst46['nextnext_contrib']:+.4f} worst_share_gross_neg={nn_conc46['worst_share_gross_neg']:.4f} worst_share_abs={nn_conc46['worst_share_abs']:.4f}")
    # 剔除账面: 剔爆发top档 / 剔最负槽
    def _ex46(tag, removed):
        _rem_codes = set((r["source_year"], r["code"]) for r in removed)
        _rest = [r for r in rows46 if (r["source_year"], r["code"]) not in _rem_codes]
        _a = agg2626(_rest)
        _full_rest = [r for r in rows2636 if r["observable"] and (r["source_year"], r["code"]) not in _rem_codes]
        _fa = agg2626(_full_rest)
        rec = dict(tag=tag, removed_codes=[r["code"] for r in removed], agg=_a,
            weight_vs_full_obs=float(_a["burst_sum_observable"]/full2636["burst_sum_observable"]),
            verdict=verdict2641_of(_a), full_agg=_fa, full_verdict=verdict2641_of(_fa))
        log(f"EX2646 {uname} ex={tag} removed={','.join(rec['removed_codes'])} n_rest={_a['n_observable']} burst_rest={_a['burst_sum_observable']:+.4f} weight_vs_full_obs={rec['weight_vs_full_obs']:.4f} nextnext_rest={_a['nextnext_sum']:+.4f} ratio_rest={_a['ratio_sum']:+.4f} pos={_a['n_pos']}/{_a['n_observable']} pos_rate={_a['pos_rate']:.4f} zero_rate={_a['zero_rate']:.4f} verdict_rest={rec['verdict']} full_n_rest={_fa['n_observable']} full_burst_rest={_fa['burst_sum_observable']:+.4f} full_nextnext_rest={_fa['nextnext_sum']:+.4f} full_ratio_rest={_fa['ratio_sum']:+.4f} full_pos_rate={_fa['pos_rate']:.4f} full_verdict_rest={rec['full_verdict']}")
        return rec
    ex46 = {}
    for _k in (1,3,5,10):
        ex46[f"burst_top{_k}"] = _ex46(f"burst_top{_k}", rows46[:_k])
    ex46["worst"] = _ex46("worst", [_worst46])
    _top5_share46 = burst_conc46["tiers"]["5"]["burst_share"]
    burst_tier46 = "少数槽集中" if _top5_share46 >= 0.5 else ("分散" if _top5_share46 < 0.25 else "中等")
    if ex46["burst_top1"]["verdict"] != "熄火" or (ex46["worst"]["agg"]["ratio_sum"] is not None and ex46["worst"]["agg"]["ratio_sum"] > 0.25):
        verdict2646_half = f"单槽主导(爆发{burst_tier46}: 剔爆发top1判读={ex46['burst_top1']['verdict']}或剔最负槽比={ex46['worst']['agg']['ratio_sum']:+.4f}>0.25)"
    elif all(ex46[t]["verdict"] == "熄火" for t in ("burst_top1","burst_top3","burst_top5","burst_top10","worst")) and _a24["zero_rate"] >= 0.5:
        verdict2646_half = f"普遍熄火(爆发{burst_tier46}: 剔爆发top1/3/5/10与剔最负槽后仍全熄火且零率{_a24['zero_rate']:.4f}>=0.5)"
    else:
        verdict2646_half = f"混合(爆发{burst_tier46}: 剔除判读={[ex46[t]['verdict'] for t in ex46]},零率{_a24['zero_rate']:.4f})"
    checks2646.append(bool(abs(sum(bands46[t]["burst_sum"] for t in bands46) - _a24["burst_sum_observable"]) < 1e-12))
    checks2646.append(bool(sum(bands46[t]["n"] for t in bands46) == len(rows46)))
    checks2646.append(bool(abs(sum(_shares46) - 1.0) < 1e-12))
    checks2646.append(bool(abs(_gpos46 + _gneg46 - _a24["nextnext_sum"]) < 1e-12))
    checks2646.append(bool(abs(_gabs46 - (_gpos46 - _gneg46)) < 1e-12))
    for _k in (1,3,5,10):
        _e = ex46[f"burst_top{_k}"]["agg"]
        checks2646.append(bool(_e["n_observable"] + _k == len(rows46) and abs(_e["burst_sum_observable"] + burst_conc46["tiers"][str(_k)]["burst_sum"] - _a24["burst_sum_observable"]) < 1e-12 and abs((_e["nextnext_sum"] or 0) + burst_conc46["tiers"][str(_k)]["nextnext_sum"] - _a24["nextnext_sum"]) < 1e-12))
    checks2646.append(bool(abs((ex46["worst"]["agg"]["nextnext_sum"] or 0) + _worst46["nextnext_contrib"] - _a24["nextnext_sum"]) < 1e-12))
    checks2646.append(bool(_a24["n_pos"] + _a24["n_zero"] + _a24["n_neg"] == _a24["n_observable"]))
    checks2646.append(bool(all(r["source_contrib"] <= 0 for r in rows46) and all(r["burst_contrib"] > 0 for r in rows46)))
    rec2646 = dict(cohort_agg=_a24, weight=_c24["burst_obs_weight"], composition=comp46,
        burst_conc=burst_conc46, nextnext_conc=nn_conc46, ex=ex46,
        burst_tier=burst_tier46, verdict_half=verdict2646_half,
        checks_pass=int(sum(checks2646)), checks_total=len(checks2646))
    log(f"VERDICT2646_HALF {uname} n={len(rows46)} weight={_c24['burst_obs_weight']:.4f} ratio={_a24['ratio_sum']:+.4f} top1_share={burst_conc46['tiers']['1']['burst_share']:.4f} top3_share={burst_conc46['tiers']['3']['burst_share']:.4f} top5_share={_top5_share46:.4f} top10_share={burst_conc46['tiers']['10']['burst_share']:.4f} eff_n={burst_conc46['eff_n']:.4f} zero_rate={_a24['zero_rate']:.4f} ex_top10_ratio={ex46['burst_top10']['agg']['ratio_sum']:+.4f} ex_worst_ratio={ex46['worst']['agg']['ratio_sum']:+.4f} verdict_half={verdict2646_half}")
    log(f"CHECKS2646 {uname} {sum(checks2646)}/{len(checks2646)} formal_pass=0 diagnostic_only")

    attr_rec = dict(cost=0.005, det_cold_term=det_term, w4_med=float(np.median(w4_terms)),
        w4_p10=float(np.percentile(w4_terms, 10)), w4_p90=float(np.percentile(w4_terms, 90)),
        w4_terms=[float(x) for x in w4_terms], w4_trades_med=w4_tr_med, w4_lot_f_med=w4_f_med,
        cold_random={k: dict(med=v["med"], p10=v["p10"], p90=v["p90"], mean=v["mean"],
            det_inc_vs_med=v["det_inc_vs_med"], det_pctile30=v["det_pctile"],
            frac_rand_ge_det=v["frac_rand_ge_det"], trades_med=v["trades_med"],
            merged_med=v["merged_med"], merged_p10=v["merged_p10"], merged_p90=v["merged_p90"],
            rand_inc_merged=v["rand_inc_merged"], wk_t_det_vs_randmed=v["wk_t_det_vs_randmed"],
            terms=[float(x) for x in v["terms"]],
            merged_terms=[float(x) for x in v["merged_terms"]]) for k, v in cold_rand.items()},
        w4_random_main=dict(med=float(np.median(rw_terms)), p10=float(np.percentile(rw_terms, 10)),
            p90=float(np.percentile(rw_terms, 90)), mean=float(rw_terms.mean()),
            terms=[float(x) for x in rw_terms], trades_med=rw_tr_med, lot_f_med=rw_f_med,
            pool_days=int(len(sig_rand)), pool_sz_med=float(np.median(pool_sz)),
            w4_inc_vs_med=float(np.median(w4_terms)-np.median(rw_terms)),
            pair_frac_w4_gt_rand=pair_frac, wk_t_w4med_vs_randmed=float(wk_t(wk_w4-wk_rw))),
        combos=dict(M_det_w4=[float(x) for x in M_dw], M_randcold_w4=[float(x) for x in M_rw4],
            M_det_randw4=[float(x) for x in M_drw], M_randcold_randw4=[float(x) for x in M_rr],
            medians=dict(det_w4=float(np.median(M_dw)), randcold_w4=float(np.median(M_rw4)),
                det_randw4=float(np.median(M_drw)), randcold_randw4=float(np.median(M_rr)))),
        shapley=dict(total_mean=float(total_inc.mean()), total_med=float(np.median(total_inc)),
            cold_mean=float(shap_cold.mean()), cold_med=float(np.median(shap_cold)),
            cold_p10=float(np.percentile(shap_cold, 10)), cold_p90=float(np.percentile(shap_cold, 90)),
            cold_frac_pos=float(np.mean(shap_cold > 0)),
            cold_share_mean=float(shap_cold.mean()/total_inc.mean()),
            w4_mean=float(shap_w4.mean()), w4_med=float(np.median(shap_w4)),
            w4_p10=float(np.percentile(shap_w4, 10)), w4_p90=float(np.percentile(shap_w4, 90)),
            w4_frac_pos=float(np.mean(shap_w4 > 0)),
            w4_share_mean=float(shap_w4.mean()/total_inc.mean()),
            cold_per_seed=[float(x) for x in shap_cold], w4_per_seed=[float(x) for x in shap_w4]),
        log_decomp_samepool=dict(log_inc_med=float(np.median(log_inc)), log_inc_mean=float(log_inc.mean()),
            half_log_cold_med=float(np.median(log_cold_half)), half_log_cold_mean=float(log_cold_half.mean()),
            rebal_bonus_log_med=float(np.median(log_bonus)), rebal_bonus_log_mean=float(log_bonus.mean())),
        paired_samepool=dict(inc_med=float(np.median(M_dw-M_rw4)), inc_mean=float(np.mean(M_dw-M_rw4)),
            frac_pos=float(np.mean(M_dw > M_rw4)),
            median_diff_rand_inc=float(t05["merge_med"]-np.median(M_rw4))),
        yearly2581=yearly2581, concentration2581=conc2581, segments2581=seg2581,
        attribution2592=attr2592, pool2596=pool2596, pool_conc2601=conc2601_rec, fixed2606=rec2606, next2611=rec2611, ctrl2616=rec2616, srcnonpos2621=rec2621, topnextnext2626=rec2626, nontopnextnext2631=rec2631, fullpos2636=rec2636, cohort2641=rec2641, cohort2024_2646=rec2646,
        ew_gross_adj=ew_adj_term, merge_med=t05["merge_med"],
        wk_t_vs0=t05["wk_t_vs0"], wk_t_diff_vs_eqw_adj=t05["wk_t_diff_vs_eqw_adj"])

    results["universes"][uname] = dict(
        univ_main=int((main & pm).sum()), elig_stockdays=elig_sd, cand_stockdays=cand_sd,
        tradable_stockdays=trad_sd, gate_open_days=gate_open,
        div_events_half=int(ev_h.sum()), div_mean_y_half=float(Yall[ev_h].mean()),
        w4_signals=int(sum(len(v) for v in sig.values())), w4_signal_days=len(sig),
        eqw=dict(terminal=EQW[uname]["terminal"], mdd=EQW[uname]["mdd"],
                 gross_adj_terminal=float(ew_adj_curve[-1]), gross_adj_mdd=mdd_of(ew_adj_curve),
                 uplift_ratio=float(ew_adj_curve[-1]/EQW[uname]["terminal"]),
                 ann_uplift=ann_uplift(ew_adj_curve[-1]/EQW[uname]["terminal"]),
                 events_in_ew=ew_events_in, yearly_adj=yearly_mult(ew_adj_curve),
                 yearly_base=yearly_mult(EQW[uname]["curve"])),
        sleeves=sleeve, uplift=uplift, attribution=attr_rec)


_d = {u: results["universes"][u]["attribution"]["pool_conc2601"]["contrast_2024_26_vs_2021_23"] for u in ("odd", "even")}
_dr = {u: results["universes"][u]["attribution"]["pool_conc2601"]["contrast_2024_25_vs_2021_23"] for u in ("odd", "even")}
if _d["odd"]["share_pos_diff"] > 0 and _d["even"]["share_pos_diff"] > 0:
    _v = "近段加重(主判据share_pos奇偶同升)"
elif _d["odd"]["share_pos_diff"] < 0 and _d["even"]["share_pos_diff"] < 0:
    _v = "未加重(主判据share_pos奇偶同降)"
else:
    _v = "奇偶不一致(主判据share_pos异号)"
results["verdict2601"] = dict(primary_share_pos_diff={u: _d[u]["share_pos_diff"] for u in _d},
    secondary_share_net_diff={u: _d[u]["share_net_diff"] for u in _d},
    robustness_2024_25_share_pos_diff={u: _dr[u]["share_pos_diff"] for u in _dr},
    verdict=_v, formal_pass=0)
log(f"VERDICT2601 primary_share_pos_diff odd={_d['odd']['share_pos_diff']:+.4f} even={_d['even']['share_pos_diff']:+.4f} "
    f"secondary_share_net_diff odd={('%+.4f' % _d['odd']['share_net_diff']) if _d['odd']['share_net_diff'] is not None else 'NA'} "
    f"even={('%+.4f' % _d['even']['share_net_diff']) if _d['even']['share_net_diff'] is not None else 'NA'} "
    f"robust2024-25_share_pos_diff odd={_dr['odd']['share_pos_diff']:+.4f} even={_dr['even']['share_pos_diff']:+.4f} "
    f"verdict={_v} formal_pass=0 diagnostic_only")
_r26 = {u: results["universes"][u]["attribution"]["fixed2606"] for u in ("odd", "even")}
_v26o, _v26e = _r26["odd"]["verdict_half"], _r26["even"]["verdict_half"]
if _v26o.startswith("轮换") and _v26e.startswith("轮换"):
    _v26 = "逐年轮换(两半主判据同判轮换: 集中是不同年份不同赢家拼出, 非同一批股持续霸占逐年top5)"
elif _v26o.startswith("持续") and _v26e.startswith("持续"):
    _v26 = "同一批股持续(两半主判据同判持续)"
elif _v26o.startswith("混合") and _v26e.startswith("混合"):
    _v26 = "混合/部分轮换(两半主判据均未满足强条件)"
else:
    _v26 = f"奇偶不一致(奇:{_v26o} 偶:{_v26e})"
results["verdict2606"] = dict(
    overlap_rate={u: _r26[u]["overlap_rate"] for u in _r26},
    overlap_slots={u: _r26[u]["overlap_slots"] for u in _r26},
    distinct_yearly_top5={u: _r26[u]["distinct_yearly_top5"] for u in _r26},
    adj_mean={u: _r26[u]["adj_mean"] for u in _r26},
    med_pos_years_fixed={u: _r26[u]["med_pos_years_fixed"] for u in _r26},
    med_eff_years_fixed={u: _r26[u]["med_eff_years_fixed"] for u in _r26},
    group_eff_years={u: _r26[u]["group"]["eff_years"] for u in _r26},
    group_recent_share_total={u: _r26[u]["group"]["recent_share_of_total"] for u in _r26},
    verdict_half={u: _r26[u]["verdict_half"] for u in _r26},
    verdict=_v26, formal_pass=0)
log(f"VERDICT2606 overlap odd={_r26['odd']['overlap_slots']}/30 rate={_r26['odd']['overlap_rate']:.4f} distinct={_r26['odd']['distinct_yearly_top5']}/30 adj_mean={_r26['odd']['adj_mean']:.4f} "
    f"even={_r26['even']['overlap_slots']}/30 rate={_r26['even']['overlap_rate']:.4f} distinct={_r26['even']['distinct_yearly_top5']}/30 adj_mean={_r26['even']['adj_mean']:.4f} "
    f"med_pos_years odd={_r26['odd']['med_pos_years_fixed']:.4f} even={_r26['even']['med_pos_years_fixed']:.4f} "
    f"med_eff_years odd={_r26['odd']['med_eff_years_fixed']:.4f} even={_r26['even']['med_eff_years_fixed']:.4f} "
    f"group_eff_years odd={_r26['odd']['group']['eff_years']:.4f} even={_r26['even']['group']['eff_years']:.4f} "
    f"verdict={_v26} formal_pass=0 diagnostic_only fixed_group_incl_future_timing_decomp_only")
log("NOTE 2606 diagnostic only: fixed-top5 stock x year matrix/era HHI/rotation above, pre-registered primary verdict (persistent overlap>=0.5 & distinct<=15; rotation overlap<=0.25 & distinct>=24; else mixed); fixed group selected on full sample incl future years, timing decomposition only, not independent evidence, not an ex-ante selectable portfolio; formal_pass=0")
log("NOTE 2601 diagnostic only: yearly/segment pool top5 concentration above, primary=pooled share_pos 2024-26 vs 2021-23, formal_pass=0. NOTE 2596 diagnostic only: pool (samepool random sleeve) ex-top1/top2/top5 by expected contribution above, accounting removal not rerun counterfactual, no tier selection, formal_pass=0. NOTE 2592 diagnostic only: full-sample ex-top1/top2/top5 per-stock attribution both parities above; accounting removal not rerun counterfactual; no tier selection, no five-line verdict, no pass candidate, formal_pass=0; EW dividend-adjusted gross (EW tax 未核实); execution/real slippage/rolling OOS 未核实")
_r61 = {u: results["universes"][u]["attribution"]["next2611"] for u in ("odd", "even")}
_v61o, _v61e = _r61["odd"]["verdict_half"], _r61["even"]["verdict_half"]
if _v61o.startswith("熄火") and _v61e.startswith("熄火"):
    _v61 = "单年爆发后熄火(两半主判据同判熄火: 次年合计至多源年1/4且正槽不过半)"
elif _v61o.startswith("延续") and _v61e.startswith("延续"):
    _v61 = "单年爆发后延续(两半主判据同判延续)"
elif _v61o.startswith("混合") and _v61e.startswith("混合"):
    _v61 = "混合/部分延续(两半主判据均未满足强条件)"
else:
    _v61 = f"奇偶不一致(奇:{_v61o} 偶:{_v61e})"
results["verdict2611"] = dict(
    ratio_sum={u: _r61[u]["pooled"]["ratio_sum"] for u in _r61},
    ratio_sum_ex_partial={u: _r61[u]["pooled_ex_partial"]["ratio_sum"] for u in _r61},
    source_sum={u: _r61[u]["pooled"]["source_sum"] for u in _r61},
    next_sum={u: _r61[u]["pooled"]["next_sum"] for u in _r61},
    n_pos={u: _r61[u]["pooled"]["n_pos"] for u in _r61},
    n_active={u: _r61[u]["pooled"]["n_active"] for u in _r61},
    n_zero={u: _r61[u]["pooled"]["n_zero"] for u in _r61},
    n_neg={u: _r61[u]["pooled"]["n_neg"] for u in _r61},
    n_in_next_top5={u: _r61[u]["pooled"]["n_in_next_top5"] for u in _r61},
    med_ratio={u: _r61[u]["pooled"]["med_ratio"] for u in _r61},
    next_share_pos_pooled={u: _r61[u]["pooled"]["next_share_pos_pooled"] for u in _r61},
    next_vs_own_top5_pooled={u: _r61[u]["pooled"]["next_vs_own_top5_pooled"] for u in _r61},
    verdict_half={u: _r61[u]["verdict_half"] for u in _r61},
    verdict=_v61, formal_pass=0)
log(f"VERDICT2611 ratio_sum odd={_r61['odd']['pooled']['ratio_sum']:+.4f} even={_r61['even']['pooled']['ratio_sum']:+.4f} "
    f"ex_partial odd={_r61['odd']['pooled_ex_partial']['ratio_sum']:+.4f} even={_r61['even']['pooled_ex_partial']['ratio_sum']:+.4f} "
    f"source_sum odd={_r61['odd']['pooled']['source_sum']:+.4f} even={_r61['even']['pooled']['source_sum']:+.4f} "
    f"next_sum odd={_r61['odd']['pooled']['next_sum']:+.4f} even={_r61['even']['pooled']['next_sum']:+.4f} "
    f"pos odd={_r61['odd']['pooled']['n_pos']}/25 even={_r61['even']['pooled']['n_pos']}/25 "
    f"active odd={_r61['odd']['pooled']['n_active']}/25 even={_r61['even']['pooled']['n_active']}/25 "
    f"in_next_top5 odd={_r61['odd']['pooled']['n_in_next_top5']}/25 even={_r61['even']['pooled']['n_in_next_top5']}/25 "
    f"med_ratio odd={_r61['odd']['pooled']['med_ratio']:+.4f} even={_r61['even']['pooled']['med_ratio']:+.4f} "
    f"verdict={_v61} formal_pass=0 diagnostic_only yearly_top5_ex_post_timing_decomp_only")
log("NOTE 2611 diagnostic only: yearly-top5 next-year contribution above, pre-registered primary verdict (continuation pooled ratio>=0.5 & pos>=13/25; fade ratio<=0.25 & pos<=12/25; else mixed); 2025 cohort next=2026 partial flagged, ex-partial descriptive only; yearly top5 selected ex post, not an ex-ante rule, not OOS; formal_pass=0")

_r16 = {u: results["universes"][u]["attribution"]["ctrl2616"] for u in ("odd", "even")}
_v16o, _v16e = _r16["odd"]["verdict_half"], _r16["even"]["verdict_half"]
if _v16o.startswith("池普遍") and _v16e.startswith("池普遍"):
    _v16 = "池普遍熄火(两半主判据同判: 非top5活跃股次年同样多数消失/非正且合计比<=0.25, 熄火非top5特有)"
elif _v16o.startswith("top5特有") and _v16e.startswith("top5特有"):
    _v16 = "top5特有熄火(两半主判据同判: 对照次年多数活跃且正且合计比>=0.5)"
elif _v16o.startswith("混合") and _v16e.startswith("混合"):
    _v16 = "混合(两半主判据均未满足强条件)"
else:
    _v16 = f"奇偶不一致(奇:{_v16o} 偶:{_v16e})"
results["verdict2616"] = dict(
    ctrl={u: _r16[u]["pooled"]["all"] for u in _r16},
    ctrl_srcpos={u: _r16[u]["pooled"]["srcpos"] for u in _r16},
    ctrl_rank6_20={u: _r16[u]["pooled"]["rank6_20"] for u in _r16},
    top5={u: _r16[u]["pooled"]["top5"] for u in _r16},
    diff_ctrl_minus_top5={u: _r16[u]["pooled"]["diff_ctrl_minus_top5"] for u in _r16},
    ctrl_ex_partial={u: _r16[u]["pooled_ex_partial"]["all"] for u in _r16},
    verdict_half={u: _r16[u]["verdict_half"] for u in _r16},
    verdict=_v16, formal_pass=0)
for _u in ("odd", "even"):
    _c = _r16[_u]["pooled"]["all"]; _t = _r16[_u]["pooled"]["top5"]; _dd = _r16[_u]["pooled"]["diff_ctrl_minus_top5"]
    log(f"VERDICT2616 {_u} ctrl_slots={_c['n_slots']} ctrl_ratio={_c['ratio_sum']:+.4f} ctrl_active_rate={_c['active_rate']:.4f} ctrl_pos_rate={_c['pos_rate']:.4f} ctrl_mean_next={_c['mean_next']:+.4f} top5_ratio={_t['ratio_sum']:+.4f} top5_active_rate={_t['active_rate']:.4f} top5_pos_rate={_t['pos_rate']:.4f} top5_mean_next={_t['mean_next']:+.4f} diff_active_rate={_dd['active_rate']:+.4f} diff_pos_rate={_dd['pos_rate']:+.4f} diff_mean_next={_dd['mean_next']:+.4f} diff_ratio={_dd['ratio_sum']:+.4f}")
log(f"VERDICT2616 verdict={_v16} formal_pass=0 diagnostic_only ex_post_timing_decomp_only")
log("NOTE 2616 diagnostic only: non-top5 active control next-year contribution above, pre-registered primary verdict (pool-wide fade ctrl active_rate<=0.5 & pos_rate<=0.5 & ratio<=0.25; top5-specific active_rate>0.5 & pos_rate>0.5 & ratio>=0.5; else mixed); strata/ex-partial/segments descriptive only; ex-post split, not an ex-ante rule, not OOS; formal_pass=0")

_r21 = {u: results["universes"][u]["attribution"]["srcnonpos2621"] for u in ("odd", "even")}
_v21o, _v21e = _r21["odd"]["verdict_half"], _r21["even"]["verdict_half"]
if _v21o.startswith("高度集中") and _v21e.startswith("高度集中"):
    _v21 = "高度集中(两半判读同判: 转正由单队列或少数正槽主导)"
elif _v21o.startswith("分散") and _v21e.startswith("分散"):
    _v21 = "分散(两半判读同判)"
elif _v21o.startswith("中等") and _v21e.startswith("中等"):
    _v21 = "中等集中/混合(两半判读均未满足强条件)"
else:
    _v21 = f"奇偶不一致(奇:{_v21o} 偶:{_v21e})"
results["verdict2621"] = dict(
    pooled={u: {k: v for k, v in _r21[u]["pooled"].items() if k != "top10_rows"} for u in _r21},
    pooled_ex_partial_next_sum={u: _r21[u]["pooled_ex_partial"]["next_sum"] for u in _r21},
    cohort_next_sum={u: {y: _r21[u]["cohorts"][y]["next_sum"] for y in _r21[u]["cohorts"]} for u in _r21},
    verdict_half={u: _r21[u]["verdict_half"] for u in _r21},
    verdict=_v21, formal_pass=0)
for _u in ("odd", "even"):
    _g = _r21[_u]["pooled"]
    log(f"VERDICT2621 {_u} slots={_g['n_slots']} next_sum={_g['next_sum']:+.4f} gross_pos={_g['gross_pos']:+.4f} gross_neg={_g['gross_neg']:+.4f} pos={_g['n_pos']}/{_g['n_slots']} active_rate={_g['active_rate']:.4f} max_cohort_year={_g['max_cohort_year']} max_cohort_share_gross_pos={_g['max_cohort_share_gross_pos']:.4f} max_cohort_share_net={_g['max_cohort_share_net']:.4f} top1_share_gross_pos={_g['top1']['share_gross_pos']:.4f} top5_share_gross_pos={_g['top5']['share_gross_pos']:.4f} top10_share_gross_pos={_g['top10']['share_gross_pos']:.4f} eff_n_pos={_g['eff_n_pos']:.4f} eff_n_cohorts={_g['eff_n_cohorts']:.4f} net_ex_top5={_g['net_ex_top5']:+.4f}")
log(f"VERDICT2621 verdict={_v21} formal_pass=0 diagnostic_only ex_post_timing_decomp_only")
log("NOTE 2621 diagnostic only: source-nonpos layer next-year concentration above, pre-registered label (highly-concentrated max cohort gross-pos share>=0.5 or top5 positive-slot share>=0.5; dispersed both<0.25; else medium/mixed); ex-partial/segments descriptive only; ex-post split, not an ex-ante rule, not OOS, no new rule; formal_pass=0")


_r2626 = {u: results["universes"][u]["attribution"]["topnextnext2626"] for u in ("odd", "even")}
_v26o2, _v26e2 = _r2626["odd"]["verdict_half"], _r2626["even"]["verdict_half"]
if _v26o2.startswith("熄火") and _v26e2.startswith("熄火"):
    _v2626 = "单年爆发后熄火(两半两档同判熄火: 再下一年合计至多爆发年可观测合计1/4且正率不过半)"
elif _v26o2.startswith("延续") and _v26e2.startswith("延续"):
    _v2626 = "单年爆发后延续(两半两档同判延续)"
else:
    _v2626 = f"混合/不一致(奇:{_v26o2} 偶:{_v26e2})"
results["verdict2626"] = dict(
    tiers={u: {tn: _r2626[u]["tiers"][tn]["agg"] for tn in ("top5","top10","rank6_10")} for u in _r2626},
    verdict_tier={u: {tn: _r2626[u]["tiers"][tn]["verdict_tier"] for tn in ("top5","top10")} for u in _r2626},
    verdict_half={u: _r2626[u]["verdict_half"] for u in _r2626},
    verdict=_v2626, formal_pass=0)
for _u in ("odd", "even"):
    for _tn in ("top5", "top10"):
        _a = _r2626[_u]["tiers"][_tn]["agg"]
        log(f"VERDICT2626 {_u} tier={_tn} n_top={_a['n_top']} n_observable={_a['n_observable']} n_unavailable={_a['n_unavailable']} burst_all={_a['burst_sum_all']:+.4f} burst_obs={_a['burst_sum_observable']:+.4f} nextnext_sum={_a['nextnext_sum']:+.4f} ratio_sum={_a['ratio_sum']:+.4f} med_ratio={_a['med_ratio']:+.4f} pos={_a['n_pos']}/{_a['n_observable']} pos_rate={_a['pos_rate']:.4f} active={_a['n_active']}/{_a['n_observable']} zero={_a['n_zero']} neg={_a['n_neg']} in_nextnext_top5={_a['n_in_nextnext_top5']}/{_a['n_observable']} verdict_tier={_r2626[_u]['tiers'][_tn]['verdict_tier']}")
log(f"VERDICT2626 verdict={_v2626} formal_pass=0 diagnostic_only ex_post_timing_decomp_only")
log("NOTE 2626 diagnostic only: srcnonpos top5/top10 positive slots next-next-year contribution above, pre-registered verdict per half per tier (fade ratio<=0.25 & pos_rate<=0.5; continuation ratio>=0.5 & pos_rate>0.5; else mixed), both tiers reported no tier selection; source-2025 slots next-next 2027 unobservable excluded from denominator not zero, source-2024 next-next 2026 partial flagged; ex-post slot selection, not an ex-ante rule, not OOS, no new rule; formal_pass=0")


_r2631 = {u: results["universes"][u]["attribution"]["nontopnextnext2631"] for u in ("odd", "even")}
_r2626b = {u: results["universes"][u]["attribution"]["topnextnext2626"] for u in ("odd", "even")}
_v31o, _v31e = _r2631["odd"]["verdict_half"], _r2631["even"]["verdict_half"]
if _v31o.startswith("熄火") and _v31e.startswith("熄火"):
    _v2631 = "正槽普遍熄火(非top两半两档同判熄火, 2626熄火非top特有)"
elif _v31o.startswith("延续") and _v31e.startswith("延续"):
    _v2631 = "熄火为top特有(非top两半两档同判延续)"
else:
    _v2631 = f"混合/不一致(奇:{_v31o} 偶:{_v31e}; 不得报普遍也不得报top特有)"
results["verdict2631"] = dict(
    tiers={u: {tn: _r2631[u]["tiers"][tn]["agg"] for tn in ("nontop5","nontop10","all_pos")} for u in _r2631},
    verdict_tier={u: {tn: _r2631[u]["tiers"][tn]["verdict_tier"] for tn in ("nontop5","nontop10")} for u in _r2631},
    verdict_half={u: _r2631[u]["verdict_half"] for u in _r2631},
    diff_ratio_nontop_minus_top={u: dict(
        nontop5_minus_top5=float(_r2631[u]["tiers"]["nontop5"]["agg"]["ratio_sum"]-_r2626b[u]["tiers"]["top5"]["agg"]["ratio_sum"]),
        nontop10_minus_top10=float(_r2631[u]["tiers"]["nontop10"]["agg"]["ratio_sum"]-_r2626b[u]["tiers"]["top10"]["agg"]["ratio_sum"])) for u in _r2631},
    verdict=_v2631, formal_pass=0)
for _u in ("odd", "even"):
    for _tn in ("nontop5", "nontop10", "all_pos"):
        _a = _r2631[_u]["tiers"][_tn]["agg"]
        log(f"VERDICT2631 {_u} tier={_tn} n={_a['n_top']} n_observable={_a['n_observable']} n_unavailable={_a['n_unavailable']} burst_all={_a['burst_sum_all']:+.4f} burst_obs={_a['burst_sum_observable']:+.4f} nextnext_sum={_a['nextnext_sum']:+.4f} ratio_sum={_a['ratio_sum']:+.4f} med_ratio={_a['med_ratio']:+.4f} pos={_a['n_pos']}/{_a['n_observable']} pos_rate={_a['pos_rate']:.4f} active={_a['n_active']}/{_a['n_observable']} zero={_a['n_zero']} neg={_a['n_neg']} in_nextnext_top5={_a['n_in_nextnext_top5']}/{_a['n_observable']} verdict_tier={_r2631[_u]['tiers'][_tn]['verdict_tier']}")
log(f"VERDICT2631 verdict={_v2631} formal_pass=0 diagnostic_only ex_post_timing_decomp_only")
log("NOTE 2631 diagnostic only: srcnonpos non-top positive slots (complement of 2626 top5/top10: rank6+ / rank11+) next-next-year contribution above, pre-registered verdict per half per tier (fade ratio<=0.25 & pos_rate<=0.5; continuation ratio>=0.5 & pos_rate>0.5; else mixed); both halves both tiers fade = fade is general to positive slots, both continuation = fade is top-specific, else mixed; source-2025 slots next-next 2027 unobservable excluded from denominator not zero, source-2024 next-next 2026 partial flagged; ex-post slot selection, not an ex-ante rule, not OOS, no new rule; formal_pass=0")


_r2636 = {u: results["universes"][u]["attribution"]["fullpos2636"] for u in ("odd", "even")}
_v36o, _v36e = _r2636["odd"]["verdict_half"], _r2636["even"]["verdict_half"]
if _v36o.startswith("熄火") and _v36e.startswith("熄火"):
    _v2636 = "全层熄火(两半全正层同判熄火: 再下一年合计至多爆发年可观测合计1/4且正率不过半)"
elif _v36o.startswith("延续") and _v36e.startswith("延续"):
    _v2636 = "全层延续(两半全正层同判延续)"
else:
    _v2636 = f"混合/不一致(奇:{_v36o} 偶:{_v36e}; 不得报全层熄火也不得报全层延续)"
results["verdict2636"] = dict(
    full={u: _r2636[u]["full"] for u in _r2636},
    strength={u: _r2636[u]["strength"] for u in _r2636},
    pos_share={u: _r2636[u]["pos_share"] for u in _r2636},
    composition={u: _r2636[u]["composition"] for u in _r2636},
    full_ex_partial={u: _r2636[u]["full_ex_partial"] for u in _r2636},
    verdict_half={u: _r2636[u]["verdict_half"] for u in _r2636},
    verdict=_v2636, formal_pass=0)
for _u in ("odd", "even"):
    _a = _r2636[_u]["full"]; _st = _r2636[_u]["strength"]; _ps = _r2636[_u]["pos_share"]
    log(f"VERDICT2636 {_u} n={_a['n_top']} n_observable={_a['n_observable']} n_unavailable={_a['n_unavailable']} burst_all={_a['burst_sum_all']:+.4f} burst_obs={_a['burst_sum_observable']:+.4f} burst_unavail={_a['burst_sum_unavailable']:+.4f} unavail_share_burst={_a['unavailable_share_burst_all']:.4f} nextnext_sum={_a['nextnext_sum']:+.4f} ratio_sum={_a['ratio_sum']:+.4f} decay={_st['decay']:.4f} gap_to_0.25={_st['gap_to_fade_bound']:.4f} gap_to_0.5={_st['gap_to_cont_bound']:.4f} med_ratio={_a['med_ratio']:+.4f} pos={_a['n_pos']}/{_a['n_observable']} pos_rate={_a['pos_rate']:.4f} pos_share_active={_ps['nextnext_pos_share_active']:.4f} burst_pos_share_srcnonpos={_ps['burst_pos_share_srcnonpos']:.4f} active={_a['n_active']}/{_a['n_observable']} zero={_a['n_zero']} zero_rate={_a['zero_rate']:.4f} neg={_a['n_neg']} in_nextnext_top5={_a['n_in_nextnext_top5']}/{_a['n_observable']} verdict_half={_r2636[_u]['verdict_half']}")
log(f"VERDICT2636 verdict={_v2636} formal_pass=0 diagnostic_only ex_post_timing_decomp_only")
log("NOTE 2636 diagnostic only: full positive layer (top+nontop merged, same slots as 2626+2631, not independent evidence) next-next-year summary above, pre-registered verdict per half (fade ratio<=0.25 & pos_rate<=0.5; continuation ratio>=0.5 & pos_rate>0.5; else mixed), both halves fade = full-layer fade; fade strength (decay=1-ratio, gaps to 0.25/0.5, med ratio, zero rate) and positive-slot shares (burst pos share of source-nonpos layer, next-next pos rate / pos share of active, top/nontop composition weights and weighted contributions) descriptive only, no new band thresholds; source-2025 slots next-next 2027 unobservable excluded from denominator not zero, source-2024 next-next 2026 partial flagged; ex-post slot selection, not an ex-ante rule, not OOS, no new rule; formal_pass=0")


_r2641 = {u: results["universes"][u]["attribution"]["cohort2641"] for u in ("odd", "even")}
_v41o, _v41e = _r2641["odd"]["verdict_half"], _r2641["even"]["verdict_half"]
_cross41 = ("强跨队列", "跨队列")
if _v41o.startswith(_cross41) and _v41e.startswith(_cross41):
    _v2641 = "跨队列熄火(两半同属跨队列: 熄火非单队列决定, 逐一剔队列后仍熄火)"
elif _v41o.startswith("单队列主导") and _v41e.startswith("单队列主导"):
    _v2641 = "单队列主导(两半同判: 全层熄火由单队列决定, 剔除后不再熄火)"
else:
    _v2641 = f"混合/不一致(奇:{_v41o} 偶:{_v41e}; 不得报跨队列也不得报单队列主导)"
results["verdict2641"] = dict(
    cohorts={u: {y: _r2641[u]["cohorts"][y]["agg"] for y in _r2641[u]["cohorts"]} for u in _r2641},
    verdict_cohort={u: {y: _r2641[u]["cohorts"][y]["verdict_cohort"] for y in _r2641[u]["cohorts"]} for u in _r2641},
    loco={u: {y: _r2641[u]["loco"][y]["agg"] for y in _r2641[u]["loco"]} for u in _r2641},
    dominance={u: _r2641[u]["dominance"] for u in _r2641},
    verdict_half={u: _r2641[u]["verdict_half"] for u in _r2641},
    verdict=_v2641, formal_pass=0)
for _u in ("odd", "even"):
    for _y in ("2021", "2022", "2023", "2024", "2025"):
        _c = _r2641[_u]["cohorts"][_y]; _a = _c["agg"]
        if _a["n_observable"]:
            log(f"VERDICT2641 {_u} source={_y} n={_a['n_top']} n_observable={_a['n_observable']} burst_obs={_a['burst_sum_observable']:+.4f} weight={_c['burst_obs_weight']:.4f} nextnext_sum={_a['nextnext_sum']:+.4f} ratio_sum={_a['ratio_sum']:+.4f} decay={_c['decay']:.4f} pos={_a['n_pos']}/{_a['n_observable']} pos_rate={_a['pos_rate']:.4f} contrib={_c['contrib_to_full_ratio']:+.4f} verdict_cohort={_c['verdict_cohort']}")
        else:
            log(f"VERDICT2641 {_u} source={_y} n={_a['n_top']} n_observable=0 burst_all={_a['burst_sum_all']:+.4f} burst_all_share={_c['burst_all_share']:.4f} nextnext=NA verdict_cohort=不可观测")
    _d41 = _r2641[_u]["dominance"]
    log(f"VERDICT2641 {_u} dominance fade_cohorts={_d41['n_fade_cohorts']}/4 loco_fade={_d41['n_loco_fade']}/4 loco_flip_years={_d41['loco_flip_years']} max_weight_year={_d41['max_weight_year']} max_weight={_d41['max_weight']:.4f} max_abs_contrib_year={_d41['max_abs_contrib_year']} max_abs_contrib_share={_d41['max_abs_contrib_share']:.4f} eff_n_weight={_d41['eff_n_cohorts_weight']:.4f} verdict_half={_r2641[_u]['verdict_half']}")
log(f"VERDICT2641 verdict={_v2641} formal_pass=0 diagnostic_only ex_post_timing_decomp_only")
log("NOTE 2641 diagnostic only: full positive layer split by source-year cohort 2021-2025 (same slots as 2636, burst=src+1 so same partition as 2636 by-burst, not independent evidence) next-next-year ratio by parity above, pre-registered cohort verdict (fade ratio<=0.25 & pos_rate<=0.5; continuation >=0.5 & >0.5; else mixed), leave-one-cohort-out dominance check (strong cross-cohort=all observable cohorts fade & every LOCO fade; cross-cohort majority=fade cohorts>half & every LOCO fade; single-cohort-dominated=full fade but some LOCO not fade; else mixed); source-2025 cohort next-next 2027 unobservable excluded not zero, source-2024 next-next 2026 partial flagged; ex-post slot selection, not an ex-ante rule, not OOS, no new rule; formal_pass=0")


_r2646 = {u: results["universes"][u]["attribution"]["cohort2024_2646"] for u in ("odd", "even")}
_v46o, _v46e = _r2646["odd"]["verdict_half"], _r2646["even"]["verdict_half"]
if _v46o.startswith("普遍熄火") and _v46e.startswith("普遍熄火"):
    _v2646 = "普遍熄火(两半同判: 源2024队列熄火非单槽决定, 剔爆发top1/3/5/10与剔最负槽后仍全熄火; 爆发量级集中度逐半另报)"
elif _v46o.startswith("单槽主导") and _v46e.startswith("单槽主导"):
    _v2646 = "单槽主导(两半同判: 源2024队列量级/判读由单槽决定)"
else:
    _v2646 = f"混合/不一致(奇:{_v46o} 偶:{_v46e}; 不得报普遍也不得报单槽主导)"
results["verdict2646"] = dict(
    cohort={u: _r2646[u]["cohort_agg"] for u in _r2646},
    weight={u: _r2646[u]["weight"] for u in _r2646},
    composition={u: _r2646[u]["composition"] for u in _r2646},
    burst_conc={u: _r2646[u]["burst_conc"] for u in _r2646},
    nextnext_conc={u: _r2646[u]["nextnext_conc"] for u in _r2646},
    ex={u: {t: {"agg": _r2646[u]["ex"][t]["agg"], "verdict": _r2646[u]["ex"][t]["verdict"],
                "weight_vs_full_obs": _r2646[u]["ex"][t]["weight_vs_full_obs"],
                "full_agg": _r2646[u]["ex"][t]["full_agg"]} for t in _r2646[u]["ex"]} for u in _r2646},
    burst_tier={u: _r2646[u]["burst_tier"] for u in _r2646},
    verdict_half={u: _r2646[u]["verdict_half"] for u in _r2646},
    verdict=_v2646, formal_pass=0)
for _u in ("odd", "even"):
    _r = _r2646[_u]; _a = _r["cohort_agg"]
    log(f"VERDICT2646 {_u} source=2024 n={_a['n_top']} weight={_r['weight']:.4f} burst={_a['burst_sum_observable']:+.4f} nextnext={_a['nextnext_sum']:+.4f} ratio={_a['ratio_sum']:+.4f} pos={_a['n_pos']}/{_a['n_observable']} zero_rate={_a['zero_rate']:.4f} burst_tier={_r['burst_tier']} top5_share={_r['burst_conc']['tiers']['5']['burst_share']:.4f} verdict_half={_r['verdict_half']}")
log(f"VERDICT2646 verdict={_v2646} formal_pass=0 diagnostic_only ex_post_timing_decomp_only")
log("NOTE 2646 diagnostic only: source-2024 cohort (subset of 2641 same slots, burst2025 nextnext2026 partial) composition and nextnext concentration by parity above, pre-registered burst tier (top5 share>=0.5 few-slot concentrated, <0.25 dispersed, else medium) and generality verdict (single-slot-dominated=ex-burst-top1 not fade or ex-worst ratio>0.25; general fade=ex-burst-top1/3/5/10 and ex-worst all fade and zero_rate>=0.5; else mixed); ex-post slot selection, not an ex-ante rule, not OOS, no new rule; formal_pass=0")

log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
