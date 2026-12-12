#!/usr/bin/env python3
"""892: 888 extreme limit-down days (>=100) aligned day-by-day vs cold gate-closed
spells (884 ten spells) and panic trigger days (limit-down >=50).
Descriptive only, zero new parameters, no rule.
dn recomputed with 888 definitions:
 872 spells (data-3y, unadjusted): ret=close/prev_close-1; dn if ret<=-9.5%
     and close<=low*1.001 and volume>0 and |ret|<=25%. Market count, ST not excluded.
 878 spells (panel, adjusted, suspension ffill): R=Cf/Cf_prev-1; dn if traded
     and R<=-9.5% and Cf<=Lf*1.001 (Lf missing filled with Cf).
Full-calendar dn per source is also computed so previous/next panic day can
fall outside the spell. Sources are never mixed for a given spell.
"""
import hashlib, os, statistics as st
import numpy as np
import pandas as pd

DATA3Y = os.environ.get("DATA3Y_CSV", os.path.expanduser(
    "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"))
PANEL = os.path.join(os.environ.get("W4_DATA_DIR", os.path.expanduser(
    "~/workspace/18w-work/data")), "cache_full5_v2.npz")

# rank, spell, start, end, src  (884 final table A; 888 same list)
SPELLS = [
    (1, 43, "2024-04-10", "2024-04-26", "872"),
    (2, 58, "2025-03-27", "2025-04-21", "872"),
    (3, 77, "2026-09-24", "2026-11-09", "872"),
    (4, 75, "2026-05-20", "2026-07-30", "872"),
    (5, 50, "2024-09-06", "2024-09-18", "872"),
    (6, 44, "2024-05-23", "2024-07-30", "872"),
    (7, 16, "2022-07-15", "2022-07-15", "878"),
    (8, 23, "2022-12-16", "2023-01-03", "878"),
    (9, 72, "2026-03-13", "2026-04-07", "872"),
    (10, 14, "2022-04-08", "2022-05-12", "878"),
]
# 888 DAILY888A sequences, for reconciliation only
DN888 = {
    43: [20,14,11,258,724,1,4,9,25,18,3,6,2],
    58: [22,23,31,8,11,28,2342,130,6,0,7,2,11,5,2,12,11],
    77: [14,62,12,12,15,11,27,11,12,28,13,27,7,5,60,9,28,32,7,55,98,8,21,11,0,16,2],
    75: [24,28,5,17,19,22,8,57,23,17,13,7,12,35,10,28,33,16,4,7,1,14,6,44,13,21,40,39,8,9,43,21,50,46,51,12,10,183,28,45,43,209,251,28,11,2,25,5,51,11,91],
    50: [2,10,18,15,5,10,10],
    44: [5,10,13,8,10,13,5,28,15,6,68,6,7,4,2,3,4,0,1,7,10,21,13,2,6,8,7,3,4,7,3,6,8,21,0,5,6,2,5,3,2,5,4,17,3,4,0,0],
    16: [36],
    23: [4,17,32,8,8,18,3,6,4,6,1,2],
    72: [13,8,11,4,7,18,83,1,1,12,2,11,4,6,8,30,5],
    14: [18,46,17,46,10,39,39,17,11,72,68,720,218,29,38,2,9,14,1,2,5,7],
}

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

def dn_series_872():
    df = pd.read_csv(DATA3Y, usecols=["date", "close", "low", "volume", "prev_close"])
    ret = df["close"] / df["prev_close"] - 1
    is_dn = (ret <= -0.095) & (df["close"] <= df["low"] * 1.001) & \
            (df["volume"] > 0) & (ret.abs() <= 0.25)
    s = is_dn.groupby(df["date"]).sum().astype(int)
    print(f"DATA892_872 rows={len(df)} dates={s.index.min()}..{s.index.max()} trading_days={len(s)}")
    return list(s.index), s.values

