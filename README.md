# AN7581 FTTR 光猫第三方固件

基于 [pbs05/ponwrt](https://github.com/pbs05/ponwrt)（OpenWrt main / 内核 6.18，APK 包管理）为 Airoha AN7581 平台 FTTR 光猫定制的固件，GitHub Actions 全自动构建，产物发布在 [Releases](https://github.com/zxl8888888888/an7581-Mos/releases)。

## 支持机型

| 机型 | 平台 | 说明 |
|---|---|---|
| 诺基亚 XG-040G-MD    | AN7581 | FTTR 主猫 |
| 诺基亚 XG-140G-MD    | AN7581 | FTTR 主猫；复用 040G-MD 平台/DTS，支持 2.5G WAN |
| 烽火 HG5382a         | AN7581 | FTTR 主猫 |
| 中兴 HG5585F-CT / CU | AN7581 | FTTR 主猫 |
| 华三 HM2004-DU | AN7581 + MT7916 | FTTR 母猫（首刷前务必备份 factory 分区） |

## 固件版本

| 版本 | 后缀 | 定位 |
|---|---|---|
| 正式版 | `B27` | 四机型全家桶，功能完整 |
| 个人版 | `P27` | MD 专享，QModem 4G/5G 全功能 + 更多插件 |
| 光猫版 | `M27` | 极简 PON 桥接，仅基础光猫功能 |


## 全版本内置

- **远程访问**：不集成 ，请用自建方案
- 常用插件：SmartDNS / UPnP / SQM 智能队列（全中文）
- EIP93 硬件加密引擎 + cryptodev、AN7581 ARM64/NEON/BS 软件 AES、CPU 超频（devmem 路径）、airoha NPU 界面
- 概览页 CPU 频率 / 温度 / 编译时间全部正常显示（autocore + 直读内核节点）
- 固件版本显示 **Mos R17b**（`openwrt_release` / `banner` / `os-release` 统一注入，不再显示 SNAPSHOT）
- 中文界面（luci-i18n-zh-cn）、默认 MYOS-NEW（Mos）面板，另含可选 7Dollar 主题（Argon/Bootstrap 已移除）、kmod-tcp-bbr + kmod-sched（BBR + fq pacing）、R16b 统一调优（4 档 CPU 温控守护 + RPS/RFS/XPS + fq/BBR + NAPI/conntrack/TCP）
- HG5585F-CT 带 WiFi 构建依赖 `gcc-riscv64-unknown-elf` / `binutils-riscv64-unknown-elf`（编译 MT7916 NPU 固件补丁），工作流已自动安装并在 prepare 阶段预检
- QModem 全功能 v3.2.0（短信转发 / TTL 修整 / QFirehose）、USB 4G/5G 驱动栈（QMI/PPP/MT7xx）、FileBrowser、SMB 开箱即用、CPU 频率调节界面

## 按需求移除（不回滚）

- PassWall / Xray / sing-box、上网时间控制（accesscontrol）、微信推送（wechatpush）
- ddnsto 远程访问、Tailscale
- 网络唤醒（WOL）、网络带宽监视器（nlbwmon）、AdGuard Home

构建脚本里有反向断言：这些包一旦被依赖残留带入 `CONFIG_PACKAGE_*=y`，构建直接失败，不会悄悄进固件。

## 刷机注意

- **HM2004-DU 首刷必做**：先备份 factory 分区（决定路由模式的原厂数据）
  ```sh
  cat /proc/mtd   # 确认 factory 分区编号
  dd if=/dev/mtd5 of=/tmp/factory.bin   # 编号按实际替换
  ```
- 通用升级：LuCI「系统 → 备份/升级」上传对应 `.itb`，保留配置升级
- 刷机有变砖风险，请自备 TTL 恢复手段

## R17b 变更（2026-12-26）

- **NPU 固件层升级为 ClankerNPU 735529c（2026-09-28）**：
  - 来源：https://github.com/ClankerConstruction/ClankerNPU
  - 用开源重写的 AN7581 NPU 固件替代原厂 TLB7.8.0.0_v003 镜像；
  - `HG5585F-CT` 使用 `AN7581_MT7916`（kite RX 路径）；
  - 其余 AN7581 机型使用 `AN7581_MT7992`（保持原厂默认 NPU 镜像对应的 MT7992 变体）；
  - 保持 `CLANKER=0`，使用原厂 host driver ABI，不更换 Airoha host driver；
  - 包含 TDMA TX/RX、16K FOE、kite/eagle RX 等 AN7581 修复；
  - 新增本地包 `airoha-en7581-clanker-npu-firmware` /
    `airoha-en7581-mt7916-clanker-npu-firmware`，由 prepare 在源码树内选择；
  - 旧的原厂 NPU 固件包不再被选中，避免同名固件文件冲突。
- 版本升到 **R17b**，正式版批次仍为 **B27**。个人版 / 光猫版也切换到同一 ClankerNPU 源。

## R17a 变更（2026-12-25）

- 加入 **AN7581 NPU 二层桥接硬件加速**：
  - 采用 OpenWrt PR #24038 的 firewall4 bridge flowtable 方案，补入 firewall4 `001` / `002` 补丁；
  - 覆盖 qwe 旧版 firewall4 bridge 补丁，使用新版桥成员/VLAN 解析、硬件能力探测、停止清理和优雅 hotplug 生命周期；
  - Airoha AN7581 的 `DEFAULT_PACKAGES` 增加 `kmod-nft-bridge`；
  - 删除旧版仅处理 WiFi 事件的 `50-fw4-bridge-reload`，由 firewall4 通用桥 hotplug 接管；
  - 保留 qwe 已有 AN7581 PPE/L2B、L2 桥接端口和 nft bridge flowtable 内核补丁；
  - 继续默认开启 firewall4 `flow_offloading` / `flow_offloading_hw` 和 PPE `bind_rate=2`。
- 版本升到 **R17a**，正式版批次仍为 **B27**。个人版 / 光猫版沿用同一套 NPU 桥接硬件加速。

## R17 变更（2026-12-25）

- `voice-an7581` 仅保留给 **HG5585F-CT** 和 **XG-140G-MD**：
  - 从正式版主 seed 移除 voice 包，新增 `config/seed-voice.config` 只在上述两个机型注入
  - 仅这两个机型复制 `en75xx-voip` / `asterisk-chan-en75xx` 源码包
  - 其他机型在 defconfig 后反向校验，不得选中任何 voice 包
  - 上游 packages feed 已移除旧 `lang/rust`，保留 `config/feeds/packages/lang/rust` 最后一版并让三个 prepare 脚本在 feeds update 后恢复；工作流安装 `rustup target aarch64-unknown-linux-musl` 以适配新 Rust 工具链
- 从 MYOS 主题删除 SIM 卡功能及依赖：
  - 删除 `sim_names` 云端查询路由、`nradio_crypto` 调用及 SIM 名称缓存
  - 删除 QModem SIM 信息读取、`c2000max-sim-select` 状态读取
  - 删除首页 SIM 卡槽/当前 SIM/SIM 名称/识卡状态及 SIM 名称刷新按钮
  - 保留蜂窝信号、运营商、频段、APN、数据接口等非 SIM 能力
- 版本升到 **R17**，正式版批次仍为 **B27**

## R16j 变更（2026-12-22）

- 合并 AN7581 FXS 语音移植（en75xx-voip：PCM + ZSI + Le9642 + HG5585F voice DTS；Asterisk/PJSIP + asterisk-chan-en75xx）到 R16i 四机型全矩阵（HG5382A / HG5585F-CT / XG-040G-MD / XG-140G-MD）
  - 目前 Le9642 的 ZSI bring-up 仍停在 `unexpected chip id 00 00`，`/dev/en75xx-fxs0` 还没出现，电话功能暂不可用（驱动会自检失败，不影响其它功能）
- 出厂默认 LAN IP 固定为 **192.168.1.1**（正式版/个人版/光猫版一致）
- root 登录密码固定为 **admin**（正式版/个人版/光猫版一致）

## R16i 变更（2026-12-21）

- 本地网关卡片的 `▤` 占位图标改为主题 Apple 图标（`brand.png`），不再只显示右上角附加图标
- 修复设备信息仍显示 `M-OS`：
  - MYOS 首页视图从 `home.js` 改名为 `home-mos.js`，控制器与 Makefile 同步更新
  - 新 URL 绕过浏览器对旧 `home.js` 的缓存，设备信息重新读取 `Mos` 品牌
- 增加可选主题 **7Dollar**（`itsmaiGe/luci-theme-7dollar` 1.0.22）：
  - 本地集成 `package/luci-theme-7dollar`
  - 所有版本构建包含，默认主题仍为 Mos，可在语言和界面切换
  - 不覆盖已选主题；`98-prune-themes` / `99-myos-new` 保留 `Mos` 与 `7Dollar`
- `weather.js` / `style.css` 缓存版本更新为 `20261221-r16i`
- 版本升到 **R16i**，正式版批次仍为 **B27**

## R16h 变更（2026-12-21）

- 语言和界面主题名称 `MYOS_NEW` 改为 **`Mos`**（`luci.themes.Mos`），并清理旧的 `luci.themes.MYOS_NEW`
- 修复左侧栏天气卡上方日期/时间/星期/农历不显示：
  - `weather.js` 之前使用旧的 `?v=20261220-r16f` 地址，浏览器继续用 R16f 的旧缓存；现改为 `?v=20261221-r16h`
  - `style.css` 同步改版本号，确保侧栏时钟样式刷新
- 修复本地网关卡 Apple 图标不显示：
  - 不再依赖可能被浏览器缓存的 `home.js` 内联替换
  - 通过已更新版本号的 `style.css` 给 `m-product` 卡片增加右上角 Apple 图标
- 彻底移除 Bootstrap 主题文件：
  - 三个 prepare 脚本 patch `luci-light` 的 Makefile，移除对 `luci-theme-bootstrap` 的依赖
  - 三个 seed 明确 `# CONFIG_PACKAGE_luci-theme-bootstrap is not set`
  - 构建后反向校验不得安装 Bootstrap/Argon/Aurora/Vantage
  - 版本升到 **R16h**，正式版批次仍为 **B27**

## R16g 变更（2026-12-20）

- **移除 AN7583 支持，停止构建 XG-040G-MF**：
  - 正式版仅构建 HG5382A / HG5585F-CT / XG-040G-MD / XG-140G-MD
  - 个人版 / 光猫版仅构建 XG-040G-MD
  - 移除脚本中的 AN7583 AES、模型白名单、bootloader 处理、supported_devices 规则、cpufreq 分支
  - 剩余 AN7581 机型恢复统一 CPU 温控安装
- 首页「本地网关」卡片加入 Apple 图标（与主题品牌图标一致）
- 左下角天气卡片上方增加日期、时间、星期和农历；每秒更新时间，农历跟随日期
- 主题和固件版本中的 `M-OS` 品牌统一改为 **`Mos`**（含标题、侧栏、登录页、页脚、CSV 文件名、版本字符串）
- 版本升到 **R16g**，正式版批次仍为 **B27**

## R16f 变更（2026-12-20）

- 删除语言和界面中残留的其他主题选项：
  - 新增 `98-prune-themes`：清理升级后仍留在 `luci.themes` 中的 Argon、Bootstrap、Footstrap、Material 等旧选项，只保留 `MYOS_NEW`
  - `99-myos-new` 同步增加清理循环，并继续把默认主题设为 MYOS
- 天气卡片从首页主栏移出，放到左侧栏底部、版本显示（`m-sidebar-bottom`）正上方
  - 改为全局 `weather.js`，所有 MYOS 页面侧栏均显示
  - 保留刷新按钮、点击卡片手动刷新、30 分钟自动刷新和失败 5 分钟重试
- 版本升到 **R16f**，正式版批次仍为 **B27**

## R16e 变更（2026-12-20）

- OpenClash：保持上游最新 **Mihomo v1.19.35**（已验证代理正常）；继续保留 Lua 加载优化，并将旧配置迁移检测改为纯字符串查找，避免漏检
- 修复 xg-040g-mf CPU 温度不显示：
  - 首页与 LuCI 状态页不再只读 `thermal_zone0`，改为遍历全部 `thermal_zone*`，优先 CPU/SOC 类型并取有效最大值
  - `/sbin/tempinfo` 同步改为全温区读取
  - xg-040g-mf 仍不启用 CPU 温度优化（温控脚本保持移除），仅修复显示
- 首页天气卡片增加独立的 **刷新按钮**；点击卡片仍可手动刷新
- UI 面板清理：所有固件版本仅保留默认 **MYOS-NEW** 主题，删除 Argon 及其他主题；个人版/光猫版同步改为 MYOS-NEW 默认
- 版本升到 **R16e**，正式版批次仍为 **B27**

## R16d 变更（2026-12-20）

- 首页左侧栏底部新增**天气卡片**：
  - 自动通过路由器出口 IP 定位城市，显示温度、天气、城市、湿度、最高/最低温和更新时间
  - 数据来自 Open-Meteo，后端 `/admin/myos/weather` 缓存 30 分钟
  - 页面每 30 分钟自动刷新，失败后 5 分钟自动重试
  - 点击天气卡片立即手动刷新
  - 布局编辑器标记为“天气”，默认放在主栏底部（左下角）
- OpenClash：
  - 上游 `luci-app-openclash` 当前最新为 **0.48.002**，与 immortalwrt/luci feed 一致，无需升级包
  - 内置 Mihomo 内核从 **v1.19.33** 更新到 **v1.19.35**
  - 优化 LuCI 加载：把 `luci.openclash` 每次加载都执行的 shell grep/sed 迁移检查改为纯 Lua 文件检查，只有真正存在旧配置时才执行 sed
- CPU 温度优化：按用户要求仅从 **xg-040g-mf** 移除
  - 不安装 `cpu-thermal-tuning`、`cpu-thermal-guard` 和 S90 自启软链
  - 其他 4 个机型保持原 CPU 温度优化不变
  - xg-040g-mf 仍保留网络转发、RPS/RFS/XPS、fq/BBR、conntrack、PPE 调优
- 固件版本升到 **R16d**，正式版批次后缀改为 **B27**；个人版 P27，光猫版 M27。

## R16c 变更（2026-12-19）

- 修复 R16b 的 `patch-supported-devices.py` 没有真正清理已有重复 `SUPPORTED_DEVICES` 条目：
  现在会在补全前按设备块合并去重（保留一行），仍保持幂等和只增不删其他内容。
- 修正 R16b 正式版 Release 标题漏写 `-CT` 的问题（`HG5585F-CT`）。
- 版本升到 **R16c**。

## R16b 变更（2026-12-19）

- **修复 HG5585F-CT 带 WiFi 编译失败**：`airoha-en7581-mt7916-npu-firmware` 的 `Build/Compile`
  会运行 `tools/tdma_retry.py`，该脚本在编译期调用 `riscv64-unknown-elf-gcc` / `nm` / `objcopy`
  现场编译 RV32 去重补丁；GitHub runner 默认没有这套裸机工具链，导致
  `FileNotFoundError: 'riscv64-unknown-elf-gcc'`，只有带 WiFi 的 HG5585F-CT 失败、其余 4 个机型正常。
  - 三个工作流（`build.yml` / `build-personal.yml` / `build-pon.yml`）的依赖安装统一加入
    Ubuntu 包 `gcc-riscv64-unknown-elf`、`binutils-riscv64-unknown-elf`，并增加工具链版本校验步骤。
  - `scripts/prepare.sh` 在 `make defconfig` 后对 WiFi 机型（`hg5585f-ct` / `hg5585f-cu` /
    `h3c_hm2004-du`）断言 `kmod-mt7915e`、`kmod-mt7916-firmware`、
    `airoha-en7581-mt7916-npu-firmware`、`wpad-openssl` 均已选中，并提前检查
    `riscv64-unknown-elf-{gcc,nm,objcopy}`，缺失时在编译前给出明确报错。
  - `build.yml` 的 push 路径过滤补上 `.github/workflows/build.yml`，避免只改工作流不触发验证构建。
- **修复光猫版保留配置升级被首启脚本重置**：`extra/prepare-pon.sh` 此前仍写
  `99-lan-ip` / `99-timezone` / `99-lang`，每次 sysupgrade 后首启都会把用户改过的 LAN IP、
  时区/语言覆盖回默认；现与正式版/个人版一致，改为 patch `config_generate` 出厂默认值
  （LAN 192.168.2.1、hostname 机型名、Asia/Shanghai、国内 NTP）+ 静态 `files/etc/config/luci`。
  同时光猫版概览页补齐 `pon-status.json` rpcd file ACL（温度/频率/`fs.exec` 授权）。
- **修复 supported_devices 补丁产生重复条目**：原三处 `sed` 链式追加会在 `ct`↔`ct-usb-sfp`、
  `md-ubi`↔`md-ubi-usb-sfp` 成对规则间互相命中，导致同一设备块重复写入同名条目；
  新增 `scripts/patch-supported-devices.py`，按设备块只补缺失 compatible 名、幂等且校验，
  三种版本准备脚本统一调用（正式版额外补 `fiberhome,hg5382a`）。
- **其他代码修复**：
  - `extra/prepare-personal.sh` / `extra/prepare-pon.sh` 增加 `MODEL:SUBTARGET` 白名单校验，
    防止用错机型/子目标组合白跑数小时。
  - `scripts/build.sh` / `extra/build-extra.sh` 的 `BUILD-INFO.txt` 改为从源码仓库 origin
    动态读取来源（此前固定写死 `pbs05/ponwrt`，正式版实际克隆的是 `qwe-qaq/ponwrt`）。
- 版本升到 **R16b**（固件命名 `arioha-<机型>-R16b-<批次>-<月>-<日>.itb`，版本显示 Mos R16b）。

## R16a 变更（2026-12-19）

- **代码审查修复**：
  - 光猫版移除旧的 `98-dns-cache`（`cachesize=2000`），不再把上游默认 8000 反手调小
  - OAF：`files/fwx.config` 的 `disable_hnat` 由 `0` 改为 `1`，与 `appfilter.init` 首启默认值一致；Makefile 补上 `fwx.config → /etc/config/fwx` 安装（此前 `conffiles` 指向未安装文件），appfilter 升 r11
  - 删除仓库误提交的 vim 交换文件 `.dashboard.htm.swp`
  - `cpu-thermal-tuning` 的 ondemand 参数同时兼容全局 `cpufreq/ondemand` 与按 policy 的 `policy*/ondemand` 布局，数值写入前做非数字保护，新增 `reload_service` 重载即重施参数
- **CPU 温度优化升级**：温控守护改为 4 档——≥70°C→0.9GHz、≥78°C→0.8GHz、≥85°C→最低可用频点（自动读取 `scaling_available_frequencies`，缺省 600MHz）；温度取全部 CPU/SOC 相关 `thermal_zone` 的最高值（按 `type` 匹配 cpu/soc/airoha/core/package/tsens，无匹配才回退全部传感器最高值），不再只盯 `thermal_zone0`
- **网络速度与转发优化升级**：
  - 三个版本种子统一加入 `kmod-sched`（提供 `sch_fq`），`net.core.default_qdisc=fq`，让 BBR 走完整 fq pacing 而不是内部 pacing 退化路径；`net-forward-tuning` 在 START=95 预加载 `tcp_bbr`/`sch_fq` 并二次确认 `tcp_congestion_control=bbr`
  - START=95 预加载 `nf_conntrack` 并把哈希桶 `hashsize` 扩到 16384（`nf_conntrack_max 65536 / 4`），大连接表查找不再退化
  - RPS/RFS 单队列 RFS 流表上限 16384 → 32768，充分使用 65536 全局表
- 版本升到 **R16a**。

## R16 变更（2026-12-17）

- **固件版本不再显示 SNAPSHOT**：新增 `scripts/patch-version.sh`，构建时把上游 `include/version.mk` 的版本默认值改为 `Mos` / `R16` / 构建日期，`/etc/openwrt_release`、`/etc/banner`、`/usr/lib/os-release` 同步生效；LuCI 状态页、Mos 首页/侧栏/页脚、SSH 登录 banner 均显示 **Mos R16**。构建末尾校验 `openwrt_release` 含 `SNAPSHOT` 直接失败。
- **修复调优脚本开机不自启**：`cpu-thermal-tuning`、`ppe-tune` 之前只写进 `/etc/init.d`，缺少 `/etc/rc.d/S*` 软链，开机实际没有运行。R16 新增统一安装器 `scripts/install-tuning.sh`，正式版 / 个人版 / 光猫版全部安装并创建 `S90cpu-thermal-tuning`、`S95net-forward-tuning`、`S99ppe-tune` 自启软链（带断链校验）。
- **CPU 温度优化升级（全版本覆盖）**：
  - 静态限频保持 1.0GHz；ondemand 更保守：`up_threshold=90`、`sampling_down_factor=20`、`sampling_rate=100ms`、`ignore_nice_load=1`，关闭 `boost` 与 `io_is_busy`
  - 新增 `/usr/sbin/cpu-thermal-guard` 温控守护：≥78°C 降到 0.8GHz，≥70°C 降到 0.9GHz，≤62°C 逐级恢复 1.0GHz（带滞回，仅档位变化时写 sysfs，不干扰手动调频）
  - 个人版 / 光猫版此前没有 CPU 温控，本次一并覆盖
- **网络速度与转发能力优化（全版本覆盖）**：
  - RPS/RFS：改为按在线 CPU 动态生成掩码（AN7581 4 核→`f`，AN7583 2 核→`3`，不再写死 `e`）；全局流表 `32768 → 65536`，按 RX 队列数均分；多发送队列启用 XPS 轮询绑定；网卡热插拔自动应用
  - NAPI：`netdev_max_backlog 8192 → 16384`、`netdev_budget=1000`、`netdev_budget_usecs=8000`、`gro_normal_batch=16`、`somaxconn=4096`
  - conntrack/TCP：`net-forward-tuning`（`START=95`）在防火墙/网络就绪后二次应用 sysctl（修复 `nf_conntrack` 尚未加载时 `net.netfilter.*` 被静默跳过）；缩短 UDP / time_wait / close_wait 超时；`tcp_fastopen=3`、`tcp_slow_start_after_idle=0`、`tcp_mtu_probing=1`、`tcp_tw_reuse=1`、`tcp_max_syn_backlog=8192`；临时端口范围扩到 `10240-65535`（代理/Mihomo 大量出站连接不再耗尽端口）
  - PPE：`bind_rate` 保持 2，改为带重试的 procd init 并补自启软链
  - 说明：OAF 默认 `disable_hnat=1` 仍会关闭硬件流卸载（否则应用过滤失效），以上调优针对软件转发路径充分榨取多核
- 版本升到 **R16**。

## R15 变更（2026-12-16）

- 修复左侧导航栏/首页菜单打不开：旧的 `shell.js` 浏览器缓存与新页面不匹配。
  脚本改名为 `app-shell.js` 并更新版本查询，强制浏览器重新加载；侧栏、折叠菜单和首页导航恢复。
- 登录页与登录后品牌图标仍显示旧图：所有 `brand.png` 引用增加新版本参数，绕过旧缓存；左上/登录图标统一为苹果图标。
- **删除手机上报拦截功能**：移除 `phone-report-block` 包、右上角开关、`phone-block.js`、控制器接口、后台脚本和内置清单。
- 保留 Mos 品牌、已移除的搜索设置、CPU 温度优化、XG-140G 显示修复和 4 机型支持。
- 版本升到 **R15**。

## R13d 变更（2026-12-16）

- 删除 MYOS 侧栏的“搜索设置”输入框及对应筛选逻辑。
- 界面中所有可见的 `MYOS` / `MYOS-NEW` 文案统一改为 `Mos`（标题、侧栏、登录页、页脚、向导、CSV 文件名、主题版本）。
- 左上角品牌图标替换为苹果图标（`brand.png`，512×512，透明背景）。
- 版本升到 **R13d**。

## R13b 变更（2026-12-15）

- 修复 XG-140G-MD 在 LuCI/ubus 中显示为 XG-040G-MD 的问题：为 140G 生成独立 DTS，
  `model` 改为 `Nokia XG-140G-MD (UBI)`；`compatible` 仍以 040G 为首，保留
  原 040G 的 network/PON/升级 board_name 映射与刷机兼容性。
- CPU 温度优化（全部型号）：新增 `/etc/init.d/cpu-thermal-tuning`，每次启动生效：
  - AN7581/AN7583 最高频从 1.2GHz 限制到 1.0GHz
  - ondemand `up_threshold=85`、`sampling_down_factor=10`、`sampling_rate=100000`
  - 关闭 CPU boost，启用 ignore_nice_load
- 版本升到 **R13b**。

## R13a 变更（2026-12-15）

- 新增 **XG-140G-MD** 固件：复用 XG-040G-MD 平台/DTS，镜像 metadata 同时支持 `nokia,xg-140g-md-ubi` 与 `nokia,xg-040g-md-ubi`。
- 新增 **HG5585F-CT** 固件（AN7581 + MT7916D）；构建时自动带入 MT7916/无线包。
- **内存/固件占用优化（全部型号）**：MYOS-NEW 删除未使用的 C2000/C5800/C8 产品图和背景视频（约 15MB），登录品牌图从 1254×1254 压缩到 512×512；保留通用设备图标与完整面板功能。
- AES：AN7581 型号统一走 ARM64/NEON/BS 软件 AES；AN7583 MF 走 ARMv8 CE 硬件 AES。
- 版本升到 **R13a**。

## R13 变更（2026-12-14）

- 删除 MYOS-NEW 侧栏的“打赏支持”“冠名支持”外链。
- 删除连续点击固件版本（snapshot）8 次唤起的插件认证弹窗、`myosmyos` 隐藏入口及 `admin/myos/unlock` 接口。
- 移除主题中的 `unlock.js`、对应 CSS 和控制器路由，避免隐藏认证入口残留。
- 版本升到 **R13**。

## R12 变更（2026-12-13）

- 从 `immortalwrt-by-MYOS` 提取 **MYOS-NEW 通用 UI 面板/主题**，作为三机型默认界面：
  - 首页卡片：CPU/内存/温度/存储、网口、流量、无线、版本等
  - 深色毛玻璃/浅色、手机导航、侧栏搜索、全局通知
  - 适配未知机型为通用设备标记；本固件三机型均按 generic 展示
- 原 Argon 主题已由 R16e 删除，固件仅保留默认 MYOS-NEW 面板。
- 默认主题写入 `/etc/config/luci`，并由主题自带的 `99-myos-new` 首启注册。
- 版本升到 **R12**。

## R11 变更（2026-12-12）

- **HG5382A**：移除 QModem 全家（含短信转发）和打印服务器（p910nd / kmod-usb-printer / printer-support）；MD/MF 保持原有 QModem 与打印功能。
- **HG5382A / MD（AN7581）**：软件 AES 路径更新为 ARM64 + NEON/bit-sliced（BS）+ XTS，关闭 ARMv8 Crypto Extensions 指令路径（AN7581 Cortex-A53 不支持）。
- **XG-040G-MF（AN7583）**：硬件 AES 保持 ARMv8 Crypto Extensions，并补齐 NEON 回退、BS、XTS；构建时新增实际内核 `.config` 断言。
- **OAF**：修正 feed 中 `open-app-filter` 目录漏清理导致旧版 appfilter/kmod 混装的问题；新固件强制使用本地 7.0.3-r10。
- 三机型回归测试与构建前 AES/QModem/打印包断言全部通过后才允许出包，版本升到 **R11**。

## OAF 家长控制（内置）

自 R09 起，HG5382A / MD / MF 固件自动编入 OAF；R10 增加主程序与 LuCI 的接口配对检查，防止旧 `appfilter` 主程序与新版 `fwx/common` 界面混装导致特征库导入失败：

- `package/OpenAppFilter/`：`appfilter`（用户态）、`luci-app-oaf`（界面）、`oaf`（内核模块）源码
- `package/oaf-feature/`：独立特征库 `feature.bin`（887 应用，v4.0）
- `config/seed.config`、`extra/seed-personal.config`、`extra/seed-pon.config` 已选中
  `appfilter` / `kmod-oaf` / `luci-app-oaf` / `oaf-feature` 及依赖
- `scripts/prepare.sh` 会把两个 package 目录复制进 PonWrt 构建树，并调用 `scripts/check-oaf-interface.py` 校验：
  - 内核模块含 FORWARD 方向修复
  - 用户态含 `import_feature` API，并注册 `fwx/common`
  - LuCI 调用 `fwx/common`，不得再调用旧 `appfilter` 对象
  - `appfilter` 包不内嵌 `feature.bin`，不依赖 libcurl
  - LuCI 含“导入特征库”标签
  - 特征库 SHA256 必须匹配
- `tests/` 回归测试在 GitHub Actions 三机型编译前运行，接口不匹配时会直接阻断构建
- 特征库与应用端仍是分开的：升级 `appfilter` 不会覆盖 `feature.bin`；特征库可在
  LuCI「应用过滤 → 特征库 → 导入特征库」或 `ubus call fwx common` 单独导入校验。
- HNAT/flow offload 默认关闭，避免硬件转发绕过 OAF；如改回 `disable_hnat=0`，
  会出现用户列表无应用、应用记录为空。

## 构建

- 推送到 `main`（`config/**`、`scripts/**`、`package/**` 变更）自动触发正式版构建
- 手动触发：Actions 页 `build-personal.yml`（个人版）、`build-pon.yml`（光猫专版）
- 脚本结构：`scripts/prepare.sh`（正式版）、`extra/prepare-personal.sh`（个人版）、`extra/prepare-pon.sh`（光猫版）；包清单见 `config/seed.config`、`extra/seed-*.config`

## 致谢

[pbs05/ponwrt](https://github.com/pbs05/ponwrt) · [Openwrt-Passwall](https://github.com/Openwrt-Passwall) · [linkease/iStore](https://github.com/linkease/istore)  · myos作者· immortalwrt 团队
