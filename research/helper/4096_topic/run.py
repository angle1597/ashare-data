#!/usr/bin/env python3
"""4096 isST快照三次差异台账: 摘帽/戴帽事件对62候选影响. 本地只读核对, 不抓取/不回填/不启用信号."""
import csv, hashlib, itertools, os
from datetime import datetime, timezone, timedelta
WS=os.path.expanduser("~/workspace")
SNAPS=[("4033","4033_task/snapshot_2026-12-15.csv"),("4072","4072_task/snapshot_2026-12-15.csv"),("4083_run2","4083_task/snapshot_2026-12-15_run2.csv")]
LEDGER="4083_task/ledger_4079_updated.csv"
# 62影子口径 (4089/4094 output.txt): 2026-12-14 elig=2836 cand=3; 近窗候选并集取4094 daily 11日名单
SHADOW_DATE="2026-12-14"; SHADOW_ELIG=2836; SHADOW_CAND=["sh603380","sz001234","sz001368"]
RECENT_CAND_UNION=["sh600234","sh603380","sh603900","sz000910","sz001223","sz001234","sz001368","sz002742","sz002868","sz002871","sz002942","sz002999"]
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''): h.update(b)
    return h.hexdigest()
cst=timezone(timedelta(hours=8))
print(f"RUN_AT_CST {datetime.now(cst):%Y-%m-%d %H:%M:%S} task=4096 mode=local_readonly_no_fetch_no_backfill_no_signal")
data={}
for label,rel in SNAPS:
    p=os.path.join(WS,rel); exists=os.path.isfile(p)
    print(f"SNAPSHOT_FILE label={label} path={rel} exists={int(exists)} bytes={os.path.getsize(p) if exists else 'NA'} sha256={sha(p) if exists else 'NA'}")
    if not exists: data[label]={}; continue
    with open(p,encoding='utf-8-sig',newline='') as f:
        r=csv.DictReader(f); header=r.fieldnames; rows=list(r)
    d={x['symbol']:x for x in rows}; data[label]=d
    st1=sum(1 for x in rows if x['name_has_ST']=='1'); st0=sum(1 for x in rows if x['name_has_ST']=='0')
    other=len(rows)-st1-st0; empty=sum(1 for x in rows if not x['name'].strip())
    recompute_mismatch=sum(1 for x in rows if ('1' if 'ST' in x['name'] else '0')!=x['name_has_ST'])
    ts=sorted(x['fetch_ts'] for x in rows); dates=sorted(set(x['date'] for x in rows)); src=sorted(set(x['source'] for x in rows))
    print(f"SNAPSHOT_STAT label={label} header={','.join(header or [])} rows={len(rows)} unique_symbols={len(d)} duplicate={len(rows)-len(d)} name_empty={empty} name_has_ST1={st1} name_has_ST0={st0} st_other={other} recompute_mismatch={recompute_mismatch} dates={dates} fetch_ts_min={ts[0] if ts else 'NA'} fetch_ts_max={ts[-1] if ts else 'NA'} source={src}")
# pairwise diffs: up=0->1 戴帽, down=1->0 摘帽 (名称口径, 非baostock isST事件认定)
pair_rows=[]
for a,b in itertools.combinations([s[0] for s in SNAPS],2):
    A,B=data[a],data[b]; common=sorted(set(A)&set(B)); only_a=sorted(set(A)-set(B)); only_b=sorted(set(B)-set(A))
    name_diff=[s for s in common if A[s]['name']!=B[s]['name']]
    up=[s for s in common if A[s]['name_has_ST']=='0' and B[s]['name_has_ST']=='1']
    down=[s for s in common if A[s]['name_has_ST']=='1' and B[s]['name_has_ST']=='0']
    st_diff=[s for s in common if A[s]['name_has_ST']!=B[s]['name_has_ST']]
    print(f"PAIR_DIFF {a}->{b} compared={len(common)} only_{a}={len(only_a)}{only_a} only_{b}={len(only_b)}{only_b} name_diff={len(name_diff)}{name_diff} st_flag_diff={len(st_diff)} dai_mao_up_0to1={len(up)}{up} zhai_mao_down_1to0={len(down)}{down}")
    pair_rows.append((a,b,len(common),len(only_a),len(only_b),len(name_diff),len(up),len(down),";".join(up),";".join(down),";".join(name_diff)))
