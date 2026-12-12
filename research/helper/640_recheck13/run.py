"""640 数据落地复查十三(与549合并判定, 与620逐项diff): 复用620探针同口径复查 + data-3y三年日线核查.
全落地判定(549口径): 2026-12-10或12-11全市场日线进入面板/daily_bs(含amount/isST),
或12月公告原始分片/announce_date行存在. signal_date=2026-12-01不算12月公告.
data-3y(~/workspace/data-3y/, Sina填充12-09~11): 只查不预判——流式统计12-09/10/11行数
与amount/isST/turnover空白数; 冷门池定义=成交额最低20%(25项), amount空白则新信号日
无法构造冷门池, isST空白则点时ST过滤无法做, 故价格行存在 != 549口径全落地.
未全落地则不重跑冷门+R2、不重复空跑, 改做638极端值删除独立抽查(见文件后半, 构造同639/626); 不凑数、不外爬新源. 仓内只读PAT探针; 本脚本不推仓库(交付三文件由外部push-file推送).
"""
import os, sys, glob, json, subprocess, datetime, gzip, csv
sys.path.insert(0, os.path.expanduser("~/.local/lib/python3.12/site-packages"))
import numpy as np
from zoneinfo import ZoneInfo
W = os.path.expanduser("~/workspace/18w-work")
print("CHECK_TIME_CST", datetime.datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S"))
landed = False
panel_sizes = {}
for name in ["cache_full5_v2.npz", "cache_full5.npz", "cache_full5_9y.npz", "cache_full5_stfiltered.npz"]:
    p = f"{W}/data/{name}"; d = np.load(p, allow_pickle=False)
    days = [str(x)[:10] for x in d["days"]]
    hit = [x for x in ("2026-12-09", "2026-12-10", "2026-12-11") if x in days]
    panel_sizes[name] = os.path.getsize(p)
    print(f"PANEL {name} {days[0]}..{days[-1]} ndays={len(days)} size={os.path.getsize(p)} dec09_11_present={hit}")
    if "2026-12-10" in days or "2026-12-11" in days:
        landed = True
import pyarrow.parquet as pq
p = f"{W}/data/daily_bs.parquet"; pf = pq.ParquetFile(p)
col = [c for c in pf.schema_arrow.names if "date" in c.lower()][0]
s = pf.read(columns=[col]).column(col).to_pandas()
print(f"DAILY_BS col={col} min={s.min()} max={s.max()} rows={len(s)} size={os.path.getsize(p)}")
if str(s.max())[:10] >= "2026-12-10":
    landed = True
ann = sorted(glob.glob(os.path.expanduser("~/workspace/**/ann_raw_2026*.parquet"), recursive=True))
months = sorted({os.path.basename(x)[8:14] for x in ann})
dec = [os.path.basename(x) for x in ann if os.path.basename(x) == "ann_raw_202612.parquet"]
print("ANN_RAW_2026_MONTHS", months, "dec_file", dec)
if dec:
    landed = True
for p in sorted(glob.glob(os.path.expanduser("~/workspace/**/ann_classified_2026.parquet"), recursive=True)):
    pf = pq.ParquetFile(p); names = pf.schema_arrow.names
    out = {}
    for c in names:
        if "date" in c.lower() or "ts" in c.lower():
            s = pf.read(columns=[c]).column(c).to_pandas(); out[c] = f"{s.min()}..{s.max()}"
            if c == "announce_date" and str(s.max())[:7] == "2026-12":
                landed = True
    print("ANN_CLASSIFIED_2026", p, "rows", pf.metadata.num_rows, out)
clone = sorted(glob.glob(os.path.expanduser("~/workspace/ashare-data/research/data/*2026121*")))
print("LOCAL_CLONE_DEC_FILES_NOT_PANEL", [os.path.basename(x) for x in clone])
# data-3y 三年日线 (600同口径): 流式统计, 不全量载入
d3 = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
price_landed = False
if os.path.exists(d3):
    from collections import Counter
    rows_by_day, blank, src = Counter(), Counter(), Counter()
    total = 0; dmin = dmax = None
    with gzip.open(d3, "rt", newline="") as f:
        for r in csv.DictReader(f):
            total += 1; dt = r["date"]
            dmin = dt if dmin is None or dt < dmin else dmin
            dmax = dt if dmax is None or dt > dmax else dmax
            if dt >= "2026-12-09":
                rows_by_day[dt] += 1; src[(dt, r.get("source", ""))] += 1
                for c in ("amount", "isST", "turnover", "close", "volume"):
                    if r.get(c, "") in ("", None):
                        blank[(dt, c)] += 1
    print(f"DATA3Y file={os.path.basename(d3)} size={os.path.getsize(d3)} total_rows={total} range={dmin}..{dmax}")
    for dt in sorted(rows_by_day):
        print(f"DATA3Y {dt} rows={rows_by_day[dt]} blank_amount={blank[(dt,'amount')]} blank_isST={blank[(dt,'isST')]} "
              f"blank_turnover={blank[(dt,'turnover')]} blank_close={blank[(dt,'close')]} blank_volume={blank[(dt,'volume')]} "
              f"sources={ {k[1]: v for k, v in src.items() if k[0] == dt} }")
    price_landed = rows_by_day.get("2026-12-10", 0) > 0 and rows_by_day.get("2026-12-11", 0) > 0
    full_fields = all(blank[(dt, c)] == 0 for dt in ("2026-12-10", "2026-12-11") for c in ("amount", "isST", "turnover"))
    print(f"DATA3Y price_rows_1210_1211_present={price_landed} amount_isST_turnover_complete={full_fields}")
    print("DATA3Y_VERDICT", "FULL_FIELDS 可按549口径评估真复跑" if (price_landed and full_fields)
          else "PARTIAL_PRICE_ONLY 价格行在但amount/isST/turnover空白, 冷门(成交额最低20%)新信号与点时ST过滤不可构造, 不算549全落地")
else:
    print("DATA3Y missing 未核实")
# 仓内分片核查 (PAT helper, 只读)
helper = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
repo_sizes = {}
for path in ["research/data", "research/data/v2"]:
    try:
        r = subprocess.run([sys.executable, helper, "get-file", "angle1597", "ashare-data", path],
                           capture_output=True, text=True, timeout=60)
        payload = json.loads(r.stdout)
        entries = payload.get("payload", [])
        names = [e["name"] for e in entries] if isinstance(entries, list) else []
        dec_names = [n for n in names if "202612" in n or n == "ann_raw_202612.parquet"]
        print(f"REPO {path} status={payload.get('status')} entries={len(names)} names={names}")
        print(f"REPO {path} dec_shard_present={bool(dec_names)} dec_names={dec_names}")
        if dec_names:
            landed = True
        if isinstance(entries, list):
            for e in entries:
                repo_sizes[e["name"]] = e.get("size", 0)
    except Exception as ex:
        print(f"REPO {path} probe_failed={type(ex).__name__}: {ex} 未核实")
for base in ["cache_full5_v2.npz", "cache_full5_9y.npz"]:
    total = sum(v for k, v in repo_sizes.items() if k.startswith(base + ".part"))
    local = panel_sizes.get(base)
    print(f"REPO {base} parts total={total} local={local} equal={total == local}")
    if total != local:
        print(f"REPO {base} size_differs_from_local=True 需人工核查是否新版面板 未核实")
print("VERDICT", "LANDED_FULL rerun required" if landed else
      f"NOT_LANDED_FULL 549口径未全落地(面板/daily_bs/公告/仓内无12-10/11全字段日线与12月公告); data3y_price_only={price_landed}, 不重跑冷门+R2不凑数")
print("PROBE_DONE")

# ---- 640 appended: if not landed, independent spot-check = 638 extreme-value trim ----
# (640 instruction: do not repeat empty rerun; do one unfinished 631-638 item instead.
#  Chosen: 638 extreme-value deletion robustness, event-level. Panel/elig/mask/gate/exit
#  construction inserted below verbatim from 639/626 header.)
if landed:
    print("TRIM640 skipped: data landed, true rerun required instead"); raise SystemExit
print("TRIM640 data not landed -> independent spot-check of 638 (delete best 1/3/5 cold events)")
# panel construction verbatim from 639/626 header
import os, hashlib, time, datetime as _dt
import numpy as np, pandas as pd
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
FILES=(f"{W}/data/cache_full5_9y.npz", f"{W}/bs_aligned_9y.npz")
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(FILES[0],allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(FILES[1],allow_pickle=False); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL9Y T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan)
with np.errstate(all="ignore"):
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
    return P_
pr,pa,po=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
mask=elig&(pr>0.6)&(po<=0.2)&(pa<=0.2)
P=np.cumprod(1+Rc,axis=0)
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
di={x:i for i,x in enumerate(days)}
exit_idx=np.full((T,N),T-1,dtype=int); ok_exit=traded&~dnS
for t in range(T-11,-1,-1):
    e=t+10; ex=np.full(N,e); bad_e=~ok_exit[e]
    for k in range(e+1,min(e+61,T)):
        fix=bad_e&ok_exit[k]; ex=np.where(fix,k,ex); bad_e=bad_e&~ok_exit[k]
        if not bad_e.any(): break
    exit_idx[t]=ex
cand_cold=np.zeros_like(mask)
cand_cold[1:]=mask[:-1]&traded[1:]&~luS[1:]
ev_cold=[np.array([]) for _ in range(T)]
for t in range(1,T-1):
    idx=np.where(cand_cold[t])[0]
    if len(idx): ev_cold[t]=P[exit_idx[t,idx],idx]/P[t,idx]-1.0
gate_open_entry=np.zeros(T,bool); gate_open_entry[1:]=above[:-1]

# ---- 638 trim stats on gate-open cold events (entry t, exit +10d deferred, 626 caliber) ----
rows=[]
for t in range(1,T-1):
    if not gate_open_entry[t]: continue
    idx=np.where(cand_cold[t])[0]
    for s in idx:
        rows.append((t,int(s),float(P[exit_idx[t,s],s]/P[t,s]-1.0)))
print(f"REPRO640 gate_open_cold_events={len(rows)} (626/639 ref 7923)")
assert len(rows)==7923
gross=np.array([r[2] for r in rows]); yrs=np.array([int(days[r[0]][:4]) for r in rows])
order=np.argsort(-gross)
def evstat(net,label):
    t=float(net.mean()/(net.std(ddof=1)/np.sqrt(len(net)))) if len(net)>1 else float('nan')
    print(f"TRIM640 {label} n={len(net)} mean={net.mean()*100:+.3f}% median={np.median(net)*100:+.3f}% "
          f"win={(net>0).mean()*100:.1f}% event_t={t:+.3f} sum={net.sum()*100:+.1f}pp")
    return t
for c in (0.0025,0.005,0.01):
    net=gross-c
    evstat(net,f"cost={c*100:.2f}% all")
    for k in (1,3,5):
        evstat(np.delete(net,order[:k]),f"cost={c*100:.2f}% delete_best{k}")
net=gross-0.005
print(f"CONTRIB640 cost=0.50% sum_all={net.sum()*100:+.1f}pp best1_share_of_sum={net[order[:1]].sum()/net.sum()*100:.2f}% "
      f"best3_share={net[order[:3]].sum()/net.sum()*100:.2f}% best5_share={net[order[:5]].sum()/net.sum()*100:.2f}% "
      f"best5_values_pct={[round(float(net[i]*100),2) for i in order[:5]]}")
for i in order[:5]:
    t,s,_=rows[i]; print(f"BEST640 entry={days[t]} sym={syms[s]} exit={days[exit_idx[t,s]]} net@0.5%={net[i]*100:+.2f}%")
for i in order[-5:][::-1]:
    t,s,_=rows[i]; print(f"WORST640 entry={days[t]} sym={syms[s]} exit={days[exit_idx[t,s]]} net@0.5%={net[i]*100:+.2f}%")
keep=np.ones(len(net),bool); keep[order[:5]]=False
for y in range(2018,2027):
    m=yrs==y; mk=m&keep
    if m.sum()==0: continue
    t_all=net[m].mean()/(net[m].std(ddof=1)/np.sqrt(m.sum()))
    t_k=net[mk].mean()/(net[mk].std(ddof=1)/np.sqrt(mk.sum())) if mk.sum()>1 else float('nan')
    print(f"YEAR640 {y} cost=0.50% n={int(m.sum())} mean={net[m].mean()*100:+.3f}% event_t={t_all:+.3f} "
          f"after_delete_global_best5 n={int(mk.sum())} mean={net[mk].mean()*100:+.3f}% event_t={t_k:+.3f}")
for a,b in ((2021,2023),(2024,2026)):
    m=(yrs>=a)&(yrs<=b); mk=m&keep
    print(f"SEG640 {a}-{b} cost=0.50% n={int(m.sum())} mean={net[m].mean()*100:+.3f}% "
          f"event_t={net[m].mean()/(net[m].std(ddof=1)/np.sqrt(m.sum())):+.3f} "
          f"after_delete_best5 mean={net[mk].mean()*100:+.3f}% event_t={net[mk].mean()/(net[mk].std(ddof=1)/np.sqrt(mk.sum())):+.3f}")
print("\nTRIALS 1 landing probe (620 caliber, 0 rerun if not landed) + 1 trim spot-check (638) x 3 costs x delete-best 1/3/5; 0 new filters, 0 parameter scan")
print("NOTE event_t treats overlapping 10d events as independent (overstates significance; weekly/portfolio t in 626/639 is the stricter caliber); trim is descriptive robustness, not a selection rule; extra slippage/impact and survivorship/delisted unverified. Paper only.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
