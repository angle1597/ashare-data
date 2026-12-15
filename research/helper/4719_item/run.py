# HELPER 4719: announcement cache pre-gap vs post-gap event-type/field distribution (cont. 4714).
# Safety: no pickle.load. pickletools.genops + stack machine, primitives only (reused from 4714).
# No backtest, no parameter scan. Narrow gate remains HOLD.
import pickletools, collections, datetime, os, hashlib, statistics, re
P = os.path.expanduser("~/workspace/ashare-data/research/data/cache_events5.pkl")
data = open(P, "rb").read()
st = os.stat(P)
print(f"file={P}")
print(f"size={st.st_size} mtime_utc={datetime.datetime.fromtimestamp(st.st_mtime, datetime.timezone.utc):%Y-%m-%d %H:%M} sha256={hashlib.sha256(data).hexdigest()}")
ops = collections.Counter(); stack, memo = [], {}; MARK = object()
for op, arg, pos in pickletools.genops(data):
    ops[op.name] += 1; n = op.name
    if n in ("PROTO", "FRAME", "STOP"): pass
    elif n == "EMPTY_LIST": stack.append([])
    elif n == "MARK": stack.append(MARK)
    elif n in ("SHORT_BINUNICODE", "BINUNICODE", "UNICODE"): stack.append(arg)
    elif n in ("LONG1", "LONG", "BININT", "BININT1", "BININT2"): stack.append(arg)
    elif n == "MEMOIZE": memo[len(memo)] = stack[-1]
    elif n in ("BINGET", "LONG_BINGET", "GET"): stack.append(memo[int(arg)])
    elif n == "TUPLE":
        items = []
        while stack[-1] is not MARK: items.append(stack.pop())
        stack.pop(); stack.append(tuple(reversed(items)))
    elif n == "APPENDS":
        items = []
        while stack[-1] is not MARK: items.append(stack.pop())
        stack.pop(); stack[-1].extend(reversed(items))
    elif n == "APPEND":
        v = stack.pop(); stack[-1].append(v)
    else: raise SystemExit(f"unexpected opcode {n} - abort")
print("opcodes=" + ",".join(f"{k}:{v}" for k, v in ops.most_common()))
rows = stack[-1]
tz = datetime.timezone(datetime.timedelta(hours=8))
def d_of(r): return datetime.datetime.fromtimestamp(r[2]/1000, tz).date()
dated = [(d_of(r), r) for r in rows]
pre = [(d, r) for d, r in dated if d <= datetime.date(2021, 2, 22)]
post = [(d, r) for d, r in dated if d >= datetime.date(2023, 1, 3)]
mid = [(d, r) for d, r in dated if datetime.date(2021, 2, 22) < d < datetime.date(2023, 1, 3)]
print(f"rows={len(rows)} pre_rows={len(pre)} mid_gap_rows={len(mid)} post_rows={len(post)}")
print(f"pre_range={min(d for d,_ in pre)}..{max(d for d,_ in pre)} post_range={min(d for d,_ in post)}..{max(d for d,_ in post)}")
print(f"gap_days={(min(d for d,_ in post)-max(d for d,_ in pre)).days}")

def pctile(xs, q):
    s = sorted(xs); 
    if not s: return None
    k = (len(s)-1)*q; f = int(k); c = min(f+1, len(s)-1)
    return s[f] + (s[c]-s[f])*(k-f)

