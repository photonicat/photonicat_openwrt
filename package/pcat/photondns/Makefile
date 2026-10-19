include $(TOPDIR)/rules.mk

PKG_NAME:=photondns
PKG_VERSION:=1.2.1
PKG_RELEASE:=1

PKG_LICENSE:=GPL-3.0-only
PKG_MAINTAINER:=c2h2

PKG_SOURCE_PROTO:=git
PKG_SOURCE_URL:=https://github.com/c2h2/luci-app-photondns
PKG_SOURCE_DATE:=2026-09-04
PKG_SOURCE_VERSION:=23b142f0eec5d1b16b4859759d6a5f1e9b4a5e8c
PKG_MIRROR_HASH:=skip

PKG_BUILD_DEPENDS:=rust/host

include $(INCLUDE_DIR)/package.mk
include $(TOPDIR)/feeds/packages/lang/rust/rust-package.mk

define Package/photondns
  SECTION:=net
  CATEGORY:=Network
  SUBMENU:=IP Addresses and Names
  TITLE:=High-performance DNS forwarder with adaptive failover
  DEPENDS:=$(RUST_ARCH_DEPENDS)
endef

define Package/photondns/description
  DNS forwarder written in Rust: sharded LRU cache with configurable size,
  serve-stale, prefetch, cache persistence, UDP/TCP/DoT/DoH upstreams and
  hedged-racing failover with per-upstream health tracking.
endef

define Package/photondns/conffiles
/etc/config/photondns
endef

PKG_ROOT:=$(PKG_BUILD_DIR)/openwrt/photondns/root

define Package/photondns/install
	$(INSTALL_DIR) $(1)/usr/bin $(1)/etc/config $(1)/etc/init.d $(1)/etc/uci-defaults
	$(INSTALL_BIN) $(PKG_INSTALL_DIR)/bin/photondns $(1)/usr/bin/
	$(INSTALL_BIN) $(PKG_ROOT)/usr/bin/photondns-chinalist $(1)/usr/bin/
	$(INSTALL_BIN) $(PKG_ROOT)/usr/bin/photondns-adlist $(1)/usr/bin/
	$(INSTALL_CONF) $(PKG_ROOT)/etc/config/photondns $(1)/etc/config/photondns
	# Ship idle. The init script reads "enabled" out of UCI and returns before
	# it registers an instance when the option is 0, so flipping the shipped
	# default is enough to keep the daemon off a fresh image - the rc.d link
	# stays in place and LuCI's own Enable switch is the way back on. Doing it
	# the other way (init.d disable) would leave that switch lying: it would
	# start photondns now and never again after a reboot.
	$(SED) "s/option enabled '1'/option enabled '0'/" $(1)/etc/config/photondns
	$(INSTALL_BIN) $(PKG_ROOT)/etc/init.d/photondns $(1)/etc/init.d/photondns
	$(INSTALL_BIN) $(PKG_ROOT)/etc/uci-defaults/40_photondns $(1)/etc/uci-defaults/40_photondns
endef

$(eval $(call RustBinPackage,photondns))
$(eval $(call BuildPackage,photondns))

