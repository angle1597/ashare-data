# HELPER 4714: cache_events5.pkl 2022 zero-sample gap cause check (read-only, cont. 4709).
# Safety: no pickle.load. pickletools.genops + stack machine, primitives only (same as 4709).
import pickletools, collections, datetime, os, hashlib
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
print(f"rows={len(rows)} arity_dist={dict(collections.Counter(len(r) for r in rows))}")
tz = datetime.timezone(datetime.timedelta(hours=8))
def d_of(r): return datetime.datetime.fromtimestamp(r[2]/1000, tz).date()
dates = [d_of(r) for r in rows]
# field completeness
for i, name in enumerate(["code","name","ts_ms","event_type","title"]):
    empty = sum(1 for r in rows if r[i] in ("", None, 0))
    types = dict(collections.Counter(type(r[i]).__name__ for r in rows))
    print(f"field{i}_{name} empty_or_zero={empty} types={types}")
print(f"ts_ms_min={min(r[2] for r in rows)} ts_ms_max={max(r[2] for r in rows)}")
print(f"min_date={min(dates)} max_date={max(dates)} distinct_codes={len(set(r[0] for r in rows))}")
print(f"exact_duplicate_rows={len(rows)-len(set(rows))}")
print(f"rows_sorted_by_ts={all(rows[i][2]<=rows[i+1][2] for i in range(len(rows)-1))}")
by_year = collections.Counter(d.year for d in dates)
print("by_year=" + ",".join(f"{y}:{by_year.get(y,0)}" for y in range(2020, 2027)))
bym = collections.Counter((d.year, d.month) for d in dates)
print("by_ym_2020_12_to_2023_12=" + ",".join(f"{y}-{m:02d}:{bym.get((y,m),0)}" for y in range(2020,2024) for m in range(1,13) if not (y==2020 and m<12)))
# boundary around gap
pre = [(d, r) for d, r in zip(dates, rows) if d.year <= 2021]
post = [(d, r) for d, r in zip(dates, rows) if d.year >= 2023]
print(f"pre2022_rows={len(pre)} pre2022_max_date={max(d for d,_ in pre)}")
print(f"post2022_rows={len(post)} post2022_min_date={min(d for d,_ in post)}")
print(f"gap_days={(min(d for d,_ in post)-max(d for d,_ in pre)).days}")
print("last5_pre2022=" + " | ".join(f"{d} {r[0]} {r[3]}" for d, r in sorted(pre)[-5:]))
print("first5_post2022=" + " | ".join(f"{d} {r[0]} {r[3]}" for d, r in sorted(post)[:5]))
for y in range(2020, 2027):
    yr = [r for d, r in zip(dates, rows) if d.year == y]
    if yr:
        print(f"year{y} rows={len(yr)} codes={len(set(r[0] for r in yr))} types={len(set(r[3] for r in yr))} min={min(d_of(r) for r in yr)} max={max(d_of(r) for r in yr)}")
    else:
        print(f"year{y} rows=0 codes=0 types=0")
# event types present pre vs post (is 2022 missing for all types?)
print("types_pre2022=" + ",".join(f"{k}:{v}" for k, v in collections.Counter(r[3] for _, r in pre).most_common()))
print("types_2023=" + ",".join(f"{k}:{v}" for k, v in collections.Counter(r[3] for d, r in zip(dates, rows) if d.year==2023).most_common()))
# titles containing 2022 as sanity (not date evidence)
print(f"titles_containing_2022={sum(1 for r in rows if '2022' in r[4])}")
print("cause=UNVERIFIED_no_metadata_in_file narrow_gate=HOLD_no_test trial_count_this_run=0 formal_pass=0")
