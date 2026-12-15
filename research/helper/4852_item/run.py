import pathlib
base=pathlib.Path(__file__).parent.parent
for n in (4849,4850,4851):
    p=base/f"{n}_item"/"output.txt"
    t=p.read_text()
    print(n,"output_chars",len(t),"formal_pass0",("formal_pass=0" in t or "formal_pass | 0" in (base/f"{n}_item"/"report.md").read_text()))
print("4848_scoreboard=HOLD_pre_0925_window rows=0_unverified")
print("4689_4703_4828_4833=HOLD_pre_window_not_ticked")
print("new_passing_candidate=0 paper_62_548_632=0/30 formal_pass=0")
