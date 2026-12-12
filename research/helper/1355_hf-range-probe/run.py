#!/usr/bin/env python3
"""1355 HF Range部分读探针: 单票parquet Range请求验行组裁剪可行性.

口径承1349: 数据集 vessel888/china-a-share-1min-ohlcv, 按票单文件
data/stock_1m/{SH,SZ}/{code}.parquet, 929只全下7.093GB/留存65.8-90.7MB/放大78.2倍.
本探针只对单票(默认603538, 1349清单hf_file_bytes=7386468近中位7.41MB,
信号股日2024-04-10+2024-04-24共2日)发至多几次请求:
  1) HEAD resolve URL(手动跟随重定向<=3跳, 不取本体)拿总大小/Accept-Ranges;
  2) Range尾部64KB取parquet footer(末8B=metadata_len+PAR1);
  3) 仅当metadata_len>64KB-8时再Range补齐footer元数据一段;
  4) 仅当目标股日命中的行组压缩字节合计<=512KB时, 再Range实取该段验206
     (行组过大则不取, 只算术, 避免探针本身变成整文件下载).
环境无pyarrow/fastparquet(实测), 故手写Thrift-compact通用解析footer
FileMetaData(schema/num_rows/row_groups/列chunk offset+compressed_size/statistics).
限速: 请求间隔>=1s, 总请求<=8; 403/429立即停不重试不绕; 失败写真实原因.
环境变量 CODE/EX 可换票(默认603538/SH), NEED_DATES 逗号分隔目标股日.
"""
import os, struct, sys, time, urllib.error, urllib.request
from datetime import datetime, timezone

REPO = "vessel888/china-a-share-1min-ohlcv"
CODE = os.environ.get("CODE", "603538")
EX = os.environ.get("EX", "SH")
NEED_DATES = [d for d in os.environ.get("NEED_DATES", "2024-04-10,2024-04-24").split(",") if d]
KNOWN_BYTES_1349 = 7386468  # manifest_stocks_with_hf_size.csv 603538行
URL = f"https://huggingface.co/datasets/{REPO}/resolve/main/data/stock_1m/{EX}/{CODE}.parquet"
TAIL = 65536
MAX_REQ = 8
req_count = 0
bytes_fetched = 0

class Stop(Exception):
    pass

def request(method, url, headers=None, follow=3):
    """手动跟随重定向(保Range头); 返回(status, headers_dict_lower, body). 403/429抛Stop."""
    global req_count, bytes_fetched
    hdrs = {"User-Agent": "helper1355-range-probe/1.0"}
    if headers:
        hdrs.update(headers)
    cur = url
    for hop in range(follow + 1):
        if req_count >= MAX_REQ:
            raise Stop(f"request_budget_exhausted max={MAX_REQ}")
        if req_count > 0:
            time.sleep(1.0)  # 限速
        req_count += 1
        req = urllib.request.Request(cur, headers=hdrs, method=method)
        opener = urllib.request.build_opener(NoRedirect())
        try:
            with opener.open(req, timeout=30) as r:
                body = r.read() if method != "HEAD" else b""
                status, rh = r.status, {k.lower(): v for k, v in r.headers.items()}
        except urllib.error.HTTPError as e:
            body = e.read() if method != "HEAD" else b""
            status, rh = e.code, {k.lower(): v for k, v in e.headers.items()}
        bytes_fetched += len(body)
        print(f"REQ#{req_count} {method} hop={hop} status={status} body_bytes={len(body)} "
              f"content-length={rh.get('content-length')} content-range={rh.get('content-range')} "
              f"accept-ranges={rh.get('accept-ranges')} x-linked-size={rh.get('x-linked-size')} "
              f"location={'yes' if 'location' in rh else 'no'}")
        if status in (403, 429):
            raise Stop(f"http_{status}_STOP_no_retry")
        if status in (301, 302, 303, 307, 308) and rh.get("location"):
            cur = urllib.request.urljoin(cur, rh["location"])
            continue
        return status, rh, body
    raise Stop("too_many_redirects")

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

# ---------- Thrift compact 通用解析 ----------
CT = {0: "STOP", 1: "TRUE", 2: "FALSE", 3: "BYTE", 4: "I16", 5: "I32", 6: "I64",
      7: "DOUBLE", 8: "BINARY", 9: "LIST", 10: "SET", 11: "MAP", 12: "STRUCT"}

class Reader:
    def __init__(self, buf):
        self.b, self.i = buf, 0
    def byte(self):
        v = self.b[self.i]; self.i += 1; return v
    def varint(self):
        shift = result = 0
        while True:
            x = self.byte()
            result |= (x & 0x7F) << shift
            if not (x & 0x80):
                return result
            shift += 7
    def zigzag(self):
        n = self.varint()
        return (n >> 1) ^ -(n & 1)
    def bytes(self, n):
        v = self.b[self.i:self.i + n]; self.i += n; return v

