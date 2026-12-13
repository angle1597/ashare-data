"""1863: 1851 industry-label coverage completion feasibility (audit only, no backtest).
Reconstructs 1851 candidate pool verbatim (62 funnel), then:
 1) repo board/industry file inventory (local clone ls-files; PAT checks in report)
 2) bk_members vintage diagnosis (IPO years of labeled vs unlabeled)
 3) name-keyword rules: completion on unlabeled candidates + validation
    (fire rate & agreement) on labeled names. No new strategy, no passing verdict.
"""
import os, pickle, collections, subprocess, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
REPO = os.path.expanduser("~/workspace/ashare-data")

# ---------- 1) repo inventory ----------
print("== REPO INVENTORY (local clone, git ls-files) ==")
try:
    head = subprocess.run(["git", "-C", REPO, "log", "-1", "--format=%H %ci %s"],
                          capture_output=True, text=True).stdout.strip()
    files = subprocess.run(["git", "-C", REPO, "ls-files"], capture_output=True, text=True).stdout.splitlines()
    print("clone HEAD:", head, " tracked files:", len(files))
    for pat in ["bk", "board", "industry", "sector"]:
        hits = [f for f in files if pat in f.lower()]
        print(f" ls-files grep -i {pat}: {hits}")
    print(" research/data/:", [f for f in files if f.startswith("research/data/")])
except Exception as e:
    print(" inventory FAILED (未核实):", e)

# ---------- panel + funnel (1851 verbatim) ----------
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float); AMTBS = bs["amt"].astype(float)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")

class _Safe(pickle.Unpickler):
    _OK = {'dict':dict,'list':list,'tuple':tuple,'set':set,'frozenset':frozenset,'str':str,
           'int':int,'float':float,'bool':bool,'bytes':bytes}
    def find_class(self, module, name):
        if module == 'builtins' and name in self._OK: return self._OK[name]
        raise pickle.UnpicklingError(f'blocked {module}.{name}')
BKPATH = os.path.expanduser("~/workspace/ashare-data/research/data/cache_bk_members.pkl")
with open(BKPATH, 'rb') as f: bk = _Safe(f).load()
ind_names = list(bk.keys())
code2ind = {}
for gi, name in enumerate(ind_names):
    for code in bk[name]: code2ind.setdefault(code, gi)
stock_ind = np.full(N, -1, dtype=int)
for i, s in enumerate(syms):
    if s in code2ind: stock_ind[i] = code2ind[s]
print(f"\n== BK MEMBERS == boards={len(ind_names)} rows={sum(len(v) for v in bk.values())} "
      f"unique_codes={len(code2ind)} covered_main={int(((stock_ind>=0)&main).sum())}/{int(main.sum())}"
      f"={((stock_ind>=0)&main).sum()/main.sum():.4f}")
extra = sorted(set(code2ind) - set(syms))
print(" bk codes not in universe:", len(extra), collections.Counter(c[2:5] for c in extra))
with open(os.path.expanduser("~/workspace/ashare-data/research/data/cache_bkflow_hist.pkl"), 'rb') as f:
    bf = _Safe(f).load()
k0 = list(bf)[0]
print(f" bkflow_hist: boards={len(bf)} same_names={list(bf)==ind_names} rows/board={len(bf[k0])} "
      f"dates {bf[k0][0]['opendate']}..{bf[k0][-1]['opendate']} member_lists=NO (board aggregates only)")

Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
base_elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & main & (~ISST)
elig_b = base_elig & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0)
def pct_within(x, elig):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
mask = elig_b & (pct_within(r20, elig_b) > 0.6) & (pct_within(amt_raw, elig_b) <= 0.2) & (pct_within(off60, elig_b) <= 0.2)
cands = []
for t in range(s0, e0):
    if not above[t-1]: continue
    idx = np.where(mask[t-1] & traded[t] & elig_b[t])[0]
    cands += [(t, int(i)) for i in idx]
lab_sd = sum(1 for _, i in cands if stock_ind[i] >= 0)
uniq = sorted(set(i for _, i in cands))
lab_u = [i for i in uniq if stock_ind[i] >= 0]; unl_u = [i for i in uniq if stock_ind[i] < 0]
print(f"\n== CANDIDATE POOL (1851 funnel) == stock-days={len(cands)} labeled={lab_sd}={lab_sd/len(cands):.4f} "
      f"unlabeled={len(cands)-lab_sd}={(len(cands)-lab_sd)/len(cands):.4f}")
print(f" unique stocks={len(uniq)} labeled={len(lab_u)} unlabeled={len(unl_u)}")

# ---------- 2) vintage diagnosis ----------
meta = pd.read_csv(f"{W}/data/meta.csv", dtype=str)
meta['sym'] = meta.code.str.replace('.', '', regex=False)
nm = dict(zip(meta.sym, meta.name)); ipo = dict(zip(meta.sym, meta.ipoDate))
def vintage(tag, idxs):
    yrs = [int(ipo[syms[i]][:4]) for i in idxs if isinstance(ipo.get(syms[i]), str)]
    dates = sorted(ipo[syms[i]] for i in idxs if isinstance(ipo.get(syms[i]), str))
    print(f" {tag}: n={len(idxs)} with_ipo={len(yrs)} ipo_med={np.median(yrs):.0f} ipo_max_date={dates[-1]} "
          f"ipo>=2016={np.mean([y>=2016 for y in yrs]):.4f} prefix={dict(collections.Counter(syms[i][-6:][:3] for i in idxs))}")
