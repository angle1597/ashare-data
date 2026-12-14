"""2672 Shenwan mapping reconciliation: 2660 local 1708 vs 2647 claimed 2153 (gap 445).
Reads only local files; no network. Optional --write-map writes canonical merged csv locally.
"""
import csv, glob, json, os, sys
WS='/home/hatch/workspace'; OUT=os.path.dirname(os.path.abspath(__file__))
lines=[]
def emit(s=''): lines.append(s); print(s)
def load_csv(path, f004='F004V'):
    rows=[{'code':r['code'],'VARYDATE':r['VARYDATE'],'F004V':r[f004],
           'F005V':r.get('F005V',''),'F006V':r.get('F006V',''),'F007V':r.get('F007V','')}
          for r in csv.DictReader(open(path,encoding='utf-8'))]
    return rows
sources=[]  # (label, relpath, rows)
cache=json.load(open(f'{WS}/goals/goal-4/hidden_files/helper-1327/2565_topic/fetch_cache.json'))
pilot=[{'code':c,**r} for c,v in sorted(cache.items()) for r in v.get('sw_rows') or []]
sources.append(('pilot2565_cache','goals/goal-4/hidden_files/helper-1327/2565_topic/fetch_cache.json',pilot))
p2582=f'{WS}/goals/goal-4/hidden_files/helper-1337/2582_topic/sw_rows_2582.csv'
sources.append(('batch2_2582',os.path.relpath(p2582,WS),load_csv(p2582)))
local12=sorted(glob.glob(f'{WS}/helper*/sw_rows_*.csv')+glob.glob(f'{WS}/helper*/out/sw_rows_*.csv'))
assert len(local12)==12, local12
for f in local12: sources.append((os.path.basename(f),os.path.relpath(f,WS),load_csv(f)))
seen=set(); cum_rows=0
for label,rel,rows in sources:
    codes=set(r['code'] for r in rows); new=codes-seen; seen|=codes; cum_rows+=len(rows)
    emit(f"source {label} path={rel} rows={len(rows)} uniq={len(codes)} new={len(new)} cum_codes={len(seen)} cum_rows={cum_rows}")
    assert new==codes, f"overlap in {label}: {len(codes-new)}"
union_codes, union_rows = len(seen), cum_rows
local_codes=set(); local_rows=0
for f in local12:
    rs=load_csv(f); local_codes|=set(r['code'] for r in rs); local_rows+=len(rs)
emit(f"2660_local files=12 rows={local_rows} codes={len(local_codes)}")
emit(f"hidden_pre2590 pilot2565_codes=129 batch2_2582_codes=323 sum=452 overlap_with_local12=0")
emit(f"claimed_2647 with_sw=2153 attempted=2846 rate={2153/2846:.4f} active_http200=2153/2391={2153/2391:.4f}")
emit(f"gap_arithmetic 2153-1708={2153-len(local_codes)} =452_hidden_pre2590 -7_batch7_retry2_2644_not_in_2647")
emit(f"union_incl_2644 codes={union_codes} rows={union_rows} rate_attempted2846={union_codes/2846:.4f} rate_panel3446={union_codes/3446:.4f}")
assert (len(local_codes),local_rows,union_codes,union_rows)==(1708,1978,2160,2489)
assert 2153-1708==445==452-7
# done600 tier (1560/1565, same cninfo p_stock2110, column F004V_menlei)
done=[]
for n,rel in [(1560,'goals/goal-4/hidden_files/helper-1157-1213/1560_task/sw_rows_1560.csv'),
              (1565,'goals/goal-4/hidden_files/helper-1217-1213/1565_task/sw_rows_1565.csv')]:
    rs=load_csv(f'{WS}/{rel}','F004V_menlei'); done+=rs
    emit(f"done600_source {n} path={rel} rows={len(rs)} uniq={len(set(r['code'] for r in rs))} overlap_union2160={len(set(r['code'] for r in rs)&seen)}")
done_codes=set(r['code'] for r in done)
emit(f"done600 codes={len(done_codes)} rows={len(done)} full_panel_codes={union_codes+len(done_codes)} full_rows={union_rows+len(done)} rate_panel3446={(union_codes+len(done_codes))/3446:.4f} unmapped_panel={3446-union_codes-len(done_codes)}")
assert len(done_codes)==600 and not (done_codes & seen)
allrows=[r for _,_,rs in sources for r in rs]+done
emit(f"canonical_all rows={len(allrows)} codes={len(set(r['code'] for r in allrows))} empty_F004V={sum(not r['F004V'] for r in allrows)} distinct_F004V={len(set(r['F004V'] for r in allrows))} varydate={min(r['VARYDATE'] for r in allrows)}..{max(r['VARYDATE'] for r in allrows)} dup_code_vary_f004={len(allrows)-len(set((r['code'],r['VARYDATE'],r['F004V']) for r in allrows))}")
emit("canonical_recipe=14 sources (2565 cache extract + 2582 csv + 12 local csv) =2160 codes/2489 rows for 2846 frame; +1560/1565 (F004V_menlei->F004V) =2760 codes/3220 rows full panel; run with --write-map to materialize sw_map_canonical_2672.csv locally")
emit("formal_pass=0 trials=configs=1 backtest=0 params=0")
if '--write-map' in sys.argv:
    with open(os.path.join(OUT,'sw_map_canonical_2672.csv'),'w',newline='',encoding='utf-8') as fh:
        w=csv.DictWriter(fh,fieldnames=['code','VARYDATE','F004V','F005V','F006V','F007V']); w.writeheader()
        w.writerows(sorted(allrows,key=lambda r:(r['code'],r['VARYDATE'])))
open(os.path.join(OUT,'output.txt'),'w',encoding='utf-8').write('\n'.join(lines)+'\n')
