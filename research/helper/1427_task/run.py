#!/usr/bin/env python3
"""1427 eps-book day-1 field rehearsal for entry day 2026-12-14. Paper only,
no orders, rehearsal NOT counted (count_flag=0), 0 new params, no search.

Builds on 1422 three-book validation (eps=1 / maskA=4 / W4=20 on signal day
2026-12-11, eps subset of maskA, eps&W4 and maskA&W4 overlaps empty) and
1415 empty-ledger fields (leg,sym,prev_close,entry_rule,exit,status; empty
open,open_ratio,fill,exit_price,pnl to fill on 2026-12-14).
Generates three empty 2026-12-14 ledger CSVs (eps/maskA/W4) next to this
script, then runs anti-mixing + field validation on the real tables and on
mutated copies (every mutation must be caught). Sets are recomputed from the
frozen helper981 Panel (helper942 ext panel) + cache_fin_bs.parquet PIT
epsTTM exactly as in 1422 and asserted equal to the 1422 frozen sets.
isST 2026-12-09..11 placeholder False unverified (942/1422)."""
import os, sys, csv, copy, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd

SIG = "2026-12-11"          # signal day (1422)
ENTRY = "2026-12-14"        # rehearsal entry day, fields left empty
EPS_FROZEN = {"sz001234"}
MASKA_FROZEN = {"sh603378", "sz001234", "sz002743", "sz002816"}
W4_FROZEN = {"sh600127", "sh600149", "sh600396", "sh600682", "sh600706",
             "sh600719", "sh600818", "sh601086", "sh603696", "sh603755",
             "sh603825", "sh603991", "sh605011", "sz000759", "sz001219",
             "sz001230", "sz002162", "sz002432", "sz002623", "sz003039"}
EXPECTED_N = {"eps": 1, "maskA": 4, "W4": 20}
FIELDS = ["book", "signal_date", "entry_date", "sym", "prev_close_signal",
          "epsTTM_PIT", "eps_pubDate", "in_eps", "in_maskA", "in_W4",
          "entry_rule", "exit_rule", "status", "count_flag",
          "open_1214", "open_ratio_1214", "traded_1214", "luS_sealed_1214",
          "isST_1214_verified", "fill_status", "entry_price",
          "exit_date", "exit_price", "ret_gross", "ret_net_0p5pct", "notes"]
EMPTY_FIELDS = ["open_1214", "open_ratio_1214", "traded_1214",
                "luS_sealed_1214", "isST_1214_verified", "fill_status",
                "entry_price", "exit_date", "exit_price", "ret_gross",
                "ret_net_0p5pct"]
ENTRY_RULE = {
    "eps": "entry_close_if_traded_and_not_sealed_LU_gate_above_sig",
    "maskA": "next_close_if_gate_and_not_sealed_LU",
    "W4": "open_ratio_in_[0.960,0.970]",
}
EXIT_RULE = {
    "eps": "plus10_close_per_cold_ledger_1415",
    "maskA": "plus10_close",
    "W4": "next_close",
}
OUTDIR = os.path.dirname(os.path.abspath(__file__))


def sha(f):
    return hashlib.sha256(open(f, 'rb').read()).hexdigest()


def validate_books(eps_set, maska_set, w4_set, eps_frozen=EPS_FROZEN):
    """1422 anti-mixing check, verbatim logic."""
    fails = []
    if eps_set != eps_frozen:
        fails.append(f"eps_book!={sorted(eps_frozen)} got={sorted(eps_set)}")
    if not eps_set <= maska_set:
        fails.append(f"eps_not_subset_maskA extra={sorted(eps_set - maska_set)}")
    if len(maska_set) != 4:
        fails.append(f"maskA_n={len(maska_set)}!=4")
    if len(w4_set) != 20:
        fails.append(f"w4_n={len(w4_set)}!=20")
    overlaps = {
        "eps&maskA": sorted(eps_set & maska_set),
        "eps&W4": sorted(eps_set & w4_set),
        "maskA&W4": sorted(maska_set & w4_set),
    }
    if overlaps["eps&W4"]:
        fails.append(f"eps_W4_overlap_unregistered={overlaps['eps&W4']}")
    if overlaps["maskA&W4"]:
        fails.append(f"maskA_W4_overlap_unregistered={overlaps['maskA&W4']}")
    return (len(fails) == 0), fails, overlaps


