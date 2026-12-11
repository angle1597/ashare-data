# 444: industry-map source audit + coverage-uplift plan + concentration recompute under existing coverage.
# Recomputes from 432 DIST counts / ARM terminals embedded below (cited, parsed values from
# research/helper/432_industry/output.txt sha=70965d07...), audits local mapping files if present.
# Does NOT fabricate Shenwan mapping; unverified sources marked UNVERIFIED. No pkl unpickling.
import csv, os, hashlib, math
H=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-45")
def audit(path):
    if not os.path.exists(path): print(f"AUDIT {path} MISSING"); return None
    b=open(path,'rb').read(); print(f"AUDIT {os.path.basename(path)} bytes={len(b)} sha256={hashlib.sha256(b).hexdigest()}")
    rows=list(csv.DictReader(open(path,encoding='utf-8-sig')))
    print(f"  rows={len(rows)} cols={list(rows[0]) if rows else []}")
    return rows
sw=audit(f"{H}/index_first_info_sw.csv")
if sw:
    tot=sum(int(r['成份个数']) for r in sw)
    print(f"  SW_L1 indices={len(sw)} sum_constituent_counts={tot} has_stock_code_col={'证券代码' in sw[0] or 'code' in sw[0]} constituent_mapping=ABSENT")
sina=audit(f"{H}/sina_industry_members.csv")
if sina:
    codes=[r['code'] for r in sina]; secs=set(r['sector_name'] for r in sina)
    print(f"  SINA rows={len(sina)} unique_codes={len(set(codes))} dup_rows={len(codes)-len(set(codes))} sectors={len(secs)}")
cn=audit(f"{H}/stock_industry_change_cninfo.csv")
if cn:
    print(f"  CNINFO unique_stocks={len(set(r['证券代码'] for r in cn))} standards={sorted(set(r['分类标准'] for r in cn))}")
    for r in cn: print(f"    {r['证券代码']} {r['分类标准']} code={r['行业编码']} date={r['变更日期']}")
meta=audit(os.path.expanduser("~/workspace/18w-work/data/meta.csv"))
if meta: print(f"  META has_industry_col={any('indust' in c.lower() or '行业' in c for c in meta[0])}")
pkl=os.path.expanduser("~/workspace/ashare-data/research/data/cache_bk_members.pkl")
print(f"AUDIT cache_bk_members.pkl exists={os.path.exists(pkl)} bytes={os.path.getsize(pkl) if os.path.exists(pkl) else 0} NOT_unpickled content_UNVERIFIED")
print("LOCAL_REPO ~/workspace/ashare-data/research: no Shenwan constituent csv found (find *indust*/*_sw*/*bk_member*: only bk_members.py + cache_bk_members.pkl)")

# --- 432 cited values (output.txt) ---
print("CITED432 coverage panel_mapped=2261/3446 (0.6561) W4 mapped=151/247 (0.6113) unmapped=96 (0.3887) unique_unmapped_stocks=92")
for tgt in (0.80,0.90,0.95,1.00):
    need=math.ceil(tgt*247)-151; needp=math.ceil(tgt*3446)-2261
    print(f"UPLIFT target={tgt:.0%} W4_need_more_signals={need} (of 96 unmapped) panel_need_more_stocks={needp}")
# DIST counts from 432 output (39 mapped industries), recompute concentration
dist=[16,16,11,9,9,7,7,6,5,4,4,4,4,4,4,4,3,3,3,3,3,2,2,2,2]+[1]*14
assert sum(dist)==151 and len(dist)==39, (sum(dist),len(dist))
hhi=sum((n/151)**2 for n in dist)
print(f"RECALC mapped_n=151 industries=39 HHI_mapped_renorm={hhi:.4f} eff_N={1/hhi:.2f} (432: 0.0500 / 19.98)")
for k in (1,3,5,10):
    print(f"RECALC top{k} share_mapped={sum(sorted(dist,reverse=True)[:k])/151:.4f} share_full={sum(sorted(dist,reverse=True)[:k])/247:.4f}")
lo=sum((n/247)**2 for n in dist); hi=lo+(96/247)**2
print(f"RECALC HHI_full_bounds=[{lo:.4f},{hi:.4f}] (432: [0.0187,0.1698]) width={hi-lo:.4f}")
# sensitivity: if uplift maps unmapped proportionally vs concentrated (illustrative bounds, not data)
print(f"RECALC if_unmapped_all_one_industry top1_share_full={96/247:.4f} >> current_top1={16/247:.4f} -> identity_of_largest_UNVERIFIED_until_mapped")
arms={("FULL_BASE",0.25):5.1597,("FULL_BASE",0.5):3.6568,("FULL_BASE",1.0):1.8316,
("FULL_EXCL_LARGEST",0.25):2.7257,("FULL_EXCL_LARGEST",0.5):1.9657,("FULL_EXCL_LARGEST",1.0):1.0196,
("FULL_EXCL_TIE2",0.5):2.1843,("FULL_EXCL_TOP3",0.5):1.2219,("MAPPED_BASE",0.5):2.9793,
("MAPPED_EXCL_LARGEST",0.5):1.8941,("UNMAPPED_ONLY",0.5):1.0595}
for c in (0.25,0.5,1.0):
    print(f"RECALC cost={c}% excl_largest_ratio={arms[('FULL_EXCL_LARGEST',c)]/arms[('FULL_BASE',c)]:.4f} base={arms[('FULL_BASE',c)]} excl={arms[('FULL_EXCL_LARGEST',c)]}")
print("RECALC net05_share largest(化工)=0.3798 signal_share_full=0.0648 ratio=5.86x (432 DIST)")
print("SOURCES verified_local: sina48_snapshot(2832 excl_xingu,nonPIT) | SW_L1_index_list_only(31,no_mapping) | cninfo_change_sample(1_stock,has_SW_code_S480301_for_000001_2021-07-30)")
print("SOURCES unverified_candidates: cninfo_per_stock_industry_change_full_pull(PIT_history_if_complete,UNVERIFIED_coverage/rate) | akshare_SW_component(UNVERIFIED) | tushare_index_member/stock_basic(UNVERIFIED,token) | baostock_query_stock_industry(CSRC_not_SW,UNVERIFIED) | SW_official_constituent_download(UNVERIFIED) | eastmoney_board_members(not_SW,UNVERIFIED)")
print("PLAN 1)cninfo逐股拉92只未映射+231信号股行业变更史,取申银万国标准行,按变更日期PIT对齐;验收:信号覆盖>=95%且每笔有生效日期<=入场日")
print("PLAN 2)若cninfo覆盖不足,再试akshare/申万官网当前成分补静态映射,标注非PIT+幸存者偏差,不与PIT混报")
print("PLAN 3)补齐后原样重跑432三件套(分布/HHI界收窄/剔最大终值),最大行业身份重定;覆盖<90%不下行业结论")
print("NOTE no Shenwan mapping fabricated; all candidate-source availability UNVERIFIED until pulled; paper only")
