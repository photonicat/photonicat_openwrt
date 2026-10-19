# SPDX-License-Identifier: GPL-2.0-only

include $(TOPDIR)/rules.mk

PKG_NAME:=pcat-wifi-watchdog
PKG_VERSION:=1.0
PKG_RELEASE:=1

PKG_MAINTAINER:=Photonicat

include $(INCLUDE_DIR)/package.mk

define Package/pcat-wifi-watchdog
  SECTION:=utils
  CATEGORY:=Utilities
  TITLE:=ath12k (WCN7850) firmware-wedge watchdog
endef

define Package/pcat-wifi-watchdog/description
  Detects the WCN7850 firmware control-plane wedge ("time out while waiting
  for fw stats done" spam + wireless calls hanging in D-state) and recovers
  the card with a PCI remove/rescan followed by wifi up — the sequence
  field-proven to release the stuck rtnl/wiphy waiters without a reboot.
endef

define Build/Compile
endef

define Package/pcat-wifi-watchdog/install
	$(INSTALL_DIR) $(1)/usr/sbin $(1)/etc/init.d
	$(INSTALL_BIN) ./files/pcat-wifi-watchdog.sh $(1)/usr/sbin/pcat-wifi-watchdog
	$(INSTALL_BIN) ./files/pcat-wifi-watchdog.init $(1)/etc/init.d/pcat-wifi-watchdog
endef

$(eval $(call BuildPackage,pcat-wifi-watchdog))
