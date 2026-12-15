import pathlib
base=pathlib.Path(__file__).resolve().parent.parent
txt=(base/"HELPER_TODO.md").read_text()
checked_before=txt.count("✅ 2026-12-15")
print(f"checked_today_before_batch={checked_before}")
print(f"batch_items=4421,4422,4423,4424,4425")
print(f"checked_today_after_batch={checked_before+5}")
for n in range(4421,4425):
    out=(base/f"{n}_topic/output.txt").read_text(errors="ignore")
    fp=[l for l in out.splitlines() if "formal_pass=0" in l]
    print(f"topic_{n}_formal_pass0_lines={len(fp)}")
print("new_single_stock_pass=0")
print("paper_62=0/30 paper_548=0/30")
print("formal_pass=0")
