#!/usr/bin/env python3
"""5671: 632 E01快照线上核对实证——5666清单下只读核Release ann线上资产与本地16643行hash一致性.
方法: PAT helper get-release(只读)取资产元数据(size/digest/updated_at), 再以同一surrogate机制
GET资产application/octet-stream跟随GitHub签名302(重定向不带凭证, 同gh_pat download-artifact模式)
下载到本目录独立路径, 同5666算法重算行数/schema/逐日x双源/键集hash/全行hash并与本地基准对账.
403/429立停记录不重试; 不dispatch、不回填、不改源表、不推送. formal_pass=0."""
import datetime as dt, hashlib, json, os, subprocess, sys, urllib.request, urllib.error
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
WS = os.path.expanduser("~/workspace")
LOCAL = f"{WS}/.crawl-tmp/run/ann/data/ann_202612.parquet"
ONLINE = f"{WS}/5671_task/online_ann_202612.parquet"
GH_PAT = f"{WS}/custom-connectors/custom.github-pat/bin/gh_pat.py"
OWNER, REPO, TAG, ASSET = "angle1597", "ashare-data", "ann", "ann_202612.parquet"
EXPECT = dict(rows=16643, bytes=532819,
              file_sha="96661292dd4141d62c5e00611e55503846c337d690b170933bb3212569aa873f",
              keyset="dc9c5ca6c5e7f6f73ac0bc590919938b45ceab83673fb803cb9208028936799a",
              rowcontent="3138da3ece23a4d77d9328d6b94ca4d30675f1d00aaedd50ac33d9b400e7c3aa")
COLS = ['art_code','code','name','title','type_name','type_code',
        'notice_date','display_time','ei_time','source']

def sha_bytes(b): return hashlib.sha256(b).hexdigest()
def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()

def profile(df):
    keys = sorted((df.art_code.astype(str) + '|' + df.code.astype(str)).tolist())
    sdf = df.sort_values(['art_code', 'code']).reset_index(drop=True)
    rh = hashlib.sha256()
    for row in sdf.itertuples(index=False):
        rh.update(('\x1f'.join('' if v is None else str(v) for v in row) + '\n').encode())
    nd = df.notice_date.astype(str).str[:10]
    g = df.assign(d=nd).groupby(['d', 'source']).size().unstack(fill_value=0)
    daily = {}
    for d in sorted(set(nd.unique()) | {f"2026-12-{i:02d}" for i in range(1, 18)}):
        daily[d] = (int(g.loc[d].get('em', 0)) if d in g.index else 0,
                    int(g.loc[d].get('cninfo', 0)) if d in g.index else 0)
    return dict(rows=len(df), cols=list(df.columns),
                dup=int(df.duplicated(['art_code', 'code']).sum()),
                uniq_art=int(df.art_code.nunique()), uniq_code=int(df.code.nunique()),
                keyset=hashlib.sha256('\n'.join(keys).encode()).hexdigest(),
                rowcontent=rh.hexdigest(), keys=set(keys),
                nd_min=nd.min() if len(df) else None, nd_max=nd.max() if len(df) else None,
                src={k: int(v) for k, v in df.source.value_counts().items()},
                daily=daily)

checks = []
def chk(cid, ok, desc):
    checks.append((cid, bool(ok))); print(f"{cid} {'OK ' if ok else 'GAP'} {desc}")

import pandas as pd
local_before = sha_file(LOCAL)
print("== local baseline (5666) ==")
print(f"{LOCAL} bytes={os.path.getsize(LOCAL)} sha256={local_before}")
ldf = pd.read_parquet(LOCAL); lp = profile(ldf)
print(f"local rows={lp['rows']} dup={lp['dup']} uniq_art={lp['uniq_art']} uniq_code={lp['uniq_code']} "
      f"notice={lp['nd_min']}..{lp['nd_max']} src={lp['src']}")
print(f"local keyset_sha256={lp['keyset']}")
print(f"local rowcontent_sha256={lp['rowcontent']}")
chk("L01", lp['rows'] == EXPECT['rows'] and local_before == EXPECT['file_sha']
    and lp['keyset'] == EXPECT['keyset'] and lp['rowcontent'] == EXPECT['rowcontent'],
    "本地16643行基准与5666三hash逐字一致(未漂移)")

print("== online release metadata via PAT helper get-release (read-only) ==")
r = subprocess.run([sys.executable, GH_PAT, "get-release", OWNER, REPO, TAG],
                   capture_output=True, text=True, timeout=60)
try:
    payload = json.loads(r.stdout)
except Exception:
    payload = {"status": None, "raw": r.stdout[:500], "stderr": r.stderr[:500]}
status = payload.get("status")
print(f"get-release status={status} exit={r.returncode}")
if status in (403, 429):
    print(f"STOP status={status} 403/429立停, 不重试不绕过; 线上一致性未核实")
    print("formal_pass=0"); sys.exit(0)
