# HELPER 4754: feasibility audit of zengchi+buyback merged code-dates (post-gap).
# Feasibility ONLY: no return test, no parameter scan, no preregistration decision data beyond counts.
# Safe parse: pickletools opcode walk + primitive stack machine; never pickle.load (zero execution).
import collections, datetime, hashlib, os, pickletools, statistics

PATH = os.path.expanduser("~/workspace/ashare-data/research/data/cache_events5.pkl")
TODAY = datetime.date(2026, 12, 16)
raw = open(PATH, "rb").read()
print(f"file={PATH}")
print(f"size={len(raw)} sha256={hashlib.sha256(raw).hexdigest()}")

MARK = object()
stack, memo = [], {}
opcodes = collections.Counter()
for op, arg, _pos in pickletools.genops(raw):
    n = op.name
    opcodes[n] += 1
    if n in ("PROTO", "FRAME", "STOP"):
        continue
    if n == "EMPTY_LIST":
        stack.append([])
    elif n == "MARK":
        stack.append(MARK)
    elif n in ("SHORT_BINUNICODE", "BINUNICODE", "UNICODE", "LONG1", "LONG",
               "BININT", "BININT1", "BININT2"):
        stack.append(arg)
    elif n == "MEMOIZE":
        memo[len(memo)] = stack[-1]
    elif n in ("BINGET", "LONG_BINGET", "GET"):
        stack.append(memo[int(arg)])
    elif n == "TUPLE":
        items = []
        while stack[-1] is not MARK:
            items.append(stack.pop())
        stack.pop()
        stack.append(tuple(reversed(items)))
    elif n == "APPENDS":
        items = []
        while stack[-1] is not MARK:
            items.append(stack.pop())
        stack.pop()
        stack[-1].extend(reversed(items))
    elif n == "APPEND":
        v = stack.pop()
        stack[-1].append(v)
    else:
        raise SystemExit(f"unexpected opcode {n} - abort")
print("opcodes=" + ",".join(f"{k}:{v}" for k, v in sorted(opcodes.items())))
print(f"dangerous_opcodes_GLOBAL_REDUCE_BUILD={sum(opcodes[k] for k in ('GLOBAL','STACK_GLOBAL','REDUCE','BUILD','OBJ','INST','NEWOBJ'))}")

rows = stack[-1]  # each: (code, name, ts_ms, event_type, title)
tz = datetime.timezone(datetime.timedelta(hours=8))
print(f"rows={len(rows)} arity_dist={dict(collections.Counter(len(r) for r in rows))}")
print(f"field_types={[type(x).__name__ for x in rows[0]]} fields=code,name,ts_ms,event_type,title")
print("amount_ratio_progress_disclosure_time_fields=absent (only 5 fields above)")

dated = [(datetime.datetime.fromtimestamp(r[2] / 1000, tz), r) for r in rows]
pre = [(dt, r) for dt, r in dated if dt.date() <= datetime.date(2021, 2, 22)]
mid = [(dt, r) for dt, r in dated if datetime.date(2021, 2, 22) < dt.date() < datetime.date(2023, 1, 3)]
post = [(dt, r) for dt, r in dated if dt.date() >= datetime.date(2023, 1, 3)]
print(f"pre_rows={len(pre)} mid_gap_rows={len(mid)} post_rows={len(post)}")
print(f"gap=2021-02-23..2023-01-02 gap_days={(min(dt.date() for dt,_ in post)-max(dt.date() for dt,_ in pre)).days}")
print(f"max_date_all={max(dt.date() for dt,_ in dated)} today={TODAY} age_days={(TODAY-max(dt.date() for dt,_ in dated)).days}")

# subset: zengchi+buyback, buyback2 excluded (4729)
def subset(seg):
    return [(dt, r) for dt, r in seg if r[3] in ("zengchi", "buyback")]

for label, segall in (("pre", pre), ("post", post)):
    seg = subset(segall)
    cd = collections.Counter((r[0], dt.date()) for dt, r in seg)
    ds = [dt.date() for dt, _ in seg]
    print(f"[{label}] rows={len(seg)} distinct_code_date={len(cd)} distinct_codes={len(set(r[0] for _,r in seg))} "
          f"date_range={min(ds)}..{max(ds)} distinct_dates={len(set(ds))} span_days={(max(ds)-min(ds)).days+1}")

seg = subset(post)
cd_keys = sorted(set((r[0], dt.date()) for dt, r in seg))
print(f"\n[post_merged] code_dates={len(cd_keys)} rows={len(seg)} extra_rows={len(seg)-len(cd_keys)}")
by_year = collections.Counter(d.year for _, d in cd_keys)
rows_year = collections.Counter(dt.year for dt, _ in seg)
for y in sorted(by_year):
    print(f"[post_merged] year{y} code_dates={by_year[y]} rows={rows_year[y]} share_code_dates={by_year[y]/len(cd_keys):.4%}")
for t in ("zengchi", "buyback"):
    s = [(dt, r) for dt, r in seg if r[3] == t]
    print(f"[post_type] {t} rows={len(s)} code_dates={len(set((r[0],dt.date()) for dt,r in s))} codes={len(set(r[0] for _,r in s))}")
both = 0
types_by_cd = collections.defaultdict(set)
for dt, r in seg:
    types_by_cd[(r[0], dt.date())].add(r[3])
both = sum(1 for s in types_by_cd.values() if s == {"zengchi", "buyback"})
print(f"[post_merged] code_dates_both_types={both} share={both/len(cd_keys):.4%}")

