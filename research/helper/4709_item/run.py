# HELPER 4709: cache_events5.pkl announcement-date freshness check (read-only).
# Safety: no pickle.load (would execute). Parse opcodes with pickletools.genops
# and reconstruct only primitive list/tuple/str/int via a stack machine.
# Opcode inventory shows no GLOBAL/REDUCE/BUILD, so nothing is executed.
import pickletools, collections, datetime, os, hashlib
P = os.path.expanduser("~/workspace/ashare-data/research/data/cache_events5.pkl")
TODAY = datetime.date(2026, 12, 16)
data = open(P, "rb").read()
st = os.stat(P)
print(f"file={P}")
print(f"size={st.st_size} mtime_utc={datetime.datetime.fromtimestamp(st.st_mtime, datetime.timezone.utc):%Y-%m-%d %H:%M} sha256={hashlib.sha256(data).hexdigest()}")
ops = collections.Counter()
stack, memo = [], {}
MARK = object()
for op, arg, pos in pickletools.genops(data):
    ops[op.name] += 1
    n = op.name
    if n in ("PROTO", "FRAME", "STOP"):
        pass
    elif n == "EMPTY_LIST":
        stack.append([])
    elif n == "MARK":
        stack.append(MARK)
    elif n in ("SHORT_BINUNICODE", "BINUNICODE", "UNICODE"):
        stack.append(arg)
    elif n in ("LONG1", "LONG", "BININT", "BININT1", "BININT2"):
        stack.append(arg)
    elif n == "MEMOIZE":
        memo[len(memo)] = stack[-1]
    elif n in ("BINGET", "LONG_BINGET", "GET"):
        stack.append(memo[int(arg)])
    elif n == "TUPLE":
        items = []
        while stack[-1] is not MARK:
            items.append(stack.pop())
        stack.pop(); stack.append(tuple(reversed(items)))
    elif n == "APPENDS":
        items = []
        while stack[-1] is not MARK:
            items.append(stack.pop())
        stack.pop(); stack[-1].extend(reversed(items))
    elif n == "APPEND":
        v = stack.pop(); stack[-1].append(v)
    else:
        raise SystemExit(f"unexpected opcode {n} - abort, do not load")
print("opcodes=" + ",".join(f"{k}:{v}" for k, v in ops.most_common()))
rows = stack[-1]
print(f"top_type={type(rows).__name__} rows={len(rows)}")
print(f"row_type={type(rows[0]).__name__} arity_dist={dict(collections.Counter(len(r) for r in rows))}")
print(f"field_types={[type(x).__name__ for x in rows[0]]}")
print(f"sample_row0={rows[0]}")
tz = datetime.timezone(datetime.timedelta(hours=8))
dates = [datetime.datetime.fromtimestamp(r[2]/1000, tz).date() for r in rows]
print(f"date_field=index2_ms_epoch min_date={min(dates)} max_date={max(dates)}")
print(f"today={TODAY} max_date_age_days={(TODAY-max(dates)).days}")
print(f"count_2026_12={sum(1 for d in dates if d.year==2026 and d.month==12)}")
print(f"count_after_max_to_today_missing_days={(TODAY-max(dates)).days} (2026-12-08..2026-12-16 no samples)")
print("by_year=" + ",".join(f"{y}:{c}" for y, c in sorted(collections.Counter(d.year for d in dates).items())))
print("by_ym_tail=" + ",".join(f"{y}-{m:02d}:{c}" for (y, m), c in sorted(collections.Counter((d.year, d.month) for d in dates).items())[-6:]))
print("event_type_dist=" + ",".join(f"{k}:{v}" for k, v in collections.Counter(r[3] for r in rows).most_common()))
print(f"distinct_codes={len(set(r[0] for r in rows))}")
print("verdict=EXPIRED_FOR_CURRENT_NARROW_GATE_HOLD_no_test trial_count_this_run=0 formal_pass=0")
