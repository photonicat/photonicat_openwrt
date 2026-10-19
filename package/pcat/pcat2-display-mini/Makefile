# SPDX-License-Identifier: GPL-3.0-only
#
# Copyright (C) 2021-2023  sirpdboy  <herboy2008@gmail.com>
# 
# This is free software, licensed under the Apache License, Version 2.0 .
#

include $(TOPDIR)/rules.mk

PKG_NAME:=pcat2-display-mini
PKG_VERSION:=1.0.0
PKG_RELEASE:=88

PKG_SOURCE_PROTO:=git
PKG_SOURCE_URL:=https://github.com/photonicat/photonicat2_mini_display
PKG_SOURCE_DATE:=2026-08-26
PKG_SOURCE_VERSION:=bd1e054b1e874d9846875e65abcf807a8784643c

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

# Build without cgo. golang-package.mk hardcodes CGO_ENABLED=1 in GO_PKG_VARS
# and offers no toggle, but that list is used as an environment prefix, so a
# later assignment wins.
#
# The binary built with cgo segfaults on startup before any Go package init
# runs, faulting on a write inside musl:
#
#   unhandled exception: DABT (lower EL), ESR 0x92000046,
#   level 2 translation fault in libc.so[6f6f0,...]
#
# Neither this program nor the gc9307 display driver uses `import "C"`, so the
# only thing cgo contributes here is the libc-backed net/os-user stdlib paths.
# Dropping it removes the faulting code entirely and yields a static binary.
# Note this switches DNS to the pure Go resolver, which does not consult NSS.
GO_PKG_VARS+= CGO_ENABLED=0
#
# Disabling cgo also means -linkmode external must go: golang-package.mk puts it
# in GO_PKG_DEFAULT_LDFLAGS unconditionally, and the Go linker rejects the
# combination outright with
#
#   -linkmode requires external (cgo) linking, but cgo is not enabled
#
# Redefine that list here (after the include, so this assignment wins) with the
# same contents minus -linkmode external. -extldflags is inert without an
# external link step but is kept so the flags stay in sync with upstream.
GO_PKG_DEFAULT_LDFLAGS= \
	-buildid '$(SOURCE_DATE_EPOCH)' \
	-extldflags '$(patsubst -z%,-Wl$(comma)-z$(comma)%,$(TARGET_LDFLAGS))'

define Package/pcat2-display-mini
  TITLE:=Display service for photonicat2
  SECTION:=utils
  CATEGORY:=Utilities
  DEPENDS:=$(GO_ARCH_DEPENDS)
  PROVIDES:=pcat2-display-mini
  URL:=https://git.g77k.com/yiling.cao/photonicat2_display_go.git
endef

define Package/pcat2-display-mini/description
  Display service for photonicat2.
endef

define Build/Prepare
	$(call Build/Prepare/Default)

	cd $(PKG_BUILD_DIR); go mod tidy
endef

define Package/pcat2-display-mini/install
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

$(eval $(call GoBinPackage,pcat2-display-mini))
$(eval $(call BuildPackage,pcat2-display-mini))
