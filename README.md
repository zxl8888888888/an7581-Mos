# AN7581 FTTR 光猫第三方固件

基于 [pbs05/ponwrt](https://github.com/pbs05/ponwrt)（OpenWrt main / 内核 6.18，APK 包管理）为 Airoha AN7581 平台 FTTR 光猫定制的固件，GitHub Actions 全自动构建，产物发布在 [Releases](https://github.com/luxinxin0378-create/an7581-HG5585-md-mf/releases)。

## 支持机型

| 机型 | 平台 | 说明 |
|---|---|---|
| 诺基亚 XG-040G-MD    | AN7581 | FTTR 主猫 |
| 诺基亚 XG-140G-MD    | AN7581 | FTTR 主猫；复用 040G-MD 平台/DTS，支持 2.5G WAN |
| 诺基亚 XG-040G-MF    | AN7583 | FTTR 主猫 |
| 烽火 HG5382a         | AN7581 | FTTR 主猫 |
| 中兴 HG5585F-CT / CU | AN7581 | FTTR 主猫 |
| 华三 HM2004-DU | AN7581 + MT7916 | FTTR 母猫（首刷前务必备份 factory 分区） |

## 固件版本

| 版本 | 后缀 | 定位 |
|---|---|---|
| 正式版 | `B26` | 五机型全家桶，功能完整 |
| 个人版 | `P26` | MD/MF 专享，QModem 4G/5G 全功能 + 更多插件 |
| 光猫版 | `O26` | 极简 PON 桥接，仅基础光猫功能 |


## 全版本内置

- **远程访问**：不集成 ，请用自建方案
- 常用插件：SmartDNS / UPnP / SQM 智能队列（全中文）
- EIP93 硬件加密引擎 + cryptodev、**CPU AES 硬件加速（ARMv8 Crypto Extensions / NEON 位切片，仅 XG-040G-MF）**、CPU 超频（devmem 路径）、airoha NPU 界面
- 概览页 CPU 频率 / 温度 / 编译时间全部正常显示（autocore + 直读内核节点）
- 中文界面（luci-i18n-zh-cn）、Argon 主题、kmod-tcp-bbr、TCP/RPS 调优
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

## R13d 变更（2026-12-16）

- 手机上报拦截改为明确的**圆角滑块开关**样式（44×24px 胶囊轨道 + 20px 圆形滑块）：
  - 打开：自动部署拦截
  - 关闭：自动取消拦截并回滚
- 删除 MYOS 侧栏的“搜索设置”输入框及对应筛选逻辑。
- 界面中所有可见的 `MYOS` / `MYOS-NEW` 文案统一改为 `M-OS`（标题、侧栏、登录页、页脚、向导、CSV 文件名、主题版本）。
- 左上角品牌图标替换为苹果图标（`brand.png`，512×512，透明背景）。
- 版本升到 **R13d**。

## R13c 变更（2026-12-15）

- 新增 **手机上报域名拦截**组件 `phone-report-block`，内置不翻车 A 级清单（352 条，
  `address=/域名/`），右上角增加「上报拦截」开关：
  - 打开开关：自动写入内置清单、配置 dnsmasq 独立目录、添加 53/853 防火墙规则并重启服务
  - 关闭开关：自动删除清单、移除 53/853 规则，并恢复启用前的 dnsmasq `confdir`/`logqueries`
  - 状态持久化到 `/etc/config/phone_block`，重启后按开关状态恢复
  - 设备无外网时使用内置清单；内置清单缺失时才尝试联网下载
- 右上角开关在 MYOS-NEW 所有已登录页面显示，部署/回滚期间显示处理中状态。
- 版本升到 **R13c**。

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
- 原 Argon 主题保留为回退，可在「系统 → 系统 → 语言和界面 → 设计」切换。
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
