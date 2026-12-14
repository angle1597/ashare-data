#!/usr/bin/env python3
"""2571 申万覆盖缺口归因: 2565 失败41 / 无申万行30(empty18+other12) vs 成功有行129.
本地对照, 不联网. 面板 cache_full5_v2 + bs_aligned_v2 (路径同2559), 名单取2565 results.json.
四维: 退市代理(末次观测距面板末端)/ST(isST ever/末次/占比)/价格(RAW末价/近250中位/<3占比)/
上市时长代理(首观测左删失/观测数/跨度). Fisher精确 + Mann-Whitney U, 描述性, 不扫阈值不换分半.
退市/ST真状态未逐只核公告: 末观测早停仅为代理(长停牌亦然), 标注未核实. 正式过线=0, 不动真钱.
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np
from scipy import stats

HOME = os.path.expanduser("~"); HERE = os.path.dirname(os.path.abspath(__file__))
W = f"{HOME}/workspace/18w-work"
F1 = f"{W}/data/cache_full5_v2.npz"; F2 = f"{W}/bs_aligned_v2.npz"
SRC_CANDS = [os.path.join(HERE, "..", "2565_topic", "results.json"),
             f"{HOME}/workspace/goals/goal-4/hidden_files/helper-1327/2565_topic/results.json"]
SRC = next(p for p in SRC_CANDS if os.path.exists(p))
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
log(f"INPUT2565 {SRC}")

r = json.load(open(SRC))
sample = r["frame"]["sample_codes"]; fail = r["fetch"]["fail_codes"]
nosw = r["coverage"]["no_sw_codes"]; empty = r["coverage"]["empty_codes"]
other = [c for c in nosw if c not in set(empty)]
withsw = [c for c in sample if c not in set(fail) and c not in set(nosw)]
groups = {"fail41": fail, "nosw30": nosw, "empty18": empty, "other12": other,
          "with129": withsw, "gap71": fail + nosw}
assert (len(sample), len(fail), len(nosw), len(empty), len(other), len(withsw)) == (200, 41, 30, 18, 12, 129)
assert len(set(sample)) == 200 and not (set(fail) & set(nosw)) and not (set(fail) & set(withsw))
log(f"FUNNEL sample=200 fail41={len(fail)} nosw30={len(nosw)}(empty18={len(empty)} other12={len(other)}) with129={len(withsw)} gap71={len(fail)+len(nosw)}")
log("TRIALS attribution_1config; param_search=0 threshold_scan=0 split=none(audit) formal_pass=0 network=0")

d = np.load(F1, allow_pickle=True); bs = np.load(F2, allow_pickle=True)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
assert list(bs["days"]) == days and list(bs["syms"]) == syms
RAW = bs["close_bs"].astype(float); ISST = bs["isST"].astype(bool); AMT = bs["amt"].astype(float)
T, N = RAW.shape
code2i = {s[-6:]: i for i, s in enumerate(syms)}
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} sample_in_panel={sum(c in code2i for c in sample)}/200")
assert all(c in code2i for c in sample)
daynum = np.array([np.datetime64(x).astype("datetime64[D]").astype(int) for x in days])

def feats(code):
    i = code2i[code]; raw = RAW[:, i]; obs = np.where(np.isfinite(raw) & (raw > 0))[0]
    if len(obs) == 0:  # 面板期(2020-09-28起)零观测: 早于面板退市/从未交易, 原因未核实
        return dict(code=code, obs_n=0, first=None, last=None, first_idx=-1, last_idx=-1,
                    stale_td=T, span_cal=0, obs_years=0.0, left_censored=False, zero_obs=True,
                    active_end=False, stale_gt250=True, stale_gt60=True,
                    ever_st=False, last_st=False, st_share=float("nan"),
                    last_px=float("nan"), med250_px=float("nan"), frac_lt3=float("nan"),
                    last_lt3=False, med250_amt=float("nan"), last_year=0)
    f, l = int(obs[0]), int(obs[-1]); px = raw[obs]; st = ISST[obs, i]
    tail = obs[-250:]
    return dict(code=code, obs_n=len(obs), first=days[f], last=days[l],
                first_idx=f, last_idx=l, stale_td=T - 1 - l,
                span_cal=int(daynum[l] - daynum[f]), obs_years=len(obs) / 250.0,
                left_censored=bool(f == 0), zero_obs=False,
                active_end=bool(l >= T - 10), stale_gt250=bool(T - 1 - l > 250),
                stale_gt60=bool(T - 1 - l > 60),
                ever_st=bool(st.any()), last_st=bool(st[-1]), st_share=float(st.mean()),
                last_px=float(px[-1]), med250_px=float(np.median(raw[tail])),
                frac_lt3=float(np.mean(px < 3)), last_lt3=bool(px[-1] < 3),
                med250_amt=float(np.nanmedian(AMT[tail, i])) if np.isfinite(AMT[tail, i]).any() else float("nan"),
                last_year=int(days[l][:4]))

F = {c: feats(c) for c in sample}
BIN = ["zero_obs", "active_end", "stale_gt250", "stale_gt60", "ever_st", "last_st", "last_lt3", "left_censored"]
CONT = ["obs_n", "span_cal", "obs_years", "stale_td", "st_share", "last_px", "med250_px", "frac_lt3", "med250_amt"]

def summ(codes):
    out = {"n": len(codes)}
    for k in BIN: out[k] = int(sum(F[c][k] for c in codes))
    for k in CONT:
        v = np.array([F[c][k] for c in codes], float); v = v[np.isfinite(v)]
        out[k] = dict(median=float(np.median(v)), p25=float(np.quantile(v, .25)),
                      p75=float(np.quantile(v, .75)), mean=float(np.mean(v)))
    out["last_year_dist"] = {("zero_obs" if y == 0 else str(y)): int(sum(F[c]["last_year"] == y for c in codes))
                             for y in sorted(set(F[c]["last_year"] for c in codes))}
    out["first_after_panel_start"] = int(sum(not F[c]["left_censored"] for c in codes))
    return out

S = {g: summ(c) for g, c in groups.items()}
for g in ("fail41", "nosw30", "empty18", "other12", "with129", "gap71"):
    s = S[g]
    log(f"GROUP {g} n={s['n']} zero_obs={s['zero_obs']} active_end={s['active_end']}({s['active_end']/s['n']:.4f}) "
        f"stale_gt60={s['stale_gt60']} stale_gt250={s['stale_gt250']}({s['stale_gt250']/s['n']:.4f}) "
        f"ever_st={s['ever_st']}({s['ever_st']/s['n']:.4f}) last_st={s['last_st']} last_lt3={s['last_lt3']} "
        f"left_censored={s['left_censored']} first_after_start={s['first_after_panel_start']}")
    log(f"GROUP {g} med obs_n={s['obs_n']['median']:.1f} span_cal={s['span_cal']['median']:.0f} "
        f"stale_td={s['stale_td']['median']:.0f} st_share={s['st_share']['median']:.4f} "
        f"last_px={s['last_px']['median']:.3f} med250_px={s['med250_px']['median']:.3f} "
        f"frac_lt3={s['frac_lt3']['median']:.4f} med250_amt={s['med250_amt']['median']:.0f}")
    log(f"GROUP {g} last_year_dist={s['last_year_dist']}")

def compare(a, b):
    """a vs b(=with129 基准): Fisher + MWU(双侧)."""
    out = {}
    for k in BIN:
        xa, xb = S[a][k], S[b][k]
        tab = [[xa, S[a]["n"] - xa], [xb, S[b]["n"] - xb]]
        orr, p = stats.fisher_exact(tab)
        out[k] = dict(a=f"{xa}/{S[a]['n']}", b=f"{xb}/{S[b]['n']}",
                      a_rate=xa / S[a]["n"], b_rate=xb / S[b]["n"],
                      odds_ratio=float(orr) if np.isfinite(orr) else None, fisher_p=float(p))
        log(f"CMP {a}_vs_{b} {k}: {xa}/{S[a]['n']}={xa/S[a]['n']:.4f} vs {xb}/{S[b]['n']}={xb/S[b]['n']:.4f} "
            f"OR={orr:.3f} fisher_p={p:.4g}")
    for k in CONT:
        va = np.array([F[c][k] for c in groups[a]], float); vb = np.array([F[c][k] for c in groups[b]], float)
        va, vb = va[np.isfinite(va)], vb[np.isfinite(vb)]
        u, p = stats.mannwhitneyu(va, vb, alternative="two-sided")
        # rank-biserial: 2U/(na*nb)-1, >0 表示 a 倾向更大
        rb = 2 * u / (len(va) * len(vb)) - 1
        out[k] = dict(a_median=float(np.median(va)), b_median=float(np.median(vb)),
                      mwu_p=float(p), rank_biserial=float(rb))
        log(f"CMP {a}_vs_{b} {k}: med {np.median(va):.4g} vs {np.median(vb):.4g} rank_biserial={rb:.3f} mwu_p={p:.4g}")
    return out

CMP = {a: compare(a, "with129") for a in ("fail41", "nosw30", "empty18", "other12", "gap71")}
# fail vs nosw 直接对照(两类缺口是否同质)
CMP["fail41_vs_nosw30"] = {}
for k in BIN:
    xa, xb = S["fail41"][k], S["nosw30"][k]
    orr, p = stats.fisher_exact([[xa, 41 - xa], [xb, 30 - xb]])
    CMP["fail41_vs_nosw30"][k] = dict(a_rate=xa / 41, b_rate=xb / 30, fisher_p=float(p))
    log(f"CMP fail41_vs_nosw30 {k}: {xa}/41={xa/41:.4f} vs {xb}/30={xb/30:.4f} fisher_p={p:.4g}")

# 明细: 早停/末ST 名单(归因落点)
for g in ("fail41", "nosw30", "empty18", "other12", "with129"):
    stale = [(c, F[c]["last"], F[c]["stale_td"]) for c in groups[g] if F[c]["stale_gt60"]]
    log(f"DETAIL {g} stale_gt60_list={stale}")
    log(f"DETAIL {g} last_st_list={[c for c in groups[g] if F[c]['last_st']]}")
    log(f"DETAIL {g} last_lt3_list={[(c, round(F[c]['last_px'],3)) for c in groups[g] if F[c]['last_lt3']]}")


# 条件口径: 仅面板末端活跃股内, 缺口构成(派生, 分母明示)
act = {g: [c for c in groups[g] if F[c]["active_end"]] for g in groups}
log(f"ACTIVE_ONLY fail={len(act['fail41'])} nosw={len(act['nosw30'])}(empty={len(act['empty18'])} other={len(act['other12'])}) with={len(act['with129'])} total_active={len(act['fail41'])+len(act['nosw30'])+len(act['with129'])}")
log(f"ACTIVE_ONLY sw_rate_of_ok_active={len(act['with129'])}/{len(act['with129'])+len(act['nosw30'])}={len(act['with129'])/(len(act['with129'])+len(act['nosw30'])):.4f} sw_rate_of_all_active={len(act['with129'])}/{len(act['fail41'])+len(act['nosw30'])+len(act['with129'])}={len(act['with129'])/(len(act['fail41'])+len(act['nosw30'])+len(act['with129'])):.4f}")
stale_ok = [c for c in nosw + withsw if F[c]["stale_gt60"]]
log(f"STALE_GT60 ok_stocks={len(stale_ok)} with_sw_among_them={sum(c in set(withsw) for c in stale_ok)} nosw={sum(c in set(nosw) for c in stale_ok)}")
for k in ("ever_st", "last_lt3"):
    xa = sum(F[c][k] for c in act["fail41"]); xb = sum(F[c][k] for c in act["with129"])
    orr, p = stats.fisher_exact([[xa, len(act["fail41"]) - xa], [xb, len(act["with129"]) - xb]])
    log(f"CMP active_fail_vs_active_with {k}: {xa}/{len(act['fail41'])}={xa/len(act['fail41']):.4f} vs {xb}/{len(act['with129'])}={xb/len(act['with129']):.4f} fisher_p={p:.4g}")
for k in ("last_px", "obs_n"):
    va = np.array([F[c][k] for c in act["fail41"]], float); vb = np.array([F[c][k] for c in act["with129"]], float)
    u, p = stats.mannwhitneyu(va, vb, alternative="two-sided")
    log(f"CMP active_fail_vs_active_with {k}: med {np.median(va):.4g} vs {np.median(vb):.4g} mwu_p={p:.4g}")

# 前缀构成(抽样框对照, 防前缀混杂)
for g in ("fail41", "nosw30", "with129"):
    pref = {}
    for c in groups[g]: pref[c[:3]] = pref.get(c[:3], 0) + 1
    log(f"PREFIX {g} {dict(sorted(pref.items()))}")

res = dict(panel=dict(T=T, N=N, start=days[0], end=days[-1]),
           groups={g: groups[g] for g in groups}, summary=S, compare=CMP,
           per_stock=F, formal_pass=0,
           note="delist proxy=stale last obs (long suspension indistinguishable, unverified); "
                "listing age proxy left-censored at panel start 2020-09-28; descriptive Fisher/MWU, no threshold scan")
json.dump(res, open(os.path.join(HERE, "results.json"), "w"), ensure_ascii=False, indent=1)
log("WROTE results.json")
open(os.path.join(HERE, "output.txt"), "w").write("\n".join(LINES) + "\n")
