#!/usr/bin/env python3
"""2383 真实ST剔除审计：逐年核对isST口径（戴帽摘帽）、内部一致性交叉验证。

数据 cache_full5_v2 + bs_aligned_v2（isST字段），口径同2374（主板前缀
600/601/603/605/000/001/002/003，面板N=3446含退市，逐日真实isST剔除）。
无本地公告数据：公告比对未核实，误剔误留只给内部交叉验证估计并标注。

交叉验证方法（涨跌停幅度）：主板ST涨跌幅5%、非ST 10%（数据内含2026-07-06
起ST幅度变10%的断点，见输出REGIME；断点后价格无法区分ST与否）。
理论涨跌停价=昨收原始价close_bs[t-1]（先四舍五入到分，float32存储误差）
*(1±幅度)，按交易所四舍五入到分（half-up，勿用Python round的banker舍入，
且float32的3.30实为3.29999995，不先取整会把5.15%的合法涨停误判违规）。
当日盘中极值收益 HR=H[t]/Cf[t-1]-1、LR=L[t]/Cf[t-1]-1（Cf为调整收盘
前向填充，同2374）；仅取连续两日都traded的股·日（剔除停牌复牌跳空）；
超出理论幅度+0.3pp记违规。封板5%：收盘收益距理论5%幅度<=0.15pp且
收盘=最高（涨）/最低（跌）（差<=0.1%）。
误剔估计=isST=1却突破5%幅度的股·日（断点前）；误留估计=isST=0的整段
spell（>=60个连续交易日）封板5%>=3次且从未突破5%幅度——正常10%股票
突破5%盘中幅度的日频约13%，长段零突破+多次恰封5%即5%制度特征。
"""
import hashlib, os, warnings
warnings.filterwarnings("ignore")
import numpy as np
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1 = f"{W}/data/cache_full5_v2.npz"; F2 = f"{W}/bs_aligned_v2.npz"
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s)

for f in (F1, F2):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
    log(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}")

