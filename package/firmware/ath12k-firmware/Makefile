# SPDX-License-Identifier: GPL-2.0-only
#
# WCN7850 (ath12k) firmware, pinned to a linux-firmware release tag.
#
# The linux-firmware package in this tree is the 20241110 snapshot, whose
# WCN7850 firmware is WLAN.HMT.1.0.c5-00481 (built 2023-12-06). That build
# wedges in the field: the firmware stops answering WMI stats requests
# ("time out while waiting for fw stats done" spam, error -71), and every
# process touching wireless/netlink then hangs in D-state — rpcd, iwinfo,
# even `ip route` — because the dead request holds the wiphy/rtnl locks.
# Observed live on a photonicat2 (2026-08). Upstream has shipped three newer
# firmware releases since; this package pulls the current 1.1.c7 branch from
# the linux-firmware 20260810 release without bumping the whole snapshot.
#
# Files are fetched individually from kernel.org cgit pinned to the release
# tag, so each blob is hash-verified and no gigabyte firmware clone is
# involved.

include $(TOPDIR)/rules.mk

PKG_NAME:=ath12k-firmware
PKG_VERSION:=20260810
PKG_RELEASE:=1

PKG_MAINTAINER:=Photonicat

# Never strip these blobs. amss.bin and m3.bin are signed ELF images whose
# hash segment covers the whole file, and OpenWrt's post-install rstrip
# treats any ELF "executable" in a package as something to strip. With
# CONFIG_USE_SSTRIP that drops the section headers (m3.bin lost 2.6 KB,
# amss.bin its 66-byte tail) and the card's boot ROM rejects the upload:
# "mhi mhi0: Image transfer failed / ERROR_CODE 0xef0a0104", ath12k_pci
# probe fails with -110, no phy, and the UI reads "PCIe WiFi not detected".
# Seen on a photonicat2 flashed 2026-09-03; the genuine files load fine.
# Same opt-out linux-firmware and ath11k-firmware carry.
RSTRIP:=:
STRIP:=:

include $(INCLUDE_DIR)/package.mk

WCN7850_URL:=https://web.git.kernel.org/pub/scm/linux/kernel/git/firmware/linux-firmware.git/plain/ath12k/WCN7850/hw2.0

define Download/wcn7850_amss
  FILE:=wcn7850-hw2.0-amss-$(PKG_VERSION).bin
  URL:=$(WCN7850_URL)
  URL_FILE:=amss.bin?h=$(PKG_VERSION)
  HASH:=43aadfd3df887f27de74020273aee484bac6a31dd53068f91baf2a9b094d6a68
endef
$(eval $(call Download,wcn7850_amss))

define Download/wcn7850_m3
  FILE:=wcn7850-hw2.0-m3-$(PKG_VERSION).bin
  URL:=$(WCN7850_URL)
  URL_FILE:=m3.bin?h=$(PKG_VERSION)
  HASH:=0e72f44df7defc269fe92dcea25d4d409046c04b77d41c510c52879b3dfc1055
endef
$(eval $(call Download,wcn7850_m3))

define Download/wcn7850_board
  FILE:=wcn7850-hw2.0-board-2-$(PKG_VERSION).bin
  URL:=$(WCN7850_URL)
  URL_FILE:=board-2.bin?h=$(PKG_VERSION)
  HASH:=1abee7132dbccb523cca44a8de4e8968aa7bf5a5fcc032c338f687f94ea5bf4e
endef
$(eval $(call Download,wcn7850_board))

define Build/Prepare
	mkdir -p $(PKG_BUILD_DIR)
endef

define Build/Compile
endef

define Package/ath12k-firmware-wcn7850
  SECTION:=firmware
  CATEGORY:=Firmware
  TITLE:=WCN7850 ath12k firmware (WLAN.HMT.1.1.c7-00108)
  URL:=https://web.git.kernel.org/pub/scm/linux/kernel/git/firmware/linux-firmware.git
endef

define Package/ath12k-firmware-wcn7850/description
  Qualcomm WCN7850 hw2.0 firmware for the ath12k driver, from the
  linux-firmware $(PKG_VERSION) release (WLAN.HMT.1.1.c7-00108).
  Replaces the 2023-era 1.0.c5-00481 build carried by the linux-firmware
  snapshot package, which is known to wedge its WMI control plane under
  sustained stats polling.
endef

define Package/ath12k-firmware-wcn7850/install
	$(INSTALL_DIR) $(1)/lib/firmware/ath12k/WCN7850/hw2.0
	$(INSTALL_DATA) $(DL_DIR)/wcn7850-hw2.0-amss-$(PKG_VERSION).bin \
		$(1)/lib/firmware/ath12k/WCN7850/hw2.0/amss.bin
	$(INSTALL_DATA) $(DL_DIR)/wcn7850-hw2.0-m3-$(PKG_VERSION).bin \
		$(1)/lib/firmware/ath12k/WCN7850/hw2.0/m3.bin
	$(INSTALL_DATA) $(DL_DIR)/wcn7850-hw2.0-board-2-$(PKG_VERSION).bin \
		$(1)/lib/firmware/ath12k/WCN7850/hw2.0/board-2.bin
endef

$(eval $(call BuildPackage,ath12k-firmware-wcn7850))
