"""522 冷门池冻结纸面台账首周模板核验: 首批候选清单.
冷门A腿同519/507口径全期P2复现(基线0.5%终值1.9264); 数据止2026-12-09
(parquet补12-09, 缺12-10/11标未核实, 不爬新源); 最新信号日s=面板末日按冻结
规则生成首批候选, 按506台账17字段输出; 入场日t=s+1不在数据内, 涨停买不进/
停牌剔除待验未核实; 另以信号2026-12-08/入场2026-12-09批演示剔除规则已执行.
纸面only, 无买入指令, 不推荐. 需pyarrow(/tmp/pylibs)."""
import os, sys, hashlib, datetime as dt, time, json, glob
sys.path.insert(0, "/tmp/pylibs")
import numpy as np, pandas as pd
from scipy import stats
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
PQ = f"{W}/data/daily_bs.parquet"
FILES = (PQ, f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz")
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}", flush=True)

# ---------- 1. daily_bs.parquet 审计 ----------
import pyarrow.parquet as pq
pf = pq.ParquetFile(PQ)
print(f"PARQUET rows={pf.metadata.num_rows} cols={pf.metadata.num_columns} row_groups={pf.metadata.num_row_groups} schema={[s.name for s in pf.schema]}")
tab = pf.read(columns=["date", "code", "close", "volume", "tradestatus", "isST"]).to_pandas()
tab["main"] = tab["code"].str[-6:].str[:3].isin(["600","601","603","605","000","001","002","003"])
g = tab.groupby("date").agg(n=("code","size"), codes=("code","nunique"),
    main=("main","sum"), traded=("tradestatus", lambda x: int((x==1).sum())),
    isST=("isST", lambda x: int((x==1).sum())),
    close_ok=("close", lambda x: int(np.isfinite(x).sum()))).reset_index()
print(f"PARQUET_DATE min={g.date.min()} max={g.date.max()} ndays={len(g)} distinct_codes={tab.code.nunique()} main_codes={tab.loc[tab.main,'code'].nunique()}")
print("PARQUET_LAST25_DAYS date n codes main traded isST close_ok")
for _, r in g.tail(25).iterrows():
    print(f"  {r.date} {int(r.n)} {int(r.codes)} {int(r.main)} {int(r.traded)} {int(r.isST)} {int(r.close_ok)}")
print(f"PARQUET_DUP date_code_dup={int(tab.duplicated(['date','code']).sum())}")
# 文件内缺失工作日 (最近90日历日, 节假日亦列, 不区分)
have = set(g.date); dmax = dt.date.fromisoformat(g.date.max())
miss_in = [str(dmax - dt.timedelta(days=i)) for i in range(90)
           if (dmax - dt.timedelta(days=i)).weekday() < 5 and str(dmax - dt.timedelta(days=i)) not in have]
print(f"MISSING_WEEKDAYS_IN_FILE_LAST90CAL {sorted(miss_in)} (holidays not distinguished, unverified)")
# 最新交易日证据 (本地文件, 非爬取): zt_pool 12-10 + auction 12-11 test json
zt = sorted(glob.glob(os.path.expanduser("~/workspace/ashare-data/research/data/zt_pool_2026*.parquet")))
print(f"LOCAL_EVIDENCE zt_pool_files={[os.path.basename(x) for x in zt]}")
auc_json = os.path.expanduser("~/workspace/helper-02-auction/results/auction_2026-12-11_test.json")
auc = json.load(open(auc_json)) if os.path.exists(auc_json) else {}
print(f"LOCAL_EVIDENCE auction_2026-12-11_test date={auc.get('date')} rows_main_board={auc.get('rows_main_board')} test_mode={auc.get('test_mode')}")
latest = "2026-12-11"  # 周五; 12-12为周六. 证据: auction json date + zt_pool_20261210
missing_days = []
d = dmax + dt.timedelta(days=1)
while str(d) <= latest:
    if d.weekday() < 5: missing_days.append(str(d))
    d += dt.timedelta(days=1)
print(f"MISSING_DAYS after_max_to_latest={latest}({dt.date.fromisoformat(latest).strftime('%a')}) missing={missing_days}")
last = g[g.date == g.date.max()].iloc[0]
print(f"MISSING_TICKETS per_missing_day_exact=unverified ref_last_day_main={int(last.main)} ref_last_day_traded={int(last.traded)} auction_1211_main_rows={auc.get('rows_main_board')} panel_syms_see_below")

