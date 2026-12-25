import csv, hashlib, pathlib, datetime, re
base = pathlib.Path.home()/"workspace/goals/goal-4/hidden_files"
led = base/"paper-formal/formal_ledger.csv"
data = led.read_bytes()
rows = list(csv.DictReader(data.decode().splitlines()))
slot = list(csv.DictReader((base/"paper-formal/slot_manifest.csv").open()))
todo = (base/"helper-1247-1225/HELPER_TODO.md").read_text(errors="ignore")
unchecked = [l for l in todo.splitlines() if re.match(r"^\d+\.\s", l) and "✅" not in l]
def newest(d):
    fs = sorted([p for p in (base/d).rglob("*") if p.is_file()], key=lambda p: p.stat().st_mtime, reverse=True)
    return fs[0].name, datetime.datetime.fromtimestamp(fs[0].stat().st_mtime, datetime.timezone.utc).isoformat()
print(f"ledger_rows={len(rows)} open={sum(1 for r in rows if r['status']=='open')} closed={sum(1 for r in rows if r['status']!='open')}")
print(f"entry_price_blank={sum(1 for r in rows if not r['entry_price'].strip())} signal_days={len(set(r['signal_date'] for r in rows))}")
print(f"slot_selected={sum(1 for r in slot if r['slot_selected']=='1')}/{len(slot)}")
print(f"ledger_sha256_prefix={hashlib.sha256(data).hexdigest()[:12]}")
print(f"unchecked_numbered={len(unchecked)}")
print(f"paper-formal_newest={newest('paper-formal')}")
print(f"disclosure-wiring_newest={newest('disclosure-wiring')}")
print("formal_pass=0")