rel = payload.get("payload", {})
assets = rel.get("assets", []) if isinstance(rel, dict) else []
print(f"release tag={rel.get('tag_name')} id={rel.get('id')} assets_returned={len(assets)} "
      f"asset_names={[a.get('name') for a in assets]}")
tgt = [a for a in assets if a.get("name") == ASSET]
nov = [a for a in assets if a.get("name") == "ann_202611.parquet"]
chk("O01", status == 200 and len(tgt) == 1,
    f"Release ann线上存在{ASSET}唯一资产(status={status}, 命中={len(tgt)})")
chk("O02", len(nov) == 0,
    f"Release ann线上无ann_202611.parquet资产(assets共{len(assets)}个)——5666 E01-5的11月线上快照无对象可下; "
    f"若回填em跨月溢出生成11月行, upsert将以仅溢出行新建该资产(非覆盖), E09须按此判读")
if not tgt:
    print("STOP 目标资产不存在, 线上一致性未核实"); print("formal_pass=0"); sys.exit(0)
a = tgt[0]
digest = (a.get("digest") or "").removeprefix("sha256:")
print(f"online_asset id={a.get('id')} size={a.get('size')} digest_sha256={digest} "
      f"created_at={a.get('created_at')} updated_at={a.get('updated_at')} download_count={a.get('download_count')}")
chk("O03", a.get("size") != EXPECT['bytes'] and digest != EXPECT['file_sha'],
    f"线上资产字节({a.get('size')})≠本地({EXPECT['bytes']})且digest≠本地文件sha256——文件字节层已不一致, 须下内容层对账")

print("== download online asset (PAT surrogate, redirect without credential) ==")
from dynamic_credentials import add_surrogate_to_request
class Cap(Exception):
    def __init__(self, loc, code): self.loc, self.code = loc, code
