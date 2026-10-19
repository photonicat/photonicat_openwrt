include $(TOPDIR)/rules.mk

PKG_NAME:=pcat-manager-web
PKG_VERSION:=2.2.1
PKG_RELEASE:=283

PKG_SOURCE_PROTO:=git
PKG_SOURCE_URL:=ssh://git@git.g77k.com/qichunren/pcat-manager-web.git
PKG_SOURCE_DATE:=2026-10-19
PKG_SOURCE_VERSION:=af93fe22f70f0ea71680c8068fd62d63237d440c

PKG_LICENSE:=GPL-3.0
PKG_LICENSE_FILES:=LICENSE

PKG_INSTALL:=1
PKG_USE_MIPS16:=0

include $(INCLUDE_DIR)/package.mk
include $(INCLUDE_DIR)/nls.mk
include $(TOPDIR)/feeds/packages/lang/python/python3-package.mk

define Package/pcat-manager-web
  SECTION:=net
  CATEGORY:=Network
  DEPENDS:=+python3 +python3-flask +python3-flask-babel \
	+python3-flask-httpauth +python3-flask-login \
	+python3-flask-seasurf +python3-flask-session \
	+python3-flask-socketio +python3-pyserial \
	+python3-requests +python3-click +python3-jinja2 \
	+python3-werkzeug +python3-itsdangerous +python3-passlib \
	+python3-granian +python3-asgiref \
	+python3-legacy-cgi +python3-blinker +python3-pam \
	+px5g-mbedtls +alsa-utils +alsa-lib +libmbedtls
  TITLE:=PCat Manager Web interface
  URL:=https://git.g77k.com
  PROVIDES:=pcat-manager-web
endef

define Package/pcat-manager-web/description
  PCat Manager Web is a web interface for easier OpenWRT system configuration.
endef

define Package/pcat-manager-web/install
	$(INSTALL_DIR) $(1)/usr/share/pcat-manager-web
	$(INSTALL_DIR) $(1)/usr/share/pcat-manager-web/pcat_util
	$(INSTALL_DIR) $(1)/usr/share/pcat-manager-web/locales
	$(INSTALL_DIR) $(1)/usr/share/pcat-manager-web/templates
	$(INSTALL_DIR) $(1)/usr/share/pcat-manager-web/static

	$(INSTALL_DATA) \
		$(PKG_BUILD_DIR)/build/*.pyc \
		$(1)/usr/share/pcat-manager-web/
	$(INSTALL_DATA) \
		$(PKG_BUILD_DIR)/build/pcat_util/*.pyc \
		$(1)/usr/share/pcat-manager-web/pcat_util/
	$(INSTALL_DATA) \
		$(PKG_BUILD_DIR)/build/locales/*.pyc \
		$(1)/usr/share/pcat-manager-web/locales/
	$(INSTALL_BIN) \
		$(PKG_BUILD_DIR)/build/pcat-manager-web-main.pyc \
		$(1)/usr/share/pcat-manager-web/pcat-manager-web-main.pyc
	$(INSTALL_BIN) \
		$(PKG_BUILD_DIR)/build/opkg-install.pyc \
		$(1)/usr/share/pcat-manager-web/opkg-install.pyc
	$(INSTALL_BIN) \
		$(PKG_BUILD_DIR)/build/pcat-call-audio \
		$(1)/usr/share/pcat-manager-web/pcat-call-audio
	$(INSTALL_DATA) \
		$(PKG_BUILD_DIR)/build/templates/*.* \
		$(1)/usr/share/pcat-manager-web/templates/
	# Copied recursively rather than enumerated per directory. The old rules
	# listed every static subdirectory and its file extension by hand, so any
	# asset added to the source tree was silently dropped from the package
	# until someone remembered to touch this file -- and nothing failed the
	# build when that did not happen. static/fonts/JetBrainsMono (the terminal
	# page's font), static/leaflet and static/tiles were all missing that way,
	# 404ing on the device while being present in build/. static/tiles alone is
	# 40-odd nested directories, which is not enumerable by hand in practice.
	$(CP) $(PKG_BUILD_DIR)/build/static/. \
		$(1)/usr/share/pcat-manager-web/static/

	$(INSTALL_DIR) $(1)/etc/init.d
	$(INSTALL_BIN) ./files/pcat-manager-web.init $(1)/etc/init.d/pcat-manager-web
	# Taken from the source tree, not ./files, so the init script stays next to
	# the daemon it starts and cannot drift from it.
	$(INSTALL_BIN) $(PKG_BUILD_DIR)/misc/pcat-call-audio.init \
		$(1)/etc/init.d/pcat-call-audio

	# Keeps the web's settings and user data across sysupgrade; the list lives
	# in the source tree next to the files it names.
	$(INSTALL_DIR) $(1)/lib/upgrade/keep.d
	$(INSTALL_DATA) $(PKG_BUILD_DIR)/misc/pcat-manager-web.keep \
		$(1)/lib/upgrade/keep.d/pcat-manager-web

	$(INSTALL_DIR) $(1)/etc/uci-defaults
	$(INSTALL_BIN) ./files/pcat-manager-web.defaults \
		$(1)/etc/uci-defaults/99-pcat-manager-web
endef

define Build/Configure
	$(call HostPython3/PipInstall,--requirement ./requirements-host.txt)
	$(call HostPython3/PipInstall,--requirement $(PKG_BUILD_DIR)/requirements-openwrt.txt)
endef

# The pcat-call-audio daemon (src/callaudio) carries the in-call sample path in
# C. It MUST be built before make.py runs: make.py only copies the binary into
# build/ if one already exists at src/callaudio/pcat-call-audio, and otherwise
# just prints a note and produces a package that silently falls back to the
# Python bridge. Build failures here are therefore not allowed to pass quietly.
define Build/Compile
	$(MAKE) -C $(PKG_BUILD_DIR)/src/callaudio \
		CC="$(TARGET_CC)" \
		CFLAGS="$(TARGET_CFLAGS) $(TARGET_CPPFLAGS)" \
		LDFLAGS="$(TARGET_LDFLAGS)"
	cd $(PKG_BUILD_DIR); $(HOST_PYTHON3_BIN) ./misc/make.py
	# make.py degrades rather than fails when the binary is absent; assert it
	# really got shipped so a broken cross-build cannot ship as a good package.
	test -x $(PKG_BUILD_DIR)/build/pcat-call-audio
endef

define Build/Install

endef

$(eval $(call BuildPackage,pcat-manager-web))