# ---------- 2. 本地其他源能否补 ----------
cands = zt + [os.path.expanduser("~/workspace/helper-02-auction/results/auction_2026-12-11_test.parquet"),
              os.path.expanduser("~/workspace/ashare-data/research/data/margin_sse_daily.parquet")]
for f in cands:
    if not os.path.exists(f): print(f"LOCAL_SRC {os.path.basename(f)} MISSING"); continue
    m = pq.ParquetFile(f)
    print(f"LOCAL_SRC {os.path.basename(f)} rows={m.metadata.num_rows} cols={[s.name for s in m.schema]}")
hist = os.path.expanduser("~/workspace/ashare-data/research/data/hist_002197_20261208_20261210_sina.json")
if os.path.exists(hist):
    h = json.load(open(hist)); print(f"LOCAL_SRC hist_002197 rows={len(h)} days={[x['day'] for x in h]} (single stock only)")
print("FILL_VERDICT parquet_extends_to_2026-12-09_one_day_fillable_see_EXTEND; zt_pool=limit-up subset only; auction1211=open snapshot test_mode intraday, no close/high/low/full volume/isST; hist=1 stock; no local full OHLCV+isST for 2026-12-10..11; not crawling new source per task; missing marked unverified")

# ---------- 3. 冷门A腿 (同507) ----------
d = np.load(FILES[1], allow_pickle=False)
O,C,H,L,V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T,N = C.shape
bs = np.load(FILES[2], allow_pickle=False); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST = bs["isST"].astype(bool)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
# ---- EXTEND: parquet max 2026-12-09 > panel max 2026-12-08, append aligned day(s) ----
ext_days=sorted(set(tab.date)-set(days))
ext_days=[x for x in ext_days if x>days[-1]]
print(f"EXTEND parquet_days_after_panel={ext_days}")
if ext_days:
    sym_idx={s:i for i,s in enumerate(syms)}
    def to_sym(code): return code.replace(".","")  # sh.600000->sh600000
    # overlap check on panel last day
    ov=tab[tab.date==days[-1]].copy(); ov["sym"]=ov.code.map(to_sym); ov=ov[ov.sym.isin(sym_idx)]
    ii=np.array([sym_idx[s] for s in ov.sym])
    print(f"EXTEND_OVERLAP {days[-1]} matched={len(ov)}/{N} close_max_absdiff={np.nanmax(np.abs(ov.close.values-C[-1,ii])):.6f} vol_ratio_med={np.nanmedian(ov.volume.values/np.maximum(V[-1,ii],1)):.6f} isST_agree={float((ov.isST.values.astype(bool)==ISST[-1,ii]).mean()):.4f}")
    full=pf.read(columns=["date","code","open","high","low","close","volume","tradestatus","isST"]).to_pandas()
    for ed in ext_days:
        sub=full[full.date==ed].copy(); sub["sym"]=sub.code.map(to_sym); sub=sub[sub.sym.isin(sym_idx)]
        jj=np.array([sym_idx[s] for s in sub.sym])
        def row(col):
            r=np.full(N,np.nan); r[jj]=sub[col].values.astype(float); return r[None,:]
        O=np.vstack([O,row("open")]); H=np.vstack([H,row("high")]); L=np.vstack([L,row("low")])
        C=np.vstack([C,row("close")]); V=np.vstack([V,np.nan_to_num(row("volume"))/100.0])  # parquet shares -> panel lots, overlap ratio 100
        st=np.zeros((1,N),bool); st[0,jj]=sub.isST.values.astype(bool); ISST=np.vstack([ISST,st])
        days.append(ed); T+=1
        print(f"EXTEND_APPENDED {ed} matched={len(sub)}/{N} traded_status1={int((sub.tradestatus==1).sum())} isST={int(sub.isST.sum())} panel_now {days[0]}..{days[-1]} T={T}")
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
print("PANEL_LAST10_DAYS date traded_main traded_all")
for t in range(T-10, T):
    print(f"  {days[t]} {int((traded[t]&main).sum())} {int(traded[t].sum())}")
Cf = C.copy()
for t in range(1,T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x,w):
    cs = np.cumsum(x,0,dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad,61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT,20)/20
r20 = np.full_like(C,np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C,np.nan); hi60[59:] = np.nanmax(sw(Hf,60,axis=0),axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded,0)
elig = main & traded & (nhist>=120) & (Cf>=3) & (~ISST) & (bad60==0) & np.isfinite(r20) & np.isfinite(off60) & (amt20>0)
def pct(x,el):
    P_ = np.full_like(x,np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t,idx])); P_[t,idx] = (o+0.5)/len(idx)
    return P_