def read_value(r, ctype):
    if ctype == 1: return True
    if ctype == 2: return False
    if ctype == 3:
        v = r.byte(); return v - 256 if v > 127 else v
    if ctype in (4, 5, 6): return r.zigzag()
    if ctype == 7: return struct.unpack("<d", r.bytes(8))[0]
    if ctype == 8: return r.bytes(r.varint())
    if ctype in (9, 10):
        h = r.byte(); size, etype = h >> 4, h & 0x0F
        if size == 15:
            size = r.varint()
        return [read_value(r, etype) for _ in range(size)]
    if ctype == 11:
        size = r.varint()
        if size == 0:
            return {}
        h = r.byte(); kt, vt = h >> 4, h & 0x0F
        return {read_value(r, kt): read_value(r, vt) for _ in range(size)}
    if ctype == 12: return read_struct(r)
    raise ValueError(f"unknown compact type {ctype} at {r.i}")

def read_struct(r):
    out, last_id = {}, 0
    while True:
        h = r.byte()
        if h == 0:
            return out
        delta, ctype = h >> 4, h & 0x0F
        if delta == 0:
            fid = r.zigzag()
        else:
            fid = last_id + delta
        last_id = fid
        if ctype in (1, 2):  # bool field value in type nibble
            out[fid] = (ctype == 1)
        else:
            out[fid] = read_value(r, ctype)

PHYS = {0: "BOOLEAN", 1: "INT32", 2: "INT64", 3: "INT96", 4: "FLOAT", 5: "DOUBLE",
        6: "BYTE_ARRAY", 7: "FIXED_LEN_BYTE_ARRAY"}

def stat_str(raw, phys):
    if raw is None:
        return "None"
    if isinstance(raw, bytes):
        s = f"hex={raw.hex()}"
        try:
            if phys == 1 and len(raw) == 4:
                v = struct.unpack("<i", raw)[0]; s += f" int32={v}"
            elif phys == 2 and len(raw) == 8:
                v = struct.unpack("<q", raw)[0]; s += f" int64={v}"
                for unit, div in (("s", 1), ("ms", 1e3), ("us", 1e6), ("ns", 1e9)):
                    try:
                        dt = datetime.fromtimestamp(v / div, tz=timezone.utc)
                        if 2000 <= dt.year <= 2035:
                            s += f" as_{unit}={dt.isoformat()}"
                    except Exception:
                        pass
            elif phys == 5 and len(raw) == 8:
                s += f" double={struct.unpack('<d', raw)[0]}"
            elif phys == 4 and len(raw) == 4:
                s += f" float={struct.unpack('<f', raw)[0]}"
            else:
                s += f" utf8={raw.decode('utf-8', 'replace')!r}"
        except Exception as e:
            s += f" decode_err={e}"
        return s
    return repr(raw)

