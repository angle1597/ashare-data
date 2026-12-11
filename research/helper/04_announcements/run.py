"""HELPER_TODO #4 历史公告分类表: merge raw shards -> classify 6 categories -> yearly shards + coverage.

Raw input (not in repo, local crawl output): data_raw*/ann_raw_YYYYMM.parquet
  columns: art_code, code, name, title, type_name, type_code, notice_date,
           display_time, ei_time, source   (Eastmoney np-anotice-stock, main-board only)
  produced by backfill2.py / fill_missing.py (403/429 -> stop, checkpoint.json).
Trading calendar: trading_days.txt (v2 cache days, 2020-09-28..2026-12-08).

Classification: title keywords, priority ctrl_change > restructure > earn_up >
  buyback > increase > contract; all_matches keeps every hit for audit.
PIT: disclose_ts = ei_time (fallback display_time, else notice_date 15:00 flagged
  in time_quality). bucket: pre <09:15 | intra 09:30-15:00 | post >=15:00 or
  non-trading day. signal_date: pre on trading day -> same day, else next trading day.
  NOTE 09:15-09:30 auction window falls in "post" bucket by the rule above
  (conservative: signal pushed to next trading day); count printed in output.

Usage: python3 run.py [--raw-glob 'data_raw*/ann_raw_*.parquet'] [--out classified]
Prints the coverage funnel; report.md numbers are copied verbatim from this output.
"""
import argparse, glob, json, os, re, datetime as dt
import pandas as pd

CATS = {"ctrl_change": "控股权变更/实控人变更", "earn_up": "业绩预增/扭亏",
        "buyback": "回购方案", "increase": "增持计划",
        "contract": "重大合同", "restructure": "资产重组"}
ORDER = ["ctrl_change", "restructure", "earn_up", "buyback", "increase", "contract"]

def has(t, *keys):
    return any(k in t for k in keys)

def match(title):
    t = title or ""
    hits = []
    if (has(t, "实际控制人变更", "实控人变更", "控股股东变更", "控制权变更", "控制权转移",
            "要约收购", "表决权委托", "控制权拟发生变更", "控制权拟变更", "拟发生变更")
        or re.search(r"(控股股东|实际控制人|实控人).{0,12}拟.{0,6}变更", t)) and not has(
            t, "变更名称", "变更住所", "工商登记信息", "免于以要约收购方式",
            "变更承诺", "变更同业竞争承诺", "变更部分承诺"):
        hits.append("ctrl_change")
    if has(t, "重大资产重组", "资产重组", "发行股份购买资产", "重组预案", "重组草案",
           "重组报告书", "吸收合并"):
        hits.append("restructure")
    if has(t, "业绩预告", "业绩预增", "业绩快报", "年度业绩预告", "半年度业绩预告"):
        if has(t, "预增", "扭亏", "增长", "上升", "盈利") and not has(
                t, "预减", "预亏", "首亏", "下降", "亏损"):
            hits.append("earn_up")
    elif has(t, "扭亏为盈"):
        hits.append("earn_up")
    if (has(t, "回购股份方案", "回购公司股份", "股份回购") and has(t, "方案", "预案", "报告书", "提议", "计划")) \
            or has(t, "回购股份预案", "回购预案", "回购报告书", "回购股份的方案", "回购公司股份的方案"):
        hits.append("buyback")
    if has(t, "增持") and has(t, "计划", "预案"):
        hits.append("increase")
    if has(t, "重大合同", "中标") and not has(t, "纠纷", "诉讼", "仲裁", "解除", "中标土地", "竞得土地"):
        hits.append("contract")
    elif (has(t, "签订合同", "合同签订") or re.search(r"签订.{0,20}合同", t)) and not has(
            t, "纠纷", "诉讼", "仲裁", "解除", "监管协议"):
        hits.append("contract")
    if not hits:
        return None, []
    hits.sort(key=ORDER.index)
    return hits[0], hits

def stage_of(title):
    t = title or ""
    if has(t, "完成", "完毕", "实施结果", "实施完毕", "已完成"):
        return "done"
    if has(t, "进展", "实施情况", "继续履行"):
        return "progress"
    if has(t, "预案", "方案", "计划", "提议", "筹划", "提示性公告"):
        return "plan"
    return "other"

