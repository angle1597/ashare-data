# HELPER 4724: zengchi+buyback same-caliber subset usability pre/post gap (cont. 4719).
# Safety: no pickle.load. pickletools.genops + stack machine, primitives only (reused 4714/4719).
# Availability/coverage only: NO return test, NO parameter scan. Narrow gate remains HOLD.
import pickletools, collections, datetime, os, hashlib, statistics, re
P = os.path.expanduser("~/workspace/ashare-data/research/data/cache_events5.pkl")
data = open(P, "rb").read(); st = os.stat(P)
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
print(f"pre_range={min(d for d,_ in pre)}..{max(d for d,_ in pre)} post_range={min(d for d,_ in post)}..{max(d for d,_ in post)} gap_days={(min(d for d,_ in post)-max(d for d,_ in pre)).days}")

MAIN3 = {"600","601","603","605","000","001","002","003"}  # main-board prefixes (record only, ST/delisted unverified)
KEYS = ["回购","增持","减持","计划","进展","实施","完成","结果","注销","股份","控股股东","实际控制人","董监高","董事","监事","高级管理人员","员工持股"]
def pctile(xs, q):
    s = sorted(xs); k = (len(s)-1)*q; f = int(k); c = min(f+1, len(s)-1)
    return s[f] + (s[c]-s[f])*(k-f)

def describe(label, seg_all, types):
    seg = [(d, r) for d, r in seg_all if r[3] in types]
    rs = [r for _, r in seg]; ds = [d for d, _ in seg]; n = len(rs); nseg = len(seg_all)
    if n == 0:
        print(f"\n[{label}] n=0 share_of_seg=0.0000%"); return seg
    span = (max(ds)-min(ds)).days+1
    codes = collections.Counter(r[0] for r in rs); dates = collections.Counter(ds)
    sd = sorted(dates)
    maxgap = max(((sd[i+1]-sd[i]).days for i in range(len(sd)-1)), default=0)
    print(f"\n[{label}] n={n} share_of_seg={n/nseg:.4%} ({n}/{nseg}) date_range={min(ds)}..{max(ds)} span_days={span} rows_per_day={n/span:.4f} distinct_dates={len(dates)} date_coverage={len(dates)/span:.4%} max_gap_between_event_dates_days={maxgap}")
    print(f"[{label}] distinct_codes={len(codes)} rows_per_code={n/len(codes):.4f} max_rows_one_code={max(codes.values())} codes_with_1row={sum(1 for v in codes.values() if v==1)} distinct_names={len(set(r[1] for r in rs))} distinct_titles={len(set(r[4] for r in rs))} exact_duplicate_rows={n-len(set(rs))} distinct_code_date={len(set((r[0],d) for d,r in seg))} same_code_date_extra={n-len(set((r[0],d) for d,r in seg))}")
    for i, name in enumerate(["code","name","ts","event_type","title"]):
        empty = sum(1 for r in rs if r[i] in ("", None, 0) or (isinstance(r[i], str) and r[i].strip()==""))
        types_c = dict(collections.Counter(type(r[i]).__name__ for r in rs))
        print(f"[{label}] field_{name} empty={empty} complete_rate={(n-empty)/n:.4%} types={types_c}")
    fmt = collections.Counter("6digit" if re.fullmatch(r"\d{6}", str(r[0])) else "other" for r in rs)
    main = sum(1 for r in rs if str(r[0])[:3] in MAIN3)
    print(f"[{label}] code_format={dict(fmt)} mainboard_prefix_rows={main} mainboard_prefix_share={main/n:.4%} nonmain_prefix_top={collections.Counter(str(r[0])[:3] for r in rs if str(r[0])[:3] not in MAIN3).most_common(5)} code_prefix3_top={collections.Counter(str(r[0])[:3] for r in rs).most_common(8)}")
    print(f"[{label}] ts_ms_mod1000_zero={sum(1 for r in rs if r[2]%1000==0)}/{n} ts_exact_midnight_cst={sum(1 for r in rs if datetime.datetime.fromtimestamp(r[2]/1000,tz).strftime('%H:%M:%S')=='00:00:00')}/{n}")
    tl = [len(r[4]) for r in rs]
    print(f"[{label}] title_len mean={statistics.mean(tl):.2f} median={statistics.median(tl):.1f} p10={pctile(tl,0.1):.1f} p90={pctile(tl,0.9):.1f} min={min(tl)} max={max(tl)}")
    for k in KEYS:
        c = sum(1 for r in rs if k in r[4])
        print(f"[{label}] title_contains_{k} count={c} share={c/n:.4%}")
    for y in range(2020, 2027):
        yr = [(d, r) for d, r in seg if d.year == y]
        if yr:
            print(f"[{label}] year{y} rows={len(yr)} share_of_type={len(yr)/n:.4%} codes={len(set(r[0] for _,r in yr))} distinct_dates={len(set(d for d,_ in yr))} range={min(d for d,_ in yr)}..{max(d for d,_ in yr)}")
        else:
            print(f"[{label}] year{y} rows=0")
    return seg

