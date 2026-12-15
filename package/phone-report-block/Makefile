include $(TOPDIR)/rules.mk

PKG_NAME:=phone-report-block
PKG_VERSION:=2026.12.15
PKG_RELEASE:=1
PKG_LICENSE:=MIT
PKGARCH:=all

include $(INCLUDE_DIR)/package.mk

define Package/phone-report-block
  SECTION:=utils
  CATEGORY:=Utilities
  TITLE:=Phone reporting domain blocking switch
  DEPENDS:=+firewall4
  PKGARCH:=all
endef

define Package/phone-report-block/description
 Mobile-phone telemetry/reporting domain blocking with a one-click enable/rollback switch.
endef

define Package/phone-report-block/conffiles
/etc/config/phone_block
endef

define Build/Compile
endef

define Package/phone-report-block/install
	$(INSTALL_DIR) $(1)/usr/libexec
	$(INSTALL_BIN) ./files/phone-report-block.sh $(1)/usr/libexec/phone-report-block.sh
	$(INSTALL_DIR) $(1)/usr/share/phone-report-block
	$(INSTALL_DATA) ./files/bufanche.conf $(1)/usr/share/phone-report-block/bufanche.conf
	$(INSTALL_DIR) $(1)/etc/init.d
	$(INSTALL_BIN) ./files/phone-report-block.init $(1)/etc/init.d/phone-report-block
	$(INSTALL_DIR) $(1)/etc/config
	$(INSTALL_CONF) ./files/phone_block.config $(1)/etc/config/phone_block
endef

$(eval $(call BuildPackage,phone-report-block))
