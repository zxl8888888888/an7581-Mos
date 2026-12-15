#!/bin/sh
# 手机上报域名拦截：部署 / 回滚（可重复执行）
# 清单随固件内置，设备无外网也可部署；只有内置清单缺失时才尝试联网下载。
set -u

LIST=/etc/dnsmasq.d/bufanche.conf
SRC=/usr/share/phone-report-block/bufanche.conf
URL=https://bufanche.com/downloads/privacy-blocklist/dnsmasq-A.conf
BACKUP=/root/phone-block/backup
STATE=phone_block.settings

log() { echo "[phone-block] $*"; }

list_count() {
	local c
	[ -s "$1" ] || { echo 0; return; }
	c="$(grep -c '^address=/' "$1" 2>/dev/null || true)"
	printf '%s\n' "${c:-0}"
}

find_section() {
	uci -q show firewall 2>/dev/null | grep -F ".name='$1'" | head -1 | sed 's/\.name=.*//'
}

delete_rule() {
	while :; do
		local sec
		sec="$(find_section "$1")"
		[ -n "$sec" ] || break
		uci -q delete "$sec"
	done
}

save_backup() {
	mkdir -p "$BACKUP"
	uci -q get dhcp.@dnsmasq[0].confdir >"$BACKUP/confdir" 2>/dev/null || : >"$BACKUP/confdir"
	uci -q get dhcp.@dnsmasq[0].logqueries >"$BACKUP/logqueries" 2>/dev/null || : >"$BACKUP/logqueries"
	cp /etc/config/dhcp "$BACKUP/dhcp.orig" 2>/dev/null || true
	cp /etc/config/firewall "$BACKUP/firewall.orig" 2>/dev/null || true
}

restore_dnsmasq() {
	local v
	if [ -f "$BACKUP/confdir" ]; then
		v="$(cat "$BACKUP/confdir")"
		if [ -n "$v" ]; then uci -q set dhcp.@dnsmasq[0].confdir="$v"; else uci -q delete dhcp.@dnsmasq[0].confdir; fi
	else
		uci -q delete dhcp.@dnsmasq[0].confdir
	fi
	if [ -f "$BACKUP/logqueries" ]; then
		v="$(cat "$BACKUP/logqueries")"
		if [ -n "$v" ]; then uci -q set dhcp.@dnsmasq[0].logqueries="$v"; else uci -q delete dhcp.@dnsmasq[0].logqueries; fi
	else
		uci -q delete dhcp.@dnsmasq[0].logqueries
	fi
	uci commit dhcp
}

install_block() {
	local count source tmp enabled_now
	mkdir -p /etc/dnsmasq.d
	enabled_now="$(uci -q get "$STATE.enabled" 2>/dev/null || true)"
	count="$(list_count "$SRC")"
	if [ "$count" -ge 300 ]; then
		cp "$SRC" "$LIST"
		source=bundled
	else
		tmp="/tmp/phone-block-list.$$"
		if command -v timeout >/dev/null 2>&1; then
			timeout 15 wget -q -O "$tmp" "$URL" 2>/dev/null || true
		else
			wget -q -O "$tmp" "$URL" 2>/dev/null || true
		fi
		count="$(list_count "$tmp")"
		if [ "$count" -ge 300 ]; then
			mv "$tmp" "$LIST"
			source=download
		else
			rm -f "$tmp"
			log "没有可用清单，停止部署"
			return 1
		fi
	fi
	if [ "$enabled_now" != "1" ] || [ ! -f "$BACKUP/confdir" ]; then
		save_backup
	fi

	if [ -z "$(find_section '手机DNS劫持')" ]; then
		uci -q add firewall redirect >/dev/null
		uci -q set firewall.@redirect[-1].name='手机DNS劫持'
		uci -q set firewall.@redirect[-1].src='lan'
		uci -q set firewall.@redirect[-1].src_dport='53'
		uci -q set firewall.@redirect[-1].dest='lan'
		uci -q set firewall.@redirect[-1].dest_port='53'
		uci -q set firewall.@redirect[-1].proto='tcp udp'
		uci -q set firewall.@redirect[-1].target='DNAT'
	fi
	if [ -z "$(find_section '手机拦DoT')" ]; then
		uci -q add firewall rule >/dev/null
		uci -q set firewall.@rule[-1].name='手机拦DoT'
		uci -q set firewall.@rule[-1].src='lan'
		uci -q set firewall.@rule[-1].dest='wan'
		uci -q set firewall.@rule[-1].dest_port='853'
		uci -q set firewall.@rule[-1].proto='tcp udp'
		uci -q set firewall.@rule[-1].target='REJECT'
	fi
	uci set dhcp.@dnsmasq[0].confdir='/etc/dnsmasq.d'
	uci set dhcp.@dnsmasq[0].logqueries='1'
	uci set "$STATE.enabled='1'"
	uci commit firewall
	uci commit dhcp
	uci commit phone_block

	/etc/init.d/firewall restart >/dev/null 2>&1 || true
	/etc/init.d/dnsmasq restart >/dev/null 2>&1 || true
	log "已部署：$source，清单 $(list_count "$LIST") 条"
	[ "$(list_count "$LIST")" -ge 300 ]
}

uninstall_block() {
	rm -f "$LIST"
	rmdir /etc/dnsmasq.d 2>/dev/null || true
	delete_rule '手机DNS劫持'
	delete_rule '手机拦DoT'
	delete_rule '手机拦DoT-本机'
	uci commit firewall
	restore_dnsmasq
	uci set "$STATE.enabled='0'"
	uci commit phone_block
	/etc/init.d/firewall restart >/dev/null 2>&1 || true
	/etc/init.d/dnsmasq restart >/dev/null 2>&1 || true
	log "已回滚：清单、防火墙规则和 dnsmasq 设置已恢复"
	return 0
}

case "${1:-status}" in
	install) install_block ;;
	uninstall) uninstall_block ;;
	boot)
		[ "$(uci -q get "$STATE.enabled" 2>/dev/null || true)" = "1" ] && install_block >/dev/null 2>&1 || true
		;;
	status)
		echo "enabled=$(uci -q get "$STATE.enabled" 2>/dev/null || echo 0) count=$(list_count "$LIST")"
		;;
	*)
		echo "用法: $0 install|uninstall|boot|status" >&2
		exit 2
		;;
esac
