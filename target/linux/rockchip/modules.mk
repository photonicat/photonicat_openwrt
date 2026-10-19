# SPDX-License-Identifier: GPL-2.0-only
#
# Copyright (C) 2020 OpenWrt.org

define KernelPackage/drm-rockchip
  SUBMENU:=$(VIDEO_MENU)
  TITLE:=Rockchip DRM support
  DEPENDS:=@TARGET_rockchip +kmod-backlight +kmod-drm-kms-helper \
	+(LINUX_6_1||LINUX_6_6||LINUX_6_12):kmod-drm-display-helper \
	+kmod-multimedia-input
  KCONFIG:= \
	CONFIG_DRM_ROCKCHIP \
	CONFIG_DRM_LOAD_EDID_FIRMWARE=y \
	CONFIG_DRM_FBDEV_EMULATION=y \
	CONFIG_DRM_FBDEV_OVERALLOC=100 \
	CONFIG_DRM_BRIDGE=y \
	CONFIG_HDMI=y \
	CONFIG_PHY_ROCKCHIP_INNO_HDMI \
	CONFIG_DRM_DW_HDMI \
	CONFIG_DRM_DW_HDMI_CEC \
	CONFIG_ROCKCHIP_ANALOGIX_DP=n \
	CONFIG_ROCKCHIP_CDN_DP=n \
	CONFIG_ROCKCHIP_DW_HDMI=y \
	CONFIG_ROCKCHIP_DW_MIPI_DSI=y \
	CONFIG_ROCKCHIP_INNO_HDMI=y \
	CONFIG_ROCKCHIP_LVDS=y \
	CONFIG_ROCKCHIP_RGB=n \
	CONFIG_ROCKCHIP_RK3066_HDMI=n \
	CONFIG_ROCKCHIP_VOP=y \
	CONFIG_ROCKCHIP_VOP2=y \
	CONFIG_DRM_GEM_CMA_HELPER@lt6.1 \
	CONFIG_DRM_GEM_DMA_HELPER@ge6.1 \
	CONFIG_DRM_PANEL=y \
	CONFIG_DRM_PANEL_BRIDGE=y \
	CONFIG_DRM_PANEL_SIMPLE \
	CONFIG_ROCKCHIP_DW_HDMI_QP=y@ge6.12 \
	CONFIG_PHY_ROCKCHIP_SAMSUNG_HDPTX=y@ge6.12 \
	CONFIG_DRM_AUX_BRIDGE
  FILES:= \
	$(LINUX_DIR)/drivers/gpu/drm/bridge/synopsys/dw-hdmi.ko \
	$(LINUX_DIR)/drivers/gpu/drm/bridge/synopsys/dw-hdmi-cec.ko \
	$(LINUX_DIR)/drivers/gpu/drm/bridge/synopsys/dw-mipi-dsi.ko \
	$(LINUX_DIR)/drivers/gpu/drm/bridge/analogix/analogix_dp.ko \
	$(LINUX_DIR)/drivers/phy/rockchip/phy-rockchip-inno-hdmi.ko \
	$(LINUX_DIR)/drivers/gpu/drm/drm_dp_aux_bus.ko@lt5.19 \
	$(LINUX_DIR)/drivers/gpu/drm/drm_dma_helper.ko@ge6.1 \
	$(LINUX_DIR)/drivers/gpu/drm/panel/panel-simple.ko \
	$(LINUX_DIR)/drivers/gpu/drm/rockchip/rockchipdrm.ko \
	$(LINUX_DIR)/drivers/media/cec/core/cec.ko \
	$(LINUX_DIR)/drivers/gpu/drm/bridge/synopsys/dw-hdmi-qp.ko@ge6.12 \
	$(LINUX_DIR)/drivers/gpu/drm/display/drm_dp_aux_bus.ko@ge6.12 \
	$(LINUX_DIR)/drivers/gpu/drm/bridge/aux-bridge.ko
  AUTOLOAD:=$(call AutoProbe,dw-hdmi-cec phy-rockchip-inno-hdmi dw-hdmi-qp rockchipdrm,1)
