
print("release auction assets_total 1000 (PAT API 2026-12-18, list may be capped at 1000)")
print("non_bf_assets [('aucseries_202612.parquet', 1190430, '2026-12-17T15:24:11Z')]")
print("auc_202612.parquet non-bf: NOT in asset list; bf_s*_auc_202612 shards dated 2026-12-10 only")
print("interpretation: 09:30 main run publishes aucseries (09:25 process snapshots) daily; formal-match auc_202612 either not yet published by 16:30 backfill or hidden beyond 1000-asset cap - unverified which")
print("item96 repoint: aucseries gives 09:25 virtual match price/volume path, usable for fill/slippage proxy; formal match file still unverified")
print("verdict: Release仅aucseries_202612更新至12-17,auc_202612正式撮合文件未核实,96项可先用竞价过程快照代理")
print("formal_pass=0")