segs = {}
for segname, segall in [("pre", pre), ("post", post)]:
    for t in ["zengchi", "buyback", "buyback2"]:
        segs[(segname, t)] = describe(f"{segname}_{t}", segall, {t})
    segs[(segname, "zengchi+buyback")] = describe(f"{segname}_zengchi+buyback", segall, {"zengchi", "buyback"})
    segs[(segname, "zengchi+buyback+buyback2")] = describe(f"{segname}_zengchi+buyback+buyback2", segall, {"zengchi", "buyback", "buyback2"})

print("\n[comparison]")
for t in ["zengchi", "buyback", "buyback2", "zengchi+buyback", "zengchi+buyback+buyback2"]:
    a, b = len(segs[("pre", t)]), len(segs[("post", t)])
    print(f"type {t} pre_count={a} pre_share_of_pre={a/len(pre):.4%} post_count={b} post_share_of_post={b/len(post):.4%} share_diff_pp={(b/len(post)-a/len(pre))*100:.2f} post/pre_count_ratio={(b/a if a else float('nan')):.4f}")
# within combined renormalized mix
for segname in ["pre", "post"]:
    comb = len(segs[(segname, "zengchi+buyback")])
    for t in ["zengchi", "buyback"]:
        c = len(segs[(segname, t)])
        print(f"within_combined {segname} {t} {c}/{comb}={c/comb:.4%}")
    comb2 = len(segs[(segname, "zengchi+buyback+buyback2")])
    print(f"within_combined_plus_buyback2 {segname} buyback2 {len(segs[(segname,'buyback2')])}/{comb2}={len(segs[(segname,'buyback2')])/comb2:.4%}")
# code overlap per type
for t in ["zengchi", "buyback", "zengchi+buyback"]:
    a = set(r[0] for _, r in segs[("pre", t)]); b = set(r[0] for _, r in segs[("post", t)])
    print(f"code_overlap {t} overlap={len(a&b)} pre_codes={len(a)} post_codes={len(b)} overlap_share_of_pre={len(a&b)/len(a):.4%} overlap_share_of_post={len(a&b)/len(b):.4%}")
# post yearly combined vs post total share (density stability, record only)
for y in range(2023, 2027):
    tot = sum(1 for d, _ in post if d.year == y)
    comb = sum(1 for d, _ in segs[("post", "zengchi+buyback")] if d.year == y)
    comb2 = sum(1 for d, _ in segs[("post", "zengchi+buyback+buyback2")] if d.year == y)
    print(f"post_year{y} total={tot} zengchi+buyback={comb} share={comb/tot:.4%} plus_buyback2={comb2} share={comb2/tot:.4%}")
print("narrow_gate=HOLD_no_test_no_scan same_caliber_subset_record_only trial_count_this_run=0 formal_pass=0")

print("\n[buyback_vs_buyback2_overlap_post]")
bb = [(d, r) for d, r in post if r[3] == "buyback"]; bb2 = [(d, r) for d, r in post if r[3] == "buyback2"]
for keyname, kf in [("code_ts_title", lambda d, r: (r[0], r[2], r[4])), ("code_date_title", lambda d, r: (r[0], d, r[4])), ("code_date", lambda d, r: (r[0], d)), ("title", lambda d, r: r[4]), ("code", lambda d, r: r[0])]:
    A = set(kf(d, r) for d, r in bb); B = set(kf(d, r) for d, r in bb2)
    print(f"overlap_{keyname} buyback_keys={len(A)} buyback2_keys={len(B)} intersect={len(A&B)} buyback2_keys_in_buyback={len(A&B)/len(B):.4%} buyback2_rows_key_in_buyback={sum(1 for d,r in bb2 if kf(d,r) in A)}/{len(bb2)}")
print("\n[zengchi_title_plan_caliber]")
for segname, segall in [("pre", pre), ("post", post)]:
    z = [r for _, r in segall if r[3] == "zengchi"]
    print(f"{segname}_zengchi n={len(z)} contains_计划={sum(1 for r in z if '计划' in r[4])} ({sum(1 for r in z if '计划' in r[4])/len(z):.4%}) contains_增持计划={sum(1 for r in z if '增持计划' in r[4])} ({sum(1 for r in z if '增持计划' in r[4])/len(z):.4%}) no_计划={sum(1 for r in z if '计划' not in r[4])}")
    b = [r for _, r in segall if r[3] == "buyback"]
    print(f"{segname}_buyback n={len(b)} contains_回购股份={sum(1 for r in b if '回购股份' in r[4])} ({sum(1 for r in b if '回购股份' in r[4])/len(b):.4%}) contains_计划={sum(1 for r in b if '计划' in r[4])}")