pr,pa,po = pct(r20,elig), pct(amt20,elig), pct(off60,elig)
maskA = elig & (pr>0.6) & (po<=0.2) & (pa<=0.2)
P = np.cumprod(1+Rc,axis=0)
m_ = main & traded & ~bad & (np.arange(T)[:,None]>0)
mret = np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
di = {x:i for i,x in enumerate(days)}
S,E = di["2021-01-04"], di["2026-11-30"]
print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1} gate_above_s_days={int(above[S-1:E-1].sum())} elig_per_day={elig[S-1:E-1].sum()/(E-S-1):.1f} maskA_per_day={maskA[S-1:E-1].sum()/(E-S-1):.2f}")
last_tr = np.where(traded.any(0), T-1-np.argmax(traded[::-1],0), -1)
gone = main & (last_tr < E-20)
print(f"DELIST_PROXY main_last_trade_before_{days[E-20]}={int(gone.sum())} of {int(main.sum())} (unverified)")
gate = np.zeros(T,bool); gate[S:E] = above[S-1:E-1]
def make_cand(mask, s=S, e=E):
    cand = [None]*T; skip=0; denom=0
    for t in range(s,e):
        if above[t-1]:
            b = mask[t-1] & traded[t]; denom += int(b.sum())
            idx = np.where(b & ~luS[t])[0]; skip += int(b.sum()-len(idx))
            if len(idx): cand[t] = idx
    return cand,denom,skip
cand,denom,skip = make_cand(maskA)
tot = sum(len(c) for c in cand if c is not None)
print(f"CELL A clean_cand={tot} denom={denom} skip={skip} skip_rate={skip/max(denom,1):.4f} cand_from_gone={sum(int(gone[c].sum()) for c in cand if c is not None)}")
cand_rand = [None]*T
for t in range(S,E):
    if above[t-1]:
        ridx = np.where(elig[t-1] & traded[t] & ~luS[t])[0]
        if len(ridx): cand_rand[t] = ridx
def run_port(cand_,gate_,seeds,start=S,end=E,K=8,Hd=10,costs=(0.0,0.0025,0.005,0.01),entry_at_end=False):
    costs = np.array(costs); nc = len(costs)
    fin = np.zeros((len(seeds),nc)); mdd = np.zeros((len(seeds),nc)); ntr = np.zeros(len(seeds))
    curves=[]; occ = np.zeros((len(seeds),end-start+1))
    for si,seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cap = np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq = np.zeros((end-start+1,nc)); tl=0
        for t in range(start,end+1):
            for j in range(K):
                i = hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    cap[j] *= (P[t,i]/P[ent[j],i]-costs); tl+=1; hold[j]=-1
            if (t<end or (entry_at_end and t==end)) and gate_[t] and cand_[t] is not None and len(cand_[t]):
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cand_[t] if i not in held]
                    if cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            occ[si,t-start]=sum(1 for h in hold if h>=0)
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=v.sum(0)
        fin[si]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[si]=(eq/pk-1).min(0)
        curves.append(eq); ntr[si]=tl
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),occ=occ)
COSTS=["0%","0.25%","0.5%","1%"]
def summ(o,ci):
    f=o["fin"][:,ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))}")
# 472 baseline
valid = np.isfinite(C) & (np.abs(R)<=0.25)
elig_b = np.zeros_like(valid); elig_b[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1]>=3) & valid[1:]
cnt = elig_b.sum(1)
r_b = np.where(cnt>0, np.where(elig_b,R,0).sum(1)/np.maximum(cnt,1), 0.0)
months={}
for t in range(S,E):
    idx=np.where(elig_b[t])[0]; nxt=np.where(elig_b[t+1])[0]
    w=np.zeros(N); w[idx]=(1.0/len(idx))*(1+R[t,idx])/(1+r_b[t])
    tgt=np.zeros(N); tgt[nxt]=1.0/len(nxt)
    months[days[t][:7]] = months.get(days[t][:7],0.0)+0.5*np.abs(w-tgt).sum()
def base_curve(rate):
    eq=np.ones(E-S+1); v=1.0
    for i,t in enumerate(range(S,E+1)):
        v*=(1+r_b[t])
        if t==E or days[t+1][:7]!=days[t][:7]: v*=(1-rate*months.get(days[t][:7],0.0))
        eq[i]=v
    return eq
