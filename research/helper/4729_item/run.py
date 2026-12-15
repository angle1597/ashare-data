# HELPER 4729: recount zengchi+buyback after excluding buyback2, value-by-value vs 4724.
# Counting only: no return test, no scan. Narrow gate HOLD.
# Safe parse: pickletools opcode walk + primitive stack machine; never pickle.load.
import collections, datetime, hashlib, os, pickletools

PATH = os.path.expanduser("~/workspace/ashare-data/research/data/cache_events5.pkl")
raw = open(PATH, "rb").read()
print(f"file={PATH}")
print(f"size={len(raw)} sha256={hashlib.sha256(raw).hexdigest()}")

MARK = object()
stack, memo = [], {}
for op, arg, _pos in pickletools.genops(raw):
    n = op.name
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

rows = stack[-1]  # each: (code, name, ts_ms, event_type, title)
tz = datetime.timezone(datetime.timedelta(hours=8))
dated = [(datetime.datetime.fromtimestamp(r[2] / 1000, tz).date(), r) for r in rows]
pre = [(d, r) for d, r in dated if d <= datetime.date(2021, 2, 22)]
mid = [(d, r) for d, r in dated if datetime.date(2021, 2, 22) < d < datetime.date(2023, 1, 3)]
post = [(d, r) for d, r in dated if d >= datetime.date(2023, 1, 3)]
print(f"rows={len(rows)} pre_rows={len(pre)} mid_gap_rows={len(mid)} post_rows={len(post)}")
print(f"pre_range={min(d for d,_ in pre)}..{max(d for d,_ in pre)} "
      f"post_range={min(d for d,_ in post)}..{max(d for d,_ in post)} "
      f"gap_days={(min(d for d,_ in post)-max(d for d,_ in pre)).days}")
print("event_types_all=" + ",".join(f"{k}:{v}" for k, v in
      collections.Counter(r[3] for r in rows).most_common()))

def subset(seg, types):
    return [(d, r) for d, r in seg if r[3] in types]

def stats(label, seg_all, types):
    seg = subset(seg_all, types)
    n, nseg = len(seg), len(seg_all)
    if n == 0:
        print(f"[{label}] n=0 share_of_seg=0.0000% (0/{nseg})")
        return seg
    ds = [d for d, _ in seg]
    span = (max(ds) - min(ds)).days + 1
    cd = collections.Counter((r[0], d) for d, r in seg)
    per_cd = collections.Counter(cd.values())
    # code-dates carrying both zengchi and buyback
    types_by_cd = collections.defaultdict(set)
    for d, r in seg:
        types_by_cd[(r[0], d)].add(r[3])
    both = sum(1 for s in types_by_cd.values() if {"zengchi", "buyback"} <= s)
    print(f"[{label}] n={n} share_of_seg={n/nseg:.4%} ({n}/{nseg}) "
          f"date_range={min(ds)}..{max(ds)} span_days={span} rows_per_day={n/span:.4f} "
          f"distinct_dates={len(set(ds))} date_coverage={len(set(ds))/span:.4%}")
    print(f"[{label}] distinct_codes={len(set(r[0] for _,r in seg))} "
          f"distinct_code_date={len(cd)} same_code_date_extra={n-len(cd)} "
          f"merged_rows_per_code_date={n/len(cd):.4f} max_rows_one_code_date={max(cd.values())} "
          f"code_dates_with_1row={per_cd.get(1,0)} with_2rows={per_cd.get(2,0)} "
          f"with_3plus_rows={sum(v for k,v in per_cd.items() if k>=3)} "
          f"code_dates_both_zengchi_and_buyback={both}")
    for y in range(2020, 2027):
        yr = [(d, r) for d, r in seg if d.year == y]
        print(f"[{label}] year{y} rows={len(yr)} codes={len(set(r[0] for _,r in yr))} "
              f"distinct_dates={len(set(d for d,_ in yr))} "
              f"distinct_code_date={len(set((r[0],d) for d,r in yr))}")
    return seg

segs = {}
for segname, segall in (("pre", pre), ("post", post)):
    for t in ("zengchi", "buyback", "buyback2"):
        segs[(segname, t)] = stats(f"{segname}_{t}", segall, {t})
    # the 4729 subset: buyback2 excluded
    segs[(segname, "excl")] = stats(f"{segname}_zengchi+buyback_excl_buyback2",
                                    segall, {"zengchi", "buyback"})
    segs[(segname, "incl")] = stats(f"{segname}_zengchi+buyback+buyback2",
                                    segall, {"zengchi", "buyback", "buyback2"})

print("\n[exclusion_effect]")
for segname, segall in (("pre", pre), ("post", post)):
    excl, incl = len(segs[(segname, "excl")]), len(segs[(segname, "incl")])
    b2 = len(segs[(segname, "buyback2")])
    print(f"{segname} excl_n={excl} incl_n={incl} removed_buyback2={b2} "
          f"removed_share_of_incl={(b2/incl if incl else 0):.4%} "
          f"excl_share_of_seg={excl/len(segall):.4%} incl_share_of_seg={incl/len(segall):.4%} "
          f"share_diff_pp={(excl-incl)/len(segall)*100:.2f}")
    for t in ("zengchi", "buyback"):
        c = len(segs[(segname, t)])
        print(f"{segname} within_excl {t} {c}/{excl}={(c/excl if excl else 0):.4%}")
    cd_excl = len(set((r[0], d) for d, r in segs[(segname, "excl")]))
    cd_incl = len(set((r[0], d) for d, r in segs[(segname, "incl")]))
    print(f"{segname} distinct_code_date excl={cd_excl} incl={cd_incl} "
          f"extra_excl={excl-cd_excl} extra_incl={incl-cd_incl}")

