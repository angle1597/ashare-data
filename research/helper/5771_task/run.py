#!/usr/bin/env python3
"""5771: 62 engine hash manifest + reproducibility acceptance for 5768 HOLD item.
Manifest only; does not change frozen rule. Live rerun only if local v2 cache present."""
import hashlib, pathlib

# Canonical signal formula, transcribed verbatim from engine core (5756/5765 run.py,
# core sha256 below; core itself labelled "verbatim 5540" in source).
FORMULA = """elig_base = main & traded & (nhist>=120) & (Cf>=3) & (ISST<0.5) & (bad60==0) & finite(r20) & finite(off60) & (amt20>0)
main: sym[2:5] in (600,601,603,605,000,001,002,003); traded=finite(C)&(V>0); Cf=forward-filled close
R[t]=Cf[t]/Cf[t-1]-1 (nonfinite->0); bad=|R|>0.25; bad60=61d rolling sum of bad
amt20 = 20d mean of (Cf*V if traded else 0); r20[t]=Cf[t]/Cf[t-20]-1
hi60[t]=max(Hf[t-59..t]); off60=Cf/hi60-1; nhist=cumsum(traded)
pct(x,elig): per-day cross-sectional rank (argsort(argsort)+0.5)/n over elig, NaN if n<300
mask = elig & (pct(r20,elig)>0.6) & (pct(amt20,elig)<=0.2) & (pct(off60,elig)<=0.2)
cands[t] (t in [2021-01-04,2026-11-30)): skip if mask[t-1].sum()>20 (burst day);
  else mask[t-1] & traded[t] & elig[t] & ~luS[t]; luS=traded&(R>=0.095)&(Cf>=Hf*0.999)
run62(seed): K=8 slots cap=1/8 each, hold Hd=10; entry at day t close basis P_coarse=cumprod(1+Rc),
  Rc=R with bad->0; exit first t>=entry+10 with traded & not dnS (dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)) or window end;
  fac=1+(P_exit/P_entry-1)-cost; cost=0.005 main; picks rng=default_rng(seed).choice(cl,free,replace=False)
  excluding held; terminal=sum slot caps; headline=median over seeds 0..29"""

# sha256 of UTF-8 bytes as fetched via PAT get-file (status=200) 2026-12-17; git blob sha in report.
MANIFEST = {
 "research/helper/5768_task/report.md": "815e3584bd8ba2310f4467f5e624989f23db79684ffaf5e3e89e7e6916b1f0a2",
 "research/helper/5768_task/run.py": "18e6fac891ca512d17916d3028818542091036ee84fe082856634b2fddc66d32",
 "research/helper/5768_task/output.txt": "152f010864906e6a668f2946fd3f5bf6499ef20e00a0f368bea90eae0bd1603c",
 "research/helper/5756_task/report.md": "d07177df03c52408894595d1eabc89d7685e5db75671604d7d5484b9d5578d0a",
 "research/helper/5756_task/run.py": "fc135ddcb74ee937e4ec2278501bbd919e703c387f9a4c65500107836701e4ff",
 "research/helper/5756_task/output.txt": "45ad4fc1ff1ebca7e67ab7dc3a817bd3aef1a86dc53c0222db1069d0c8d97772",
 "research/helper/5765_task/report.md": "6f7f7f46b5087f7481d20804106666ceb438e0c723aabcaa7d40e58410d4c88e",
 "research/helper/5765_task/run.py": "980dea66ece9d5e6e2d2f3d80737f62e0e025e14b61106c3987ce410c7fbc807",
 "research/helper/5765_task/output.txt": "65c03475b2632bcf05833205f7c63e72fb39983580483ed288b70d3f62b2c732",
 "research/helper/62_cold_final/report.md": "ef92bbefc56f8b1c6e4ab083d4b3eb3821bff8a2b49002cb933d9db2df1a1895",
 "research/helper/62_cold_final/run.py": "40a75b78e8e6cfc9155f52c951c464fa071084f1f9156c2e1c84979a1cf1343a",
 "research/helper/62_cold_final/output.txt": "4608b84d67f175e734c0aadec6684a51889d8eb7365a308e746a3cb790b12d93",
}
CORE_SHA256 = "5e2c48f6c76821bd54e43e928a045692747e87e1fb11217b57419e0a27434b60"  # 67 lines, 5756==5765
DATA_SHA256 = {
 "cache_full5_v2.npz": "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605",
 "bs_aligned_v2.npz": "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf",
}
EXPECTED = {"pool": 6258, "median_terminal_cost0.005_seeds0_29": 2.7307, "tol": 5e-5}

def sha_bytes(b): return hashlib.sha256(b).hexdigest()
def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