endef

define KernelPackage/drm-rockchip/description
  Direct Rendering Manager (DRM) support for Rockchip
endef

$(eval $(call KernelPackage,drm-rockchip))

define KernelPackage/saradc-rockchip
  SUBMENU:=$(IIO_MENU)
  TITLE:=Rockchip SARADC support
  DEPENDS:=@TARGET_rockchip +kmod-industrialio-triggered-buffer
  KCONFIG:= \
	CONFIG_RESET_CONTROLLER=y \
	CONFIG_ROCKCHIP_SARADC
  FILES:= \
	$(LINUX_DIR)/drivers/iio/adc/rockchip_saradc.ko
  AUTOLOAD:=$(call AutoProbe,rockchip_saradc)
endef

define KernelPackage/saradc-rockchip/description
  Support for the SARADC found in SoCs from Rockchip
endef

$(eval $(call KernelPackage,saradc-rockchip))

define KernelPackage/phy-rockchip-usbdp
  SUBMENU:=$(USB_MENU)
  TITLE:=Rockchip USBDP COMBO PHY Driver
  DEPENDS:=@TARGET_rockchip +kmod-usb-dwc3 +kmod-drm-rockchip
  KCONFIG:= \
	CONFIG_PHY_ROCKCHIP_USBDP
  FILES:= \
	$(LINUX_DIR)/drivers/phy/rockchip/phy-rockchip-usbdp.ko
  AUTOLOAD:=$(call AutoProbe,phy-rockchip-usbdp)
endef

define KernelPackage/phy-rockchip-usbdp/description
  Support for Rockchip USBDP COMBO PHY Driver
endef

$(eval $(call KernelPackage,phy-rockchip-usbdp))
define KernelPackage/sound-soc-rockchip-sai
  SUBMENU:=$(SOUND_MENU)
  TITLE:=Rockchip SAI support
  DEPENDS:=@TARGET_rockchip +kmod-sound-soc-core
  KCONFIG:=CONFIG_SND_SOC_ROCKCHIP_SAI
  FILES:=$(LINUX_DIR)/sound/soc/rockchip/snd-soc-rockchip-sai.ko
  AUTOLOAD:=$(call AutoProbe,snd-soc-rockchip-sai)
endef

define KernelPackage/sound-soc-rockchip-sai/description
  Serial audio interface (SAI) driver for RK3576 and newer Rockchip SoCs.
endef

$(eval $(call KernelPackage,sound-soc-rockchip-sai))

define KernelPackage/sound-soc-simple-card
  SUBMENU:=$(SOUND_MENU)
  TITLE:=simple-audio-card support
  DEPENDS:=+kmod-sound-soc-core
  KCONFIG:= \
	CONFIG_SND_SIMPLE_CARD \
	CONFIG_SND_SIMPLE_CARD_UTILS
  FILES:= \
	$(LINUX_DIR)/sound/soc/generic/snd-soc-simple-card.ko \
	$(LINUX_DIR)/sound/soc/generic/snd-soc-simple-card-utils.ko
  AUTOLOAD:=$(call AutoProbe,snd-soc-simple-card)
endef

define KernelPackage/sound-soc-simple-card/description
  ASoC simple sound card support, as used by devicetree
  "simple-audio-card" nodes.
endef

$(eval $(call KernelPackage,sound-soc-simple-card))

define KernelPackage/sound-soc-bt-sco
  SUBMENU:=$(SOUND_MENU)
  TITLE:=Dummy BT SCO / modem PCM codec
  DEPENDS:=+kmod-sound-soc-core
  KCONFIG:=CONFIG_SND_SOC_BT_SCO
  FILES:=$(LINUX_DIR)/sound/soc/codecs/snd-soc-bt-sco.ko
  AUTOLOAD:=$(call AutoProbe,snd-soc-bt-sco)
endef

define KernelPackage/sound-soc-bt-sco/description
  Dummy codec driver for digital PCM links that have no real codec,
  such as Bluetooth SCO or a cellular modem's PCM voice interface.
endef

$(eval $(call KernelPackage,sound-soc-bt-sco))
