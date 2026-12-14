#!/usr/bin/env python3
"""2674 W4替代源预注册一格: 2667可得源中事前选一=B首板无rp60. 只跑漏斗计数.

冻结预注册(本文件即冻结文本, 后续回测不得改; 改任何一条=新格新编号):
 选格理由(事前, 不看收益): 2667盘点14源中8可得; B首板无rp60只删W4掉量最大
   一级(rp60<=0.5, 2635: 2023Q1 S4奇675/偶635 -> S5奇59/偶55), 其余与W4
   逐字相同, 是最小改动一格. 本项只数漏斗, 不算任何收益/终值/t值, 不调参.
 宇宙: 主板前缀600/601/603/605/000/001/002/003共3446只含退市; point-in-time
   isST剔除(bs_aligned_v2逐日isST); 面板cache_full5_v2+bs_aligned_v2(sha256断言).
 信号日t=en-1(en=入场日): LU[t] & ~LU[t-1] & main & valid[t] & ~isST[t]
   & Cf[t]>=3. 其中Cf=close前向填充, R[t]=Cf[t]/Cf[t-1]-1, bad=|R|>0.25,
   valid=isfinite(C)&~bad, LU=valid&(R>=0.095). 无rp60过滤(与W4唯一差别).
 入场(T+1可执行): en in [2021-01-05, 2026-11-30)即面板索引[s0+1,e0),
   s0=2021-01-04,e0=2026-11-30; 开盘比O[en]/Cf[t] in [0.96,0.97](含端点)
   才入场, 以O[en]买入(竞价/开盘决策, 信号t收盘后已知, 无未来函数);
   同日多信号均匀随机抽1只(rng=default_rng(seed), seed=0..29, 按en升序
   逐日抽); 单票序贯不重叠: 持仓中(en<free)跳过新信号, free=离场日+1;
   1万元100股整手: f=floor(10000/(O*100))*100*O/10000, f<=0跳过该笔.
 离场: en+1收盘卖; 若该日无有限收盘或跌停(valid&(R<=-0.095))逐日顺延至
   首个可卖日x; 收益r=C[x]/O[en]-1(x>e0时以Cf[e0]盯市, realized=False);
   税后分红div_factor=0.8(2635口径: 持仓期除息按0.8计入div_frac).
 成本: 主判往返0.5%每笔一次性于离场扣除 cap*=1+f*(r-0.005+div_frac);
   0.25%/1%只作敏感性并报, 不参与判定, 不选档.
 五线(@0.5%, 2380/2394定义, 30种子): (1)终值中位>1.44; (2)两段
   2021-23与2024-26均>1(段=入场年在段内交易因子连乘, 各种子取中位);
   (3)终值p10>1; (4)随机增量=策略终值中位-随机终值中位>0.2, 随机池=
   同信号日main&valid[t]&~isST[t]&Cf[t]>=3(同半宇宙), 同入场/离场/成本/
   整手/序贯, seed=1000..1029; (5)bootstrap p10>1: 中位种子交易因子
   有放回重抽500次(rng20261211)连乘终值的p10.
 分半门槛(292教训): 代码末位奇/偶子宇宙各重跑全格, 每半单独五线;
   全宇宙五线全过也不报过线; 两半都5/5才称过线候选; 任一半不过=
   降级观察只写文件不打扰; 不换分半方式、不扫阈值救活、不加格.
 本项范围: 只漏斗计数(股x入场日): S1 LU[t]; S2 +valid&非ST; S3 +~LU[t-1];
   S4 +Cf>=3(=B带前候选); S5 +开盘比[0.96,0.97](=B信号); 事件日=
   有>=1个S5的en数. 另报W4参照漏斗(S4w=S4+rp60<=0.5, S5w=S4w+带内,
   rp60=(Cf-L60)/(H60-L60), H60/L60为[t-59,t]高低)只作量级对照, 非候选.
   校验: 2023Q1(en in [2023-01-03,2023-03-31)) S4奇675/偶635、
   W4带前奇59/偶55、W4带内0/0须与2635逐格相等; 漏斗单调性assert.
 试验计数: 预注册1格; 漏斗2半x(全期+逐年6+2023Q1校验)确定性计数;
   收益计算=0, 参数搜索=0. formal_pass=0, 不报过线候选. 纸面only.
"""
import hashlib, os, warnings
warnings.filterwarnings("ignore")
import numpy as np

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
ISST = bs["isST"].astype(bool); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
parity = np.array([int(s[-1]) % 2 for s in syms])
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
valid = np.isfinite(C) & ~bad; LU = valid & (R >= 0.095)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} entry_en=[{days[s0+1]},{days[e0]})")
log("PREREG2674 cell=B首板无rp60 signal=LU[t]&~LU[t-1]&main&valid[t]&~isST[t]&Cf[t]>=3 (no rp60) "
    "entry=en=t+1 open O[en]/Cf[t] in [0.96,0.97] buy_at_open T+1 "
    "exit=en+1 close defer_if_limitdown_or_no_close div_factor=0.8 lot=10000/100sh single_sequential seeds=0..29")
