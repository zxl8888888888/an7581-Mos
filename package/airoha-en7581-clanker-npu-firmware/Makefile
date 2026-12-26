# SPDX-License-Identifier: GPL-2.0-only
include $(TOPDIR)/rules.mk

# ClankerNPU 2026-09-28: AN7581 TDMA TX/RX, 16K FOE, kite/eagle RX.
# CLANKER=0 keeps the stock Airoha host driver ABI used by this firmware.
PKG_NAME:=airoha-en7581-clanker-npu-firmware
PKG_VERSION:=735529c
PKG_RELEASE:=1
PKG_SOURCE_PROTO:=git
PKG_SOURCE_URL:=https://github.com/ClankerConstruction/ClankerNPU.git
PKG_SOURCE_VERSION:=735529c10d5120e10f7e4a6ddf97fb384fce9903
PKG_SOURCE_DATE:=2026-09-28
PKG_BUILD_DIR:=$(BUILD_DIR)/$(PKG_NAME)-$(PKG_VERSION)

include $(INCLUDE_DIR)/package.mk

define Package/airoha-en7581-clanker-npu-firmware
  SECTION:=firmware
  CATEGORY:=Firmware
  TITLE:=ClankerNPU firmware for AN7581 (MT7992/default NPU image)
  DEPENDS:=@TARGET_airoha_an7581
  CONFLICTS:=airoha-en7581-npu-firmware
endef

define Package/airoha-en7581-clanker-npu-firmware/description
  Open-source ClankerNPU bare-metal NPU firmware for Airoha AN7581.
  This package installs the AN7581_MT7992 build under the stock
  en7581_npu_rv32.bin / en7581_npu_data.bin names (the stock default image).
  CLANKER=0 keeps compatibility with the stock host driver.
endef

define Build/Compile
	$(MAKE) -C $(PKG_BUILD_DIR) \
		SOC=AN7581 WIFI=MT7992 CLANKER=0 \
		GITREV=735529c CROSS=riscv64-unknown-elf- \
		$(PKG_MAKE_FLAGS)
endef

define Package/airoha-en7581-clanker-npu-firmware/install
	$(INSTALL_DIR) $(1)/lib/firmware/airoha
	$(INSTALL_DATA) $(PKG_BUILD_DIR)/build/AN7581_MT7992/npu_rv32.bin \
		$(1)/lib/firmware/airoha/en7581_npu_rv32.bin
	$(INSTALL_DATA) $(PKG_BUILD_DIR)/build/AN7581_MT7992/npu_data.bin \
		$(1)/lib/firmware/airoha/en7581_npu_data.bin
endef

$(eval $(call BuildPackage,airoha-en7581-clanker-npu-firmware))