def live_rerun():
    """Minimal verbatim-core rerun; returns dict or None if cache absent."""
    W = pathlib.Path.home() / "workspace"; DATA = W / "18w-work" / "data"
    cache, bs_p = DATA / "cache_full5_v2.npz", W / "18w-work" / "bs_aligned_v2.npz"
    if not (cache.exists() and bs_p.exists()): return None
    assert sha_file(cache) == DATA_SHA256["cache_full5_v2.npz"], "cache sha mismatch"
    assert sha_file(bs_p) == DATA_SHA256["bs_aligned_v2.npz"], "bs sha mismatch"
    import numpy as np
    from numpy.lib.stride_tricks import sliding_window_view as sw
    d = np.load(cache, allow_pickle=False)
    O, C, H, L, V = (d[k].astype(float).copy() for k in "OCHLV")
    days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
    T, N = C.shape; assert (T, N) == (1500, 3446)
    bs = np.load(bs_p, allow_pickle=False); ISST = bs["isST"].astype(float)
    assert list(bs["days"]) == days and list(bs["syms"]) == syms
    Cf = C.copy()
    for t in range(1, T):
        m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
    R = np.zeros((T, N)); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
    s = days.index("2021-01-04"); e = days.index("2026-11-30")
    main = np.array([x[2:5] in ("600","601","603","605","000","001","002","003") for x in syms])
    traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
    bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
    Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
    luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
    def rsum(x, w):
        cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
    bad60 = rsum(bad, 61)
    AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
    r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
    hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
    off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
    elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) \
        & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
    def pct(x, elig):
        P_ = np.full_like(x, np.nan)
        for t in range(T):
            ii = np.where(elig[t])[0]
            if len(ii) < 300: continue
            o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
        return P_
    mask = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
    P_coarse = np.cumprod(1+Rc, axis=0)
    cands = {}
    for t in range(s, e):
        if int(mask[t-1].sum()) > 20: continue
        ii = np.where(mask[t-1] & traded[t] & elig[t] & ~luS[t])[0]
        if len(ii): cands[t] = ii
    pool = sum(len(v) for v in cands.values())
    def run62(seed, cost=0.005):
        rng = np.random.default_rng(seed); K, Hd = 8, 10
        cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
        ntr = 0
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                    cap[j] *= 1 + (P_coarse[t, i]/P_coarse[ent[j], i]-1) - cost; ntr += 1; hold[j] = -1
            if t < e and t in cands:
                free = [j for j in range(K) if hold[j] < 0]
                held = set(h for h in hold if h >= 0)
                cl = [i for i in cands[t] if i not in held]
                if free and cl:
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
        v = cap.copy()  # terminal = eq[-1]: open holds marked at window end (verbatim run62)
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * P_coarse[e, hold[j]] / P_coarse[ent[j], hold[j]]
        return float(v.sum()), ntr
    terms = [run62(sd)[0] for sd in range(30)]
    return {"pool": pool, "median": float(np.median(terms)),
            "p10": float(np.percentile(terms, 10)), "p90": float(np.percentile(terms, 90)),
            "terms_sha256": sha_bytes(",".join(f"{x:.10f}" for x in terms).encode())}

def main():
    print(f"formula_sha256={sha_bytes(FORMULA.encode())} formula_lines={FORMULA.count(chr(10))+1}")
    print(f"engine_core_sha256={CORE_SHA256} core_lines=67 core_identical_5756_5765=1")
    for k, v in MANIFEST.items(): print(f"manifest {k} sha256={v}")
    for k, v in DATA_SHA256.items(): print(f"data_gate {k} sha256={v}")
    r1 = live_rerun()
    if r1 is None:
        print("live_rerun=unverified_local_cache_absent")
    else:
        r2 = live_rerun()
        print(f"live_rerun pool={r1['pool']} expected_pool={EXPECTED['pool']} pool_match={int(r1['pool']==EXPECTED['pool'])}")
        print(f"live_rerun median={r1['median']:.4f} expected=2.7307 absdiff={abs(r1['median']-2.7307):.2e} "
              f"within_tol={int(abs(r1['median']-2.7307)<EXPECTED['tol'])} p10={r1['p10']:.4f} p90={r1['p90']:.4f}")
        print(f"determinism terms_sha256_run1={r1['terms_sha256']}")
        print(f"determinism terms_sha256_run2={r2['terms_sha256']} identical={int(r1==r2)}")
        assert r1["pool"] == EXPECTED["pool"] and abs(r1["median"]-2.7307) < EXPECTED["tol"] and r1 == r2
    print("hold_item_5768=formula_and_engine_hash_attached; paper_still_0/30; isST_gap_hold_unchanged")
    print("formal_pass=0")

if __name__ == "__main__":
    main()
