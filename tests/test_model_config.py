import pathlib
import subprocess
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]


class ModelConfigTest(unittest.TestCase):
    def setUp(self):
        self.prepare = (REPO / "scripts/prepare.sh").read_text()
        self.build = (REPO / "scripts/build.sh").read_text()

    def test_hg5382a_removes_qmodem_and_printer(self):
        self.assertIn('MODEL" = "hg5382a"', self.prepare)
        for token in ("qmodem", "sms-forwarder", "p910nd", "printer", "qfirehose"):
            self.assertIn(token, self.prepare)
        self.assertIn('SEED="$SEED_FILTERED"', self.prepare)
        self.assertIn("不应包含 QModem / 短信转发 / 打印服务器", self.prepare)

    def test_hg5382a_skips_qmodem_printer_overlay_files(self):
        # 仅有包过滤不够：p910nd 菜单、qmodem rpcd 修复、sms_forwarder 修复
        # 都是 prepare.sh 直接写进 rootfs files overlay 的，必须同样跳过。
        self.assertGreaterEqual(self.prepare.count('if [ "$MODEL" != "hg5382a" ]'), 3)
        self.assertIn('luci-app-p910nd.json', self.prepare)
        self.assertIn('95-qmodem-rpcd-cmds', self.prepare)
        self.assertIn('94-smsf-apitype', self.prepare)

    def test_qmodem_kconfig_suboptions_do_not_count_as_packages(self):
        # qmodem_INCLUDE_* 是包内 Kconfig 子选项，即使包未安装也可能默认 y，
        # HG5382A 的断言不能把这类 y 误判成“装了 QModem 包”。
        self.assertIn("qmodem([-_][a-z]", self.prepare)
        self.assertNotIn("CONFIG_PACKAGE_.*qmodem.*=y", self.prepare)

    def test_hg5382a_is_excluded_from_qmodem_required_list(self):
        self.assertIn('if [ "$MODEL" != "hg5382a" ]', self.prepare)
        self.assertIn("REQUIRED_MODEL_PKGS", self.prepare)

    def test_an7581_uses_arm64_neon_bs_software_aes(self):
        for token in (
            "CONFIG_CRYPTO_AES_ARM64=y",
            "CONFIG_CRYPTO_AES_ARM64_NEON_BLK=y",
            "CONFIG_CRYPTO_AES_ARM64_BS=y",
            "CONFIG_CRYPTO_XTS=y",
        ):
            # prepare.sh sets these via set_kconfig; build.sh asserts them.
            self.assertIn(token.split("=")[0], self.prepare)
            self.assertIn(token.split("=")[0], self.build)

    def test_an7581_rejects_ce_but_not_neon(self):
        self.assertIn("AES_ARM64_CE", self.build)
        self.assertIn("不应启用 ARMv8 Crypto Extensions CE", self.build)
        # NEON/BS must not be treated as forbidden CE
        forbidden = (
            "CONFIG_CRYPTO_(AES_ARM64|GHASH_ARM64_CE)(_[A-Z0-9_]+)?=y"
        )
        self.assertNotIn(forbidden, self.build)

    def test_revision_is_r16i(self):
        self.assertEqual((REPO / "config/REVISION").read_text().strip(), "17b")

    def test_r13a_firmware_name_preserves_suffix(self):
        import subprocess
        out = subprocess.check_output(
            ["bash", "-c", "source scripts/name-firmware.sh; firmware_basename xg-140g-md config/REVISION"],
            cwd=REPO, text=True,
        ).strip()
        self.assertIn("-R17b-", out)

    def test_r16_firmware_version_replaces_snapshot(self):
        # patch-version.sh 必须把上游 version.mk 的 SNAPSHOT/PonWrt 默认值
        # 改成 Mos R<REVISION>，否则 LuCI 状态页/首页会显示 SNAPSHOT。
        with tempfile.TemporaryDirectory() as tmp:
            src = pathlib.Path(tmp)
            (src / "include").mkdir()
            vmf = src / "include/version.mk"
            vmf.write_text(
                "VERSION_NUMBER:=$(call qstrip,$(CONFIG_VERSION_NUMBER))\n"
                "VERSION_NUMBER:=$(if $(VERSION_NUMBER),$(VERSION_NUMBER),SNAPSHOT)\n"
                "VERSION_CODE:=$(call qstrip,$(CONFIG_VERSION_CODE))\n"
                "VERSION_CODE:=$(if $(VERSION_CODE),$(VERSION_CODE),$(REVISION))\n"
                "VERSION_DIST:=$(call qstrip,$(CONFIG_VERSION_DIST))\n"
                "VERSION_DIST:=$(if $(VERSION_DIST),$(VERSION_DIST),PonWrt)\n"
            )
            subprocess.check_output(
                ["bash", str(REPO / "scripts/patch-version.sh"), str(src), str(REPO)],
                text=True,
            )
            patched = vmf.read_text()
            self.assertIn("VERSION_NUMBER),R17b)", patched)
            self.assertIn("VERSION_DIST),Mos)", patched)
            self.assertNotIn(",SNAPSHOT)", patched)
            self.assertNotIn(",PonWrt)", patched)
        for script in ("scripts/prepare.sh", "extra/prepare-personal.sh", "extra/prepare-pon.sh"):
            text = (REPO / script).read_text()
            self.assertIn("patch-version.sh", text, script)
        self.assertIn("SNAPSHOT", (REPO / "scripts/build.sh").read_text())
        self.assertIn("SNAPSHOT", (REPO / "extra/build-extra.sh").read_text())

    def test_r16_unified_tuning_all_versions(self):
        # 三种版本共用 install-tuning.sh 安装调优并补 /etc/rc.d 自启软链
        for script in ("scripts/prepare.sh", "extra/prepare-personal.sh", "extra/prepare-pon.sh"):
            self.assertIn("install-tuning.sh", (REPO / script).read_text(), script)
            self.assertNotIn("rps_sock_flow_entries = 32768", (REPO / script).read_text(), script)
            self.assertNotIn("91-proxy-tuning.conf", (REPO / script).read_text(), script)
        with tempfile.TemporaryDirectory() as tmp:
            ovl = pathlib.Path(tmp) / "files"
            subprocess.check_output(
                ["bash", str(REPO / "scripts/install-tuning.sh"), str(ovl), str(REPO)],
                text=True,
            )
            for rel in (
                "etc/init.d/cpu-thermal-tuning",
                "etc/init.d/net-forward-tuning",
                "etc/init.d/ppe-tune",
                "usr/sbin/cpu-thermal-guard",
                "usr/lib/net-forward-tuning.sh",
                "etc/hotplug.d/net/20-rps",
                "etc/sysctl.d/90-rps.conf",
                "etc/sysctl.d/91-net-tuning.conf",
            ):
                self.assertTrue((ovl / rel).exists(), rel)
            for name in ("S90cpu-thermal-tuning", "S95net-forward-tuning", "S99ppe-tune"):
                link = ovl / "etc/rc.d" / name
                self.assertTrue(link.is_symlink(), name)
                self.assertTrue(link.exists(), name)
            sysctl = (ovl / "etc/sysctl.d/91-net-tuning.conf").read_text()
            for token in (
                "rps_sock_flow_entries",
                "default_qdisc = fq",
                "netdev_budget = 1000",
                "netdev_max_backlog = 16384",
                "nf_conntrack_max = 65536",
                "ip_local_port_range = 10240 65535",
                "tcp_fastopen = 3",
                "tcp_slow_start_after_idle = 0",
            ):
                if token == "rps_sock_flow_entries":
                    token_text = (ovl / "etc/sysctl.d/90-rps.conf").read_text()
                else:
                    token_text = sysctl
                self.assertIn(token, token_text, token)
            lib = (ovl / "usr/lib/net-forward-tuning.sh").read_text()
            self.assertIn("online_cpu_ids", lib)
            self.assertIn("1 << c", lib)
            self.assertIn("rps_flow_cnt", lib)
            self.assertIn("xps_cpus", lib)
            hotplug = (ovl / "etc/hotplug.d/net/20-rps").read_text()
            self.assertIn("net-forward-tuning.sh", hotplug)
            guard = (ovl / "usr/sbin/cpu-thermal-guard").read_text()
            self.assertIn("LOW=800000", guard)
            self.assertIn("78000", guard)
            self.assertIn("62000", guard)
            # R16a：4 档温控（>=85°C 降到最低可用频点）+ 多 thermal_zone 按类型取最高
            self.assertIn("EMERG", guard)
            self.assertIn("85000", guard)
            self.assertIn("thermal_zone", guard)
            self.assertIn("*cpu*", guard)
            self.assertIn("lowest_freq", guard)
            # R16a：BBR/fq 二次确认 + conntrack hashsize + 按 policy ondemand 兼容
            netinit = (ovl / "etc/init.d/net-forward-tuning").read_text()
            self.assertIn("hashsize", netinit)
            self.assertIn("tcp_congestion_control=bbr", netinit)
            self.assertIn("default_qdisc=fq", netinit)
            self.assertIn("modprobe nf_conntrack", netinit)
            thermal = (ovl / "etc/init.d/cpu-thermal-tuning").read_text()
            self.assertIn("policy*/ondemand", thermal)
            self.assertIn("reload_service", thermal)

    def test_r16a_kmod_sched_for_fq_pacing_all_seeds(self):
        for seed in ("config/seed.config", "extra/seed-personal.config", "extra/seed-pon.config"):
            text = (REPO / seed).read_text()
            self.assertIn("CONFIG_PACKAGE_kmod-sched=y", text, seed)
            self.assertIn("CONFIG_PACKAGE_kmod-tcp-bbr=y", text, seed)
        for script in ("scripts/prepare.sh", "extra/prepare-personal.sh", "extra/prepare-pon.sh"):
            self.assertIn("kmod-sched", (REPO / script).read_text(), script)

    def test_r16a_bugfixes(self):
        # 光猫版不再写 98-dns-cache 2000（反而覆盖上游默认 8000）
        pon = (REPO / "extra/prepare-pon.sh").read_text()
        self.assertNotIn('98-dns-cache" <<', pon)
        self.assertNotIn("cachesize='2000'", pon)
        # OAF 默认配置一致：fwx.config 与 appfilter.init 都是 disable_hnat=1，
        # 且 Makefile 真正把 fwx.config 安装到 /etc/config/fwx（conffiles 不再悬空）
        fwx = (REPO / "package/OpenAppFilter/open-app-filter/files/fwx.config").read_text()
        init = (REPO / "package/OpenAppFilter/open-app-filter/files/appfilter.init").read_text()
        mk = (REPO / "package/OpenAppFilter/open-app-filter/Makefile").read_text()
        self.assertIn("option disable_hnat '1'", fwx)
        self.assertIn("option disable_hnat '1'", init)
        self.assertNotIn("option disable_hnat '0'", fwx)
        self.assertIn("files/fwx.config $(1)/etc/config/fwx", mk)
        self.assertIn("PKG_RELEASE:=11", mk)
        # 仓库不再混入 vim 交换文件
        self.assertFalse(
            (REPO / "package/OpenAppFilter/luci-app-oaf/luasrc/view/oaf/.dashboard.htm.swp").exists()
        )

    def test_r16f_weather_card_in_sidebar(self):
        root = REPO / "package/luci-theme-myos-new/root"
        home = (root / "www/luci-static/resources/view/myos-new/home-mos.js").read_text()
        weather = (root / "www/luci-static/myos-new/weather.js").read_text()
        header = (root / "usr/share/ucode/luci/template/themes/myos-new/header.ut").read_text()
        footer = (root / "usr/share/ucode/luci/template/themes/myos-new/footer.ut").read_text()
        controller = (root / "usr/lib/lua/luci/controller/myos_new.lua").read_text()
        self.assertIn("m-sidebar-weather", header)
        self.assertIn("m-sidebar-weather", weather)
        self.assertIn("weather.js", footer)
        self.assertIn("5 * 60 * 1000", weather)
        self.assertIn("30 * 60 * 1000", weather)
        self.assertIn("m-weather-refresh", weather)
        self.assertIn('fetch(base + \'/weather\'', weather)
        self.assertIn("m-sidebar-clock", weather)
        self.assertIn("lunarDate", weather)
        self.assertIn("renderClock", weather)
        self.assertIn("weekday: 'long'", weather)
        self.assertNotIn("slot('weather')", home)
        self.assertNotIn("initWeather", home)
        self.assertIn('"weather"', controller)
        self.assertIn("api.open-meteo.com", controller)
        self.assertIn("myos-weather-cache", controller)

    def test_r16d_openclash_update_and_load_patch(self):
        # R16e 保持上游最新 Mihomo；仍保留 Lua 加载优化
        self.assertIn('MIHOMO_VERSION="${MIHOMO_VERSION:-v1.19.35}"', self.prepare)
        self.assertIn("patch-openclash-speed.py", self.prepare)
        personal = (REPO / "extra/prepare-personal.sh").read_text()
        self.assertIn("patch-openclash-speed.py", personal)
        patch = (REPO / "scripts/patch-openclash-speed.py").read_text()
        self.assertIn("pure-Lua", patch)
        self.assertIn("luci-app-openclash", patch)
        self.assertTrue((REPO / "scripts/patch-openclash-speed.py").exists())

    def test_r16e_mf_temperature_display_all_zones(self):
        controller = (REPO / "package/luci-theme-myos-new/root/usr/lib/lua/luci/controller/myos_new.lua").read_text()
        prepare = self.prepare
        tempinfo = (REPO / "config/overlay/sbin/tempinfo").read_text()
        self.assertIn("read_cpu_temp", controller)
        self.assertIn("thermal_zone%d", controller)
        self.assertIn("/sys/class/thermal/thermal_zone*/temp", prepare)
        self.assertIn("L.isObject(data[11])", prepare)
        self.assertIn("for t in /sys/class/thermal/thermal_zone*/temp", tempinfo)
        self.assertIn("CPU/SOC", tempinfo)

    def test_r16e_only_myos_theme(self):
        for seed in ("config/seed.config", "extra/seed-personal.config", "extra/seed-pon.config"):
            text = (REPO / seed).read_text()
            self.assertIn("CONFIG_PACKAGE_luci-theme-myos-new=y", text, seed)
            self.assertNotIn("CONFIG_PACKAGE_luci-theme-argon=y", text, seed)
        for script in ("scripts/prepare.sh", "extra/prepare-personal.sh", "extra/prepare-pon.sh"):
            text = (REPO / script).read_text()
            self.assertIn("mediaurlbase '/luci-static/myos-new'", text, script)
            self.assertIn("luci-theme-myos-new", text, script)
        # 个人版/光猫版也要把本地 MYOS 主题拷入构建树
        for script in ("extra/prepare-personal.sh", "extra/prepare-pon.sh"):
            self.assertIn('cp -a "$REPO/package/luci-theme-myos-new" "$SRC/package/"', (REPO / script).read_text(), script)
        prune = (REPO / "package/luci-theme-myos-new/root/etc/uci-defaults/98-prune-themes").read_text()
        self.assertIn("luci.themes", prune)
        self.assertIn("Mos", prune)
        self.assertIn("uci -q delete", prune)
        old99 = (REPO / "package/luci-theme-myos-new/root/etc/uci-defaults/99-myos-new").read_text()
        self.assertIn("luci.themes", old99)
        self.assertIn("for t in", old99)
        for seed in ("config/seed.config", "extra/seed-personal.config", "extra/seed-pon.config"):
            text = (REPO / seed).read_text()
            self.assertIn("# CONFIG_PACKAGE_luci-theme-bootstrap is not set", text, seed)
            self.assertNotIn("CONFIG_PACKAGE_luci-theme-bootstrap=y", text, seed)
        for script in ("scripts/prepare.sh", "extra/prepare-personal.sh", "extra/prepare-pon.sh"):
            self.assertIn("patch-luci-light-theme.py", (REPO / script).read_text(), script)
        self.assertTrue((REPO / "scripts/patch-luci-light-theme.py").exists())
        # 7Dollar 作为可选主题保留，默认主题仍是 Mos
        self.assertTrue((REPO / "package/luci-theme-7dollar/Makefile").exists())
        for seed in ("config/seed.config", "extra/seed-personal.config", "extra/seed-pon.config"):
            self.assertIn("CONFIG_PACKAGE_luci-theme-7dollar=y", (REPO / seed).read_text(), seed)
        for script in ("scripts/prepare.sh", "extra/prepare-personal.sh", "extra/prepare-pon.sh"):
            self.assertIn("luci-theme-7dollar", (REPO / script).read_text(), script)
        for f in ("98-prune-themes", "99-myos-new"):
            text = (REPO / "package/luci-theme-myos-new/root/etc/uci-defaults" / f).read_text()
            self.assertIn("7Dollar", text, f)

    def test_r16g_no_mf_build_support(self):
        for wf in (".github/workflows/build.yml", ".github/workflows/build-personal.yml", ".github/workflows/build-pon.yml"):
            text = (REPO / wf).read_text()
            self.assertNotIn("xg-040g-mf", text, wf)
            self.assertNotIn("an7583", text, wf)
        for script in ("scripts/prepare.sh", "scripts/build.sh", "extra/prepare-personal.sh", "extra/prepare-pon.sh"):
            text = (REPO / script).read_text()
            self.assertNotIn("xg-040g-mf", text, script)
            self.assertNotIn("an7583", text, script)
        installer = (REPO / "scripts/install-tuning.sh").read_text()
        self.assertNotIn("xg-040g-mf", installer)
        self.assertNotIn("an7583", installer)
        with tempfile.TemporaryDirectory() as tmp:
            ovl = pathlib.Path(tmp) / "files"
            subprocess.check_output(
                ["bash", str(REPO / "scripts/install-tuning.sh"), str(ovl), str(REPO), "xg-040g-md"],
                text=True,
            )
            self.assertTrue((ovl / "etc/init.d/cpu-thermal-tuning").exists())
            self.assertTrue((ovl / "etc/rc.d/S90cpu-thermal-tuning").is_symlink())

    def test_r17b_clanker_npu_firmware(self):
        base = (REPO / "package/airoha-en7581-clanker-npu-firmware/Makefile").read_text()
        mt7916 = (REPO / "package/airoha-en7581-mt7916-clanker-npu-firmware/Makefile").read_text()
        for text in (base, mt7916):
            self.assertIn("ClankerConstruction/ClankerNPU.git", text)
            self.assertIn("735529c10d5120e10f7e4a6ddf97fb384fce9903", text)
            self.assertIn("CLANKER=0", text)
            self.assertIn("riscv64-unknown-elf-", text)
        self.assertIn("WIFI=MT7992", base)
        self.assertIn("WIFI=MT7916", mt7916)
        self.assertIn("en7581_npu_rv32.bin", base)
        self.assertIn("en7581_MT7916_npu_rv32.bin", mt7916)
        helper = (REPO / "scripts/patch-clanker-npu.sh").read_text()
        self.assertIn("airoha-en7581-mt7916-clanker-npu-firmware", helper)
        self.assertIn("airoha-en7581-clanker-npu-firmware", helper)
        for script in ("scripts/prepare.sh", "extra/prepare-personal.sh", "extra/prepare-pon.sh"):
            text = (REPO / script).read_text()
            self.assertIn("scripts/patch-clanker-npu.sh", text, script)
            self.assertNotIn("CONFIG_PACKAGE_airoha-en7581-mt7916-npu-firmware=y", text, script)
        self.assertIn("CONFIG_PACKAGE_airoha-en7581-mt7916-clanker-npu-firmware=y", (REPO / "scripts/prepare.sh").read_text())

    def test_r17a_npu_l2_bridge_offload(self):
        bridge = REPO / "extra/npu-bridge"
        self.assertTrue((bridge / "001-add-bridge-flowtable-support.patch").exists())
        self.assertTrue((bridge / "002-harden-bridge-offload-lifecycle.patch").exists())
        self.assertIn("check_bridge_flowtable", (bridge / "001-add-bridge-flowtable-support.patch").read_text())
        self.assertIn("bridge_hw_offload", (bridge / "002-harden-bridge-offload-lifecycle.patch").read_text())
        patch = (REPO / "scripts/patch-npu-bridge.sh").read_text()
        for token in ("extra/npu-bridge", "PKG_RELEASE:=3", "kmod-nft-bridge",
                      "50-fw4-bridge-reload"):
            self.assertIn(token, patch)
        for script in ("scripts/prepare.sh", "extra/prepare-personal.sh", "extra/prepare-pon.sh"):
            text = (REPO / script).read_text()
            self.assertIn("scripts/patch-npu-bridge.sh", text, script)
            self.assertIn("AN7581 NPU 二层桥接硬件加速", text, script)

    def test_r17_voice_only_two_models(self):
        seed = (REPO / "config/seed.config").read_text()
        self.assertNotIn("en75xx", seed)
        self.assertNotIn("asterisk", seed)
        voice = (REPO / "config/seed-voice.config").read_text()
        for p in ("kmod-en75xx-lec", "kmod-en75xx-pcm", "kmod-en75xx-slic-serial",
                  "kmod-en75xx-slic-le9642", "asterisk", "asterisk-pjsip",
                  "asterisk-bridge-simple", "asterisk-chan-en75xx"):
            self.assertIn("CONFIG_PACKAGE_" + p + "=y", voice, p)
        # voice 的主源码包复制与 .config 注入都必须是机型条件
        self.assertIn("case \"$MODEL\" in", self.prepare)
        self.assertIn("hg5585f-ct|xg-140g-md)", self.prepare)
        self.assertIn('cat "$REPO/config/seed-voice.config"', self.prepare)
        self.assertIn("${MODEL}: 已排除 voice-an7581 包", self.prepare)

    def test_r17_restore_rust_feed_package(self):
        rust = REPO / "config/feeds/packages/lang/rust/rust-package.mk"
        self.assertTrue(rust.exists())
        for script in ("scripts/prepare.sh", "extra/prepare-personal.sh", "extra/prepare-pon.sh"):
            text = (REPO / script).read_text()
            self.assertIn("config/feeds/packages/lang/rust", text, script)
        for wf in (".github/workflows/build.yml", ".github/workflows/build-personal.yml", ".github/workflows/build-pon.yml"):
            self.assertIn("rustup target add aarch64-unknown-linux-musl", (REPO / wf).read_text(), wf)

    def test_r17_remove_cellular_card(self):
        layout = (REPO / "package/luci-theme-myos-new/root/www/luci-static/myos-new/layout.js").read_text()
        home = (REPO / "package/luci-theme-myos-new/root/www/luci-static/resources/view/myos-new/home-mos.js").read_text()
        self.assertNotIn("modems:'蜂窝网络'", layout)
        self.assertNotIn("'modems'", layout)
        self.assertNotIn("slot('modems')", home)
        self.assertNotIn("['quality','modems'", home)

    def test_r17_remove_theme_sim(self):
        controller = (REPO / "package/luci-theme-myos-new/root/usr/lib/lua/luci/controller/myos_new.lua").read_text()
        home = (REPO / "package/luci-theme-myos-new/root/www/luci-static/resources/view/myos-new/home-mos.js").read_text()
        for token in ("sim_names", "sim_name_cache", "nradio_crypto", "queryTypeByIccid"):
            self.assertNotIn(token, controller)
        for token in ("refreshSimNames", "simNames", "SIM 名称", "当前 SIM", "已选卡槽"):
            self.assertNotIn(token, home)
        self.assertNotIn("simno", controller)

    def test_r16d_batches(self):
        formal = (REPO / ".github/workflows/build.yml").read_text()
        personal = (REPO / ".github/workflows/build-personal.yml").read_text()
        pon = (REPO / ".github/workflows/build-pon.yml").read_text()
        self.assertIn('FW_BATCH: "B27"', formal)
        self.assertIn('FW_BATCH: "P27"', personal)
        self.assertIn('FW_BATCH: "M27"', pon)

    def test_r16b_wifi_npu_toolchain_installed_in_workflows(self):
        # HG5585F-CT 带 WiFi 编译 ClankerNPU MT7916 固件时
        # 需要 riscv64-unknown-elf-{gcc,nm,objcopy}；三个工作流都必须安装对应 Ubuntu 包
        for wf in (".github/workflows/build.yml",
                   ".github/workflows/build-personal.yml",
                   ".github/workflows/build-pon.yml"):
            text = (REPO / wf).read_text()
            self.assertIn("gcc-riscv64-unknown-elf", text, wf)
            self.assertIn("binutils-riscv64-unknown-elf", text, wf)
            self.assertIn("riscv64-unknown-elf-gcc --version", text, wf)
            self.assertIn("riscv64-unknown-elf-objcopy --version", text, wf)
        # prepare.sh 在 defconfig 后对 WiFi 机型提前校验包与工具链（失败即停，不浪费 2 小时）
        for token in (
            "hg5585f-ct|hg5585f-cu|h3c_hm2004-du",
            "kmod-mt7915e kmod-mt7916-firmware airoha-en7581-mt7916-clanker-npu-firmware wpad-openssl",
            "缺少 WiFi/NPU 包",
            "riscv64-unknown-elf-gcc riscv64-unknown-elf-nm riscv64-unknown-elf-objcopy",
            "gcc-riscv64-unknown-elf 与 binutils-riscv64-unknown-elf",
        ):
            self.assertIn(token, self.prepare, token)

    def test_r16b_supported_devices_patch_is_deduped_and_idempotent(self):
        script = REPO / "scripts/patch-supported-devices.py"
        self.assertTrue(script.exists())
        sample = pathlib.Path("/tmp/_sd_an7581_test.mk")
        try:
            sample.write_text(
                "define Device/fiberhome_hg5585f-ct\n"
                "  DEVICE_DTS := an7581-fiberhome-hg5585f-ct\n"
                "  SUPPORTED_DEVICES += fiberhome,hg5585f-ct-usb-sfp\n"
                "endef\n"
                "define Device/fiberhome_hg5585f-ct-usb-sfp\n"
                "  DEVICE_DTS := an7581-fiberhome-hg5585f-ct-usb-sfp\n"
                "  SUPPORTED_DEVICES += fiberhome,hg5585f-ct\n"
                "endef\n"
                "define Device/fiberhome_hg5585f-cu\n"
                "  DEVICE_DTS := an7581-fiberhome-hg5585f-cu\n"
                "endef\n"
                "define Device/fiberhome_hg5585f-cu-usb-sfp\n"
                "  DEVICE_DTS := an7581-fiberhome-hg5585f-cu-usb-sfp\n"
                "endef\n"
                "define Device/nokia_xg-040g-md-ubi\n"
                "  DEVICE_DTS := an7581-nokia_xg-040g-md-ubi\n"
                "  SUPPORTED_DEVICES += nokia,xg-040g-md-ubi-usb-sfp\n"
                "endef\n"
                "define Device/nokia_xg-040g-md-ubi-usb-sfp\n"
                "  DEVICE_DTS := an7581-nokia_xg-040g-md-ubi-usb-sfp\n"
                "endef\n"
                "define Device/h3c_hm2004-du\n"
                "  DEVICE_DTS := an7581-h3c-hm2004-du\n"
                "endef\n"
                "define Device/fiberhome_hg5382a\n"
                "  DEVICE_DTS := an7581-fiberhome-hg5382a\n"
                "endef\n",
                encoding="utf-8",
            )
            out1 = subprocess.check_output(
                ["python3", str(script), str(sample), "--formal"], text=True)
            self.assertIn("补全", out1)
            patched = sample.read_text()
            self.assertEqual(patched.count("SUPPORTED_DEVICES += fiberhome,hg5585f-ct\n"), 2)
            self.assertEqual(patched.count("SUPPORTED_DEVICES += fiberhome,hg5585f-ct-usb-sfp\n"), 2)
            for chunk in patched.split("define Device/")[1:]:
                toks = []
                for line in chunk.splitlines():
                    if line.strip().startswith("SUPPORTED_DEVICES +="):
                        toks += line.split("+=", 1)[1].split()
                self.assertEqual(len(toks), len(set(toks)), chunk)
            self.assertIn("SUPPORTED_DEVICES += h3c,hm2004-du\n", patched)
            self.assertIn("SUPPORTED_DEVICES += fiberhome,hg5382a\n", patched)
            self.assertIn("SUPPORTED_DEVICES += nokia,xg-040g-md-ubi\n", patched)
            before = sample.read_text()
            out2 = subprocess.check_output(
                ["python3", str(script), str(sample), "--formal"], text=True)
            self.assertIn("无需修改", out2)
            self.assertEqual(sample.read_text(), before)
            sample.write_text(sample.read_text().replace("  SUPPORTED_DEVICES += fiberhome,hg5382a\n", ""), encoding="utf-8")
            subprocess.check_output(["python3", str(script), str(sample)], text=True)
            self.assertNotIn("fiberhome,hg5382a", sample.read_text())
        finally:
            if sample.exists():
                sample.unlink()
        for script_path in ("scripts/prepare.sh", "extra/prepare-personal.sh", "extra/prepare-pon.sh"):
            text = (REPO / script_path).read_text()
            self.assertIn("patch-supported-devices.py", text, script_path)
            self.assertNotIn("an7583", text, script_path)

    def test_r16c_supported_devices_dedupes_existing_tokens(self):
        script = REPO / "scripts/patch-supported-devices.py"
        with tempfile.TemporaryDirectory() as td:
            a = pathlib.Path(td) / "an7581.mk"
            a.write_text(
                "define Device/fiberhome_hg5585f-ct\n"
                "  DEVICE_DTS := x\n"
                "  SUPPORTED_DEVICES += fiberhome,hg5585f-ct fiberhome,hg5585f-ct\n"
                "endef\n"
                "define Device/fiberhome_hg5585f-ct-usb-sfp\n"
                "  DEVICE_DTS := x\n"
                "endef\n"
                "define Device/fiberhome_hg5585f-cu\n"
                "  DEVICE_DTS := x\n"
                "endef\n"
                "define Device/fiberhome_hg5585f-cu-usb-sfp\n"
                "  DEVICE_DTS := x\n"
                "endef\n"
                "define Device/nokia_xg-040g-md-ubi\n"
                "  DEVICE_DTS := x\n"
                "endef\n"
                "define Device/nokia_xg-040g-md-ubi-usb-sfp\n"
                "  DEVICE_DTS := x\n"
                "endef\n"
                "define Device/h3c_hm2004-du\n"
                "  DEVICE_DTS := x\n"
                "endef\n"
                "define Device/fiberhome_hg5382a\n"
                "  DEVICE_DTS := x\n"
                "endef\n",
                encoding="utf-8",
            )
            subprocess.check_output(["python3", str(script), str(a), "--formal"], text=True)
            patched = a.read_text()
            for chunk in patched.split("define Device/")[1:]:
                toks = []
                for line in chunk.splitlines():
                    if line.strip().startswith("SUPPORTED_DEVICES +="):
                        toks += line.split("+=", 1)[1].split()
                self.assertEqual(len(toks), len(set(toks)), chunk)

    def test_r16b_extra_scripts_validate_model_and_subtarget(self):
        for script in ("extra/prepare-personal.sh", "extra/prepare-pon.sh"):
            text = (REPO / script).read_text()
            self.assertIn("xg-040g-md:an7581", text, script)
            self.assertIn("仅支持 xg-040g-md(an7581)", text, script)
            self.assertNotIn("an7583", text, script)

    def test_r16b_pon_static_defaults_and_acl(self):
        pon = (REPO / "extra/prepare-pon.sh").read_text()
        # 光猫版改为 config_generate 出厂默认 + 静态 LuCI 配置，不再用首启脚本重置用户配置
        self.assertIn("CG=\"$SRC/package/base-files/files/bin/config_generate\"", pon)
        self.assertIn("ipaddr:-\"192.168.1.1\"", pon)
        self.assertIn("set system.@system[-1].timezone='CST-8'", pon)
        self.assertIn("ntp.aliyun.com", pon)
        self.assertIn("option lang 'zh_cn'", pon)
        self.assertNotIn('99-lan-ip" <<', pon)
        self.assertNotIn('99-timezone" <<', pon)
        self.assertNotIn('99-lang" <<', pon)
        self.assertIn("pon-status.json", pon)
        self.assertIn("$OVL/usr/share/rpcd/acl.d/pon-status.json", pon)

    def test_r16b_build_info_reads_origin_url(self):
        for script in ("scripts/build.sh", "extra/build-extra.sh"):
            text = (REPO / script).read_text()
            self.assertIn("remote get-url origin", text, script)
            self.assertIn("${SRC_URL:-ponwrt}", text, script)
            self.assertNotIn("pbs05/ponwrt %h %cd", text, script)

    def test_new_models_are_in_build_matrix(self):
        workflow = (REPO / ".github/workflows/build.yml").read_text()
        for model, profile in (
            ("xg-140g-md", "nokia_xg-140g-md-ubi"),
            ("hg5585f-ct", "fiberhome_hg5585f-ct"),
        ):
            self.assertIn(f"- model: {model}", workflow)
            self.assertIn(f"profile: {profile}", workflow)
        self.assertIn("nokia_xg-140g-md-ubi", self.prepare)

    def test_xg140g_has_independent_model_dts(self):
        self.assertIn("Nokia XG-140G-MD (UBI)", self.prepare)
        self.assertIn("an7581-nokia_xg-140g-md-ubi.dts", self.prepare)
        self.assertIn('DEVICE_DTS := an7581-nokia_xg-140g-md-ubi', self.prepare)

    def test_mos_branding_search_and_apple_icon(self):
        root = REPO / "package/luci-theme-myos-new"
        header = (root / "root/usr/share/ucode/luci/template/themes/myos-new/header.ut").read_text()
        footer = (root / "root/usr/share/ucode/luci/template/themes/myos-new/footer.ut").read_text()
        login = (root / "root/usr/share/ucode/luci/template/themes/myos-new/sysauth.ut").read_text()
        shell = (root / "root/www/luci-static/myos-new/app-shell.js").read_text()
        self.assertIn("<span>Mos</span>", header)
        self.assertIn("Mos · LuCI", header)
        self.assertIn("<span>Mos</span>", footer)
        self.assertIn("<span>Mos</span>", login)
        self.assertNotIn("MYOS-NEW", header + footer + login + shell)
        self.assertNotIn("m-menu-search", header)
        self.assertNotIn("#m-menu-search", shell)
        self.assertNotIn("搜索设置", header)
        brand = root / "root/www/luci-static/myos-new/brand.png"
        self.assertTrue(brand.exists())
        self.assertLess(brand.stat().st_size, 200_000)
        home = (root / "root/www/luci-static/resources/view/myos-new/home-mos.js").read_text()
        self.assertIn("m-product-apple", home)
        self.assertIn("L.media('brand.png')", home)
        style = (root / "root/www/luci-static/myos-new/style.css").read_text()
        self.assertIn(".m-product-apple", style)

    def test_r15_nav_cache_icon_and_phone_block_removed(self):
        root = REPO / "package/luci-theme-myos-new"
        header = (root / "root/usr/share/ucode/luci/template/themes/myos-new/header.ut").read_text()
        footer = (root / "root/usr/share/ucode/luci/template/themes/myos-new/footer.ut").read_text()
        login = (root / "root/usr/share/ucode/luci/template/themes/myos-new/sysauth.ut").read_text()
        controller = (root / "root/usr/lib/lua/luci/controller/myos_new.lua").read_text()
        self.assertIn("app-shell.js?v=20261216-r15", footer)
        self.assertNotIn("shell.js?v=20261112", footer)
        self.assertTrue((root / "root/www/luci-static/myos-new/app-shell.js").exists())
        self.assertFalse((root / "root/www/luci-static/myos-new/shell.js").exists())
        self.assertIn("brand.png?v=20261216-r15", header)
        self.assertIn("brand.png?v=20261216-r15", login)
        self.assertNotIn("m-phone-block", header)
        self.assertNotIn("phone-block.js", footer)
        self.assertNotIn("phone_block", controller)
        self.assertNotIn("phone-report-block", (REPO / "config/seed.config").read_text())
        self.assertFalse((REPO / "package/phone-report-block").exists())
        self.assertFalse((root / "root/www/luci-static/myos-new/phone-block.js").exists())

    def test_all_models_cpu_thermal_tuning(self):
        init = REPO / "config/overlay/etc/init.d/cpu-thermal-tuning"
        self.assertTrue(init.exists())
        text = init.read_text()
        self.assertIn("cap=1000000", text)
        self.assertIn("up_threshold", text)
        self.assertIn("cpu-thermal-tuning", self.prepare)
        self.assertIn("START=90", text)
        self.assertIn("USE_PROCD=1", text)
        self.assertIn("cpu-thermal-guard", text)
        guard = REPO / "config/overlay/usr/sbin/cpu-thermal-guard"
        self.assertTrue(guard.exists())
        gtext = guard.read_text()
        self.assertIn("LOW=800000", gtext)
        self.assertIn("MID=900000", gtext)
        self.assertIn("APPLIED", gtext)

    def test_myos_new_unused_assets_trimmed(self):
        root = REPO / "package/luci-theme-myos-new"
        self.assertFalse((root / "root/www/luci-static/myos-new/products").exists())
        self.assertFalse((root / "root/www/luci-static/myos-new/media").exists())

    def test_myos_new_donation_and_unlock_removed(self):
        root = REPO / "package/luci-theme-myos-new"
        header = (root / "root/usr/share/ucode/luci/template/themes/myos-new/header.ut").read_text()
        footer = (root / "root/usr/share/ucode/luci/template/themes/myos-new/footer.ut").read_text()
        controller = (root / "root/usr/lib/lua/luci/controller/myos_new.lua").read_text()
        self.assertNotIn("打赏支持", header)
        self.assertNotIn("冠名支持", header)
        self.assertNotIn("unlock", footer)
        self.assertNotIn("unlock_plugins", controller)
        self.assertNotIn('"unlock"', controller)
        self.assertFalse((root / "root/www/luci-static/myos-new/unlock.js").exists())

    def test_myos_new_ui_is_default_theme(self):
        seed = (REPO / "config/seed.config").read_text()
        self.assertIn("CONFIG_PACKAGE_luci-theme-myos-new=y", seed)
        self.assertIn("luci-theme-myos-new", self.prepare)
        self.assertIn("for p in OpenAppFilter oaf-feature luci-theme-myos-new", self.prepare)
        self.assertIn("mediaurlbase '/luci-static/myos-new'", self.prepare)
        self.assertTrue((REPO / "package/luci-theme-myos-new/Makefile").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
