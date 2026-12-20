#!/usr/bin/env bash
# R16a 统一调优安装器：把 CPU 温控 / 网络转发调优资产安装进构建树的 files/ overlay，
# 并创建 /etc/rc.d 自启软链（overlay 直接装入的 init.d 脚本不会自动启用，
# R15 之前 cpu-thermal-tuning / ppe-tune 因缺 S* 软链实际未开机运行）。
# 用法：install-tuning.sh <overlay 目录> [仓库根目录] [机型]
# xg-040g-mf：按用户要求跳过 CPU 温控优化，只保留网络转发调优。
set -euo pipefail

OVL="${1:?缺少 overlay 目录}"
REPO="${2:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
MODEL="${3:-}"
SRC="$REPO/config/overlay"
SKIP_THERMAL=0
if [ "$MODEL" = "xg-040g-mf" ]; then SKIP_THERMAL=1; fi

group(){ echo "::group::$*"; }
endg(){ echo "::endgroup::"; }

group "安装 R16a 统一调优（CPU 温控 + 网络转发）"
mkdir -p "$OVL/etc/init.d" "$OVL/etc/sysctl.d" "$OVL/etc/hotplug.d/net" \
         "$OVL/etc/rc.d" "$OVL/usr/sbin" "$OVL/usr/lib" "$OVL/sbin"

if [ "$SKIP_THERMAL" = "0" ]; then
  install -m 0755 "$SRC/etc/init.d/cpu-thermal-tuning" "$OVL/etc/init.d/cpu-thermal-tuning"
  install -m 0755 "$SRC/usr/sbin/cpu-thermal-guard"    "$OVL/usr/sbin/cpu-thermal-guard"
else
  echo "xg-040g-mf：按要求跳过 CPU 温度优化（不安装 cpu-thermal-tuning / guard）"
fi
install -m 0755 "$SRC/etc/init.d/net-forward-tuning"   "$OVL/etc/init.d/net-forward-tuning"
install -m 0644 "$SRC/usr/lib/net-forward-tuning.sh"   "$OVL/usr/lib/net-forward-tuning.sh"
install -m 0755 "$SRC/etc/hotplug.d/net/20-rps"        "$OVL/etc/hotplug.d/net/20-rps"
install -m 0755 "$SRC/etc/init.d/ppe-tune"             "$OVL/etc/init.d/ppe-tune"
install -m 0644 "$SRC/etc/sysctl.d/90-rps.conf"        "$OVL/etc/sysctl.d/90-rps.conf"
install -m 0644 "$SRC/etc/sysctl.d/91-net-tuning.conf" "$OVL/etc/sysctl.d/91-net-tuning.conf"

# 开机自启软链（START=90/95/99）
if [ "$SKIP_THERMAL" = "0" ]; then
  ln -sfn ../init.d/cpu-thermal-tuning "$OVL/etc/rc.d/S90cpu-thermal-tuning"
fi
ln -sfn ../init.d/net-forward-tuning "$OVL/etc/rc.d/S95net-forward-tuning"
ln -sfn ../init.d/ppe-tune            "$OVL/etc/rc.d/S99ppe-tune"

# 自检：文件齐全、可执行、软链正确、关键调优参数存在
THERMAL_FILES=""
if [ "$SKIP_THERMAL" = "0" ]; then
  THERMAL_FILES="etc/init.d/cpu-thermal-tuning usr/sbin/cpu-thermal-guard"
fi
for f in $THERMAL_FILES \
  etc/init.d/net-forward-tuning \
  usr/lib/net-forward-tuning.sh \
  etc/hotplug.d/net/20-rps \
  etc/init.d/ppe-tune \
  etc/sysctl.d/90-rps.conf \
  etc/sysctl.d/91-net-tuning.conf; do
  [ -e "$OVL/$f" ] || { echo "::error::调优文件缺失: $f"; exit 1; }
