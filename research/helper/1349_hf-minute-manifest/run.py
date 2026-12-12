#!/usr/bin/env python3
"""1349 HF分钟试点第一步清单: 按1346实用口径生成信号股日拉取清单 + 核实HF文件组织/清单接口.

只做清单与公开元数据, 不下载数据本体:
- 信号口径同1346 (冻结引擎helper981, 0新参数): W4事件[en-1,en,en+1] U 冷门门开候选[入场,入场+10],
  HF窗入场2021-01-04..2026-08-07; 2026-08-08后359股日缺口不在清单内(HF无源, 见1346).
- 交付 manifest_stockdays.csv (股日级, 去重) + manifest_stocks.csv (票级, HF按票一文件时的实际拉取单).
- HF核实: 数据集 vessel888/china-a-share-1min-ohlcv (TODO第3项/hf_backfill.py本地已用路径
  data/stock_1m/{SH,SZ}/{code}.parquet). 本脚本只发3个公开元数据请求:
  GET /api/datasets/<repo> 与 GET /api/datasets/<repo>/tree/main/data/stock_1m/{SH,SZ}
  (文件树含每文件size, 不取文件本体); 403/429立即停并记录, 不重试不绕; 联网失败写未核实, 清单照常交付.
  环境变量 HF_META=0 可跳过联网(离线复跑清单部分).
"""
import csv, importlib.util, json, os, sys, urllib.error, urllib.request, warnings
from collections import defaultdict
warnings.filterwarnings('ignore')
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = "vessel888/china-a-share-1min-ohlcv"
spec = importlib.util.spec_from_file_location('h981', os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
p = h.Panel(os.path.expanduser('~/workspace/helper942/cache_full5_v3_ext.npz'),
            os.path.expanduser('~/workspace/helper942/bs_aligned_v3_ext.npz'))
A = p.di['2021-01-04']; HF = p.di['2026-08-07']
print(f"WINDOW hf_entry={p.days[A]}..{p.days[HF]} hf_days={HF-A+1} panel={p.days[0]}..{p.days[-1]} main={int(p.main.sum())}")
print(f"SYMS_SAMPLE {p.syms[:3]}")

def code_of(i):
    return p.syms[i][-6:]

def ex_of(code):
    return "SH" if code.startswith("6") else "SZ"

# ---- 信号股日 (同1346) ----
by = h.w4_events(p, A, HF + 1)
w4_ev = [(en, i) for en, lst in by.items() for i, op, x in lst]
cold_gate = []
for s in range(A - 1, HF):
    if p.above[s]:
        cold_gate += [(s + 1, int(i)) for i in np.where(p.maskA[s])[0]]
print(f"SIGNALS w4_events={len(w4_ev)} w4_syms={len({i for _,i in w4_ev})} "
      f"cold_gate_cand={len(cold_gate)} cold_syms={len({i for _,i in cold_gate})}")

rows = {}  # (day_idx, sym_idx) -> {sources:set, roles:set}
def add(d, i, src, role):
    if A <= d <= HF:
        r = rows.setdefault((d, i), {"sources": set(), "roles": set()})
        r["sources"].add(src); r["roles"].add(role)

for en, i in w4_ev:
    add(en - 1, i, "W4", "w4_pre"); add(en, i, "W4", "w4_entry"); add(en + 1, i, "W4", "w4_next")
for t, i in cold_gate:
    add(t, i, "COLD", "cold_entry"); add(t + 10, i, "COLD", "cold_exit10")

keys = sorted(rows)
syms = sorted({i for _, i in keys})
print(f"MANIFEST stockdays={len(keys)} syms={len(syms)} "
      f"w4_only_sd={sum(1 for k in keys if rows[k]['sources']=={'W4'})} "
      f"cold_only_sd={sum(1 for k in keys if rows[k]['sources']=={'COLD'})} "
      f"both_sd={sum(1 for k in keys if rows[k]['sources']=={'W4','COLD'})}")
# 与1346交叉核对 (实用11077股日/929只/入场日并集5801)
narrow = {(en, i) for en, i in w4_ev} | {(t, i) for t, i in cold_gate}
print(f"CHECK1346 practical_sd={len(keys)} expect=11077 syms={len(syms)} expect=929 "
      f"narrow_sd={len(narrow)} expect=5801 match={len(keys)==11077 and len(syms)==929 and len(narrow)==5801}")

sd_path = os.path.join(HERE, "manifest_stockdays.csv")
with open(sd_path, "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["date", "code", "exchange", "sources", "roles", "hf_path"])
    for d, i in keys:
        c = code_of(i); ex = ex_of(c)
        w.writerow([p.days[d], c, ex, "+".join(sorted(rows[(d, i)]["sources"])),
                    "+".join(sorted(rows[(d, i)]["roles"])), f"data/stock_1m/{ex}/{c}.parquet"])
per_sym = defaultdict(list)
for d, i in keys:
    per_sym[i].append(d)
st_path = os.path.join(HERE, "manifest_stocks.csv")
with open(st_path, "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["code", "exchange", "hf_path", "n_stockdays", "first_date", "last_date", "sources"])
    for i in syms:
        c = code_of(i); ex = ex_of(c); ds = sorted(per_sym[i])
        srcs = set()
        for d in ds:
            srcs |= rows[(d, i)]["sources"]
        w.writerow([c, ex, f"data/stock_1m/{ex}/{c}.parquet", len(ds),
                    p.days[ds[0]], p.days[ds[-1]], "+".join(sorted(srcs))])
print(f"CSV stockdays={sd_path} rows={len(keys)} stocks={st_path} rows={len(syms)} "
      f"sh={sum(1 for i in syms if ex_of(code_of(i))=='SH')} sz={sum(1 for i in syms if ex_of(code_of(i))=='SZ')} "
      f"sd_per_sym_mean={len(keys)/len(syms):.2f} max={max(len(v) for v in per_sym.values())}")

# ---- HF 公开元数据核实 (只列清单, 不下载本体; 403/429停) ----
def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "helper1349-manifest/1.0",
                                               "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, json.loads(r.read().decode("utf-8")), r.headers.get("Link", "")

def next_link(link):
    for part in link.split(","):
        if 'rel="next"' in part:
            return part.split(";")[0].strip().strip("<>")
    return None

if os.environ.get("HF_META", "1") == "0":
    print("HF_META skipped_by_env status=未核实")
    print("DONE1349 trials=1 manifest_only no_download no_push")
    sys.exit(0)

try:
    st, info, _ = get_json(f"https://huggingface.co/api/datasets/{REPO}")
    sib = info.get("siblings") or []
    print(f"HF_API status={st} id={info.get('id')} private={info.get('private')} gated={info.get('gated')} "
          f"lastModified={info.get('lastModified')} sha={str(info.get('sha'))[:12]} "
          f"usedStorage={info.get('usedStorage')} siblings={len(sib)}")
    if sib:
        tops = defaultdict(int)
        for s in sib:
            tops[s.get("rfilename", "").split("/")[0]] += 1
        print(f"HF_SIBLINGS_TOP {dict(sorted(tops.items()))}")
except urllib.error.HTTPError as e:
    print(f"HF_API http_error={e.code} STOP_no_retry status=未核实")
    print("DONE1349 trials=1 manifest_only no_download no_push")
    sys.exit(0)
except Exception as e:
    print(f"HF_API error={type(e).__name__}:{str(e)[:120]} status=未核实")
    print("DONE1349 trials=1 manifest_only no_download no_push")
    sys.exit(0)

sizes = {}  # hf_path -> size bytes (tree元数据)
for ex in ("SH", "SZ"):
    # tree接口分页: 单页上限1000条, 须跟随Link rel=next (首跑实测截断, 缺失为分页假象)
    url = f"https://huggingface.co/api/datasets/{REPO}/tree/main/data/stock_1m/{ex}"
    tree, pages, ok = [], 0, True
    while url and pages < 10:
        try:
            st, page, link = get_json(url)
        except urllib.error.HTTPError as e:
            print(f"HF_TREE {ex} page={pages} http_error={e.code} STOP_no_retry status=未核实")
            ok = False; break
        except Exception as e:
            print(f"HF_TREE {ex} page={pages} error={type(e).__name__}:{str(e)[:120]} status=未核实")
            ok = False; break
        tree += page; pages += 1; url = next_link(link)
    if not ok:
        break
    files = [t for t in tree if t.get("type") == "file"]
    for t in files:
        if t.get("size") is not None:
            sizes[t["path"]] = int(t["size"])
    tot = sum(int(t["size"]) for t in files if t.get("size") is not None)
    print(f"HF_TREE {ex} status={st} pages={pages} entries={len(tree)} files={len(files)} "
          f"with_size={sum(1 for t in files if t.get('size') is not None)} total_bytes={tot} total_GB={tot/1e9:.3f} "
          f"sample={[t['path'] for t in files[:2]]}")

if sizes:
    want = {f"data/stock_1m/{ex_of(code_of(i))}/{code_of(i)}.parquet": i for i in syms}
    hit = {k: sizes[k] for k in want if k in sizes}
    miss = sorted(set(want) - set(sizes))
    tot = sum(hit.values())
    arr = np.array(sorted(hit.values()), dtype=float) if hit else np.array([0.0])
    print(f"HF_MATCH manifest_syms={len(want)} found={len(hit)} missing={len(miss)} "
          f"download_bytes={tot} download_GB={tot/1e9:.3f} file_MB_mean={arr.mean()/1e6:.2f} "
          f"median={np.median(arr)/1e6:.2f} p90={np.percentile(arr,90)/1e6:.2f} max={arr.max()/1e6:.2f}")
    print(f"HF_MISSING sample={miss[:10]}")
    # 下载量 vs 留存量 (1346实用留存65.8-90.7MB)
    print(f"HF_RATIO download_GB={tot/1e9:.3f} vs_retained_MB_1346=65.8-90.7 "
          f"amplification_vs_90.7MB={tot/90.7e6:.1f}x shards40MB_if_retained_raw=2-3")
    # 把size回填票级清单 (另写带size版, 原清单不动)
    sz_path = os.path.join(HERE, "manifest_stocks_with_hf_size.csv")
    with open(sz_path, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["code", "exchange", "hf_path", "n_stockdays", "first_date", "last_date", "sources",
                    "hf_file_bytes", "hf_found"])
        for i in syms:
            c = code_of(i); ex = ex_of(c); ds = sorted(per_sym[i]); path = f"data/stock_1m/{ex}/{c}.parquet"
            srcs = set()
            for d in ds:
                srcs |= rows[(d, i)]["sources"]
            w.writerow([c, ex, path, len(ds), p.days[ds[0]], p.days[ds[-1]],
                        "+".join(sorted(srcs)), sizes.get(path, ""), path in sizes])
    print(f"CSV stocks_with_size={sz_path} rows={len(syms)}")
else:
    print("HF_MATCH status=未核实 (tree无size或请求失败, 下载量未核实)")
print("DONE1349 trials=1 manifest_only no_download no_push")