def parse_ts(row):
    for col in ("ei_time", "display_time"):
        v = str(row.get(col) or "").strip()
        if v and v != "nan":
            m = re.match(r"(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2}:\d{2})", v)
            if m:
                return f"{m.group(1)} {m.group(2)}", col
            m = re.match(r"(\d{4}-\d{2}-\d{2})", v)
            if m:
                return f"{m.group(1)} 15:00:00", col + "_date_only"
    nd = str(row.get("notice_date") or "")[:10]
    return (f"{nd} 15:00:00", "notice_date_only") if nd else ("", "missing")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-glob", default="data_raw*/ann_raw_*.parquet")
    ap.add_argument("--out", default="classified")
    ap.add_argument("--calendar", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "trading_days.txt"))
    a = ap.parse_args()
    tdays = [l.strip() for l in open(a.calendar) if l.strip()]
    tset = set(tdays)
    import bisect
    def next_tday(d):
        i = bisect.bisect_right(tdays, d)
        return tdays[i] if i < len(tdays) else None
    def bucket(ts):
        if not ts:
            return "unknown", None
        d, tm = ts[:10], ts[11:19]
        if tm < "09:15:00":
            b = "pre"
        elif "09:30:00" <= tm < "15:00:00":
            b = "intra"
        else:
            b = "post"
        if d not in tset:
            b = "post"
        sig = d if (b == "pre" and d in tset) else next_tday(d)
        return b, sig

    files = sorted(glob.glob(a.raw_glob))
    print(f"raw_shard_files={len(files)}")
    months = {}
    for f in files:
        months.setdefault(os.path.basename(f)[8:14], []).append(f)
    os.makedirs(a.out, exist_ok=True)
    all_cls, cov = [], []
    raw_rows_total, raw_codes = 0, set()
    for ym in sorted(months):
        df = pd.concat([pd.read_parquet(f) for f in months[ym]], ignore_index=True)
        before = len(df)
        df = df.drop_duplicates(["art_code", "code"], keep="first").reset_index(drop=True)
        raw_rows_total += len(df); raw_codes |= set(df["code"])
        recs = []
        for r in df.itertuples(index=False):
            row = r._asdict()
            cat, allm = match(str(row.get("title") or ""))
            if cat is None:
                continue
            ts, tq = parse_ts(row)
            b, sig = bucket(ts)
            recs.append(dict(code=row["code"], name=row.get("name"),
                             announce_date=str(row.get("notice_date") or "")[:10],
                             disclose_ts=ts, time_quality=tq, bucket=b, signal_date=sig,
                             category=cat, category_cn=CATS[cat],
                             stage=stage_of(str(row.get("title") or "")),
                             all_matches="|".join(allm), title=row.get("title"),
                             type_name=row.get("type_name"), type_code=row.get("type_code"),
                             art_code=row.get("art_code"), source=row.get("source")))
        cdf = pd.DataFrame(recs)
        cov.append(dict(year_month=ym, raw_rows=len(df), raw_dup_dropped=before - len(df),
                        classified_rows=len(cdf),
                        **{c: int((cdf["category"] == c).sum()) if not cdf.empty else 0 for c in CATS}))
        if not cdf.empty:
            all_cls.append(cdf)
        print(ym, "raw", len(df), "classified", len(cdf), flush=True)
    cls = pd.concat(all_cls, ignore_index=True)
    cls = cls.drop_duplicates(["art_code", "code"], keep="first")
    cls = cls.sort_values(["announce_date", "disclose_ts", "code"]).reset_index(drop=True)
    pd.DataFrame(cov).to_csv(os.path.join(a.out, "coverage_by_month.csv"), index=False)
    for y, g in cls.groupby(cls.announce_date.str[:4]):
        g.to_parquet(os.path.join(a.out, f"ann_classified_{y}.parquet"), index=False, compression="zstd")
        g.to_csv(os.path.join(a.out, f"ann_classified_{y}.csv"), index=False)
        print("shard", y, len(g))

    # coverage funnel / gaps from crawl checkpoints
    done = set()
    for f in glob.glob("data_raw*/checkpoint.json"):
        done |= set(json.load(open(f))["done"])
    missing, d = [], dt.date(2021, 1, 1)
    while d <= dt.date(2026, 11, 30):
        if str(d) not in done:
            missing.append(str(d))
        d += dt.timedelta(days=1)
    print()
    print(f"expected_days={(dt.date(2026,11,30)-dt.date(2021,1,1)).days+1} done_days={len(done & {str(dt.date(2021,1,1)+dt.timedelta(days=i)) for i in range((dt.date(2026,11,30)-dt.date(2021,1,1)).days+1)})} missing_days={len(missing)}")
    print("missing_list", missing)
    print(f"raw_main_rows={raw_rows_total} raw_main_codes={len(raw_codes)} classified_rows={len(cls)}")
    print(f"date_range_announce={cls['announce_date'].min()}..{cls['announce_date'].max()}")
    print(f"date_range_disclose={cls['disclose_ts'].min()}..{cls['disclose_ts'].max()}")
    print()
    for c in ["ctrl_change", "earn_up", "buyback", "increase", "contract", "restructure"]:
        s = cls[cls["category"] == c]
        miss = float((s["time_quality"] != "ei_time").mean()) if len(s) else 0
        b = s["bucket"].value_counts().to_dict()
        print(f"CAT {c} {CATS[c]} rows={len(s)} codes={s['code'].nunique()} "
              f"range={s['announce_date'].min()}..{s['announce_date'].max()} "
              f"codes_cov={s['code'].nunique()}/{len(raw_codes)} "
              f"time_not_ei_rate={miss:.4f} signal_null={int(s['signal_date'].isna().sum())} "
              f"bucket_pre={b.get('pre',0)} bucket_intra={b.get('intra',0)} bucket_post={b.get('post',0)} "
              f"stage={s['stage'].value_counts().to_dict()}")
    print()
    cls["year"] = cls["announce_date"].str[:4]
    pivot = cls.groupby(["category", "year"]).size().unstack(fill_value=0)
    pivot.to_csv(os.path.join(a.out, "coverage_by_year.csv"))
    print(pivot.to_string())
    print()
    print("time_quality overall:", cls["time_quality"].value_counts().to_dict())
    print("bucket overall:", cls["bucket"].value_counts().to_dict())
    print("multi-match rows:", int(cls["all_matches"].str.contains(r"\|").sum()))
    auc = cls[(cls.disclose_ts.str[11:19] >= "09:15:00") & (cls.disclose_ts.str[11:19] < "09:30:00")
              & cls.disclose_ts.str[:10].isin(tset)]
    print("auction_window_0915_0930_tradingday_rows:", len(auc))
    print("dup_art_code_code_after_merge:", int(cls.duplicated(['art_code', 'code']).sum()))

if __name__ == "__main__":
    main()
