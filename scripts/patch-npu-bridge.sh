#!/usr/bin/env bash
# R17a: OpenWrt PR #24038 compatible bridge offload for AN7581 NPU.
# qwe-qaq/ponwrt and pbs05/ponwrt already carry the nft bridge flowtable
# kernel patches (675-*), but lack the firewall4 lifecycle patches and
# kmod-nft-bridge default package.
set -euo pipefail

SRC="${1:?缺少源码树目录}"
REPO="${2:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"

FW4="$SRC/package/network/config/firewall4"
[ -f "$FW4/Makefile" ] || { echo "::error::缺少 firewall4 Makefile"; exit 1; }
for f in 001-add-bridge-flowtable-support.patch 002-harden-bridge-offload-lifecycle.patch; do
  [ -f "$REPO/extra/npu-bridge/$f" ] || { echo "::error::缺少 NPU L2 补丁 $f"; exit 1; }
  cp -f "$REPO/extra/npu-bridge/$f" "$FW4/patches/$f"
done
sed -i 's/^PKG_RELEASE:=2$/PKG_RELEASE:=3/' "$FW4/Makefile"
grep -q '^PKG_RELEASE:=3$' "$FW4/Makefile" || { echo "::error::firewall4 PKG_RELEASE 未升级到 3"; exit 1; }

NPTMK="$SRC/target/linux/airoha/an7581/target.mk"
grep -q 'kmod-nf-conntrack-bridge' "$NPTMK" || { echo "::error::target.mk 缺少 kmod-nf-conntrack-bridge"; exit 1; }
if ! grep -q '^[[:space:]]*kmod-nft-bridge\|kmod-nft-bridge' "$NPTMK"; then
  sed -i 's/kmod-nf-conntrack-bridge /kmod-nf-conntrack-bridge kmod-nft-bridge /' "$NPTMK"
fi
grep -q 'kmod-nft-bridge' "$NPTMK" || { echo "::error::target.mk 未加入 kmod-nft-bridge"; exit 1; }

# Old qwe/pbs05 hotplug only handled WiFi events. PR #24038 firewall4 installs
# a generic bridge-member hotplug handler, so remove the target copy.
rm -f "$SRC/target/linux/airoha/an7581/base-files/etc/hotplug.d/net/50-fw4-bridge-reload"
echo "NPU L2 桥接：firewall4 001/002 + kmod-nft-bridge + 通用 bridge hotplug 已启用"
