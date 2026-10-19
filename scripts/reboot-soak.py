#!/usr/bin/env python3
"""
reboot-soak.py — reboot N times and check every device came back each time.

modem-ready-monitor.py answers "how fast"; this answers "did everything show
up, every time". Both matter here because the USB bring-up on this board is
erratic: hub enumeration has been seen anywhere from 1.6s to 14.6s on the same
build, and a boot that is merely slow looks identical to one that lost a device
unless you go and count them.

Per boot it collects a device inventory -- USB ids, ttyUSB count, netdevs,
wiphys, block devices, rfkill soft-block states -- plus the hub/FM350 arrival
times and a count of kernel splats. Every boot is then diffed against a
reference and anything that differs is reported.

The reference is the MODAL value per key across all boots, not boot 1. Using
boot 1 was actively misleading: on one run boot 1 was itself a boot that had
lost the whole USB bus, so it became the reference and all three healthy boots
were reported as mismatches. The mode is right for the question being asked --
"did any boot differ from how this board normally comes up" -- and survives a
minority of bad boots.

Each fact is fetched with its own short command. Combining them into one line
does not work: the console truncates a long command mid-word and drops the
shell to a '> ' continuation prompt, and nested double quotes inside "$( )"
(e.g. awk '$2=="UP"') break it as well. Values are wrapped in <<KEY=...>>
markers; since the console echoes the command back, the echo matches the
marker too, so the LAST match per key is the one to keep.

Usage:
    reboot-soak.py -p /dev/cu.usbserial-3110 --cycles 20
    reboot-soak.py --cycles 20 --json /tmp/soak.json
"""

import argparse
import collections
import importlib.util
import json
import os
import re
import sys
import time

_spec = importlib.util.spec_from_file_location(
    "serial_cmd", os.path.join(os.path.dirname(os.path.abspath(__file__)), "serial-cmd.py"))
_serial_cmd = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_serial_cmd)
open_port, wake, run = _serial_cmd.open_port, _serial_cmd.wake, _serial_cmd.run

# One short command per key. Two things force this shape:
#   - The console will not take a long line: a single combined command got cut
#     mid-word and dropped the shell to a '> ' continuation prompt.
#   - Nested double quotes inside "$( )" break it, so no awk '$2=="UP"'.
# The console echoes each command back, so the echo of `echo "<<K=$(...)>>"`
# also matches the parser; parse() therefore keeps the LAST match per key,
# which is the expanded output rather than the echo.
INV_CMDS = [
    ("VER", r"""echo "<<VER=$(cat /etc/openwrt_version)>>" """),
    ("USB", r"""echo "<<USB=$(lsusb | cut -d' ' -f6 | sort | tr '\n' ' ')>>" """),
    ("TTY", r"""echo "<<TTY=$(ls -d /dev/ttyUSB* 2>/dev/null | wc -l)>>" """),
    ("NET", r"""echo "<<NET=$(ls /sys/class/net | sort | tr '\n' ' ')>>" """),
    ("PHY", r"""echo "<<PHY=$(ls /sys/class/ieee80211 | sort | tr '\n' ' ')>>" """),
    ("BLK", r"""echo "<<BLK=$(ls -d /dev/nvme0n1 /dev/mmcblk0 2>/dev/null | tr '\n' ' ')>>" """),
    ("RFK", r"""echo "<<RFK=$(cat /sys/class/rfkill/*/soft | tr '\n' ' ')>>" """),
    ("UP", r"""echo "<<UP=$(ip -br link | grep -w UP | cut -d' ' -f1 | sort | tr '\n' ' ')>>" """),
    ("WDT", r"""echo "<<WDT=$(dmesg | grep -c 'not live')>>" """),
    ("HUB", r"""echo "<<HUB=$(dmesg | sed -n 's/.*\[ *\([0-9]*\.[0-9]*\)\].*idProduct=0610.*/\1/p' | head -1)>>" """),
    ("FM", r"""echo "<<FM=$(dmesg | sed -n 's/.*\[ *\([0-9]*\.[0-9]*\)\].*idProduct=7127.*/\1/p' | head -1)>>" """),
    ("SPLAT", r"""echo "<<SPLAT=$(dmesg | grep -ciE 'Oops|BUG:|kernel panic|Call trace')>>" """),
]

# Keys compared against the modal reference. HUB/FM/WDT are timings, not
# identity, and vary hugely by design -- they are reported, never diffed.
IDENTITY_KEYS = ["VER", "USB", "TTY", "NET", "PHY", "BLK", "RFK", "UP"]
KV = re.compile(r"<<(\w+)=([^>]*)>>")


def reset_console(ser):
    """Ctrl-C first: a truncated command leaves the shell at a '> ' continuation
    prompt, where a bare newline just gets you another '> '."""
    ser.write(b"\x03")
    ser.flush()
    time.sleep(0.3)
    wake(ser)


