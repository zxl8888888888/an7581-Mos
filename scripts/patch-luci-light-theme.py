#!/usr/bin/env python3
"""Remove the default Bootstrap theme dependency from LuCI light collection.

R16h keeps only the MYOS-NEW theme.  luci-light normally pulls
luci-theme-bootstrap; drop that dependency so the bootstrap theme package and
its files are not installed.
"""
import pathlib
import sys

if len(sys.argv) != 2:
    raise SystemExit("用法: patch-luci-light-theme.py <collections/luci-light/Makefile>")
p = pathlib.Path(sys.argv[1])
if not p.is_file():
    raise SystemExit(f"缺少 luci-light Makefile: {p}")
s = p.read_text(encoding="utf-8")
lines = s.splitlines(keepends=True)
kept = [line for line in lines if "luci-theme-bootstrap" not in line]
if kept == lines:
    print(f"{p.name}: 已无 luci-theme-bootstrap 依赖，跳过")
else:
    p.write_text("".join(kept), encoding="utf-8")
    print(f"{p.name}: 已移除 luci-theme-bootstrap 依赖")