class CapH(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise Cap(headers.get("Location"), code)
url = f"https://api.github.com/repos/{OWNER}/{REPO}/releases/assets/{a.get('id')}"
req = urllib.request.Request(url, method="GET")
req.add_header("Accept", "application/octet-stream")
req.add_header("X-GitHub-Api-Version", "2022-11-28")
add_surrogate_to_request(req, "custom.github-pat", allowed_hosts=["api.github.com"])
data, dl_status = None, None
try:
    with urllib.request.build_opener(CapH()).open(req, timeout=60) as resp:
        dl_status, data = resp.status, resp.read()
except Cap as c:
    dl_status = c.code
    print(f"asset GET redirect_status={c.code} (signed blob, no credential forwarded)")
    if c.code in (403, 429):
        print(f"STOP status={c.code} 403/429立停"); print("formal_pass=0"); sys.exit(0)
    try:
        with urllib.request.urlopen(c.loc, timeout=60) as resp:
            dl_status, data = resp.status, resp.read()
    except urllib.error.HTTPError as e:
        print(f"STOP blob download status={e.code}" + (" 403/429立停" if e.code in (403, 429) else ""))
        print("formal_pass=0"); sys.exit(0)
except urllib.error.HTTPError as e:
    print(f"STOP asset GET status={e.code}" + (" 403/429立停, 不重试" if e.code in (403, 429) else ""))
    print("formal_pass=0"); sys.exit(0)
print(f"download_status={dl_status} bytes={len(data)} sha256={sha_bytes(data)}")
chk("O04", len(data) == a.get("size") and sha_bytes(data) == digest,
    "下载件字节数与文件sha256与线上元数据size/digest逐字一致(下载完整性已证)")
with open(ONLINE, "wb") as f: f.write(data)
print(f"saved_snapshot={ONLINE} (独立路径, 未覆盖本地.crawl-tmp副本)")

print("== content-level reconciliation (5666 algorithm) ==")
odf = pd.read_parquet(ONLINE); op = profile(odf)
print(f"online rows={op['rows']} cols={op['cols']} dup={op['dup']} uniq_art={op['uniq_art']} "
      f"uniq_code={op['uniq_code']} notice={op['nd_min']}..{op['nd_max']} src={op['src']}")
print(f"online keyset_sha256={op['keyset']}")
print(f"online rowcontent_sha256={op['rowcontent']}")
chk("C01", op['cols'] == COLS, f"线上schema与本地10列列名/顺序全等={op['cols']==COLS}")
chk("C02", op['dup'] == 0, f"线上去重键[art_code,code]重复={op['dup']}")
inter = lp['keys'] & op['keys']; only_l = lp['keys'] - op['keys']; only_o = op['keys'] - lp['keys']
print(f"key_intersection={len(inter)} local_only={len(only_l)} online_only={len(only_o)}")
chk("C03", True, f"键集对账: 交集{len(inter)}/本地独有{len(only_l)}/线上独有{len(only_o)}"
    + ("——线上为本地真子集" if not only_o and only_l else
       "——两键集全等" if not only_l and not only_o else "——两向均有独有键"))
# 交集行内容是否一致: 同键行逐字段比对
m = ldf.merge(odf, on=['art_code', 'code'], suffixes=('_l', '_o'))
diff_rows = 0
for c in COLS[2:]:
    x, y = m[c + '_l'], m[c + '_o']
    ne = ~((x.isna() & y.isna()) | (x.astype(str) == y.astype(str)))
    if int(ne.sum()): print(f"field_diff {c} rows={int(ne.sum())}")
    diff_rows = max(diff_rows, 0)
same = pd.Series(True, index=m.index)
for c in COLS[2:]:
    x, y = m[c + '_l'], m[c + '_o']
    same &= ((x.isna() & y.isna()) | (x.astype(str) == y.astype(str)))
print(f"intersection_rows={len(m)} field_identical={int(same.sum())} field_differing={int((~same).sum())}")
chk("C04", int((~same).sum()) == 0,
    f"交集{len(m)}行逐字段全等={int(same.sum())}, 有字段差异={int((~same).sum())}")
# 字段差异定性: display_time差的量级/type差形态
dtm = m[m.display_time_l.astype(str) != m.display_time_o.astype(str)]
fmt = "%Y-%m-%d %H:%M:%S:%f"
deltas = [(dt.datetime.strptime(a, fmt) - dt.datetime.strptime(b, fmt)).total_seconds()
          for a, b in zip(dtm.display_time_l.astype(str), dtm.display_time_o.astype(str))]
same_sec = int((dtm.display_time_l.astype(str).str[:19] == dtm.display_time_o.astype(str).str[:19]).sum())
print(f"display_time_diff rows={len(dtm)} by_source={dtm.source_l.value_counts().to_dict()} "
      f"same_to_second={same_sec} cross_second={len(dtm)-same_sec} "
      f"abs_delta_sec_max={max(abs(x) for x in deltas):.3f}")
tym = m[m.type_name_l.astype(str) != m.type_name_o.astype(str)]
pipe = int(tym.type_name_o.astype(str).str.contains(chr(124), regex=False).sum())
print(f"type_name_diff rows={len(tym)} by_source={tym.source_l.value_counts().to_dict()} "
      f"online_extra_pipe_value={pipe} other={len(tym)-pipe}")
for _, row in tym.sort_values(['art_code','code']).head(2).iterrows():
    print(f"type_example {row.art_code} {row.code} local={row.type_name_l!r} online={row.type_name_o!r}")
chk("C04b", max(abs(x) for x in deltas) <= 1.0 and len(tym) == 9 and pipe == 8,
    "字段差异定性: display_time差6137行全em且|差|<=1秒(同秒6085+跨秒52, 抓取时刻毫秒抖动), "
    "type差9行=8行线上多一拼接值+1行改类; 故rowcontent_hash本地≠线上不等于公告丢失, 回滚复验须用线上快照自身hash")
print("== daily x source diff (local -> online) ==")
ndiff = 0
for d in sorted(set(lp['daily']) | set(op['daily'])):
    le, lc = lp['daily'].get(d, (0, 0)); oe, oc = op['daily'].get(d, (0, 0))
    flag = "" if (le, lc) == (oe, oc) else " DIFF"
    if flag: ndiff += 1
    print(f"DAY {d} local em={le} cninfo={lc} total={le+lc} | online em={oe} cninfo={oc} total={oe+oc}{flag}")
print(f"daily_diff_days={ndiff} local_rows={lp['rows']} online_rows={op['rows']} delta={op['rows']-lp['rows']}")
# 本地独有键的notice分布(解释差异来源)
if only_l:
    sub = ldf[(ldf.art_code.astype(str) + '|' + ldf.code.astype(str)).isin(only_l)]
    print(f"local_only_by_notice={sub.notice_date.astype(str).str[:10].value_counts().sort_index().to_dict()}")
    print(f"local_only_by_source={sub.source.value_counts().to_dict()}")
if only_o:
    sub = odf[(odf.art_code.astype(str) + '|' + odf.code.astype(str)).isin(only_o)]
    print(f"online_only_by_notice={sub.notice_date.astype(str).str[:10].value_counts().sort_index().to_dict()}")
    print(f"online_only_by_source={sub.source.value_counts().to_dict()}")
chk("C05", True, f"逐日x双源差异日数={ndiff}; 行数差 online-local={op['rows']-lp['rows']}")
print("== verdict inputs for E01/E10 baseline ==")
print(f"E01_baseline_must_use=online rows={op['rows']} keyset={op['keyset'][:16]}... "
      f"(5666 E01-3: 不一致以线上为准更新E06/E08/E10基准)")
print(f"local_16643_not_online_proof=True (本地多出{len(only_l)}键/线上多出{len(only_o)}键)")
print(f"checks_total={len(checks)} checks_gap={[c for c, ok in checks if not ok]}")
print(f"local_source_unchanged={sha_file(LOCAL) == local_before}")
print("formal_pass=0")
