#!/usr/bin/env python3
"""5661: 632 raw补数第一步验收——5655五步之回填12-01~07的workflow/脚本输入与验收标准核对.
纯本地只读解析 ann.py/common.py/backfill-ann.yml/crawl-ann.yml + 本地12月raw量级,
不执行回填、不dispatch workflow、不联网、不写源表. formal_pass=0."""
import datetime as dt, hashlib, os, re, sys
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
WS = os.path.expanduser("~/workspace")
ANN_PY = f"{WS}/ashare-data/crawl/ann.py"
COMMON = f"{WS}/ashare-data/crawl/common.py"
BF = f"{WS}/ashare-data/.github/workflows/backfill-ann.yml"
CR = f"{WS}/ashare-data/.github/workflows/crawl-ann.yml"
DEC_RAW = f"{WS}/.crawl-tmp/run/ann/data/ann_202612.parquet"

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()[:16]

src = [ANN_PY, COMMON, BF, CR, DEC_RAW]
before = {p: sha(p) for p in src}
print("== source hashes before =="); [print(p, v) for p, v in before.items()]
ann, com, bf, cr = (open(p, encoding="utf-8").read() for p in src[:4])

checks = []
def chk(cid, ok, desc):
    checks.append((cid, bool(ok), desc)); print(f"{cid} {'OK ' if ok else 'GAP'} {desc}")

# --- ann.py 接口 ---
chk("A01", 'os.environ.get("START")' in ann and 'fromisoformat(os.environ["START"])' in ann,
    "ann.py: START env非空才进回填分支, fromisoformat解析(须YYYY-MM-DD)")
chk("A02", 'os.environ.get("END") or str(today_cn())' in ann,
    "ann.py: END缺省=today_cn() —— 只填start会一路回填到今天(风险)")
chk("A03", "exit_if_not_trading(d)" in ann and ann.index("exit_if_not_trading") > ann.index("else:"),
    "ann.py: 交易日检查只在日常分支; 回填分支逐自然日迭代(含周末), 不跳过")
chk("A04", "while day <= e" in ann and "timedelta(days=1)" in ann,
    "ann.py: 回填区间[s,e]两端闭合逐日fetch")
chk("A05", 'notice_date=(a.get("notice_date") or "")[:10]' in ann,
    "ann.py em: notice_date取API返回值(非强制=查询日), 分月按notice_date")
chk("A06", "notice_date=str(day)" in ann and 'seDate=f"{day}~{day}"' in ann,
    "ann.py cninfo: seDate=day~day且notice_date强制=查询日")
chk("A07", 'upsert(TAG, f"ann_{ym}.parquet", g, ["art_code", "code"])' in ann and 'TAG = "ann"' in ann,
    "ann.py: 按notice_date年月分组upsert到Release ann的ann_YYYYMM.parquet, 去重键[art_code,code]")
chk("A08", "groupby(df.notice_date.str[:7]" in ann,
    "ann.py: 分组键=notice_date前7位 —— em跨月notice_date会生成相邻月文件并改写该月资产(风险)")
chk("A09", 'raise SystemExit("no rows")' in ann,
    "ann.py: 全窗0行才退出不发布; 单日/单源0行无校验")
chk("A10", "except Exception as e: print(fn.__name__, \"fail:\", e" in ann,
    "ann.py fetch: 单源失败只打印fail后继续另一源, 仍发布部分数据且退出码0(风险)")
chk("A11", "403" not in ann + com and "429" not in ann + com and "status_code" not in ann,
    "403/429: ann.py/common.py均无状态码检查/立停逻辑, retry通用重试4次(2/4/6s)后被fetch吞掉(缺口)")
chk("A12", "def retry(fn, n=4, wait=2)" in com, "common.retry: n=4, wait=2*(k+1)s, 不分错误类型")
chk("A13", 'drop_duplicates(keys, keep="last")' in com and "pd.concat([old, df]" in com,
    "common.upsert: 旧+新concat后按[art_code,code]去重keep=last(新覆盖旧, 旧行不因本次缺失被删)")
chk("A14", 'gh("release", "download", tag, "-p", name, "-D", DATA, "--clobber")' in com
    and "check=False" in com,
    "common.fetch_asset: 仅ON_GH下载旧资产且不查返回码 —— 下载失败则old=None, 发布时--clobber以部分数据覆盖16643行(最高风险)")
chk("A15", '"--clobber"' in com and "if not ON_GH" in com,
    "common.publish: 仅GitHub Actions上传Release(--clobber无版本); 本地跑只写data/不发布")
chk("A16", "classify" not in ann and "classify" not in bf and "classify" not in cr,
    "ann.py/backfill-ann/crawl-ann均不含classify(无自动接线, 沿5655)")

# --- backfill-ann.yml ---
chk("B01", "inputs:" in bf and "years:" in bf and "start" not in bf.split("inputs:")[1].split("permissions")[0],
    "backfill-ann inputs只有years(JSON列表, 默认[2021..2026], 无required标记), 无start/end窄窗输入")
chk("B02", 'START: "${{ matrix.y }}-01-01", END: "${{ matrix.y }}-12-31"' in bf,
    "backfill-ann: START/END由年份矩阵硬编码整年 —— 无法只回填12-01~07; years=[2026]即整年重抓(含未来日)")
chk("B03", "concurrency" not in bf and "contents: write" in bf and "timeout-minutes: 340" in bf,
    "backfill-ann: permissions contents:write, timeout340, 无concurrency组(可与crawl-ann并发竞态同一资产)")