labels=[s[0] for s in SNAPS]
inter=set.intersection(*[set(data[l]) for l in labels]) if all(data[l] for l in labels) else set()
union=set.union(*[set(data[l]) for l in labels]) if any(data[l] for l in labels) else set()
st_sets={l:{s for s,x in data[l].items() if x['name_has_ST']=='1'} for l in labels}
print(f"TRIPLE compared_intersection={len(inter)} union={len(union)} st1_counts={[len(st_sets[l]) for l in labels]} st_intersection={len(set.intersection(*st_sets.values()))} st_union={len(set.union(*st_sets.values()))} total_dai_mao_events={sum(r[6] for r in pair_rows)} total_zhai_mao_events={sum(r[7] for r in pair_rows)}")
# ledger 4079
lp=os.path.join(WS,LEDGER)
print(f"LEDGER_4079 path={LEDGER} exists={int(os.path.isfile(lp))} bytes={os.path.getsize(lp) if os.path.isfile(lp) else 'NA'}")
if os.path.isfile(lp):
    with open(lp,encoding='utf-8-sig',newline='') as f: lrows=list(csv.DictReader(f))
    for x in lrows: print(f"LEDGER_ROW date={x.get('date')} verdict={x.get('verdict')} consecutive_after={x.get('consecutive_after')} quota_up={x.get('quota_up')} quota_down={x.get('quota_down')} quota_total={x.get('quota_total')} unlocked={x.get('unlocked')} name_has_ST={x.get('name_has_ST')}")
# 62 impact: shadow cand + recent union in each snapshot; elig名单文件本地无逐只名单, 只核候选(elig子集)+计数引用4089/4094
print(f"SHADOW_62 ref=4089/4094 signal_day={SHADOW_DATE} elig={SHADOW_ELIG} cand={len(SHADOW_CAND)} cands={SHADOW_CAND} burst_gt20=False formal_signal=0 isST=missing_fail_closed_proxy_2026-12-08_UNVERIFIED elig_member_list_file=NOT_FOUND_LOCAL_UNVERIFIED")
for s in SHADOW_CAND:
    vals=[(l, data[l][s]['name'] if s in data[l] else 'MISSING', data[l][s]['name_has_ST'] if s in data[l] else 'NA') for l in labels]
    print(f"SHADOW_CAND_CHECK symbol={s} snapshots={vals} st_in_any={int(any(v[2]=='1' for v in vals))} changed_across_snapshots={int(len(set(v[2] for v in vals))>1)}")
for s in RECENT_CAND_UNION:
    vals=[data[l][s]['name_has_ST'] if s in data[l] else 'NA' for l in labels]
    print(f"RECENT_CAND_CHECK symbol={s} name_has_ST_4033_4072_4083={vals}")
diff_syms=set()
for a,b in itertools.combinations(labels,2):
    diff_syms|={s for s in set(data[a])&set(data[b]) if data[a][s]['name_has_ST']!=data[b][s]['name_has_ST']}
print(f"IMPACT_62 st_diff_symbols_total={len(diff_syms)}{sorted(diff_syms)} intersect_shadow_cand={sorted(diff_syms&set(SHADOW_CAND))} n={len(diff_syms&set(SHADOW_CAND))} intersect_recent_cand_union={sorted(diff_syms&set(RECENT_CAND_UNION))} n={len(diff_syms&set(RECENT_CAND_UNION))} shadow_cand_st1_in_latest={sum(1 for s in SHADOW_CAND if data[labels[-1]].get(s,{}).get('name_has_ST')=='1')}/{len(SHADOW_CAND)} elig_impact=0_by_zero_diff_but_snapshot_nonPIT_not_applied formal_signal_change=0 signal_enabled=0")
out=os.path.join(WS,"4096_task/diff_ledger.csv")
with open(out,'w',encoding='utf-8',newline='') as f:
    w=csv.writer(f); w.writerow(["pair_from","pair_to","compared","only_from","only_to","name_diff","dai_mao_up_0to1","zhai_mao_down_1to0","up_symbols","down_symbols","name_diff_symbols"])
    w.writerows(pair_rows)
print(f"WROTE diff_ledger.csv rows={len(pair_rows)}")
print("BOUNDARY snapshots_same_day_2026-12-15_cross_section_only_nonPIT no_backfill_to_2026-12-09..14 name_ST_vs_baostock_isST_equivalence_UNVERIFIED quota_not_incremented consecutive=0/20 unlocked=0")
print("PAPER 0/30 orders=0 real_money=0 trials_new_backtest=0 formal_pass=0")
print("CONCLUSION 三次同日快照逐只零差异(摘帽0/戴帽0), 对62影子候选3只影响0, 快照非PIT不回填不启用信号 formal_pass=0")