yrs=np.array([int(x[:4]) for x in days])
for rate,lab in ((0.0,"gross"),(0.0025,"0.25%"),(0.005,"0.5%"),(0.01,"1%")):
    eq=base_curve(rate); pk=np.maximum.accumulate(eq); s1=eq[di["2023-12-29"]-S]
    yr=" ".join(f"y{y}={np.prod(1+r_b[(yrs==y)&(np.arange(T)>=S)&(np.arange(T)<=E)]):.4f}" for y in range(2021,2027)) if rate==0 else ""
    print(f"BASE472 cost={lab} term={eq[-1]:.4f} mdd={(eq/pk-1).min():.4f} seg21-23={s1:.4f} seg24-26={eq[-1]/s1:.4f} {yr}")
def weekly(dates,lr):
    out={}
    for x,v in zip(dates,lr):
        kk=dt.date.fromisoformat(x).isocalendar()[:2]; out[kk]=out.get(kk,0.0)+v
    return out
dd=days[S+1:E+1]
def wk_seedmean(curves_ci):
    lr=np.diff(np.log(np.maximum(curves_ci,1e-12)),axis=1)
    wk=np.array([list(weekly(dd,lr[i]).values()) for i in range(lr.shape[0])])
    return wk.mean(0)
def tline(label,ex):
    tt,pp=stats.ttest_1samp(ex,0)
    print(f"{label}: n={len(ex)} excess_mean={ex.mean()*100:.4f}% excess_std={ex.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
rand=run_port(cand_rand,gate,range(1000,1030))
for ci,c in enumerate(COSTS):
    print(f"FULL RANDOM_ELIG cost={c}: {summ(rand,ci)} occ_mean={rand['occ'].mean():.2f}",flush=True)
full=run_port(cand,gate,range(30))
for ci,c in enumerate(COSTS):
    print(f"FULL cell=A cost={c}: {summ(full,ci)} occ_mean={full['occ'].mean():.2f}",flush=True)
wk=wk_seedmean(full["curves"][:,:,2])
wb_g=np.array(list(weekly(dd,np.diff(np.log(base_curve(0.0)))).values()))
wk_rand=wk_seedmean(rand["curves"][:,:,2])
tline("WEEKLY cell=A@0.5% vs BASE_gross",wk-wb_g)
tline("WEEKLY cell=A@0.5% vs RANDOM_0.5%",wk-wk_rand)
def seg_bounds(a,b):
    return di[next(x for x in days if x>=a)], max(i for i,x in enumerate(days) if x<=b)
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    s0,e0=seg_bounds(a,b); o=run_port(cand,gate,range(30),start=s0,end=e0)
    print(f"SEGMENT cell=A {seg} standalone: "+" | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(COSTS)),flush=True)
for y in range(2021,2027):
    s0,e0=seg_bounds(f"{y}-01-01",f"{y}-12-31"); s0=max(s0,S); e0=min(e0,E)
    o=run_port(cand,gate,range(30),start=s0,end=e0)
    print(f"YEAR cell=A {y} standalone 0.5%: {summ(o,2)} occ={o['occ'].mean():.2f}",flush=True)

# ---------- 4. 首批候选 (最新信号日) + 506台账17字段 + 涨停剔除 ----------
FIELDS = ["week_id","signal_date","entry_date","symbol","name","r20_pct","amt20_pct","off60_pct",
          "gate_above","entry_close","exit_date_planned","exit_close","gross_ret","cost_assumed",
          "net_ret","status","notes"]
print(f"LEDGER_FIELDS n={len(FIELDS)} {','.join(FIELDS)}")
print("LIMITUP_EXCLUSION_RULE entry_day_t: skip if luS[t]=(traded & R>=0.095 & close>=high*0.999) -> status=skip_limitup, removed from buyable list but row kept; skip if not traded[t] -> skip_suspended; if t not in panel (no trading day after signal in data) -> status=candidate, entry_close/exit_date_planned=unverified_pending, NOT confirmed buyable")
def ledger_rows(s, t):
    """s=signal idx, t=entry idx or None if beyond panel. Returns rows for mask[s] if gate open else []."""
    raw = np.where(maskA[s])[0]
    print(f"BATCH signal={days[s]} entry={days[t] if t is not None else 'unverified_beyond_panel'} gate_above={bool(above[s])} elig_n={int(elig[s].sum())} raw_mask={len(raw)} raw_codes={','.join(syms[i] for i in raw) if len(raw) else '-'}")
    if not above[s]:
        print(f"BATCH_GATE_CLOSED signal={days[s]} candidates=0 (raw_mask not promoted)")
        return []
    rows = []
    for i in raw:
        wk = dt.date.fromisoformat(days[s]).isocalendar()
        if t is None:
            status, entry_close, exit_planned = "candidate", "unverified", "unverified"
            note = "pending_verify: entry day beyond panel (missing 2026-12-10/11 unverified), limitup/suspension exclusion not yet applied, not confirmed buyable; name unverified; paper only no buy instruction"
        elif not traded[t, i]:
            status, entry_close, exit_planned = "skip_suspended", "unverified", "unverified"
            note = "excluded: not traded on entry day; name unverified; paper only"
        elif luS[t, i]:
            status, entry_close, exit_planned = "skip_limitup", f"{Cf[t,i]:.2f}", "unverified"
            note = "excluded: sealed limit-up on entry day, cannot buy; name unverified; paper only"
        else:
            status, entry_close = "candidate", f"{Cf[t,i]:.2f}"
            exit_planned = days[t+10] if t+10 < T else "unverified"
            note = "entry day traded and not sealed limit-up; exit planned = entry+10 trading days (calendar unverified if beyond panel); name unverified; paper only no buy instruction"
        row = [f"{wk[0]}-W{wk[1]:02d}", days[s], days[t] if t is not None else "unverified",
               syms[i][-6:], "unverified", f"{pr[s,i]:.4f}", f"{pa[s,i]:.4f}", f"{po[s,i]:.4f}",
               "1", entry_close, exit_planned, "", "", "0.005", "", status, note]
        rows.append(row)
        print("LEDGER_ROW " + "|".join(row))
        print(f"  DETAIL {syms[i]} signal_close={Cf[s,i]:.2f} isST_signal={bool(ISST[s,i])} r20={r20[s,i]*100:.4f}% amt20_lots_x_price={amt20[s,i]:.1f} off60={off60[s,i]*100:.4f}% entry_R={f'{R[t,i]*100:.4f}%' if t is not None else 'unverified'} entry_luS={bool(luS[t,i]) if t is not None else 'unverified'} entry_traded={bool(traded[t,i]) if t is not None else 'unverified'}")
    buyable = [r for r in rows if r[15] == "candidate"]
    skipped = [r for r in rows if r[15].startswith("skip")]
    print(f"BATCH_SUMMARY signal={days[s]} rows={len(rows)} candidate={len(buyable)} skipped_limitup_or_suspended={len(skipped)} fields_per_row={len(FIELDS)} all_fields_present={all(len(r)==len(FIELDS) for r in rows)}")
    return rows

# 4a. 模板核验批: 信号2026-12-08, 入场2026-12-09 (数据内, 剔除规则可执行)
print("== TEMPLATE_CHECK_BATCH last_verifiable_entry ==")
rows_check = ledger_rows(di["2026-12-08"], di["2026-12-09"])
# 4b. 首批候选: 最新信号日=面板末日2026-12-09, 入场日在数据外待验
print("== FIRST_BATCH latest_signal_day ==")
s_last = T - 1
print(f"LATEST_SIGNAL_DAY {days[s_last]} panel_last={days[-1]} missing_after=2026-12-10,2026-12-11 unverified rerun_required_when_data_lands_before_2026-12-14_open")
rows_first = ledger_rows(s_last, None)
# 近5信号日门/mask漏斗 (防只看一天)
for s in range(T-5, T):
    print(f"FUNNEL_RECENT signal={days[s]} gate_above={bool(above[s])} elig_n={int(elig[s].sum())} raw_mask={int(maskA[s].sum())}")
print(f"FIRST_BATCH_VERDICT rows={len(rows_first)} template_check_rows={len(rows_check)} baseline_0.5%_reproduced_see_FULL_cell=A_above paper_only_no_orders_no_recommendation")
print("TRIALS 1 cell (A baseline frozen, no new params) x3 costs + segments/years + 1 random control 30 seeds + first-batch generation; rule family from full-sample history (~15000 sets, unverified count carried from 497)")
print("NOTE missing 2026-12-10..11 full panel unverified; first batch entry limit-up/suspension unverified pending, must rerun when data lands; names unverified; slippage beyond cost unverified; Cf split-adjusted only, dividend unverified. Paper only, no orders, no recommendation.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
