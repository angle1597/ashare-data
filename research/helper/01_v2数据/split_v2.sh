#!/bin/bash
# Split v2 npz files into 38MB chunks for GitHub Contents API upload.
# 41,943,040-byte files are rejected with 422; 38,000,000 bytes is safe.
# Usage: bash split_v2.sh  (outputs to ~/workspace/v2parts/)
set -euo pipefail
OUT="$HOME/workspace/v2parts"
mkdir -p "$OUT"
split -b 38000000 -d "$HOME/workspace/18w-work/data/cache_full5_v2.npz" "$OUT/cache_full5_v2.npz.part"
split -b 38000000 -d "$HOME/workspace/18w-work/data/cache_full5_9y.npz" "$OUT/cache_full5_9y.npz.part"
split -b 38000000 -d "$HOME/workspace/18w-work/bs_aligned_v2.npz" "$OUT/bs_aligned_v2.npz.part"
split -b 38000000 -d "$HOME/workspace/18w-work/bs_aligned_9y.npz" "$OUT/bs_aligned_9y.npz.part"
split -b 38000000 -d "$HOME/workspace/18w-work/turn_aligned_v2.npz" "$OUT/turn_aligned_v2.npz.part"
cd "$OUT"
sha256sum *.part* > parts.sha256
cat cache_full5_v2.npz.part* | sha256sum
cat cache_full5_9y.npz.part* | sha256sum
echo "OK: reassembly hashes must match MANIFEST.json"
