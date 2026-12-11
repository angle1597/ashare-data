#!/usr/bin/env python3
"""460 竞价33笔join验收脚本预置（模拟自测，非真实回填，未dispatch、不联网、不推仓）。

真实回填后用法（协调者）:
  1) 用 PAT get-release 取 Release `auction` 资产名列表 -> check_assets(names, stage)
     stage in {"baseline","pilot_shard2","sz_complete","after_sh33"}
  2) 下载目标月 bf_s*_auc_YYYYMM.parquet（202608..202611）读成 rows:
     每行 dict(date,code,auc_price,auc_vol_lots,auc_orders,auc_amt_est,err?)
     present_files=set(已下载且可读的 (shard,YYYYMM)) 或 present_months=set(YYYYMM)
     -> check_join33(rows, present_months)
  3) series 同日点位单独报告，不作硬门槛（448 §4）。
判据源: 448 §4 / 453 §4。缺片/缺文件 -> 未核实（不判FAIL、不编通过）；
文件在但行缺/err/空值/重复键 -> FAIL。
"""
from collections import Counter

# 448 output.txt 33行清单（sym, entry）
UNCOVERED_33 = [
 ("sz001232","2026-08-10"),("sh603232","2026-08-13"),("sh600578","2026-08-14"),
 ("sh600367","2026-08-19"),("sz001366","2026-08-19"),("sz001338","2026-08-20"),
 ("sh600683","2026-08-21"),("sh603095","2026-08-24"),("sh600470","2026-08-26"),
 ("sz002047","2026-08-27"),("sh600714","2026-08-31"),("sh603045","2026-08-31"),
 ("sh605006","2026-08-31"),("sh603316","2026-09-11"),("sz002806","2026-09-17"),
 ("sh603823","2026-10-09"),("sz000887","2026-10-19"),("sh603382","2026-10-30"),
 ("sz002105","2026-11-04"),("sh603186","2026-11-05"),("sz000636","2026-11-05"),
 ("sz002436","2026-11-05"),("sh603068","2026-11-06"),("sz001330","2026-11-06"),
 ("sz002463","2026-11-19"),("sh603078","2026-11-20"),("sh600360","2026-11-23"),
 ("sh603466","2026-11-23"),("sh603948","2026-11-23"),("sh603725","2026-11-25"),
 ("sh600088","2026-11-26"),("sh603122","2026-11-26"),("sz002275","2026-11-26"),
]
MAIN_SEGMENTS = {"000","001","002","003","600","601","603","605"}
AUC_FIELDS = ["date","code","auc_price","auc_vol_lots","auc_orders","auc_amt_est"]
# 453/448 资产预期（精确值，不等即未过）
EXPECTED_ASSETS = {"baseline":1001, "pilot_shard2":1082, "sz_complete":1802, "after_sh33":1802}
PILOT_NEW = {"auc":63, "series":18, "total":81}          # shard2 202110..202612 + series18
COMPLETE_SHARDS = [0,1,4,6,7,8,11,14,16,17,18]
PARTIAL_BEFORE = [2,3,5,9,10,12,13,15,19]
PARTIAL_AFTER_PILOT = [3,5,9,10,12,13,15,19]
AUC_MONTHS = [f"{y}{m:02d}" for y in range(2021,2027) for m in range(1,13)]  # 72: 202101..202612
SERIES_MONTHS = AUC_MONTHS[-18:]  # 18: 202507..202612（202507半月，2025-07-22起）

def join_key(sym, entry):
    """33笔join键: (date=entry, code=sym去市场前缀)；文件月=entry[:7]去-。"""
    return (entry, sym[2:])

def check_assets(names, stage):
    names = list(names); s = set(names)
    per_shard = {}
    for i in range(20):
        per_shard[i] = (sum(f"bf_s{i}_auc_{m}.parquet" in s for m in AUC_MONTHS),
                        sum(f"bf_s{i}_aucseries_{m}.parquet" in s for m in SERIES_MONTHS))
    partial = [i for i,(a,se) in per_shard.items() if not (a==72 and se==18)]
    exp = EXPECTED_ASSETS[stage]
    ok = (len(names)==exp and len(names)==len(s))
    if stage=="pilot_shard2": ok &= per_shard[2]==(72,18) and partial==PARTIAL_AFTER_PILOT
    if stage in ("sz_complete","after_sh33"): ok &= partial==[]
    if stage=="baseline": ok &= per_shard[2]==(9,0) and partial==PARTIAL_BEFORE
    return {"stage":stage,"assets":len(names),"expected":exp,"dup_names":len(names)-len(s),
            "shard2_auc_series":per_shard[2],"partial_or_missing":partial,
            "verdict":"PASS" if ok else "FAIL/未核实(资产数不等或缺片,查并发写入/未跑完)"}

