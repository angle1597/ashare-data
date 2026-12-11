#!/bin/bash
# Split v2 npz files into 40MB chunks for GitHub Contents API upload.
# Usage: bash split_v2.sh  (run from repo root of local workspace; outputs to ~/workspace/v2parts/)
set -euo pipefail
OUT="$HOME/workspace/v2parts"
mkdir -p "$OUT"
split -b 41943040 -d "$HOME/workspace/18w-work/data/cache_full5_v2.npz" "$OUT/cache_full5_v2.npz.part"
split -b 41943040 -d "$HOME/workspace/18w-work/data/cache_full5_9y.npz" "$OUT/cache_full5_9y.npz.part"
split -b 41943040 -d "$HOME/workspace/18w-work/bs_aligned_v2.npz" "$OUT/bs_aligned_v2.npz.part"
split -b 41943040 -d "$HOME/workspace/18w-work/bs_aligned_9y.npz" "$OUT/bs_aligned_9y.npz.part"
split -b 41943040 -d "$HOME/workspace/18w-work/turn_aligned_v2.npz" "$OUT/turn_aligned_v2.npz.part"
cd "$OUT"
sha256sum *.part* > parts.sha256
cat cache_full5_v2.npz.part* | sha256sum
cat cache_full5_9y.npz.part* | sha256sum
echo "OK: reassembly hashes must match MANIFEST.json"