def dn_series_878():
    z = np.load(PANEL)
    C, L, V, days = z["C"], z["L"], z["V"], [str(d) for d in z["days"]]
    Cf = pd.DataFrame(C).ffill().values
    Lf = np.where(np.isnan(L), Cf, L)
    R = np.full_like(Cf, np.nan)
    R[1:] = Cf[1:] / Cf[:-1] - 1
    traded = ~np.isnan(V) & (V > 0)
    is_dn = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
    dn = is_dn.sum(axis=1).astype(int)
    print(f"PANEL892 {C.shape[0]}x{C.shape[1]} {days[0]}..{days[-1]}")
    return days, dn

def main():
    print(f"MANIFEST892 data3y {os.path.basename(DATA3Y)} sha256={sha(DATA3Y)}")
    print(f"MANIFEST892 panel {os.path.basename(PANEL)} sha256={sha(PANEL)}")
    series = {"872": dn_series_872(), "878": dn_series_878()}
    for src, (days, dn) in series.items():
        print(f"FULL892 src={src} days={len(days)} panic_ge50={int((dn>=50).sum())} "
              f"extreme_ge100={int((dn>=100).sum())}")

    events = []  # one per >=100 day inside the ten spells
    total_days = total_ge50 = total_ge100 = 0
    for rank, spell, start, end, src in SPELLS:
        days, dn = series[src]
        idx = [i for i, d in enumerate(days) if start <= d <= end]
        assert days[idx[0]] == start and days[idx[-1]] == end, (spell, days[idx[0]], days[idx[-1]])
        seq = [int(dn[i]) for i in idx]
        ok = seq == DN888[spell]
        print(f"SPELL892 rank={rank} spell={spell} {start}..{end} len={len(seq)} src={src} "
              f"dn_match888={'PASS' if ok else 'FAIL'} ge50={sum(v>=50 for v in seq)} "
              f"ge100={sum(v>=100 for v in seq)}")
        assert ok, spell
        total_days += len(seq)
        total_ge50 += sum(v >= 50 for v in seq)
        total_ge100 += sum(v >= 100 for v in seq)
        panic_idx = [i for i in range(len(days)) if dn[i] >= 50]
        for pos0, gi in enumerate(idx):
            if dn[gi] < 100:
                continue
            pos, length = pos0 + 1, len(seq)
            prev_p = [p for p in panic_idx if p < gi]
            next_p = [p for p in panic_idx if p > gi]
            pp, np_ = (prev_p[-1] if prev_p else None), (next_p[0] if next_p else None)
            # consecutive >=50 run containing this day, within spell
            a = pos0
            while a - 1 >= 0 and seq[a - 1] >= 50:
                a -= 1
            b = pos0
            while b + 1 < length and seq[b + 1] >= 50:
                b += 1
            ev = dict(rank=rank, spell=spell, src=src, date=days[gi], dn=int(dn[gi]),
                      pos=pos, length=length, rel=pos / length,
                      from_start=pos - 1, to_end=length - pos,
                      prev_dn=seq[pos0 - 1] if pos0 > 0 else None,
                      next_dn=seq[pos0 + 1] if pos0 + 1 < length else None,
                      prev_panic_gap=(gi - pp) if pp is not None else None,
                      prev_panic_date=days[pp] if pp is not None else None,
                      prev_panic_dn=int(dn[pp]) if pp is not None else None,
                      prev_panic_in_spell=(pp in idx) if pp is not None else None,
                      next_panic_gap=(np_ - gi) if np_ is not None else None,
                      next_panic_date=days[np_] if np_ is not None else None,
                      next_panic_dn=int(dn[np_]) if np_ is not None else None,
                      next_panic_in_spell=(np_ in idx) if np_ is not None else None,
                      run_len=b - a + 1, run_pos=pos0 - a + 1,
                      panic_before=sum(1 for v in seq[:pos0] if v >= 50),
                      panic_after=sum(1 for v in seq[pos0 + 1:] if v >= 50),
                      panic_spell=sum(1 for v in seq if v >= 50))
            events.append(ev)
            print(f"EVENT892 date={ev['date']} dn={ev['dn']} rank={rank} spell={spell} src={src} "
                  f"pos={pos}/{length} rel={ev['rel']:.4f} from_start={ev['from_start']} to_end={ev['to_end']} "
                  f"prev_dn={ev['prev_dn']} next_dn={ev['next_dn']} "
                  f"prev_panic={ev['prev_panic_date']}({ev['prev_panic_dn']}) gap={ev['prev_panic_gap']} in_spell={ev['prev_panic_in_spell']} "
                  f"next_panic={ev['next_panic_date']}({ev['next_panic_dn']}) gap={ev['next_panic_gap']} in_spell={ev['next_panic_in_spell']} "
                  f"panic_run={ev['run_pos']}/{ev['run_len']} panic_before={ev['panic_before']} panic_after={ev['panic_after']} panic_spell={ev['panic_spell']}")

    print(f"POOL892 spell_days={total_days} ge50={total_ge50} ge100={total_ge100} "
          f"ge100_share_of_ge50={total_ge100/total_ge50:.4f} ge100_share_of_days={total_ge100/total_days:.4f}")
    spells_with = sorted({e['spell'] for e in events})
    print(f"SUM892 events={len(events)} spells_with_ge100={spells_with} n_spells={len(spells_with)}/10")
    rels = [e['rel'] for e in events]
    print(f"SUM892 rel_pos mean={st.mean(rels):.4f} med={st.median(rels):.4f} min={min(rels):.4f} max={max(rels):.4f}")
    print(f"SUM892 from_start mean={st.mean([e['from_start'] for e in events]):.4f} med={st.median([e['from_start'] for e in events]):.1f} "
          f"to_end mean={st.mean([e['to_end'] for e in events]):.4f} med={st.median([e['to_end'] for e in events]):.1f}")
    print(f"SUM892 in_first3={sum(e['pos']<=3 for e in events)}/{len(events)} "
          f"in_first_half={sum(e['rel']<=0.5 for e in events)}/{len(events)} "
          f"in_last3={sum(e['to_end']<=2 for e in events)}/{len(events)}")
    print(f"SUM892 prev_panic_gap med={st.median([e['prev_panic_gap'] for e in events]):.1f} "
          f"values={sorted(e['prev_panic_gap'] for e in events)} "
          f"prev_panic_in_spell={sum(e['prev_panic_in_spell'] for e in events)}/{len(events)}")
    print(f"SUM892 next_panic_gap med={st.median([e['next_panic_gap'] for e in events]):.1f} "
          f"values={sorted(e['next_panic_gap'] for e in events)} "
          f"next_panic_in_spell={sum(e['next_panic_in_spell'] for e in events)}/{len(events)}")
    print(f"SUM892 panic_run_len values={sorted(e['run_len'] for e in events)} "
          f"isolated_run1={sum(e['run_len']==1 for e in events)}/{len(events)}")
    print(f"SUM892 prev_dn med={st.median([e['prev_dn'] for e in events if e['prev_dn'] is not None]):.1f} "
          f"next_dn med={st.median([e['next_dn'] for e in events if e['next_dn'] is not None]):.1f} "
          f"next_dn_ge50={sum((e['next_dn'] or 0)>=50 for e in events)}/{len(events)} "
          f"prev_dn_ge50={sum((e['prev_dn'] or 0)>=50 for e in events)}/{len(events)}")
    # gaps between successive >=100 days within same spell (trading days, spell calendar)
    from collections import defaultdict
    by_spell = defaultdict(list)
    for e in events:
        by_spell[e['spell']].append(e)
    for spell, evs in sorted(by_spell.items()):
        gaps = [evs[i+1]['pos'] - evs[i]['pos'] for i in range(len(evs) - 1)]
        print(f"GAP892 spell={spell} n={len(evs)} dates={[e['date'] for e in evs]} pos={[e['pos'] for e in evs]} gaps={gaps}")
    print("NOTE892 panic trigger = limit-down >=50 (task/legacy definition); >=100 days are a subset, "
          "so each event day is itself a panic trigger day; prev/next panic exclude the day itself")
    print("NOTE892 prev/next panic searched on the full calendar of the spell's own source (872 data-3y / 878 panel), sources not mixed")
    print("TRIALS892 zero new parameters, zero parameter search; thresholds 50/100 fixed by task/888 bins")
    print("NOTE892 paper only; unverified: panel adjustment method / suspension ffill vs 872 prev_close daily diff / "
          "ex-div prev_close vs official preclose / delisted final-crash completeness")
    print("DONE892")

if __name__ == "__main__":
    main()