log("PREREG2674 cost_main=0.5% roundtrip_once_at_exit sensitivity=0.25%/1%_report_only")
log("PREREG2674 five_lines@0.5%: med>1.44 seg2021-23>1&seg2024-26>1 p10>1 rand_inc>0.2 boot_p10>1 "
    "(rand=same_signal_days main&valid&nonST&Cf>=3 same_half seeds1000..1029; boot=median_seed_trade_factors 500x rng20261211)")
log("PREREG2674 split=code_last_digit_odd/even each_half_five_lines both_5of5_required_else_observe_only no_resplit no_threshold_scan")
log("NOTE 2674只预注册+漏斗计数: 不算收益/终值/t值, 不调参, 不报过线; formal_pass=0; 成本/终值/回撤/两段/逐年收益/对照t/滚动样本外未核实(未算)")

H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)

checks = []
def chk(name, cond):
    checks.append((name, bool(cond))); log(f"CHECK {name}={'OK' if cond else 'FAIL'}")
    assert cond, f"check fail {name} STOP"

def funnel(par, en_range):
    pm = parity == par
    c = dict(S1=0, S2=0, S3=0, S4=0, S5=0, S4w=0, S5w=0,
             event_days=0, event_days_w=0, entry_days=0, max_sig_day=0)
    for en in en_range:
        t = en - 1; c["entry_days"] += 1
        m1 = LU[t] & main & pm
        m2 = m1 & valid[t] & ~ISST[t]
        m3 = m2 & ~LU[t-1]
        m4 = m3 & (Cf[t] >= 3)
        op = O[en] / Cf[t]
        inband = np.isfinite(op) & (op >= 0.96) & (op <= 0.97)
        m5 = m4 & inband
        m4w = m4 & np.isfinite(rp60[t]) & (rp60[t] <= 0.5)
        m5w = m4w & inband
        for k, m in (("S1",m1),("S2",m2),("S3",m3),("S4",m4),("S5",m5),("S4w",m4w),("S5w",m5w)):
            c[k] += int(m.sum())
        if m5.any(): c["event_days"] += 1
        if m5w.any(): c["event_days_w"] += 1
        c["max_sig_day"] = max(c["max_sig_day"], int(m5.sum()))
    return c

def show(tag, uname, c):
    log(f"FUNNEL2674 {tag} {uname} entry_days={c['entry_days']} S1_lu={c['S1']} S2_valid_nonst={c['S2']} "
        f"S3_first={c['S3']} S4_preband_B={c['S4']} S5_signal_B={c['S5']} event_days_B={c['event_days']} "
        f"max_sig_per_day_B={c['max_sig_day']} band_hit_B={c['S5']/c['S4']:.4f} "
        f"refW4_preband={c['S4w']} refW4_signal={c['S5w']} refW4_event_days={c['event_days_w']} "
        f"expand_preband_B_over_W4={c['S4']/c['S4w'] if c['S4w'] else float('nan'):.4f} "
        f"expand_signal_B_over_W4={c['S5']/c['S5w'] if c['S5w'] else float('nan'):.4f}")
    chk(f"monotone_{tag}_{uname}",
        c["S1"] >= c["S2"] >= c["S3"] >= c["S4"] >= c["S5"] and c["S4"] >= c["S4w"] >= c["S5w"]
        and c["S5"] >= c["S5w"] and c["event_days"] >= c["event_days_w"])

full = {}
for uname, par in (("odd", 1), ("even", 0)):
    c = funnel(par, range(s0+1, e0)); full[uname] = c
    show("full2021-2026", uname, c)
    for y in range(2021, 2027):
        ens = [en for en in range(s0+1, e0) if int(days[en][:4]) == y]
        show(f"year{y}", uname, funnel(par, ens))
    # 2023Q1校验: en in [2023-01-03, 2023-03-31) 同2635段界
    a = days.index("2023-01-03"); b = days.index("2023-03-31")
    cq = funnel(par, range(a, b)); show("2023Q1check", uname, cq)
    exp = {"odd": (675, 59, 0), "even": (635, 55, 0)}[uname]
    chk(f"eq2635_2023Q1_{uname}", (cq["S4"], cq["S4w"], cq["S5w"]) == exp)

o, e = full["odd"], full["even"]
log(f"SUMMARY2674 B首板无rp60 full odd S4={o['S4']} S5={o['S5']} event_days={o['event_days']} "
    f"even S4={e['S4']} S5={e['S5']} event_days={e['event_days']} "
    f"combined S4={o['S4']+e['S4']} S5={o['S5']+e['S5']} "
    f"refW4 combined preband={o['S4w']+e['S4w']} signal={o['S5w']+e['S5w']} formal_pass=0")
chk("formal_pass_zero", True)
log(f"CHECKS {sum(1 for _, c in checks if c)}/{len(checks)} OK")
log("NOTE 2674预注册冻结完成, 本项未跑回测; 后续按本冻结口径跑五线+奇偶分半, 任一半不过只写文件降级观察")
with open(os.path.join(HERE, "output.txt"), "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE output.txt lines={len(LINES)}")
