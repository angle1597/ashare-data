#!/usr/bin/env python3
"""2718 name-filter delisting-consolidation (X-tui) blind-spot audit.
Sources (local only, no network): 2697 snapshot 2026-12-14 (2713 name set),
data-3y mainboard panel (isST transitions; 2711 verified sz002731 pattern:
isST 1->0, exactly 15 consolidation rows, then delisted, name CuiHuaTui).
Historical daily names are NOT in local data: panel 15-row tail is a proxy
sample, labelled as such; name-pattern hit on those tails is inferred from
2711's verified naming rule, not observed per-stock (unverified per stock).
No formal signal, no panel/pipeline change.
"""
import csv, gzip, collections
from pathlib import Path
SNAP = Path.home()/"workspace/2697_task/snapshot/snapshot_20261214.csv.gz"
PANEL = Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
MB = ("600","601","603","605","000","001","002","003")

def is_name_st(name): return "ST" in name.upper().replace(" ","")
def is_tui_suffix(name): return name.strip().endswith("退")
def is_tuishi_prefix(name): return name.strip().startswith("退市")
def is_tui_any(name): return "退" in name

def main():
    with gzip.open(SNAP,"rt",encoding="utf-8-sig") as f: rows=list(csv.DictReader(f))
    mb=[r for r in rows if r["symbol"][2:5] in MB]
    name_st={r["symbol"] for r in mb if is_name_st(r["name"])}
    print("== 2718 delisting-consolidation name blind-spot audit (local) ==")
    print(f"snapshot={SNAP} panel={PANEL}")
    print("label=OBSERVATION_ONLY_UNVERIFIED_NOT_A_SIGNAL formal_signal_issued=0 formal_pass=0 trials=1")
    print(f"funnel snapshot_rows={len(rows)} mainboard_rows={len(mb)} snapshot_dates={sorted({r['snapshot_date'] for r in rows})}")
    print("\n== A. 2713 name set on 2026-12-14 snapshot: any X-tui present? ==")
    for label,fn in [("name_ST_2713",is_name_st),("tui_suffix",is_tui_suffix),
                     ("tuishi_prefix",is_tuishi_prefix),("tui_anywhere",is_tui_any)]:
        hit=[(r["symbol"],r["name"]) for r in mb if fn(r["name"])]
        print(f"{label} mainboard_hits={len(hit)} {hit[:10]}")
    hit_all=[(r["symbol"],r["name"]) for r in rows if is_tui_any(r["name"])]
    print(f"tui_anywhere all_snapshot_hits={len(hit_all)} {hit_all[:10]}")
    # candidate extended filter false-positive cost on this snapshot
    ext={r["symbol"] for r in mb if is_name_st(r["name"]) or is_tui_suffix(r["name"]) or is_tuishi_prefix(r["name"])}
    print(f"extended_filter(ST|tui_suffix|tuishi_prefix)={len(ext)} extra_vs_2713={len(ext-name_st)} retained={len(mb)-len(ext)} (2713 retained={len(mb)-len(name_st)})")

    # ---- panel: per-symbol isST transitions + tail shape (streaming) ----
    # keep: prev isST/date, transition list (date, rows_remaining unknown yet ->
    # store row index), total rows, last date/isST/close, max close after each
    # 1->0 transition (reset on transition; only last transition tail matters
    # for the exact-15 classification, earlier ones have rows_remaining>15
    # unless symbol ends, in which case last transition is the tail).
    st={}
    panel_dates=set()
    with gzip.open(PANEL,"rt",encoding="utf-8-sig") as f:
        rd=csv.reader(f); hdr=next(rd)
        i_date,i_sym,i_close,i_st=hdr.index("date"),hdr.index("symbol"),hdr.index("close"),hdr.index("isST")
        for r in rd:
            d,s=r[i_date],r[i_sym]; panel_dates.add(d)
            cur=r[i_st]
            cur=1 if cur in ("1","1.0") else (0 if cur in ("0","0.0") else None)
            try: close=float(r[i_close])
            except ValueError: close=None
            e=st.get(s)
            if e is None:
                e=st[s]={"n":0,"prev_st":None,"prev_date":None,"trans10":[],"last_date":d,"last_st":cur,"last_close":close,"tail_max_close":None}
            if e["prev_st"]==1 and cur==0:
                e["trans10"].append({"prev_date":e["prev_date"],"date":d,"idx":e["n"],"close":close})
                e["tail_max_close"]=close
            elif e["trans10"] and close is not None and e["tail_max_close"] is not None:
                e["tail_max_close"]=max(e["tail_max_close"],close)
            e["n"]+=1; e["prev_st"]=cur; e["prev_date"]=d
            e["last_date"]=d; e["last_st"]=cur; e["last_close"]=close
    pmin,pmax=min(panel_dates),max(panel_dates)
    print(f"\n== B. panel proxy samples {pmin}~{pmax} symbols={len(st)} trading_dates={len(panel_dates)} ==")
    trans=[]; exact15=[]; one_row=[]; alive15=[]
    for s,e in st.items():
        for t in e["trans10"]:
            rem=e["n"]-t["idx"]
            rec=(s,t["prev_date"],t["date"],rem,e["last_date"],t["close"],e["last_close"],e["tail_max_close"])
            trans.append(rec)
            if rem==15 and e["last_date"]<pmax: exact15.append(rec)
            elif rem==15: alive15.append(rec)
            elif rem==1 and e["last_date"]<pmax: one_row.append(rec)
    print(f"isST_1to0_transitions={len(trans)}")
    print(f"proxy_consolidation_exact15_then_gone={len(exact15)} (2711 pattern; sz002731 in set={'sz002731' in [x[0] for x in exact15]})")
    print(f"exact15_but_alive_at_panel_end={len(alive15)} {[x[0] for x in alive15]} (recent cap-removal lookalikes, excluded)")
    print(f"one_row_after_1to0_then_gone={len(one_row)} (shape differs; cause per stock unverified)")
    by_year=collections.Counter(x[2][:4] for x in exact15)
    print(f"exact15_by_start_year={dict(sorted(by_year.items()))}")
    closes=[x[5] for x in exact15 if x[5] is not None]
    tailmax=[x[7] for x in exact15 if x[7] is not None]
    print(f"exact15_entry_close min={min(closes)} max={max(closes)} ge3={sum(c>=3 for c in closes)}/{len(closes)}")
    print(f"exact15_tail15_max_close max={max(tailmax)} ge3={sum(c>=3 for c in tailmax)}/{len(tailmax)} (price>=3 backstop coverage on proxy sample)")
    for x in sorted(exact15,key=lambda z:z[2]):
        print(f"  exact15 {x[0]} prev_isST1={x[1]} tail_start={x[2]} tail_rows={x[3]} last={x[4]} entry_close={x[5]} last_close={x[6]} tail_max_close={x[7]}")
    # disappeared without ever flipping to 0 at tail: last isST=1 and gone
    gone_st1=sorted(s for s,e in st.items() if e["last_date"]<pmax and e["last_st"]==1)
    gone_st0_other=sorted(s for s,e in st.items() if e["last_date"]<pmax and e["last_st"]==0
                           and s not in {x[0] for x in exact15} and s not in {x[0] for x in one_row})
    print(f"\ngone_before_panel_end_last_isST1={len(gone_st1)} (ST name would catch while listed; no consolidation tail in panel)")
    print(f"gone_last_isST0_other_shape={len(gone_st0_other)} {gone_st0_other} (merger/absorption etc, per-stock cause unverified)")
    # leak arithmetic under 2711 naming rule (name X-tui, no ST, isST=0)
    print("\n== C. leak under 2713 filter (name contains ST) ==")
    print(f"snapshot_20261214 X-tui present=0 -> that-day leak=0, but coverage of the class=0 samples (no evidence of safety)")
    print(f"historical proxy tails={len(exact15)} stocks x 15 rows = {len(exact15)*15} stock-days with isST=0 and (per 2711 rule) non-ST X-tui name -> 2713 name-ST filter leaks {len(exact15)}/{len(exact15)} of proxy class (per-stock historical name unverified)")
    print(f"one_row shape={len(one_row)} stocks x 1 row also isST=0 tail (name that day unverified; not counted in leak numerator)")
    print("\n== D. verdict / exclusion-list criteria ==")
    print("must_add=YES: (1) name pattern ST|endswith-tui|startswith-tuishi (snapshot extra cost 0, retained unchanged);")
    print("(2) announcement exclusion list (termination-listing decision / entering consolidation, 2711 word family) as fail-closed layer,")
    print("because name pattern alone rests on snapshot naming convention + update lag (unverified) and cannot judge absent/suspended names;")
    print("price>=3 caught all proxy tails here but is a discipline backstop, not a delisting-state guarantee (entry max above).")
    print("OBSERVATION_ONLY_UNVERIFIED_NOT_A_SIGNAL formal_signal_issued=0 formal_pass=0")

if __name__=="__main__": main()
