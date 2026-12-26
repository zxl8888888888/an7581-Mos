#!/usr/bin/env bash
# R17b: replace the vendor AN7581 NPU images with ClankerNPU 735529c.
# - MT7916 boards (HG5585F-CT): AN7581_MT7916 (kite)
# - other AN7581 boards: AN7581_MT7992 (stock default NPU image; eagle)
# CLANKER=0 keeps the stock Airoha host driver ABI.
set -euo pipefail

SRC="${1:?缺少源码树目录}"
REPO="${2:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"

for p in airoha-en7581-clanker-npu-firmware airoha-en7581-mt7916-clanker-npu-firmware; do
  [ -f "$REPO/package/$p/Makefile" ] || { echo "::error::缺少本地包 $p"; exit 1; }
  rm -rf "$SRC/package/firmware/$p"
  mkdir -p "$SRC/package/firmware"
  cp -a "$REPO/package/$p" "$SRC/package/firmware/$p"
done

# Replace both stock package names in the target default list and device lists.
python3 - "$SRC/target/linux/airoha/an7581/target.mk" "$SRC/target/linux/airoha/image/an7581.mk" <<'PY'
import sys
from pathlib import Path
for name in sys.argv[1:]:
    p = Path(name)
    s = p.read_text()
    s = s.replace("airoha-en7581-mt7916-npu-firmware", "airoha-en7581-mt7916-clanker-npu-firmware")
    s = s.replace("airoha-en7581-npu-firmware", "airoha-en7581-clanker-npu-firmware")
    p.write_text(s)
PY

grep -q 'airoha-en7581-clanker-npu-firmware' "$SRC/target/linux/airoha/an7581/target.mk" || {
  echo "::error::target.mk 未切换到 ClankerNPU 默认包"; exit 1; }
grep -q 'airoha-en7581-mt7916-clanker-npu-firmware' "$SRC/target/linux/airoha/image/an7581.mk" || {
  echo "::error::an7581.mk 未切换到 MT7916 ClankerNPU 包"; exit 1; }
if grep -Eq 'airoha-en7581-(mt7916-)?npu-firmware([^a-z-]|$)' \
    "$SRC/target/linux/airoha/an7581/target.mk" "$SRC/target/linux/airoha/image/an7581.mk"; then
  echo "::error::源码树仍引用旧 NPU 固件包"; exit 1
fi
echo "ClankerNPU 735529c：AN7581 MT7916 / MT7992 固件包已接管"