# buyback2 duplication recheck (post): every buyback2 key already in buyback?
bb = {(r[0], r[2], r[4]) for _, r in segs[("post", "buyback")]}
bb2 = [(d, r) for d, r in segs[("post", "buyback2")]]
hit = sum(1 for _, r in bb2 if (r[0], r[2], r[4]) in bb)
print(f"\nbuyback2_post_rows={len(bb2)} key_code_ts_title_in_buyback={hit}/{len(bb2)} "
      f"={hit/len(bb2):.4%}" if bb2 else "\nbuyback2_post_rows=0")

# value-by-value comparison against 4724 output.txt numbers
def cnt(segname, key):
    return len(segs[(segname, key)])
def share(segname, key, segall):
    return f"{cnt(segname,key)/len(segall):.4%}"
def cd_count(segname, key):
    return len(set((r[0], d) for d, r in segs[(segname, key)]))
def codes(segname, key):
    return len(set(r[0] for _, r in segs[(segname, key)]))
def dates(segname, key):
    return len(set(d for d, _ in segs[(segname, key)]))
def yr(segname, key, y):
    return sum(1 for d, _ in segs[(segname, key)] if d.year == y)

checks = [
    ("rows", 38532, len(rows)), ("pre_rows", 422, len(pre)),
    ("mid_gap_rows", 0, len(mid)), ("post_rows", 38110, len(post)),
    ("pre_zengchi_n", 232, cnt("pre", "zengchi")),
    ("pre_buyback_n", 190, cnt("pre", "buyback")),
    ("pre_buyback2_n", 0, cnt("pre", "buyback2")),
    ("pre_excl_n", 422, cnt("pre", "excl")),
    ("post_zengchi_n", 3486, cnt("post", "zengchi")),
    ("post_buyback_n", 2042, cnt("post", "buyback")),
    ("post_buyback2_n", 1446, cnt("post", "buyback2")),
    ("post_excl_n", 5528, cnt("post", "excl")),
    ("post_incl_n", 6974, cnt("post", "incl")),
    ("pre_excl_share", "100.0000%", share("pre", "excl", pre)),
    ("post_zengchi_share", "9.1472%", share("post", "zengchi", post)),
    ("post_buyback_share", "5.3582%", share("post", "buyback", post)),
    ("post_buyback2_share", "3.7943%", share("post", "buyback2", post)),
    ("post_excl_share", "14.5054%", share("post", "excl", post)),
    ("post_incl_share", "18.2997%", share("post", "incl", post)),
    ("post_within_excl_zengchi", "63.0608%",
     f"{cnt('post','zengchi')/cnt('post','excl'):.4%}"),
    ("post_within_excl_buyback", "36.9392%",
     f"{cnt('post','buyback')/cnt('post','excl'):.4%}"),
    ("pre_excl_distinct_codes", 269, codes("pre", "excl")),
    ("post_excl_distinct_codes", 1677, codes("post", "excl")),
    ("pre_excl_distinct_dates", 52, dates("pre", "excl")),
    ("post_excl_distinct_dates", 1013, dates("post", "excl")),
    ("pre_excl_distinct_code_date", 401, cd_count("pre", "excl")),
    ("post_excl_distinct_code_date", 5370, cd_count("post", "excl")),
    ("post_incl_distinct_code_date", 5370, cd_count("post", "incl")),
    ("pre_excl_same_code_date_extra", 21, cnt("pre", "excl") - cd_count("pre", "excl")),
    ("post_excl_same_code_date_extra", 158, cnt("post", "excl") - cd_count("post", "excl")),
    ("post_incl_same_code_date_extra", 1604, cnt("post", "incl") - cd_count("post", "incl")),
    ("post_excl_year2023", 1021, yr("post", "excl", 2023)),
    ("post_excl_year2024", 2100, yr("post", "excl", 2024)),
    ("post_excl_year2025", 1219, yr("post", "excl", 2025)),
    ("post_excl_year2026", 1188, yr("post", "excl", 2026)),
    ("post_zengchi_year2023", 647, yr("post", "zengchi", 2023)),
    ("post_zengchi_year2024", 1255, yr("post", "zengchi", 2024)),
    ("post_zengchi_year2025", 847, yr("post", "zengchi", 2025)),
    ("post_zengchi_year2026", 737, yr("post", "zengchi", 2026)),
    ("post_buyback_year2023", 374, yr("post", "buyback", 2023)),
    ("post_buyback_year2024", 845, yr("post", "buyback", 2024)),
    ("post_buyback_year2025", 372, yr("post", "buyback", 2025)),
    ("post_buyback_year2026", 451, yr("post", "buyback", 2026)),
    ("buyback2_key_in_buyback", "1446/1446", f"{hit}/{len(bb2)}"),
]
print("\n[vs_4724_value_by_value]")
bad = 0
for label, expected, actual in checks:
    ok = expected == actual
    bad += 0 if ok else 1
    print(f"{label} 4724={expected} 4729={actual} match={'YES' if ok else 'NO'}")
print(f"checks_total={len(checks)} mismatches={bad}")
print("narrow_gate=HOLD_no_return_test_no_scan trial_count_this_run=0 formal_pass=0")
