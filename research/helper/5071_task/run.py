import csv, math, random, statistics
from collections import defaultdict
from datetime import date
from pathlib import Path

LEDGER = Path(__file__).resolve().parent.parent / "5062_task" / "ledger_62_seed0.csv"
B = 20000
SEED = 20261216

rows=[]
with open(LEDGER, newline="") as f:
    for r in csv.DictReader(f):
        if r["status"]!="closed": continue
        rows.append(r)

weeks=defaultdict(list)
for r in rows:
    d=date.fromisoformat(r["entry_date"])
    iso=d.isocalendar()  # (year, week, weekday)
    weeks[(iso[0],iso[1])].append(float(r["net_r_05"]))

keys=sorted(weeks)
w=[sum(weeks[k])/len(weeks[k]) for k in keys]
n=len(w)
mean=sum(w)/n
sd=statistics.stdev(w)  # ddof=1
se=sd/math.sqrt(n)
t_analytic=mean/se
# normal 95% CI for mean; t-dist crit approx via known df=n-1 (use 1.9686 for df=261 if n=262, else normal)
# compute t crit via simple approximation fallback: report normal and, if scipy available, exact
try:
    from scipy import stats as _st
    tcrit=float(_st.t.ppf(0.975, n-1))
    p_analytic=float(2*_st.t.sf(abs(t_analytic), n-1))
    src="scipy t"
except Exception:
    tcrit=1.959964
    p_analytic=float(math.erfc(abs(t_analytic)/math.sqrt(2)))
    src="normal approx (scipy unavailable)"

rng=random.Random(SEED)
b_means=[]; b_ts=[]
for _ in range(B):
    samp=[w[rng.randrange(n)] for _ in range(n)]
    m=sum(samp)/n
    s=statistics.stdev(samp)
    b_means.append(m)
    b_ts.append(m/(s/math.sqrt(n)) if s>0 else 0.0)

def pct(sorted_x,q):
    # linear interpolation, type 7
    if len(sorted_x)==1: return sorted_x[0]
    pos=q*(len(sorted_x)-1); lo=int(math.floor(pos)); hi=min(lo+1,len(sorted_x)-1)
    return sorted_x[lo]+(sorted_x[hi]-sorted_x[lo])*(pos-lo)

bm=sorted(b_means); bt=sorted(b_ts)
mean_ci=(pct(bm,0.025),pct(bm,0.975))
t_ci=(pct(bt,0.025),pct(bt,0.975))
share_t_gt2=sum(1 for x in b_ts if x>2)/B
share_mean_le0=sum(1 for x in b_means if x<=0)/B
share_t_le0=sum(1 for x in b_ts if x<=0)/B
b_mean_mean=sum(b_means)/B
b_mean_sd=statistics.stdev(b_means)
b_t_mean=sum(b_ts)/B
b_t_sd=statistics.stdev(b_ts)
b_t_median=pct(bt,0.5)
b_mean_median=pct(bm,0.5)

print(f"ledger={LEDGER}")
print(f"closed_trades={len(rows)} weeks={n} week_range={keys[0]}..{keys[-1]}")
print(f"weekly_equal_weight_net_mean={mean:.8f} ({mean*100:+.4f}%)")
print(f"weekly_sd_ddof1={sd:.8f} se={se:.8f}")
print(f"analytic_t={t_analytic:.6f} p_two_sided={p_analytic:.6f} ({src})")
print(f"analytic_mean_95CI_tcrit={tcrit:.6f} [{mean-tcrit*se:.8f}, {mean+tcrit*se:.8f}]")
print(f"analytic_mean_95CI_normal [{mean-1.959964*se:.8f}, {mean+1.959964*se:.8f}]")
print(f"bootstrap_B={B} seed={SEED} resample_unit=entry_ISO_week_with_replacement_n={n}")
print(f"boot_mean_of_means={b_mean_mean:.8f} boot_mean_median={b_mean_median:.8f} boot_mean_sd={b_mean_sd:.8f}")
print(f"boot_weekly_mean_95CI_percentile=[{mean_ci[0]:.8f}, {mean_ci[1]:.8f}]")
print(f"boot_t_mean={b_t_mean:.6f} boot_t_median={b_t_median:.6f} boot_t_sd={b_t_sd:.6f}")
print(f"boot_weekly_t_95CI_percentile=[{t_ci[0]:.6f}, {t_ci[1]:.6f}]")
print(f"boot_share_t_gt_2={share_t_gt2:.6f} ({share_t_gt2*100:.2f}%)")
print(f"boot_share_mean_le_0={share_mean_le0:.6f} boot_share_t_le_0={share_t_le0:.6f}")
print(f"weekly_series_min={min(w):.8f} max={max(w):.8f} median={statistics.median(w):.8f}")