def describe(label, seg):
    rs = [r for _, r in seg]; ds = [d for d, _ in seg]
    n = len(rs)
    print(f"\n[{label}] n={n} date_range={min(ds)}..{max(ds)} span_days={(max(ds)-min(ds)).days+1} rows_per_day={n/((max(ds)-min(ds)).days+1):.4f}")
    codes = collections.Counter(r[0] for r in rs)
    print(f"[{label}] distinct_codes={len(codes)} rows_per_code={n/len(codes):.4f} max_rows_one_code={max(codes.values())} codes_with_1row={sum(1 for v in codes.values() if v==1)}")
    print(f"[{label}] distinct_names={len(set(r[1] for r in rs))} distinct_titles={len(set(r[4] for r in rs))} exact_duplicate_rows={n-len(set(rs))}")
    # field completeness
    for i, name in enumerate(["code","name","ts","event_type","title"]):
        empty = sum(1 for r in rs if r[i] in ("", None, 0) or (isinstance(r[i], str) and r[i].strip()==""))
        types = dict(collections.Counter(type(r[i]).__name__ for r in rs))
        print(f"[{label}] field_{name} empty={empty} complete_rate={(n-empty)/n:.4%} types={types}")
    # code format
    fmt = collections.Counter()
    for r in rs:
        c = str(r[0])
        fmt["6digit" if re.fullmatch(r"\d{6}", c) else "other:"+c[:12]] += 1
    print(f"[{label}] code_format={dict(fmt)} code_prefix3_top={collections.Counter(str(r[0])[:3] for r in rs).most_common(8)}")
    # event types
    tc = collections.Counter(r[3] for r in rs)
    print(f"[{label}] event_type_kinds={len(tc)}")
    for k, v in tc.most_common():
        print(f"[{label}] type {k} count={v} share={v/n:.4%}")
    # title length
    tl = [len(r[4]) for r in rs]
    print(f"[{label}] title_len mean={statistics.mean(tl):.2f} median={statistics.median(tl):.1f} p10={pctile(tl,0.1):.1f} p90={pctile(tl,0.9):.1f} min={min(tl)} max={max(tl)}")
    nl = [len(r[1]) for r in rs]
    print(f"[{label}] name_len mean={statistics.mean(nl):.2f} median={statistics.median(nl):.1f} min={min(nl)} max={max(nl)}")
    # ts granularity: ms part / time of day
    print(f"[{label}] ts_ms_mod1000_zero={sum(1 for r in rs if r[2]%1000==0)}/{n} ts_exact_midnight_cst={sum(1 for r in rs if datetime.datetime.fromtimestamp(r[2]/1000,tz).strftime('%H:%M:%S')=='00:00:00')}/{n}")
    # per type title len
    for k, v in tc.most_common():
        sub = [len(r[4]) for r in rs if r[3]==k]
        print(f"[{label}] type_title_len {k} mean={statistics.mean(sub):.2f} median={statistics.median(sub):.1f}")
    return tc

tc_pre = describe("pre_gap_le_2021-02-22", pre)
tc_post = describe("post_gap_ge_2023-01-03", post)

print("\n[type_comparison] union sorted by post count")
all_types = set(tc_pre) | set(tc_post)
for k in sorted(all_types, key=lambda k: -tc_post.get(k,0)):
    a, b = tc_pre.get(k,0), tc_post.get(k,0)
    print(f"type {k} pre_count={a} pre_share={a/len(pre):.4%} post_count={b} post_share={b/len(post):.4%} share_diff_pp={(b/len(post)-a/len(pre))*100:.2f}")
print(f"types_only_pre={sorted(set(tc_pre)-set(tc_post))}")
print(f"types_only_post={sorted(set(tc_post)-set(tc_pre))}")
print(f"types_both={sorted(set(tc_pre)&set(tc_post))}")
# restricted to common types, renormalized shares
for label, tc, n in [("pre", tc_pre, len(pre)), ("post", tc_post, len(post))]:
    common_n = sum(tc[k] for k in tc if k in tc_pre and k in tc_post)
    print(f"common_types_rows_{label}={common_n} share_of_seg={common_n/n:.4%}")
# code overlap
pre_codes = set(r[0] for _, r in pre); post_codes = set(r[0] for _, r in post)
print(f"code_overlap={len(pre_codes & post_codes)} pre_codes={len(pre_codes)} post_codes={len(post_codes)} overlap_share_of_pre={len(pre_codes & post_codes)/len(pre_codes):.4%}")
# yearly post type kinds for context
for y in range(2020, 2027):
    yr = [r for d, r in dated if d.year == y]
    if yr:
        print(f"year{y} rows={len(yr)} codes={len(set(r[0] for r in yr))} types={len(set(r[3] for r in yr))} title_len_mean={statistics.mean(len(r[4]) for r in yr):.2f}")
    else:
        print(f"year{y} rows=0")
print("narrow_gate=HOLD_no_test usable_interval_record_only=post_2023-01-03_onward_unverified_for_backtest trial_count_this_run=0 formal_pass=0")
