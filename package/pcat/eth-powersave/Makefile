include $(TOPDIR)/rules.mk

PKG_NAME:=eth-powersave
PKG_VERSION:=1.0
PKG_RELEASE:=4

PKG_LICENSE:=GPL-2.0-only
PKG_MAINTAINER:=c2h2

include $(INCLUDE_DIR)/package.mk

define Package/eth-powersave
  SECTION:=net
  CATEGORY:=Network
  TITLE:=Park idle ethernet PHYs to save power
  DEPENDS:=+ip-full
endef

define Package/eth-powersave/description
  An RTL8211F with no cable attached still autonegotiates. On photonicat2 that
  costs a measured 273 mW per port; admin-downing the interface recovers it.
  This daemon parks idle ports and raises them briefly on a backoff schedule to
  detect a cable, so the saving costs only detection latency. It acts only while
  the unit is on battery.
endef

define Package/eth-powersave/conffiles
/etc/config/ethpower
endef

define Build/Compile
endef

define Package/eth-powersave/install
	$(INSTALL_DIR) $(1)/usr/sbin $(1)/etc/init.d $(1)/etc/config $(1)/etc/uci-defaults
	$(INSTALL_BIN) ./files/eth-powersave.sh $(1)/usr/sbin/eth-powersave
	$(INSTALL_BIN) ./files/eth-powersave.init $(1)/etc/init.d/eth-powersave
	$(INSTALL_CONF) ./files/ethpower.config $(1)/etc/config/ethpower
	$(INSTALL_BIN) ./files/eth-powersave.defaults $(1)/etc/uci-defaults/99-eth-powersave-policy
endef

$(eval $(call BuildPackage,eth-powersave))