done
if [ "$SKIP_THERMAL" = "0" ]; then
  for l in S90cpu-thermal-tuning S95net-forward-tuning S99ppe-tune; do
    [ -L "$OVL/etc/rc.d/$l" ] || { echo "::error::调优自启软链缺失: $l"; exit 1; }
    [ -e "$OVL/etc/rc.d/$l" ] || { echo "::error::调优自启软链断链: $l"; exit 1; }
  done
  grep -q "cap=1000000" "$OVL/etc/init.d/cpu-thermal-tuning" || {
    echo "::error::CPU 温控缺少 cap=1000000"; exit 1; }
  grep -q "up_threshold" "$OVL/etc/init.d/cpu-thermal-tuning" || {
    echo "::error::CPU 温控缺少 ondemand up_threshold"; exit 1; }
  grep -q "LOW=800000" "$OVL/usr/sbin/cpu-thermal-guard" || {
    echo "::error::温控守护缺少 LOW=800000"; exit 1; }
  grep -q "EMERG" "$OVL/usr/sbin/cpu-thermal-guard" || {
    echo "::error::温控守护缺少最低频应急档"; exit 1; }
else
  for f in etc/init.d/cpu-thermal-tuning usr/sbin/cpu-thermal-guard; do
    [ ! -e "$OVL/$f" ] || { echo "::error::xg-040g-mf 不应包含 $f"; exit 1; }
  done
  [ ! -e "$OVL/etc/rc.d/S90cpu-thermal-tuning" ] || {
    echo "::error::xg-040g-mf 不应包含 CPU 温控自启软链"; exit 1; }
fi
for l in S95net-forward-tuning S99ppe-tune; do
  [ -L "$OVL/etc/rc.d/$l" ] || { echo "::error::调优自启软链缺失: $l"; exit 1; }
  [ -e "$OVL/etc/rc.d/$l" ] || { echo "::error::调优自启软链断链: $l"; exit 1; }
done
grep -q "rps_sock_flow_entries = 65536" "$OVL/etc/sysctl.d/90-rps.conf" || {
  echo "::error::RFS rps_sock_flow_entries 校验失败"; exit 1; }
grep -q "default_qdisc = fq" "$OVL/etc/sysctl.d/91-net-tuning.conf" || {
  echo "::error::default_qdisc=fq 校验失败"; exit 1; }
grep -q "netdev_budget = 1000" "$OVL/etc/sysctl.d/91-net-tuning.conf" || {
  echo "::error::NAPI netdev_budget 校验失败"; exit 1; }
grep -q "netdev_max_backlog = 16384" "$OVL/etc/sysctl.d/91-net-tuning.conf" || {
  echo "::error::netdev_max_backlog 校验失败"; exit 1; }
grep -q "ip_local_port_range = 10240 65535" "$OVL/etc/sysctl.d/91-net-tuning.conf" || {
  echo "::error::ip_local_port_range 校验失败"; exit 1; }
grep -q "nf_conntrack_max = 65536" "$OVL/etc/sysctl.d/91-net-tuning.conf" || {
  echo "::error::nf_conntrack_max 校验失败"; exit 1; }
grep -q "hashsize" "$OVL/etc/init.d/net-forward-tuning" || {
  echo "::error::conntrack hashsize 调优缺失"; exit 1; }
grep -q "tcp_congestion_control=bbr" "$OVL/etc/init.d/net-forward-tuning" || {
  echo "::error::BBR 二次确认缺失"; exit 1; }
if [ "$SKIP_THERMAL" = "0" ]; then
  echo "调优已安装：CPU 温控(4 档含应急最低频) + RPS/RFS/XPS + fq/BBR + NAPI + conntrack/TCP + PPE bind_rate（全部带 rc.d 自启）"
else
  echo "xg-040g-mf 调优已安装：仅 RPS/RFS/XPS + fq/BBR + NAPI + conntrack/TCP + PPE bind_rate；CPU 温控已移除"
fi
endg