d = np.load(F1, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(F2, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"dup_syms={N-len(set(syms))} days_monotonic={days==sorted(days)}")
log(f"ISST dtype=bool stockdays={int(ISST.sum())} traded_stockdays={int((ISST&traded).sum())} "
    f"nontraded_stockdays={int((ISST&~traded).sum())}")

# ---------- 逐年 ----------
trans = np.zeros((T, N), dtype=int); trans[1:] = ISST[1:].astype(int) - ISST[:-1].astype(int)
log(f"INITIAL_ST {days[0]} count={int(ISST[0].sum())}")
prev_end = None
for y in range(2020, 2027):
    m = np.array([x.startswith(str(y)) for x in days]); idx = np.where(m)[0]
    dai = int((trans[m] == 1).sum()); zhai = int((trans[m] == -1).sum())
    yend = int(ISST[idx[-1]].sum())
    recon = "" if prev_end is None else f" recon_prev+dai-zhai={prev_end+dai-zhai} match={prev_end+dai-zhai==yend}"
    log(f"YEAR {y} days={int(m.sum())} range={days[idx[0]]}..{days[idx[-1]]} "
        f"ST_stockdays={int(ISST[m].sum())} ST_traded_stockdays={int((ISST[m]&traded[m]).sum())} "
        f"ever_ST_stocks={int(ISST[m].any(0).sum())} yearend_ST={yend} dai={dai} zhai={zhai}{recon}")
    prev_end = yend
log(f"EVENTS_TOTAL dai={int((trans==1).sum())} zhai={int((trans==-1).sum())} "
    f"dai_months={dict(sorted(Counter(days[t][5:7] for t,i in np.argwhere(trans==1)).items()))} "
    f"zhai_months={dict(sorted(Counter(days[t][5:7] for t,i in np.argwhere(trans==-1)).items()))}")

# ---------- point-in-time / 幸存者 ----------
ever = ISST.any(0); now = ISST[-1]; always = ISST.all(0)
has = traded.any(0); first = np.argmax(traded, 0); last = T-1-np.argmax(traded[::-1], 0)
cut = int(np.searchsorted(days, "2026-01-01"))
log(f"PIT ever_ST={int(ever.sum())} lastday_ST={int(now.sum())} always_ST={int(always.sum())} "
    f"ever_not_now={int((ever&~now).sum())} now_not_always={int((now&~always).sum())} "
    f"stocks_with_transitions={int((np.abs(trans).sum(0)>0).sum())} "
    f"max_transitions_per_stock={int(np.abs(trans).sum(0).max())}")
spells = []
for i in range(N):
    s = ISST[:, i]; start = 0
    for t in range(1, T+1):
        if t == T or s[t] != s[start]:
            spells.append((bool(s[start]), start, t-1, i)); start = t
st_spells = [x for x in spells if x[0]]; non_spells = [x for x in spells if not x[0]]
dur = np.array([b-a+1 for _, a, b, _ in st_spells])
log(f"SPELLS ST_spells={len(st_spells)} (=initial{int(ISST[0].sum())}+dai{int((trans==1).sum())}) "
    f"dur_med={np.median(dur):.0f} dur_le5={int((dur<=5).sum())} dur_le20={int((dur<=20).sum())} dur_max={int(dur.max())} "
    f"short_spells={[(days[a],days[b],syms[i]) for _,a,b,i in st_spells if b-a+1<=5]}")
gap = [x for x in non_spells if x[1] > 0 and x[2] < T-1]
gd = np.array([b-a+1 for _, a, b, _ in gap])
log(f"SPELLS nonST_gap_spells_ST_both_sides={len(gap)} dur_med={np.median(gd):.0f} dur_min={int(gd.min())} dur_le20={int((gd<=20).sum())}")
log(f"SURVIVOR no_trade_stocks={int((~has).sum())} everST_among_them={int(ISST[:,~has].any(0).sum())} "
    f"last_trade_before_2026={int((has&(last<cut)).sum())} everST_among_them={int(ISST[:,has&(last<cut)].any(0).sum())} "
    f"first_trade_after_day20={int((has&(first>20)).sum())}")
before = sum(int(ISST[:first[i], i].sum()) for i in range(N) if has[i])
after = sum(int(ISST[last[i]+1:, i].sum()) for i in range(N) if has[i])
log(f"EDGE isST_before_first_trade_stockdays={before} isST_after_last_trade_stockdays={after} "
    f"(elig要求traded, 不影响剔除)")

# ---------- 涨跌停幅度交叉验证 ----------
consec = np.zeros_like(traded); consec[1:] = traded[1:] & traded[:-1]
with np.errstate(all="ignore"):
    R = np.full_like(C, np.nan); R[1:] = Cf[1:]/Cf[:-1]-1
    HR = np.full_like(C, np.nan); HR[1:] = H[1:]/Cf[:-1]-1
    LR = np.full_like(C, np.nan); LR[1:] = L[1:]/Cf[:-1]-1
    pc = np.full_like(C, np.nan); pc[1:] = np.round(RAW[:-1], 2)
    def rhu(x): return np.floor(x*100+0.5+1e-6)/100
    cap = {k: (rhu(pc*(1+k))/pc-1, rhu(pc*(1-k))/pc-1) for k in (0.05, 0.10)}
BREAK = "2026-07-06"
pre = np.array([x < BREAK for x in days])[:, None]
# 断点定位：2026年逐日ST突破5%计数
cu5, cd5 = cap[0.05]; cu10, cd10 = cap[0.10]
exc5 = np.maximum(HR-cu5, cd5-LR); exc10 = np.maximum(HR-cu10, cd10-LR)
exceed5 = consec & (exc5 > 0.003); exceed10 = consec & (exc10 > 0.003)
sealed5 = consec & (((np.abs(R-cu5) <= 0.0015) & (np.abs(C-H) <= 0.001*np.abs(C))) |
                    ((np.abs(R-cd5) <= 0.0015) & (np.abs(C-L) <= 0.001*np.abs(C))))
sealed10 = consec & (((np.abs(R-cu10) <= 0.0015) & (np.abs(C-H) <= 0.001*np.abs(C))) |
                     ((np.abs(R-cd10) <= 0.0015) & (np.abs(C-L) <= 0.001*np.abs(C))))
for t, day in enumerate(days):
    if "2026-06-29" <= day <= "2026-07-10":
        log(f"BREAK_SCAN {day} ST_consec={int((consec[t]&ISST[t]).sum())} exceed5={int((exceed5[t]&ISST[t]).sum())}")
for name, mm in [("pre_break_ST", ISST & pre), ("pre_break_nonST", ~ISST & pre),
                 ("post_break_ST", ISST & ~pre), ("post_break_nonST", ~ISST & ~pre)]:
    base = consec & mm; r = R[base]
    log(f"REGIME {name} n={int(base.sum())} exceed5={int((exceed5&mm).sum())} "
        f"({(exceed5&mm).sum()/base.sum():.3%}) exceed10={int((exceed10&mm).sum())} "
        f"({(exceed10&mm).sum()/base.sum():.3%}) sealed5={int((sealed5&mm).sum())} "
        f"({(sealed5&mm).sum()/base.sum():.3%}) sealed10={int((sealed10&mm).sum())} "
        f"({(sealed10&mm).sum()/base.sum():.3%}) close_absR_9.7-10.3pct="
        f"{np.mean((np.abs(r)>=0.097)&(np.abs(r)<=0.103)):.3%}")
# 逐年违规（断点前ST按5%、非ST按10%；2026年拆断点前后）
for y in range(2020, 2027):
    m = np.array([x.startswith(str(y)) for x in days])[:, None]
    b_st = consec & ISST & m & pre; b_non = consec & ~ISST & m
    log(f"YEAR_VIOL {y} ST_pre_break_consec={int(b_st.sum())} exceed5={int((exceed5&ISST&m&pre).sum())} "
        f"nonST_consec={int(b_non.sum())} exceed10={int((exceed10&~ISST&m).sum())}")
viol = consec & ISST & pre & (exc5 > 0.003); idx = np.argwhere(viol); e = exc5[viol]
log(f"MIS_EXCLUDE_UPPER pre_break_ST_exceed5_stockdays={len(idx)} stocks={len(set(idx[:,1]))} "
    f"rate={len(idx)/int((consec&ISST&pre).sum()):.4%}")
for k in np.argsort(-e):
    t, i = idx[k]
    log(f"  VIOL {days[t]} {syms[i]} R={R[t,i]:.2%} HR={HR[t,i]:.2%} LR={LR[t,i]:.2%} pc={pc[t,i]:.2f} excess={e[k]:.2%}")

# ---------- 转换时点（off-by-one检查） ----------
for name, tt in [("dai", 1), ("zhai", -1)]:
    ev = np.argwhere((trans == tt) & pre)
    log(f"TRANSITION {name} pre_break_events={len(ev)} "
        f"traded_flip_day={np.mean([traded[t,i] for t,i in ev]):.3f} "
        f"traded_day_before={np.mean([traded[t-1,i] for t,i in ev]):.3f}")
    for off in (-2, -1, 0, 1, 2):
        rows = [(t+off, i) for t, i in ev if 0 <= t+off < T and consec[t+off, i]]
        log(f"  off{off:+d} consec={len(rows)} exceed5={sum(int(exceed5[t,i]) for t,i in rows)} "
            f"sealed5={sum(int(sealed5[t,i]) for t,i in rows)}")

# ---------- 误留筛查 ----------
sus = []
for _, a, b, i in non_spells:
    xs = np.array([x for x in range(a, b+1) if consec[x, i] and days[x] < BREAK])
    if len(xs) >= 60 and sealed5[xs, i].sum() >= 3 and exceed5[xs, i].sum() == 0:
        sus.append((days[a], days[b], syms[i], len(xs), int(sealed5[xs, i].sum())))
log(f"MIS_RETAIN_SCREEN nonST_spells_ge60d_sealed5ge3_exceed5eq0 count={len(sus)} {sus}")
tot = sus_w = 0; ex_w = []
for name, tt, sgn in [("pre-dai", 1, -1), ("post-zhai", -1, 1)]:
    for t, i in np.argwhere((trans == tt) & pre):
        lo, hi = (max(0, t-60), t) if sgn < 0 else (t, min(T, t+60))
        xs = np.array([x for x in range(lo, hi)
                       if consec[x, i] and not ISST[x, i] and days[x] < BREAK])
        if len(xs) >= 20:
            tot += 1
            if sealed5[xs, i].sum() >= 2 and exceed5[xs, i].sum() == 0:
                sus_w += 1; ex_w.append((name, days[t], syms[i], len(xs), int(sealed5[xs, i].sum())))
log(f"MIS_RETAIN_SCREEN transition_adjacent_60d_windows_ge20d={tot} suspect={sus_w} {ex_w}")
# 可疑股全貌
for code in sorted(set(x[2] for x in sus)):
    i = syms.index(code)
    ch = [(days[t+1], int(ISST[t+1, i])) for t in np.where(np.diff(ISST[:, i].astype(int)) != 0)[0]]
    post = np.array([x >= BREAK for x in days])
    log(f"SUSPECT {code} isST_changes={ch} isST_stockdays={int(ISST[:,i].sum())} "
        f"nonST_stockdays={int((~ISST[:,i]).sum())} pre_break_nonST_consec={int((consec[:,i]&~ISST[:,i]&pre[:,0]).sum())} "
        f"exceed5_pre_nonST={int((exceed5[:,i]&~ISST[:,i]&pre[:,0]).sum())} "
        f"sealed5_pre_nonST={int((sealed5[:,i]&~ISST[:,i]&pre[:,0]).sum())} "
        f"post_break_consec={int(consec[post,i].sum())} exceed5_post={int(exceed5[post,i].sum())} "
        f"max_absR_post={np.nanmax(np.abs(R[post,i][consec[post,i]])):.3%}")
log("ANNOUNCEMENT 未核实（无本地公告数据，未抽样比对公告）")
log("TRIALS audit_only param_search=0 tol_exceed=0.3pp sealed_tol=0.15pp spell_min=60d sealed_min=3")
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt")