def check_join33(rows, present_months):
    """rows: auc行dict列表; present_months: 该月全部20片bf文件均已确认可读的月份集(YYYYMM);某月仍有缺片时不得放入,否则缺片行会被误判FAIL(代码->分片映射随代码表漂移,未核实,故按月全片齐才判行缺)。
    月份文件缺失->该笔未核实; 文件在行缺/err/空/价量非法/段外->FAIL; 重复键->FAIL。"""
    keys = Counter((r.get("date"), str(r.get("code","")).zfill(6)) for r in rows)
    by_key = {(r.get("date"), str(r.get("code","")).zfill(6)): r for r in rows}
    out = []
    for sym, entry in UNCOVERED_33:
        k = join_key(sym, entry); month = entry[:4]+entry[5:7]
        if month not in present_months:
            out.append((sym,entry,"未核实",f"缺文件月{month}(缺片/未回填)")); continue
        r = by_key.get(k)
        if r is None: out.append((sym,entry,"FAIL","文件在但行缺失")); continue
        if keys[k] > 1: out.append((sym,entry,"FAIL",f"重复键x{keys[k]}")); continue
        if r.get("err"): out.append((sym,entry,"FAIL",f"err行:{r['err']}")); continue
        if any(r.get(f) is None for f in AUC_FIELDS):
            out.append((sym,entry,"FAIL","字段空缺")); continue
        if not (r["auc_price"]>0 and r["auc_vol_lots"]>=0):
            out.append((sym,entry,"FAIL","auc_price<=0或auc_vol_lots<0")); continue
        if k[1][:3] not in MAIN_SEGMENTS:
            out.append((sym,entry,"FAIL","code段非主板八段")); continue
        out.append((sym,entry,"PASS",""))
    c = Counter(v for _,_,v,_ in out)
    return out, {"pass":c["PASS"],"fail":c["FAIL"],"unverified":c["未核实"],"total":len(out),
                 "verdict":"PASS 33/33" if c["PASS"]==33 else "未过(FAIL须重跑该片;未核实须补片后复验)"}

def synth_assets(stage):
    """按448/453计数合成资产名（模拟，非真实Release）。"""
    names = ["auc_202612.parquet","aucseries_202612.parquet"]
    shards = {"baseline":COMPLETE_SHARDS, "pilot_shard2":COMPLETE_SHARDS+[2],
              "sz_complete":list(range(20)), "after_sh33":list(range(20))}[stage]
    for i in shards:
        names += [f"bf_s{i}_auc_{m}.parquet" for m in AUC_MONTHS]
        names += [f"bf_s{i}_aucseries_{m}.parquet" for m in SERIES_MONTHS]
    if stage=="baseline":
        names += [f"bf_s2_auc_{m}.parquet" for m in AUC_MONTHS[:9]]  # 202101..202109
    return names

def synth_rows(syms_entries):
    return [{"date":e,"code":s[2:],"auc_price":10.0,"auc_vol_lots":100,
             "auc_orders":10,"auc_amt_est":100000.0,"err":""} for s,e in syms_entries]

def main():
    print("SIMULATION_ONLY=True real_backfill=False dispatched=False network=False")
    print(f"uncovered_total={len(UNCOVERED_33)} by_market={dict(Counter(s[:2] for s,_ in UNCOVERED_33))} "
          f"by_month={dict(sorted(Counter(e[:4]+e[5:7] for _,e in UNCOVERED_33).items()))}")
    print(f"join_key=(date=entry,code=sym[2:]) auc_fields={AUC_FIELDS} series_key=(date,code,time) series_hard_gate=False")
    for stage in EXPECTED_ASSETS:
        r = check_assets(synth_assets(stage), stage)
        print(f"assets_sim stage={stage} assets={r['assets']} expected={r['expected']} shard2={r['shard2_auc_series']} "
              f"partial={r['partial_or_missing']} verdict={r['verdict']}")
        assert r["verdict"]=="PASS"
    print(f"pilot_new auc={PILOT_NEW['auc']} series={PILOT_NEW['series']} total={PILOT_NEW['total']} 1001->1082 sz_complete->1802 after_sh33=1802(同名upsert不新增)")
    # 模拟A: 33/33 全过（合成行）
    out, s = check_join33(synth_rows(UNCOVERED_33), {"202608","202609","202610","202611"})
    print(f"join_sim_all33 pass={s['pass']}/{s['total']} fail={s['fail']} unverified={s['unverified']} verdict={s['verdict']} (模拟非真实)")
    assert s["pass"]==33
    # 模拟B: 仅sz回填、sh文件未到 -> sz12 PASS, sh21 未核实（present_months空模拟缺片更严: 全未核实另测）
    sz = [(s_,e) for s_,e in UNCOVERED_33 if s_.startswith("sz")]
    out, s = check_join33(synth_rows(sz), {"202608","202609","202610","202611"})
    print(f"join_sim_sz_only pass={s['pass']} fail={s['fail']} unverified={s['unverified']} note=文件月在但sh行缺判FAIL,故真实缺片须以present_months缺失标未核实")
    out, s = check_join33([], set())
    print(f"join_sim_no_files pass={s['pass']} fail={s['fail']} unverified={s['unverified']} verdict={s['verdict']}")
    assert s["unverified"]==33
    # 模拟C: 注入 err/重复/空值 各1 -> 30 PASS 3 FAIL
    rows = synth_rows(UNCOVERED_33); rows[0] = {**rows[0], "err":"sim_err"}
    rows.append(dict(rows[1])); rows[2] = {**rows[2], "auc_vol_lots":None}
    out, s = check_join33(rows, {"202608","202609","202610","202611"})
    print(f"join_sim_corrupt pass={s['pass']} fail={s['fail']} unverified={s['unverified']} fails={[x[0]+':'+x[3] for x in out if x[2]=='FAIL']}")
    assert (s["pass"],s["fail"])==(30,3)
    # 模拟D: assets少1 -> FAIL
    r = check_assets(synth_assets("pilot_shard2")[:-1], "pilot_shard2")
    print(f"assets_sim_missing1 assets={r['assets']} expected={r['expected']} verdict={r['verdict']}")
    assert r["verdict"]!="PASS"
    print("selftest=PASS (4 stages assets + 33/33 join + missing->未核实 + corrupt detection)")
    print("real_status=未核实: shard2未dispatch(453),33笔真实join未跑,分钟VWAP/开盘5分钟量未核实")

if __name__ == "__main__":
    main()