def validate_tables(tables):
    """Field-level rehearsal check on {book: [row dicts]}. Returns (ok, fails).
    Guards: exact schema, row counts, no dup sym within a book, book label,
    signal/entry dates, REHEARSAL_NOT_COUNTED + count_flag=0, 12-14 fields
    still empty (no pre-filled / counted values), in_* flags consistent with
    actual book membership, epsTTM present only on eps/maskA rows, plus the
    1422 set-level anti-mixing rules."""
    fails = []
    sets = {}
    for book, rows in tables.items():
        sets[book] = {r["sym"] for r in rows}
        if len(rows) != EXPECTED_N[book]:
            fails.append(f"{book}_rows={len(rows)}!={EXPECTED_N[book]}")
        if len(sets[book]) != len(rows):
            fails.append(f"{book}_dup_sym")
        for r in rows:
            if list(r.keys()) != FIELDS:
                fails.append(f"{book}_{r.get('sym')}_schema_mismatch")
            if r["book"] != book:
                fails.append(f"{book}_{r['sym']}_book_label={r['book']}")
            if r["signal_date"] != SIG or r["entry_date"] != ENTRY:
                fails.append(f"{book}_{r['sym']}_dates={r['signal_date']}/{r['entry_date']}")
            if r["status"] != "REHEARSAL_NOT_COUNTED" or str(r["count_flag"]) != "0":
                fails.append(f"{book}_{r['sym']}_counted_status={r['status']}/{r['count_flag']}")
            for f in EMPTY_FIELDS:
                if str(r[f]).strip() != "":
                    fails.append(f"{book}_{r['sym']}_prefilled_{f}={r[f]}")
            if book == "W4" and (str(r["epsTTM_PIT"]).strip() != ""
                                 or str(r["eps_pubDate"]).strip() != ""):
                fails.append(f"W4_{r['sym']}_eps_fields_filled_mixing_risk")
            if book in ("eps", "maskA") and str(r["epsTTM_PIT"]).strip() == "":
                fails.append(f"{book}_{r['sym']}_epsTTM_missing")
    # in_* flags must match actual membership in the three tables
    for book, rows in tables.items():
        for r in rows:
            want = (int(r["sym"] in sets["eps"]), int(r["sym"] in sets["maskA"]),
                    int(r["sym"] in sets["W4"]))
            got = (int(r["in_eps"]), int(r["in_maskA"]), int(r["in_W4"]))
            if got != want:
                fails.append(f"{book}_{r['sym']}_in_flags={got}!=membership{want}")
    ok_b, fails_b, _ = validate_books(sets["eps"], sets["maskA"], sets["W4"])
    fails += fails_b
    return (len(fails) == 0), fails


