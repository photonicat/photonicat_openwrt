#!/bin/sh
# pcat-wlan-apup.sh — ensure the PCIe (ath12k) AP actually comes up after boot.
#
# WHY THIS EXISTS
#   The ath12k (WCN7850) is a self-managed regulatory device: its firmware pushes the
#   country/regdomain to the phy asynchronously after init. On boot, hostapd may try to
#   start the AP on its 5GHz channel (e.g. 149) BEFORE that regdomain has loaded, see
#   the channel flagged NO-IR, log "Could not select hw_mode and channel (-3)" and put
#   the interface in AP-DISABLED — and it never retries on its own. Result: the SSID
#   intermittently fails to broadcast after a restart until something re-triggers
#   bring-up. This watchdog is that re-trigger.
#
#   The old /usr/bin/pcat-wlan-watchdog.sh only covered the SDIO (ath10k) path and
#   exits immediately on PCIe units, so it never helped here.
#
# WHAT IT DOES
#   For a bounded window after boot, checks whether our AP (matched by SSID prefix,
#   phy-agnostic — the ath12k/aic8800 phy index is non-deterministic) is ENABLED in
#   hostapd. If not, it re-issues `wifi up <radio>` (and, as a stronger nudge, a full
#   `wifi`) until the AP beacons or the window expires. Once up, it exits.
#
# It is intentionally conservative: it only acts when the AP is NOT already serving.

SSID_PREFIX="photonicat2-"
MAX_SECONDS="${PCAT_APUP_MAX_SECONDS:-180}"   # give firmware regdomain plenty of time
INTERVAL="${PCAT_APUP_INTERVAL:-6}"
LOG_TAG="pcat-wlan-apup"

STATE_FILE="/tmp/pcat-wlan-apup.log"     # volatile, per-boot; for observability
log() {
    logger -t "${LOG_TAG}" "$*" 2>/dev/null
    echo "$(cat /proc/uptime 2>/dev/null | cut -d' ' -f1) $*" >> "${STATE_FILE}" 2>/dev/null
}

# Only relevant on units whose AP is an ath12k PCIe card. If no ath12k device is
# present, do nothing (other platforms/paths are unaffected).
[ -e /sys/bus/pci/drivers/ath12k_pci ] || exit 0
ATH12K_DEV="$(ls /sys/bus/pci/drivers/ath12k_pci/ 2>/dev/null | grep -E '^[0-9a-f]{4}:' | head -1)"
[ -n "${ATH12K_DEV}" ] || exit 0

# Find the hostapd object serving our AP (by ssid), across all phys.
ap_hostapd_state() {
    for OBJ in $(ubus list 2>/dev/null | grep -E '^hostapd\.'); do
        ST="$(ubus call "${OBJ}" get_status 2>/dev/null)" || continue
        S="$(echo "${ST}" | jsonfilter -e '@.ssid' 2>/dev/null)"
        case "${S}" in
            ${SSID_PREFIX}*)
                echo "${ST}" | jsonfilter -e '@.status' 2>/dev/null
                return 0
                ;;
        esac
    done
    echo "MISSING"
}

# Find the uci radio section whose wifi-iface has our AP ssid (phy-agnostic).
ap_radio() {
    local i=0 sec dev ssid
    while :; do
        sec="$(uci -q show wireless.@wifi-iface[$i] 2>/dev/null | head -n1 | cut -f1 -d=)"
        [ -z "${sec}" ] && break
        ssid="$(uci -q get "${sec}.ssid" 2>/dev/null)"
        case "${ssid}" in
            ${SSID_PREFIX}*) uci -q get "${sec}.device"; return 0 ;;
        esac
        i=$((i+1))
    done
    # fallback: the radio bound to the ath12k pcie path
    for RN in radio0 radio1 radio2; do
        p="$(uci -q get wireless.${RN}.path 2>/dev/null)"
        case "${p}" in *22000000.pcie*|*0000:01:00.0*) echo "${RN}"; return 0 ;; esac
    done
    echo ""
}

is_ap_ok() { [ "$(ap_hostapd_state)" = "ENABLED" ]; }

# If it's already up, nothing to do.
is_ap_ok && { log "AP already ENABLED at start; nothing to do"; exit 0; }

RADIO="$(ap_radio)"
[ -n "${RADIO}" ] || RADIO="radio1"
log "AP not ENABLED; will nudge radio=${RADIO} for up to ${MAX_SECONDS}s"

elapsed=0
attempt=0
while [ ${elapsed} -lt ${MAX_SECONDS} ]; do
    if is_ap_ok; then
        log "AP is now ENABLED after ${elapsed}s (${attempt} nudges)"
        exit 0
    fi
    attempt=$((attempt+1))
    if [ $((attempt % 3)) -eq 0 ]; then
        # every third try, do a full reconfigure (stronger, re-reads regdomain)
        log "nudge ${attempt}: full 'wifi' reconfigure"
        wifi >/dev/null 2>&1
    else
        log "nudge ${attempt}: wifi up ${RADIO}"
        wifi up "${RADIO}" >/dev/null 2>&1
    fi
    sleep ${INTERVAL}
    elapsed=$((elapsed+INTERVAL))
done

# Final check
if is_ap_ok; then
    log "AP ENABLED at window end"
    exit 0
fi
log "AP still not ENABLED after ${MAX_SECONDS}s — giving up (state=$(ap_hostapd_state))"
exit 1