print("\n== VINTAGE (meta.csv IPO dates; meta name = current name, not PIT) ==")
vintage("main labeled  ", [i for i in range(N) if main[i] and stock_ind[i] >= 0])
vintage("main unlabeled", [i for i in range(N) if main[i] and stock_ind[i] < 0])
vintage("cand labeled  ", lab_u)
vintage("cand unlabeled", unl_u)

# ---------- 3) name-keyword rules (strict, ordered, first match) ----------
RULES = [  # (keywords, board) -- board must be one of the 48 Sina boards
    (["银行","证券","保险","期货","信托"], "金融行业"),
    (["酒"], "酿酒行业"),
    (["药业","制药","医药","生物","疫苗"], "生物制药"),
    (["医疗器械","器械"], "医疗器械"),
    (["食品","乳业","饮料","肉业","糖业"], "食品行业"),
    (["种业","牧业","渔业","林业","农业","农牧","畜牧"], "农林牧渔"),
    (["农药","化肥"], "农药化肥"),
    (["煤炭","煤业","焦煤"], "煤炭行业"),
    (["钢铁","特钢","钢材"], "钢铁行业"),
    (["有色","矿业","黄金","稀土","锂业","铜业","铝业"], "有色金属"),
    (["石油","油服","海油"], "石油行业"),
    (["化纤"], "化纤行业"),
    (["塑料","塑业"], "塑料制品"),
    (["化工","化学"], "化工行业"),
    (["房地产","地产","置业"], "房地产"),
    (["水泥"], "水泥行业"),
    (["玻璃"], "玻璃行业"),
    (["陶瓷"], "陶瓷行业"),
    (["造纸","纸业"], "造纸行业"),
    (["印刷","包装"], "印刷包装"),
    (["摩托"], "摩托车"),
    (["船舶","造船"], "船舶制造"),
    (["汽车","汽配","轮胎","客车"], "汽车制造"),
    (["高速公路","路桥"], "公路桥梁"),
    (["港口","航运","机场","铁路","物流","海运","航空","运输"], "交通运输"),
    (["酒店","旅游","景区","旅行"], "酒店旅游"),
    (["百货","商业","零售","超市","商场"], "商业百货"),
    (["传媒","影视","电影","出版","广告"], "传媒娱乐"),
    (["软件","信息","通信","通讯","网络","数据"], "电子信息"),
    (["电子","半导体","芯片","光电","传感器"], "电子器件"),
    (["家电"], "家电行业"),
    (["电器","电气","照明"], "电器行业"),
    (["电力","发电","水电","核电","热电"], "电力行业"),
    (["环保"], "环保行业"),
    (["燃气","供水","供气","天然气","水务"], "供水供气"),
    (["服装","服饰","鞋业"], "服装鞋类"),
    (["纺织","家纺","棉纺","印染"], "纺织行业"),
    (["家具","家居"], "家具行业"),
    (["仪器","仪表"], "仪器仪表"),
    (["建工","建筑","建材","装修","装饰"], "建筑建材"),
    (["机械","重工","装备","机床","轴承","泵业"], "机械行业"),
    (["外贸","贸易"], "物资外贸"),
]
assert all(b in ind_names for _, b in RULES)
def classify(name):
    if not isinstance(name, str): return None
    for kws, board in RULES:
        if any(k in name for k in kws): return board
    return None

def validate(tag, idxs):
    fired = agree = 0; conf = collections.Counter()
    for i in idxs:
        pred = classify(nm.get(syms[i]))
        if pred is None: continue
        fired += 1
        true = ind_names[stock_ind[i]]
        if pred == true: agree += 1
        else: conf[(pred, true)] += 1
    print(f" {tag}: n={len(idxs)} fired={fired}={fired/len(idxs):.4f} "
          f"agree={agree}/{fired}={agree/fired if fired else float('nan'):.4f}")
    print(f"   top mismatches (pred->true): {conf.most_common(8)}")
    return fired, agree

print("\n== NAME RULES validation on labeled (current meta names) ==")
validate("main labeled", [i for i in range(N) if main[i] and stock_ind[i] >= 0])
validate("cand labeled", lab_u)

print("\n== NAME RULES completion on unlabeled candidates ==")
hit_u = [i for i in unl_u if classify(nm.get(syms[i]))]
hit_sd = sum(1 for _, i in cands if stock_ind[i] < 0 and classify(nm.get(syms[i])))
print(f" unique unlabeled stocks hit={len(hit_u)}/{len(unl_u)}={len(hit_u)/len(unl_u):.4f}")
print(f" unlabeled stock-days hit={hit_sd}/{len(cands)-lab_sd}={hit_sd/(len(cands)-lab_sd):.4f}")
print(f" candidate coverage after name rules: stock-days {(lab_sd+hit_sd)/len(cands):.4f} "
      f"({lab_sd+hit_sd}/{len(cands)}), unique {(len(lab_u)+len(hit_u))/len(uniq):.4f}")
print(" hit board distribution:", collections.Counter(classify(nm.get(syms[i])) for i in hit_u).most_common())
print(" sample hits:", [(syms[i], nm.get(syms[i]), classify(nm.get(syms[i]))) for i in hit_u[:15]])
miss = [i for i in unl_u if not classify(nm.get(syms[i]))]
print(f" still unlabeled unique={len(miss)} sample:", [(syms[i], nm.get(syms[i])) for i in miss[:15]])
# generic-name share among misses
for g in ["科技","股份","新材","集团","控股","实业","发展","智能","材料","工业"]:
    print(f"  miss name contains {g}: {sum(g in str(nm.get(syms[i])) for i in miss)}/{len(miss)}")

print("\nTRIALS1863 audit only: 1 funnel reconstruction + 1 strict rule set; "
      "no parameter search, no backtest, no passing verdict.")