def main():
    spec = importlib.util.spec_from_file_location(
        "h981", os.path.expanduser("~/workspace/helper981/run.py"))
    h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
    ext = os.path.expanduser('~/workspace/helper942')
    p = h.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser(
        '~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1427 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    s = p.di[SIG]
    assert p.days[-1] == SIG and s == p.T - 1, (p.days[-1], s, p.T)
    print(f"WINDOW1427 signal_day={SIG} entry_day_rehearsal={ENTRY} idx={s} "
          f"panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())}")
    print("CONV1427 eps=maskA&PIT_epsTTM>0(pubDate<=2026-12-11)[1350/1422]; "
          "maskA=cold research pool 4; W4=LU[s]&~LU[s-1]&main&valid&~ISST&Cf>=3"
          "&rp60<=0.5 pre-candidates 20; entry/exit rules per 1415 ledger; "
          "12-14 fields empty, status=REHEARSAL_NOT_COUNTED count_flag=0; "
          "isST 2026-12-09..11 placeholder False unverified; trials=0; paper only")

    # ---- recompute the three sets exactly as 1422, assert vs frozen ----
    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    eps_s = np.full(p.N, np.nan); pub_s = np.array([''] * p.N, dtype=object)
    sym_idx = {x: i for i, x in enumerate(p.syms)}; matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx:
            continue
        matched += 1
        k = int(np.searchsorted(g['pubDate'].values, SIG, side='right') - 1)
        if k >= 0:
            eps_s[sym_idx[sym]] = float(g['epsTTM'].values[k])
            pub_s[sym_idx[sym]] = str(g['pubDate'].values[k])
    maska_idx = [int(i) for i in np.where(p.maskA[s])[0]]
    eps_idx = [i for i in maska_idx if np.isfinite(eps_s[i]) and eps_s[i] > 0]
    w4_idx = [int(i) for i in np.where(
        p.LU[s] & ~p.LU[s - 1] & p.main & p.valid[s] & ~p.ISST[s]
        & (p.Cf[s] >= 3) & np.isfinite(p.rp60[s]) & (p.rp60[s] <= 0.5))[0]]
    sets = {"eps": {p.syms[i] for i in eps_idx},
            "maskA": {p.syms[i] for i in maska_idx},
            "W4": {p.syms[i] for i in w4_idx}}
    assert sets["eps"] == EPS_FROZEN, sets["eps"]
    assert sets["maskA"] == MASKA_FROZEN, sets["maskA"]
    assert sets["W4"] == W4_FROZEN, sets["W4"]
    gate, gate_prev = bool(p.above[s]), bool(p.above[s - 1])
    print(f"FUNNEL1427 fin_matched={matched}/{fin['code'].nunique()} "
          f"elig_s={int(p.elig[s].sum())} maskA_s={len(maska_idx)} "
          f"eps_candidates={len(eps_idx)} eps_excluded_epsTTM_le0={len(maska_idx)-len(eps_idx)} "
          f"W4_precandidates={len(w4_idx)} gate_above_s={int(gate)} "
          f"gate_above_prev={int(gate_prev)} panic_nDN_s={int(p.nDN[s])} "
          f"rows_total={sum(EXPECTED_N.values())} distinct_syms="
          f"{len(sets['eps'] | sets['maskA'] | sets['W4'])}")
    print(f"BOOKS1427 eps={sorted(sets['eps'])} maskA={sorted(sets['maskA'])} "
          f"W4={sorted(sets['W4'])}")

    # ---- build the three empty 2026-12-14 ledger tables ----
    idx_of = {"eps": eps_idx, "maskA": maska_idx, "W4": w4_idx}
    tables = {}
    for book in ("eps", "maskA", "W4"):
        rows = []
        for i in sorted(idx_of[book], key=lambda j: p.syms[j]):
            sym = p.syms[i]
            if book == "eps":
                note = "eps_book_only_name;epsTTM>0_PIT;also_in_maskA_research_pool"
            elif book == "maskA":
                note = ("in_eps_book" if sym in sets["eps"]
                        else "research_pool_only;epsTTM<=0_PIT_excluded_from_eps_book")
            else:
                note = "W4_precandidate;eps_fields_blank_not_eps_checked"
            row = {f: "" for f in FIELDS}
            row.update({
                "book": book, "signal_date": SIG, "entry_date": ENTRY,
                "sym": sym, "prev_close_signal": f"{p.Cf[s, i]:.4f}",
                "epsTTM_PIT": ("" if book == "W4" else f"{eps_s[i]:.4f}"),
                "eps_pubDate": ("" if book == "W4" else str(pub_s[i])),
                "in_eps": int(sym in sets["eps"]),
                "in_maskA": int(sym in sets["maskA"]),
                "in_W4": int(sym in sets["W4"]),
                "entry_rule": ENTRY_RULE[book], "exit_rule": EXIT_RULE[book],
                "status": "REHEARSAL_NOT_COUNTED", "count_flag": 0,
                "notes": note,
            })
            rows.append(row)
        tables[book] = rows
        path = os.path.join(OUTDIR, f"book_{book}_20261214.csv")
        with open(path, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=FIELDS)
            w.writeheader(); w.writerows(rows)
        print(f"TABLE1427 book={book} rows={len(rows)} file={path} "
              f"sha256={sha(path)} empty_fields={len(EMPTY_FIELDS)}/row")

    # ---- validation: real tables + mutations (each must be caught) ----
    ok, fails = validate_tables(tables)
    ok_b, fails_b, ov = validate_books(sets["eps"], sets["maskA"], sets["W4"])
    print(f"VALIDATE1427 case=real_tables ok={int(ok)} fails={fails} overlaps={ov}")
    print(f"VALIDATE1427 case=real_sets_1422logic ok={int(ok_b)} fails={fails_b}")

    def mut(name, fn):
        t = copy.deepcopy(tables); fn(t); return (name, t)

    muts = [
        # 1422 set-level mutations, expressed on the tables
        mut("eps_leaks_maskA_name",
            lambda t: t["eps"].append({**t["maskA"][0], "book": "eps"})),
        mut("eps_missing_sz001234", lambda t: t.update(eps=[])),
        mut("maskA_missing_one", lambda t: t["maskA"].pop()),
        mut("w4_contains_eps_name",
            lambda t: t["W4"].__setitem__(0, {**t["eps"][0], "book": "W4"})),
        mut("w4_n19", lambda t: t["W4"].pop()),
        # 1427 field-level mutations
        mut("count_flag_set_1",
            lambda t: t["eps"][0].update(count_flag=1)),
        mut("prefilled_open_1214",
            lambda t: t["W4"][0].update(open_1214="10.00")),
        mut("wrong_entry_date",
            lambda t: t["maskA"][0].update(entry_date="2026-12-11")),
        mut("dup_sym_in_maskA",
            lambda t: t["maskA"].__setitem__(1, dict(t["maskA"][0]))),
        mut("book_label_mixed",
            lambda t: t["maskA"][0].update(book="eps")),
        mut("in_W4_flag_wrong",
            lambda t: t["eps"][0].update(in_W4=1)),
        mut("w4_row_epsTTM_filled",
            lambda t: t["W4"][0].update(epsTTM_PIT="0.4494",
                                         eps_pubDate="2026-10-28")),
    ]
    caught = 0
    for name, t in muts:
        ok_m, fails_m = validate_tables(t)
        caught += int(not ok_m)
        print(f"VALIDATE1427 case=mut_{name} ok={int(ok_m)} fails={fails_m[:3]}")
    print(f"SUMMARY1427 rows_eps={len(tables['eps'])} rows_maskA={len(tables['maskA'])} "
          f"rows_W4={len(tables['W4'])} rows_total={sum(len(v) for v in tables.values())} "
          f"distinct_syms={len(sets['eps'] | sets['maskA'] | sets['W4'])} "
          f"real_ok={int(ok)} mutations_caught={caught}/{len(muts)} "
          f"gate_above_s={int(gate)} gate_above_prev={int(gate_prev)}")
    print("NOTE1427 rehearsal only, NOT counted: no 2026-12-14 prices exist in "
          "panel (ends 2026-12-11), all 12-14 fields empty by construction; "
          "eps book=1 name, maskA=4 research pool, W4=20 pre-candidates; "
          "no return numbers claimed. Paper only, no orders.")
    print("DONE1427")


if __name__ == "__main__":
    main()
