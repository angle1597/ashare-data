# 2827 supplement landing spec self-check: empty templates must FAIL all six (2824 mirror)
import csv, json, os
COLS=["date","symbol","isST","isST_source","amount","amount_source","turnover","turnover_source","cf","cf_source","close_bs","close_bs_source"]
PROV_KEYS=["funnel","sources","fetched_at","http_403_429_record","no_new_data_no_commit","blocked_rows_not_formal"]
def check(ext_rows, prov):
    items=[]
    items.append(bool(ext_rows) and all(r["isST"] in ("0","1") and r["isST_source"] for r in ext_rows))
    items.append(bool(ext_rows) and all(r["amount"] and r["amount_source"] and r["turnover"] and r["turnover_source"] for r in ext_rows))
    items.append(bool(ext_rows) and all(r["cf"] and float(r["cf"])>0 and r["cf_source"] for r in ext_rows))
    items.append(items[2])  # valid computable only if cf complete
    items.append(bool(ext_rows) and all(r["close_bs"] and float(r["close_bs"])>0 and r["close_bs_source"] for r in ext_rows) and items[0] and items[2] and items[3])
    items.append(isinstance(prov,dict) and bool(prov.get("funnel")) and all(k in prov for k in PROV_KEYS) and prov.get("no_new_data_no_commit") is True and prov.get("blocked_rows_not_formal") is True)
    return items
if __name__=="__main__":
    print("ext_fields_columns="+",".join(COLS))
    print("provenance_keys="+",".join(PROV_KEYS))
    empty=check([], {})
    print("empty_template_items="+str(empty)+" pass="+str(sum(empty))+"/6 expected=0/6 FAIL")
    print("units: amount=CNY turnover=original_unit(2824) isST in {0,1} unknown!=False")
    print("formal_pass=0 fail_closed=1")
