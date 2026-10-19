include $(TOPDIR)/rules.mk

PKG_NAME:=dfscheck
PKG_VERSION:=1.0
PKG_RELEASE:=1

PKG_LICENSE:=GPL-3.0
PKG_LICENSE_FILES:=LICENSE

PKG_INSTALL:=1
PKG_USE_MIPS16:=0

include $(INCLUDE_DIR)/package.mk
include $(INCLUDE_DIR)/nls.mk

define Package/dfs-checker
  SECTION:=net
  CATEGORY:=Network
  DEPENDS:=+ubus +uci
  TITLE:=OpenWRT DFS Checker
  URL:=https://github.com/Oaklight/openwrt-dfs-checker/
  PROVIDES:=dfs-checker
endef

define Package/dfs-checker/description
  The daemon is designed to monitor the status of wireless interfaces on
  OpenWrt routers, specifically handling Dynamic Frequency Selection (DFS)
  channels and radar detection events. When a radar signal causes the
  wireless interface to shut down, the script automatically switches to a
  fallback channel to maintain network connectivity and attempts to switch 
  back to the original channel after a specified period.
endef

define Package/dfs-checker/install
	$(INSTALL_DIR) $(1)/usr/bin
	$(INSTALL_BIN) ./files/dfscheck.sh $(1)/usr/bin/dfscheck.sh

	$(INSTALL_DIR) $(1)/etc/init.d
	$(INSTALL_BIN) ./files/dfscheck $(1)/etc/init.d/dfscheck
endef

define Build/Configure
endef

define Build/Compile
endef

define Build/Install

endef

$(eval $(call BuildPackage,dfs-checker))
