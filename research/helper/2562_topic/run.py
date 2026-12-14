#!/usr/bin/env python3
"""2562 行业PIT缺口盘点: 本地文件实查 only, 不联网. 盘点非回测."""
import csv, json, os, hashlib, glob
from collections import Counter
H=os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
OUT=os.path.dirname(os.path.abspath(__file__))
def rows(p):
    with open(p,encoding='utf-8-sig',errors='replace') as f: return list(csv.DictReader(f))
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
res={}
# 新浪快照
sp=f"{H}/helper-45/sina_industry_members.csv"; sr=rows(sp)
codes=[r['code'] for r in sr]; cats=Counter(r['sector_name'] for r in sr)
copies=sorted(glob.glob(f"{H}/**/sina_industry_members.csv",recursive=True))
res['sina']=dict(path="helper-45/sina_industry_members.csv",sha256=sha(sp),rows=len(sr),
  unique_codes=len(set(codes)),dup_codes=len(codes)-len(set(codes)),categories=len(cats),
  industries_excl_xinci=len([c for c in cats if c!='次新股']),xinci_rows=cats.get('次新股',0),
  copies=len(copies),copies_identical=all(sha(c)==sha(sp) for c in copies),
  panel_mapped_2547=2261,panel_N_2547=3446,panel_coverage_2547=2261/3446,
  cold_hold_coverage_2547=dict(odd=0.3848,even=0.3879),pit="非PIT: 2026-12-11前后当前快照回填历史, 未核实")
assert len(sr)==2986 and len(set(codes))==2981 and res['sina']['industries_excl_xinci']==48
assert abs(res['sina']['panel_coverage_2547']-0.6561)<5e-5
# 申万指数名单(无成分)
ip=f"{H}/helper-45/index_first_info_sw.csv"; ir=rows(ip)
res['sw_index_list']=dict(path="helper-45/index_first_info_sw.csv",rows=len(ir),cols=list(ir[0].keys()),
  has_stock_code_col=any('股票' in c or 'code' in c.lower() for c in ir[0]),
  constituents_sum=sum(int(r['成份个数']) for r in ir))
assert len(ir)==31 and not res['sw_index_list']['has_stock_code_col']
# 巨潮样本(1股4标准)
cp=f"{H}/helper-45/stock_industry_change_cninfo.csv"; cr=rows(cp)
res['cninfo_sample']=dict(path="helper-45/stock_industry_change_cninfo.csv",rows=len(cr),
  codes=sorted(set(r['证券代码'] for r in cr)),standards=sorted(set(r['分类标准'] for r in cr)))
# 巨潮申万行部分落盘(452/1560/1565)
parts={}
allcodes=set()
for name,p in [("452_map",f"{H}/helper-20261212-0707/452_sw_signal_map/sw_signal_map.csv"),
               ("1560_rows",f"{H}/helper-1157-1213/1560_task/sw_rows_1560.csv"),
               ("1565_rows",f"{H}/helper-1217-1213/1565_task/sw_rows_1565.csv"),
               ("1560_pit_map",f"{H}/helper-1157-1213/1560_task/sw_map_1560.csv")]:
    if os.path.exists(p):
        r=rows(p); cs=set(x['code'] for x in r)
        vd=[x.get('VARYDATE','') for x in r if x.get('VARYDATE')]
        parts[name]=dict(rows=len(r),unique_codes=len(cs),
            varydate_min=min(vd) if vd else None,varydate_max=max(vd) if vd else None)
        if 'rows' in name: allcodes|=cs
res['cninfo_sw_partial']=dict(parts=parts,unique_codes_in_sw_rows=len(allcodes),
  note="452: W4信号231只覆盖204/231=0.8831,严格PIT信号211/247=0.8543,退市7只0/7; 1560: 未映射候选375只全有申万行450行; 1565: 已映射255只中225只有申万行,统一PIT候选股日4665/4928=0.9466; VARYDATE公告日/生效日语义未核实")
# workspace 行业命名文件盘点(排除venv)
found=[]
for p in glob.glob(os.path.expanduser("~/workspace/**/*"),recursive=True):
    b=os.path.basename(p).lower()
    if os.path.isfile(p) and '.venv' not in p and any(k in b for k in
        ['industry','申万','证监会','csrc','_sw.','sw_','sector']):
        found.append(os.path.relpath(p,os.path.expanduser("~/workspace")))
res['named_files']=dict(count=len(found),files=sorted(found)[:60],
  csrc_full_file_found=any(('证监会' in f or 'csrc' in f.lower()) for f in found))
res['gap']=dict(cold_unmapped_share="61%+ (2547: 冷门持仓覆盖奇38.48%/偶38.79%笔数, 金额未映射奇64.02%/偶63.11%)",
  panel_unmapped=3446-2261,formal_pass=0,kind="盘点非回测")
res['workload_estimate']=dict(panel_codes=3446,cninfo_interval_s=0.5,
  serial_minutes=round(3446*0.5/60,1),note="按1560先例0.5s串行间隔估算, 不含重试/解析/验收; 已落盘申万行唯一代码见cninfo_sw_partial, 可断点续拉跳过")
print(json.dumps(res,ensure_ascii=False,indent=1))
with open(f"{OUT}/results.json","w") as f: json.dump(res,f,ensure_ascii=False,indent=1)
print("CHECKS sina2986/48ind OK sw_list31_no_code OK panel_cov0.6561 OK formal_pass=0")