# weekly capacity (for weekly equal-weight t feasibility; counts only)
weeks = collections.Counter((d.isocalendar()[0], d.isocalendar()[1]) for _, d in cd_keys)
wv = sorted(weeks.values())
print(f"\n[weeks] distinct_iso_weeks_with_events={len(weeks)} code_dates_per_week mean={statistics.mean(wv):.4f} "
      f"median={statistics.median(wv)} min={wv[0]} max={wv[-1]} weeks_with_1={sum(1 for v in wv if v==1)}")
top5 = sum(sorted(wv, reverse=True)[:5])
print(f"[weeks] top5_weeks_code_dates={top5} share={top5/len(cd_keys):.4%}")

# two-segment and odd/even split-half capacity (counts only, no returns)
seg_a = [k for k in cd_keys if k[1] <= datetime.date(2024, 12, 31)]
seg_b = [k for k in cd_keys if k[1] >= datetime.date(2025, 1, 1)]
print(f"[two_segment] 2023-2024_code_dates={len(seg_a)} ({len(seg_a)/len(cd_keys):.4%}) "
      f"2025-2026_code_dates={len(seg_b)} ({len(seg_b)/len(cd_keys):.4%})")
for name, part in (("odd_last_digit", [k for k in cd_keys if int(k[0][-1]) % 2 == 1]),
                   ("even_last_digit", [k for k in cd_keys if int(k[0][-1]) % 2 == 0])):
    print(f"[split_half_capacity] {name} code_dates={len(part)} share={len(part)/len(cd_keys):.4%} "
          f"codes={len(set(c for c,_ in part))}")

# disclosure-time availability: ts time-of-day
times = collections.Counter(dt.strftime("%H:%M:%S") for dt, _ in seg)
midnight = times.get("00:00:00", 0)
print(f"\n[disclosure_time] post_rows={len(seg)} ts_at_beijing_midnight={midnight} share={midnight/len(seg):.4%} "
      f"non_midnight={len(seg)-midnight} distinct_times={len(times)}")
print("[disclosure_time] non_midnight_time_dist=" +
      ",".join(f"{k}:{v}" for k, v in times.most_common() if k != "00:00:00"))
print(f"[disclosure_time] ts_ms_remainder_nonzero={sum(1 for _,r in seg if r[2] % 1000 != 0)}")
wd = collections.Counter(dt.weekday() for dt, _ in seg)  # Mon=0
print("[weekday_rows] " + ",".join(f"{k}:{wd.get(k,0)}" for k in range(7)) +
      f" weekend_rows={wd.get(5,0)+wd.get(6,0)} weekend_share={(wd.get(5,0)+wd.get(6,0))/len(seg):.4%}")
cd_wd = collections.Counter(d.weekday() for _, d in cd_keys)
print(f"[weekday_code_dates] weekend={cd_wd.get(5,0)+cd_wd.get(6,0)} share={(cd_wd.get(5,0)+cd_wd.get(6,0))/len(cd_keys):.4%}")

# stage heterogeneity from titles (feasibility of defining a clean narrow gate; counts only)
for kw in ("计划", "进展", "实施", "完成", "注销", "股权激励", "控股股东", "实际控制人", "董事", "高级管理人员"):
    for t in ("zengchi", "buyback"):
        s = [r for _, r in seg if r[3] == t]
        c = sum(1 for r in s if kw in r[4])
        print(f"[title_kw] {t} contains_{kw}={c}/{len(s)}={c/len(s):.4%}")

# repeat / overlap contamination for a 10-day window (counts only)
per_code = collections.Counter(c for c, _ in cd_keys)
print(f"\n[repeats] codes={len(per_code)} code_dates_per_code mean={statistics.mean(per_code.values()):.4f} "
      f"max={max(per_code.values())} codes_with_1={sum(1 for v in per_code.values() if v==1)} "
      f"codes_with_5plus={sum(1 for v in per_code.values() if v>=5)}")
by_code_dates = collections.defaultdict(list)
for c, d in cd_keys:
    by_code_dates[c].append(d)
overlap10 = overlap30 = 0
for c, ds in by_code_dates.items():
    ds = sorted(ds)
    for i, d in enumerate(ds):
        if i and (d - ds[i-1]).days <= 10:
            overlap10 += 1
        if i and (d - ds[i-1]).days <= 30:
            overlap30 += 1
print(f"[repeats] code_dates_with_prior_same_code_within_10cal_days={overlap10} share={overlap10/len(cd_keys):.4%} "
      f"within_30cal_days={overlap30} share={overlap30/len(cd_keys):.4%}")

# universe proxies available in cache
main_prefix = ("600", "601", "603", "605", "000", "001", "002", "003")
mp = sum(1 for c, _ in cd_keys if c[:3] in main_prefix)
print(f"\n[universe] mainboard_prefix_code_dates={mp}/{len(cd_keys)}={mp/len(cd_keys):.4%} "
      f"code_len6_digits={sum(1 for c,_ in cd_keys if len(c)==6 and c.isdigit())}")
print("[universe] point_in_time_isST=absent delisted_flag=absent suspension_flag=absent (fail-closed unverifiable from cache)")
dec = [k for k in cd_keys if k[1] >= datetime.date(2026, 12, 1)]
print(f"[freshness] post_code_dates_2026_12={len(dec)} max_code_date={max(d for _,d in cd_keys)} "
      f"age_days_vs_today={(TODAY-max(d for _,d in cd_keys)).days}")
print("\nverdict_inputs: sample_size=see_post_merged usable_window=post_gap_only disclosure_time=see_above")
print("returns_tested=0 parameter_scan=0 formal_pass=0")