def collect(ser, timeout=45.0):
    inv = {}
    for i, (key, cmd) in enumerate(INV_CMDS):
        out, st = run(ser, cmd.strip(), timeout, f"I{i}", echo=False)
        if st is None:
            return None
        flat = out.replace("\r", "").replace("\n", "")
        hits = [v for k, v in KV.findall(flat) if k == key]
        if not hits:
            return None
        inv[key] = hits[-1].strip()      # last = the expansion, not the echo
    return inv


def boot_once(ser, timeout, settle):
    ser.write(b"reboot\r\n")
    ser.flush()
    time.sleep(3.0)
    deadline = time.monotonic() + timeout
    buf = b""
    while time.monotonic() < deadline:
        buf += ser.read(4096)
        flat = buf.decode("utf-8", "replace").replace("\r", "").replace("\n", "")
        if "Please press Enter to activate this console" in flat:
            break
    else:
        return None
    time.sleep(settle)          # the FM350 lands ~24-31s in, well after the prompt
    reset_console(ser)
    return collect(ser)


def main():
    ap = argparse.ArgumentParser(description="Reboot N times and check all devices return.")
    ap.add_argument("-p", "--port", default="/dev/cu.usbserial-3110")
    ap.add_argument("-b", "--baud", type=int, default=1500000)
    ap.add_argument("--cycles", type=int, default=20)
    ap.add_argument("--timeout", type=float, default=180.0)
    ap.add_argument("--settle", type=float, default=40.0,
                    help="seconds after the prompt before taking inventory (default 40)")
    ap.add_argument("--json", help="write per-boot inventories here")
    args = ap.parse_args()

    ser = open_port(args.port, args.baud)
    reset_console(ser)

    boots = []
    for i in range(1, args.cycles + 1):
        inv = boot_once(ser, args.timeout, args.settle)
        boots.append(inv)
        if inv is None:
            print(f"boot {i:2d}  *** NO BOOT / no inventory ***", flush=True)
            continue
        hub, fm = inv.get("HUB", ""), inv.get("FM", "")
        wdt = f" wdt-reset x{inv['WDT']}" if inv.get("WDT", "0") != "0" else ""
        splat = f" SPLATS={inv['SPLAT']}" if inv.get("SPLAT", "0") != "0" else ""
        print(f"boot {i:2d}  hub {hub or '--':>6}s  FM350 {fm or 'ABSENT':>6}s"
              f"  usb={len(inv.get('USB','').split())}  tty={inv.get('TTY','?')}"
              f"  phy={inv.get('PHY','').replace(' ','')}{wdt}{splat}", flush=True)
    ser.close()

    ok = [b for b in boots if b]
    if not ok:
        print("no usable cycles", file=sys.stderr)
        return 1

    # Reference = modal value per key, so a minority of broken boots cannot
    # become the thing everything else is judged against.
    ref = {k: collections.Counter(b.get(k, "") for b in ok).most_common(1)[0][0]
           for k in IDENTITY_KEYS}
    print(f"\nreference (modal across {len(ok)} boots): {ref.get('VER','?')}  "
          f"{len(ref.get('USB','').split())} usb, {ref.get('TTY','?')} ttyUSB, "
          f"wiphy {ref.get('PHY','')}")

    bad = []
    for i, inv in enumerate(boots, 1):
        if inv is None:
            bad.append((i, ["boot failed or console never returned"]))
            continue
        diffs = [f"{k}: expected {ref[k]!r}, got {inv.get(k,'')!r}"
                 for k in IDENTITY_KEYS if inv.get(k, "") != ref[k]]
        if inv.get("SPLAT", "0") != "0":
            diffs.append(f"kernel splats: {inv['SPLAT']}")
        if diffs:
            bad.append((i, diffs))
            print(f"  boot {i:2d} MISMATCH:")
            for d in diffs:
                print(f"      {d}")
    print(f"\n=== {len(ok)}/{args.cycles} boots completed, "
          f"{args.cycles - len(bad)} fully clean ===")

    hubs = [float(b["HUB"]) for b in ok if b.get("HUB")]
    fms = [float(b["FM"]) for b in ok if b.get("FM")]
    missing_fm = [i + 1 for i, b in enumerate(boots) if b and not b.get("FM")]
    if hubs:
        print(f"hub enumerated : min {min(hubs):6.2f}  mean {sum(hubs)/len(hubs):6.2f}  "
              f"max {max(hubs):6.2f}  (n={len(hubs)})")
    if fms:
        print(f"FM350 on bus   : min {min(fms):6.2f}  mean {sum(fms)/len(fms):6.2f}  "
              f"max {max(fms):6.2f}  (n={len(fms)})")
    if missing_fm:
        print(f"*** FM350 ABSENT on boots: {missing_fm}")
    if bad:
        print(f"*** {len(bad)} boot(s) with problems: {[i for i, _ in bad]}")
    else:
        print("no device went missing and no kernel splats")

    if args.json:
        with open(args.json, "w") as fh:
            json.dump({"boots": boots}, fh, indent=2)
        print(f"wrote {args.json}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