def main():
    print(f"PROBE code={CODE} ex={EX} need_dates={NEED_DATES} known_bytes_1349={KNOWN_BYTES_1349} url_path=data/stock_1m/{EX}/{CODE}.parquet")
    try:
        import pyarrow  # noqa
        print("PYARROW available")
    except Exception as e:
        print(f"PYARROW unavailable ({type(e).__name__}) -> manual thrift-compact footer parse")
    total = None
    try:
        # 1) HEAD
        st, rh, _ = request("HEAD", URL)
        for k in ("content-length", "x-linked-size", "accept-ranges", "etag", "x-repo-commit"):
            if rh.get(k):
                print(f"HEAD {k}={rh[k]}")
        if rh.get("x-linked-size"):
            total = int(rh["x-linked-size"])
        elif rh.get("content-length") and st == 200:
            total = int(rh["content-length"])
        # 2) Range尾部
        st, rh, tail = request("GET", URL, {"Range": f"bytes=-{TAIL}"})
        if st == 200:
            print(f"RANGE_TAIL status=200 server_ignored_range body={len(tail)} -> Range部分读不可行(整文件返回)")
            print(f"SUMMARY requests={req_count} bytes_fetched={bytes_fetched} total={total} verdict=range_ignored")
            return
        if st != 206:
            print(f"RANGE_TAIL status={st} unexpected STOP")
            print(f"SUMMARY requests={req_count} bytes_fetched={bytes_fetched} total={total} verdict=range_failed_status_{st}")
            return
        cr = rh.get("content-range", "")  # bytes start-end/total
        if "/" in cr:
            total = int(cr.rsplit("/", 1)[1])
        start = int(cr.split()[1].split("-")[0]) if cr.startswith("bytes ") else None
        print(f"RANGE_TAIL status=206 content_range={cr} tail_bytes={len(tail)} total={total} "
              f"tail_frac={len(tail)/total:.4%}" if total else f"RANGE_TAIL status=206 tail_bytes={len(tail)} total=unknown")
        if len(tail) < 8 or tail[-4:] != b"PAR1":
            print(f"FOOTER magic_fail last4={tail[-4:]!r} STOP")
            return
        meta_len = struct.unpack("<I", tail[-8:-4])[0]
        print(f"FOOTER metadata_len={meta_len} magic=PAR1 head_magic_in_tail={tail[:4]!r}")
        meta = tail[-8 - meta_len:-8] if meta_len + 8 <= len(tail) else None
        if meta is None:
            # 3) 补齐footer元数据
            mstart = total - 8 - meta_len
            st, rh, meta = request("GET", URL, {"Range": f"bytes={mstart}-{total - 9}"})
            print(f"RANGE_META status={st} meta_bytes={len(meta)} expect={meta_len}")
            if st != 206 or len(meta) != meta_len:
                print("RANGE_META fail STOP"); return
        # 解析 FileMetaData: 1 version,2 schema,3 num_rows,4 row_groups,6 created_by
        r = Reader(meta)
        fm = read_struct(r)
        print(f"PARSE consumed={r.i}/{len(meta)} version={fm.get(1)} num_rows={fm.get(3)} "
              f"created_by={fm.get(6)!r} row_groups={len(fm.get(4) or [])}")
        schema = fm.get(2) or []
        cols = []
        for el in schema:
            name = el.get(4)
            name = name.decode("utf-8", "replace") if isinstance(name, bytes) else name
            print(f"SCHEMA name={name} type={PHYS.get(el.get(1), el.get(1))} "
                  f"converted={el.get(6)} num_children={el.get(5)} logical={el.get(10)}")
            if el.get(5) in (None, 0) and name:
                cols.append((name, el.get(1)))
        rgs = fm.get(4) or []
        rg_info = []
        for gi, rg in enumerate(rgs):
            # RowGroup: 1 columns,2 total_byte_size,3 num_rows,5 file_offset,6 total_compressed_size
            chunks = rg.get(1) or []
            comp_sum, spans = 0, []
            for ci, ch in enumerate(chunks):
                md = ch.get(3) or {}  # ColumnChunk.meta_data
                # ColumnMetaData: 1 type,3 path,4 codec,5 num_values,6 uncomp,7 comp,
                # 9 data_page_offset,11 dict_page_offset,12 statistics
                comp = md.get(7) or 0
                off = md.get(11) or md.get(9)
                comp_sum += comp
                if off is not None:
                    spans.append((off, off + comp))
                if True:
                    path = md.get(3)
                    path = [x.decode("utf-8", "replace") if isinstance(x, bytes) else x for x in path] if isinstance(path, list) else path
                    stats = md.get(12) or {}
                    print(f"RG{gi} COL{ci} path={path} phys={PHYS.get(md.get(1), md.get(1))} codec={md.get(4)} "
                          f"num_values={md.get(5)} comp={comp} uncomp={md.get(6)} data_off={md.get(9)} index_off={md.get(10)} dict_off={md.get(11)} "
                          f"stat_min={stat_str(stats.get(6, stats.get(2)), md.get(1))} "
                          f"stat_max={stat_str(stats.get(5, stats.get(1)), md.get(1))} nulls={stats.get(3)}")
            span = (min(s for s, _ in spans), max(e for _, e in spans)) if spans else None
            rg_info.append({"rows": rg.get(3), "comp_field": rg.get(6), "comp_sum": comp_sum,
                            "byte_size": rg.get(2), "span": span, "ncols": len(chunks)})
            print(f"RG{gi} rows={rg.get(3)} total_byte_size={rg.get(2)} total_compressed_field={rg.get(6)} "
                  f"cols={len(chunks)} col_comp_sum={comp_sum} span={span} span_len={span[1]-span[0] if span else None}")
        # 目标股日命中判断: 用首列(时间列)statistics min/max日期
        need = [datetime.fromisoformat(d).date() for d in NEED_DATES]
        ts_idx = [n for n, _ in cols].index("timestamp") if "timestamp" in [n for n, _ in cols] else 0
        print(f"TS_COL idx={ts_idx} cols={[n for n,_ in cols]}")
        hit_rgs, datable = [], True
        for gi, rg in enumerate(rgs):
            chunks = rg.get(1) or []
            if not chunks:
                datable = False; break
            md = (chunks[ts_idx].get(3) or {})
            stats = md.get(12) or {}
            mn, mx = stats.get(6, stats.get(2)), stats.get(5, stats.get(1))
            dates = []
            for raw in (mn, mx):
                d = None
                if isinstance(raw, bytes) and len(raw) == 8 and md.get(1) == 2:
                    v = struct.unpack("<q", raw)[0]
                    for div in (1, 1e3, 1e6, 1e9):
                        try:
                            dt = datetime.fromtimestamp(v / div, tz=timezone.utc)
                            if 2000 <= dt.year <= 2035:
                                d = dt.date(); break
                        except Exception:
                            pass
                elif isinstance(raw, bytes):
                    try:
                        d = datetime.fromisoformat(raw.decode()).date()
                    except Exception:
                        pass
                dates.append(d)
            if dates[0] is None or dates[1] is None:
                datable = False
                print(f"RG{gi} ts_col_stats_date=unparsed min={stat_str(mn, md.get(1))} max={stat_str(mx, md.get(1))}")
                break
            hit = any(dates[0] <= nd <= dates[1] for nd in need)
            print(f"RG{gi} date_range={dates[0]}..{dates[1]} hit_need={hit}")
            if hit:
                hit_rgs.append(gi)
        footer_bytes = meta_len + 8
        retained_lo = len(need) * 240 * 24.75   # 1346本地锚 B/行
        retained_hi = len(need) * 240 * 34.10   # 1346 HF锚 B/行
        print(f"RETAINED_EST need_days={len(need)} rows_est={len(need)*240} bytes={retained_lo:.0f}-{retained_hi:.0f} (1346两锚,240根/日假设)")
        if datable and rgs:
            hit_bytes = sum(rg_info[g]["comp_sum"] for g in hit_rgs)
            fetch_est = footer_bytes + hit_bytes
            for label, keep in (("all9cols", None),
                                ("ts+ohlcv", {"timestamp","open","high","low","close","volume"}),
                                ("ts+ohlc", {"timestamp","open","high","low","close"}),
                                ("ts_only", {"timestamp"})):
                sub = 0
                for g in hit_rgs:
                    for (nm, _), ch in zip(cols, rgs[g].get(1) or []):
                        if keep is None or nm in keep:
                            sub += (ch.get(3) or {}).get(7) or 0
                print(f"COLPRUNE {label} hit_bytes={sub} fetch_est={footer_bytes+sub} "
                      f"fetch_frac={(footer_bytes+sub)/total:.4%} saving_vs_full={total/(footer_bytes+sub):.2f}x "
                      f"amplification_vs_retained_hi={(footer_bytes+sub)/retained_hi:.1f}x")
            print(f"PRUNE hit_rgs={hit_rgs} hit_comp_bytes={hit_bytes} footer_bytes={footer_bytes} "
                  f"fetch_est={fetch_est} total={total} fetch_frac={fetch_est/total:.4%} "
                  f"vs_full_download_saving={total/fetch_est:.1f}x "
                  f"amplification_vs_retained_hi={fetch_est/retained_hi:.1f}x "
                  f"full_amplification_vs_retained_hi={total/retained_hi:.1f}x")
            # 4) 命中段够小才实取验206
            if 0 < hit_bytes <= 512 * 1024:
                spans = [rg_info[g]["span"] for g in hit_rgs if rg_info[g]["span"]]
                s0, e0 = min(s for s, _ in spans), max(e for _, e in spans)
                st, rh, body = request("GET", URL, {"Range": f"bytes={s0}-{e0 - 1}"})
                print(f"RANGE_HIT status={st} span={s0}-{e0-1} body={len(body)} expect={e0-s0} ok={st==206 and len(body)==e0-s0}")
            else:
                print(f"RANGE_HIT skipped hit_comp_bytes={hit_bytes} >512KB_cap_or_zero (不实取, 防探针变整文件下载)")
        else:
            print("PRUNE datable=False timestamp列statistics无法定日期 -> 行组裁剪命中未核实")
        print(f"SUMMARY requests={req_count} bytes_fetched={bytes_fetched} total={total} "
              f"known_1349={KNOWN_BYTES_1349} match_1349={total==KNOWN_BYTES_1349} "
              f"row_groups={len(rgs)} num_rows={fm.get(3)} footer_bytes={footer_bytes}")
    except Stop as e:
        print(f"STOP {e} requests={req_count} bytes_fetched={bytes_fetched} status=未核实_beyond_this")
    except Exception as e:
        print(f"ERROR {type(e).__name__}:{str(e)[:200]} requests={req_count} bytes_fetched={bytes_fetched} status=未核实")

if __name__ == "__main__":
    main()