chk("B04", "pip install -q requests pandas pyarrow" in bf and "eltdx" not in bf,
    "backfill-ann依赖requests/pandas/pyarrow; 回填分支不调is_trading, 无eltdx/baostock亦可跑")

# --- crawl-ann.yml ---
for inp in ("date", "force", "start", "end"):
    chk(f"C-{inp}", re.search(rf"^\s+{inp}: \{{description:", cr, re.M) is not None,
        f"crawl-ann input {inp} 存在(默认空/0, 无required标记)")
chk("C05", 'START: "${{ inputs.start }}", END: "${{ inputs.end }}"' in cr
    and 'DATE: "${{ inputs.date }}", FORCE: "${{ inputs.force }}"' in cr,
    "crawl-ann: date/force/start/end四inputs全透传env DATE/FORCE/START/END, 与ann.py接口对齐")
chk("C06", "concurrency: {group: crawl-ann, cancel-in-progress: false}" in cr
    and "contents: write" in cr and "timeout-minutes: 120" in cr,
    "crawl-ann: concurrency组crawl-ann(不取消在跑), contents:write, timeout120")
chk("C07", 'cron: "0 11 * * 1-5"' in cr,
    "crawl-ann schedule: UTC11:00周一至五=北京19:00日常跑(inputs为空走日常分支); 手工dispatch填start/end即窄窗回填")
chk("C08", "eltdx baostock" in cr, "crawl-ann依赖含eltdx/baostock(日常分支交易日判断用, 回填分支不用)")

# --- 本地12月raw量级(验收下限依据) ---
import pandas as pd
dec = pd.read_parquet(DEC_RAW)
print(f"dec_raw rows={len(dec)} cols={list(dec.columns)} dup_keys={int(dec.duplicated(['art_code','code']).sum())}")
g = dec.groupby(["notice_date", "source"]).size().unstack(fill_value=0)
full, mon, sun = [], [], []
for d, row in g.iterrows():
    wd = dt.date.fromisoformat(str(d)[:10]).weekday()  # Mon=0
    tot = int(row.sum()); print(f"DAY {d} wd={wd} em={int(row.get('em',0))} cninfo={int(row.get('cninfo',0))} total={tot}")
    if str(d)[:10] <= "2026-12-16":  # 12-17当日未完(250行,5655), 不入量级基准
        (mon if wd == 0 else sun if wd == 6 else full).append(tot)
print(f"adjacent_full_days(Tue-Sat) min={min(full)} max={max(full)} n={len(full)} monday={mon} sunday={sun}")
for d in [f"2026-12-0{i}" for i in range(1, 8)]:
    print(f"TARGET {d} wd={dt.date.fromisoformat(d).weekday()} current_rows={int((dec.notice_date.astype(str).str[:10]==d).sum())}")
chk("D01", len(dec) == 16643 and int(dec.duplicated(["art_code", "code"]).sum()) == 0,
    "本地ann_202612现状16643行/10列/去重键重复0(与5655一致; Release线上现状未核实)")
chk("D02", min(full) >= 1756 and max(mon) <= 189 and max(sun) <= 1,
    "相邻量级: 周二~周六1756~3319/日, 周一106~189, 周日0~1 —— 验收下限须按星期分档, 不能一刀切>0")

print("== exact backfill input (not executed) ==")
print("vehicle=crawl-ann.yml workflow_dispatch (NOT backfill-ann.yml)")
print("inputs: start=2026-12-01 end=2026-12-07 date='' force='0'  -> env START=2026-12-01 END=2026-12-07")
print("== acceptance criteria count ==")
crit = [
 "E01 执行前快照Release ann_202612(行数/逐日/双源/schema/键集hash), 无快照不dispatch",
 "E02 日志7天逐日fetch计数齐全且无'fail:'/'retry:'行(有则停并记录, 不判过)",
 "E03 notice_date逐日: 12-01~05(周二~周六)各>=1000行(相邻全量日min1756留余量)",
 "E04 12-06(周日)允许0~数行(相邻周日=1), 不以>0判; 12-07(周一)最终>=106且量级与周一106~189可比",
 "E05 双源齐全: 12-01~05每日em与cninfo均>0且量级接近(相邻日双源差<2%); 单源缺失=不过",
 "E06 总行数>=16643且旧键集为新键集子集(零丢失); 去重键[art_code,code]重复=0",
 "E07 schema与现10列全等(列名/顺序); notice_date无空/无2026-12外日期(有则逐条说明)",
 "E08 12-08~17逐日行数与快照一致(em跨日notice_date溢出致增须逐条对账, 减少=不过)",
 "E09 发布日志只出现ann_202612.parquet; 出现ann_202611等相邻月=停下核对em跨月溢出",
 "E10 upsert日志行数=下载后最终行数且>=16643(小于即下载合并失败被clobber, 立即用快照恢复)",
 "E11 执行窗避开北京19:00日常crawl-ann与backfill-ann并发(后者无concurrency组)",
 "E12 本步只验收raw; classify/续日历/632纸面append不在本步, HOLD不因本步解除",
]
for c in crit: print(c)
print(f"checks_total={len(checks)} checks_gap={[c for c,ok,_ in checks if not ok]} acceptance_items={len(crit)}")
print("== source hashes after ==")
for p in src: print(p, sha(p), "unchanged=", sha(p) == before[p])
print("formal_pass=0")
