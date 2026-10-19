# SPDX-License-Identifier: GPL-3.0-only
#
# Copyright (C) 2021-2023  sirpdboy  <herboy2008@gmail.com>
# 
# This is free software, licensed under the Apache License, Version 2.0 .
#

include $(TOPDIR)/rules.mk

PKG_NAME:=pcat2-display-mini-nightly
PKG_VERSION:=1
PKG_REAL_VERSION:=nightly
PKG_RELEASE:=3

PKG_SOURCE_PROTO:=git
PKG_SOURCE_URL:=https://github.com/photonicat/photonicat2_mini_display
PKG_SOURCE_VERSION:=main

PKG_LICENSE:=GPL-3.0
PKG_LICENSE_FILES:=LICENSE

PKG_MAINTAINER:=Kyosuke Nekoyashiki <supercatexpert@gmail.com>

PKG_BUILD_DEPENDS:=golang/host
PKG_BUILD_PARALLEL:=1
PKG_BUILD_FLAGS:=no-mips16

GO_PKG:=github.com/photonicat/photonicat2_mini_display
GO_PKG_BUILD_PKG:=$(GO_PKG)
GO_PKG_LDFLAGS_X:=main.version=$(PKG_VERSION)

include $(INCLUDE_DIR)/package.mk
include $(TOPDIR)/feeds/packages/lang/golang/golang-package.mk

define Package/pcat2-display-mini-nightly
  TITLE:=Display service for photonicat2
  SECTION:=utils
  CATEGORY:=Utilities
  DEPENDS:=$(GO_ARCH_DEPENDS)
  PROVIDES:=pcat2-display-mini
  URL:=https://git.g77k.com/yiling.cao/photonicat2_display_go.git
endef

define Package/pcat2-display-mini-nightly/description
  Display service for photonicat2 (nightly build).
endef

define Build/Prepare
	$(call Build/Prepare/Default)

	cd $(PKG_BUILD_DIR); go mod tidy
endef

define Package/pcat2-display-mini-nightly/install
	$(call GoPackage/Package/Install/Bin,$(1))

	$(INSTALL_DIR) $(1)/etc
	$(INSTALL_DIR) $(1)/usr/share/pcat2_mini_display/assets/fonts
	$(INSTALL_DIR) $(1)/usr/share/pcat2_mini_display/assets/html
	$(INSTALL_DIR) $(1)/usr/share/pcat2_mini_display/assets/svg

	$(INSTALL_DATA) \
		$(PKG_BUILD_DIR)/assets/fonts/*.* \
		$(1)/usr/share/pcat2_mini_display/assets/fonts

	$(INSTALL_DATA) \
		$(PKG_BUILD_DIR)/assets/html/*.* \
		$(1)/usr/share/pcat2_mini_display/assets/html

	$(INSTALL_DATA) \
		$(PKG_BUILD_DIR)/assets/svg/*.* \
		$(1)/usr/share/pcat2_mini_display/assets/svg

	$(INSTALL_CONF) $(PKG_BUILD_DIR)/config.json \
		$(1)/etc/pcat2_mini_display-config.json

	$(INSTALL_DIR) $(1)/etc/init.d
	$(INSTALL_BIN) ./files/pcat2-display-mini.init \
		$(1)/etc/init.d/pcat2-display-mini

	$(INSTALL_DIR) $(1)/etc/uci-defaults
	$(INSTALL_BIN) ./files/pcat2-display-mini.defaults \
		$(1)/etc/uci-defaults/99-pcat2-display-mini
endef

$(eval $(call GoBinPackage,pcat2-display-mini-nightly))
$(eval $(call BuildPackage,pcat2-display-mini-nightly))
