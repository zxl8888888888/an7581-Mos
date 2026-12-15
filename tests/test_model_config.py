import pathlib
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
        self.assertIn("CONFIG_CRYPTO_AES_ARM64_CE", self.build)
        self.assertIn("不应启用 ARMv8 Crypto Extensions CE", self.build)
        # NEON/BS must not be treated as forbidden CE
        forbidden = (
            "CONFIG_CRYPTO_(AES_ARM64|GHASH_ARM64_CE)(_[A-Z0-9_]+)?=y"
        )
        self.assertNotIn(forbidden, self.build)

    def test_mf_requires_hardware_aes_and_neon_fallback(self):
        for token in (
            "CONFIG_CRYPTO_AES_ARM64_CE_BLK",
            "CONFIG_CRYPTO_AES_ARM64_NEON_BLK",
            "CONFIG_CRYPTO_AES_ARM64_BS",
            "CONFIG_CRYPTO_GHASH_ARM64_CE",
            "CONFIG_CRYPTO_XTS",
        ):
            self.assertIn(token, self.build)

    def test_revision_is_r15(self):
        self.assertEqual((REPO / "config/REVISION").read_text().strip(), "15")

    def test_r13a_firmware_name_preserves_suffix(self):
        import subprocess
        out = subprocess.check_output(
            ["bash", "-c", "source scripts/name-firmware.sh; firmware_basename xg-140g-md config/REVISION"],
            cwd=REPO, text=True,
        ).strip()
        self.assertIn("-R15-", out)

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

    def test_m_os_branding_search_and_apple_icon(self):
        root = REPO / "package/luci-theme-myos-new"
        header = (root / "root/usr/share/ucode/luci/template/themes/myos-new/header.ut").read_text()
        footer = (root / "root/usr/share/ucode/luci/template/themes/myos-new/footer.ut").read_text()
        login = (root / "root/usr/share/ucode/luci/template/themes/myos-new/sysauth.ut").read_text()
        shell = (root / "root/www/luci-static/myos-new/app-shell.js").read_text()
        self.assertIn("<span>M-OS</span>", header)
        self.assertIn("M-OS · LuCI", header)
        self.assertIn("<span>M-OS</span>", footer)
        self.assertIn("<span>M-OS</span>", login)
        self.assertNotIn("MYOS-NEW", header + footer + login + shell)
        self.assertNotIn("m-menu-search", header)
        self.assertNotIn("#m-menu-search", shell)
        self.assertNotIn("搜索设置", header)
        brand = root / "root/www/luci-static/myos-new/brand.png"
        self.assertTrue(brand.exists())
        self.assertLess(brand.stat().st_size, 200_000)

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
