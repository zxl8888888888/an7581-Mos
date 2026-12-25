# AN7581 NPU 二层桥接硬件加速补丁

来源：OpenWrt/openwrt PR #24038（generic: add nft_flow_offload bridge offload）
https://github.com/openwrt/openwrt/pull/24038

qwe-qaq/ponwrt 已带有 675-01..14、700 等 nft bridge flowtable 内核补丁，但缺少
PR 中配套的 firewall4 桥接 flowtable 生命周期补丁及 Airoha 默认包
`kmod-nft-bridge`。这里保存两份 firewall4 补丁，由 `scripts/prepare.sh`
在克隆源码后覆盖/注入：

- `001-add-bridge-flowtable-support.patch`：生成 bridge fw4 flowtable（fb）
- `002-harden-bridge-offload-lifecycle.patch`：解析实际桥成员/VLAN、硬件能力探测、
  停止时删除 bridge table、hotplug 等待桥成员后重载
- 向 `target/linux/airoha/an7581/target.mk` 的 DEFAULT_PACKAGES 加入
  `kmod-nft-bridge`，并移除 qwe 旧版仅处理 WiFi 的 50-fw4-bridge-reload
  （由 firewall4 补丁安装的通用 hotplug 接管）

需要源码中的 airoha L2B/PPE 补丁（930/932 等）配合；它们已随 qwe-qaq/ponwrt 进入
R17 构建树。本仓库的 R17a 对四个 AN7581 机型统一启用该桥接硬件卸载链。
