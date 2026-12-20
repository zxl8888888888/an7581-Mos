#!/usr/bin/env python3
"""Optimize luci-app-openclash page load: avoid spawning grep/sed on every require.

The upstream module migrates legacy `config proxy-groups` sections by calling
`grep` and `sed` from shell on every LuCI request.  This patch replaces that
check with a pure Lua read of the two UCI files, invoking sed only when a
legacy section is actually present.
"""
import pathlib
import sys

MARKER = "-- m-os-openclash-speed: pure-Lua legacy-section check"
OLD = '''-- The section types used to be written with a hyphen, convert the stored package once.
do
\tlocal sys = require "luci.sys"
\tif sys.call("grep -q '^config proxy-groups\\\\|^config proxy-providers' /etc/config/openclash /tmp/.uci/openclash 2>/dev/null") == 0 then
\t\tsys.call("sed -i 's/^config proxy-groups/config proxy_groups/;s/^config proxy-providers/config proxy_providers/' /etc/config/openclash /tmp/.uci/openclash 2>/dev/null")
\tend
end
'''
NEW = '''-- m-os-openclash-speed: pure-Lua legacy-section check; only call sed when needed.
do
\tlocal function legacy(path)
\t\tlocal data = fs.readfile(path)
\t\treturn data and (data:match("^config proxy%-groups") or data:match("^config proxy%-providers")
\t\t\tor data:match("\\nconfig proxy%-groups") or data:match("\\nconfig proxy%-providers"))
\tend
\tif legacy("/etc/config/openclash") or legacy("/tmp/.uci/openclash") then
\t\trequire("luci.sys").call("sed -i 's/^config proxy-groups/config proxy_groups/;s/^config proxy-providers/config proxy_providers/' /etc/config/openclash /tmp/.uci/openclash 2>/dev/null")
\tend
end
'''

def main():
    if len(sys.argv) != 2:
        raise SystemExit("用法: patch-openclash-speed.py <luasrc/openclash.lua>")
    p = pathlib.Path(sys.argv[1])
    if not p.is_file():
        raise SystemExit(f"缺少 OpenClash Lua 源码: {p}")
    text = p.read_text(encoding="utf-8")
    if MARKER in text:
        print(f"{p.name}: 已是优化版本，跳过")
        return
    if OLD not in text:
        print(f"::warning::{p.name} 未找到旧迁移块，保持上游实现", file=sys.stderr)
        return
    p.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")
    print(f"{p.name}: 已移除每次页面加载触发的 grep/sed 检查")

if __name__ == "__main__":
    main()
