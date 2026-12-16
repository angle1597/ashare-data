#!/usr/bin/env python3
"""5666: 632补数快照前置清单——5661 E01/E10双闸的现有16643行快照/hash/回滚清单核对.
纯本地只读: 实核本地 ann_202612.parquet 行数/hash/字段/日期覆盖, 列快照与回滚清单(只清单).
不执行回填、不dispatch、不联网、不写源表、不推仓库. formal_pass=0."""
import datetime as dt, hashlib, os, sys
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
WS = os.path.expanduser("~/workspace")
RAW = f"{WS}/.crawl-tmp/run/ann/data/ann_202612.parquet"
NOV = f"{WS}/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/data_raw/ann_raw_202611.parquet"
COMMON = f"{WS}/ashare-data/crawl/common.py"
EXPECT_COLS = ['art_code','code','name','title','type_name','type_code',
               'notice_date','display_time','ei_time','source']

def sha_full(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

src = [RAW, NOV, COMMON]
before = {p: sha_full(p) for p in src}
print("== source files ==")
for p in src:
    st = os.stat(p)
    print(f"{p} bytes={st.st_size} mtime={dt.datetime.fromtimestamp(st.st_mtime).isoformat(timespec='seconds')} sha256={before[p]}")

import pandas as pd
df = pd.read_parquet(RAW)
nov = pd.read_parquet(NOV)
checks = []
def chk(cid, ok, desc):
    checks.append((cid, bool(ok), desc)); print(f"{cid} {'OK ' if ok else 'GAP'} {desc}")

# --- 文件/行数/schema ---
chk("S01", len(df) == 16643, f"本地ann_202612行数={len(df)} (期望16643, 沿5643/5655/5661)")
chk("S02", list(df.columns) == EXPECT_COLS, f"schema 10列列名/顺序={list(df.columns)}")
chk("S03", list(df.columns) == list(nov.columns),
    f"与11月raw schema全等={list(df.columns)==list(nov.columns)} (nov_rows={len(nov)})")
print("dtypes:", {c: str(df[c].dtype) for c in df.columns})
print("nulls:", {c: int(df[c].isna().sum()) for c in df.columns})
print("empty_str:", {c: int((df[c].astype(str) == '').sum()) for c in df.columns})
for s in ('em', 'cninfo'):
    sub = df[df.source == s]
    print(f"source={s} n={len(sub)} ei_time_null={int(sub.ei_time.isna().sum())} "
          f"type_name_empty={int((sub.type_name.astype(str)=='').sum())} "
          f"type_code_empty={int((sub.type_code.astype(str)=='').sum())}")
other_null = int(df.drop(columns=['ei_time']).isna().sum().sum())
chk("S04", other_null == 0 and int(df.ei_time.isna().sum()) == int((df.source == 'cninfo').sum()),
    f"除ei_time外空值={other_null}; ei_time空={int(df.ei_time.isna().sum())}=cninfo行数(双源字段不对称, 快照对账须按此口径, 非数据丢失)")

# --- 去重键/键集hash(E06/E10对账锚) ---
dup = int(df.duplicated(['art_code', 'code']).sum())
chk("S05", dup == 0, f"去重键[art_code,code]重复={dup}")
print(f"unique_art_code={df.art_code.nunique()} unique_code={df.code.nunique()} "
      f"unique_pairs={df.drop_duplicates(['art_code','code']).shape[0]}")
keys = sorted((df.art_code.astype(str) + '|' + df.code.astype(str)).tolist())
keyset_hash = hashlib.sha256('\n'.join(keys).encode()).hexdigest()
print(f"keyset_sha256(sorted art_code|code, LF-joined)={keyset_hash}")
# 全行内容hash: 按键排序后逐行字段拼接, 供回滚后逐字对账(不依赖parquet字节)
sdf = df.sort_values(['art_code', 'code']).reset_index(drop=True)
row_hash = hashlib.sha256()
for row in sdf.itertuples(index=False):
    row_hash.update(('\x1f'.join('' if v is None else str(v) for v in row) + '\n').encode())
print(f"rowcontent_sha256(key-sorted, US-joined fields)={row_hash.hexdigest()}")
chk("S06", len(keys) == 16643, "键集hash覆盖全部16643键(E06旧键集⊆新键集的对账锚已可算)")

# --- 日期覆盖/双源(E01快照逐日基准 + E08对账基准) ---
nd = df.notice_date.astype(str).str[:10]
print(f"notice_date min={nd.min()} max={nd.max()} distinct_days={nd.nunique()}")
chk("S07", nd.min() == '2026-12-07' and nd.max() == '2026-12-17',
    "notice_date覆盖2026-12-07~12-17 (12-01~06为0行缺口, 沿5655/5661)")
chk("S08", int((~nd.str.startswith('2026-12')).sum()) == 0,
    f"2026-12外notice_date行数={int((~nd.str.startswith('2026-12')).sum())}")
g = df.assign(d=nd).groupby(['d', 'source']).size().unstack(fill_value=0)
tot = 0
for d in [f"2026-12-{i:02d}" for i in range(1, 18)]:
    wd = dt.date.fromisoformat(d).weekday()
    em = int(g.loc[d].get('em', 0)) if d in g.index else 0
    cn = int(g.loc[d].get('cninfo', 0)) if d in g.index else 0
    tot += em + cn
    print(f"DAY {d} wd={wd} em={em} cninfo={cn} total={em+cn}")
print(f"daily_sum={tot} source_totals={df.source.value_counts().to_dict()}")
chk("S09", tot == 16643, "逐日(12-01~17, 含0行日)合计=16643, 与总行数闭合")
chk("S10", set(df.source.unique()) == {'em', 'cninfo'},
    f"source取值={sorted(df.source.unique())} em={int((df.source=='em').sum())} cninfo={int((df.source=='cninfo').sum())}")
# 主板前缀(ann.py过滤口径)分布, 快照清单字段
pref = df.code.astype(str).str[:3]
main = pref.isin(['600','601','603','605','000','001','002','003'])
print(f"mainboard_prefix_rows={int(main.sum())} non_mainboard_rows={int((~main).sum())} "
      f"prefix_top={pref.value_counts().head(8).to_dict()}")
chk("S11", int((~main).sum()) == 0, "全部行code为主板前缀(600/601/603/605/000/001/002/003)")

# --- common.py 回滚相关实核(只读源码) ---
com = open(COMMON, encoding="utf-8").read()
chk("R01", 'gh("release", "download", tag, "-p", name, "-D", DATA, "--clobber")' in com
    and "def gh(*args, check=False)" in com,
    "fetch_asset下载旧资产不查返回码(check=False): 下载失败->old=None->只写新行(5661最高风险, 本项复核)")
chk("R02", 'gh("release", "upload", tag, *files[i:i + 20], "--clobber")' in com,
    "publish为release upload --clobber无版本: 线上资产被覆盖后无历史版可回滚, 只能靠E01快照恢复")
chk("R03", 'print(f"{name}: {len(df)} rows"' in com,
    "upsert日志打印'{name}: {len} rows' —— E10闸的日志判读锚(最终行数<16643即疑clobber覆盖)")
chk("R04", "if not ON_GH" in com and "local run, skip publish" in com,
    "本地跑不publish: 本地16643副本≠线上Release资产已证一致(线上现状未核实, E01须以线上下载为准)")

print("== E01 snapshot checklist (list only, NOT executed) ==")
snap = [
 "E01-1 dispatch前从Release ann下载ann_202612.parquet到独立留档路径(不覆盖.crawl-tmp本地副本), 记下载时刻/字节数/文件sha256",
 "E01-2 对下载件重算: 行数/10列schema/逐日x双源表/去重键重复/keyset_sha256/rowcontent_sha256(算法同本run.py)",
 "E01-3 与本项本地基准对账: 行数16643/逐日表/keyset hash; 不一致则以线上为准更新E06/E08/E10基准并记录差异, 不一致未解释不dispatch",
 "E01-4 快照件只读留档(改名带日期后缀+校验hash可复算), 确认可读(parquet可打开)后才允许dispatch; 无快照不dispatch",
 "E01-5 同时留档ann_202611.parquet行数/hash(防em跨月溢出改写11月, 5661 E09); 本项未核线上11月, 未核实",
 "E01-6 记录dispatch inputs(start=2026-12-01/end=2026-12-07/date=''/force='0')与执行窗无并发(E11), 供回滚时定位",
]
for s in snap: print(s)
print("== E10 gate + rollback checklist (list only, NOT executed) ==")
roll = [
 "E10-1 dispatch后先看upsert日志'ann_202612.parquet: N rows': N>=16643(或E01线上基准)才继续E02-E09验收; N<基准即判疑clobber覆盖, 立停",
 "E10-2 N<基准或E06旧键集非子集/E08逐日减少: 立即停后续步骤(classify/搬运), 不在被覆盖资产上叠加操作",
 "RB-1 回滚源=E01快照件(唯一); 回滚动作=将快照件以同名ann_202612.parquet重新upload --clobber到Release ann(须另行批准后执行, 本项不执行)",
 "RB-2 回滚后复验: 重新下载线上资产, 行数/逐日/keyset_sha256/rowcontent_sha256与E01快照逐项全等才算恢复成功",
 "RB-3 若11月资产亦被改写(E09触发): 同法用E01-5的11月快照恢复并复验; 无11月快照则该月恢复未核实/不可证",
 "RB-4 回滚只恢复raw资产, 不动classified/纸面账本; 632 HOLD 0/30不变, 回滚事件与日志fail:/retry:行一并记录",
 "RB-5 回滚后禁止直接重试dispatch: 先查fetch_asset下载失败原因(日志/权限/资产名), 原因未明不重跑(防二次覆盖)",
]
for s in roll: print(s)
print(f"checks_total={len(checks)} checks_gap={[c for c,ok,_ in checks if not ok]} "
      f"snapshot_items={len(snap)} rollback_items={len(roll)}")
print("== source hashes after ==")
for p in src: print(p, sha_full(p)[:16], "unchanged=", sha_full(p) == before[p])
print("formal_pass=0")
