#!/usr/bin/env python3
"""
modem-ready-monitor.py — time how long the FM350 takes to reach the USB bus.

Boot-profile numbers stop at the console prompt, which on this board is ~6.7s.
The modem is not on the bus until ~28s, so nothing in the boot profile says
anything about when 5G can start. This reboots the board N times and, after each
boot, reads the kernel log and pulls the milestones of the USB/modem chain out
of it:

    hub reset -> xhci-hcd up -> USB2 hub -> USB3 hub -> modem preloader ->
    preloader hands off -> FM350-GL on the bus -> ttyUSB ports

Kernel USB messages are KERN_INFO and the cmdline pins the console at
loglevel=4, so none of this reaches the serial console. It has to come from
dmesg after the fact, which is why this is a separate tool from
serial-boot-monitor.py rather than another regex in it.

Usage:
    modem-ready-monitor.py -p /dev/cu.usbserial-3110 --cycles 3
    modem-ready-monitor.py --cycles 3 --json /tmp/modem-r7833.json --label r7833
"""

import argparse
import importlib.util
import json
import os
import re
import statistics
import sys
import time

# serial-cmd.py has a dash in its name, so it cannot be imported normally. Load
# it by path rather than reimplementing open_port/wake/run here -- run() carries
# the sentinel handling and the "console wraps at ~52 columns" workaround, and
# two copies of that would drift.
_spec = importlib.util.spec_from_file_location(
    "serial_cmd", os.path.join(os.path.dirname(os.path.abspath(__file__)), "serial-cmd.py"))
_serial_cmd = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_serial_cmd)
open_port, wake, run = _serial_cmd.open_port, _serial_cmd.wake, _serial_cmd.run

# (key, label, regex over a dmesg line). First match per boot wins.
MILESTONES = [
    ("wdt_probe", "usb-wdt probe",
     r"pcat-usb-watchdog .*: photonicat USB watchdog initialized OK"),
    ("xhci", "xhci-hcd up",
     r"xhci-hcd.*: new USB bus registered, assigned bus number 1"),
    ("hub2", "USB2 hub (05e3:0610)",
     r"usb 1-1: New USB device found, idVendor=05e3, idProduct=0610"),
    ("hub3", "USB3 hub (05e3:0620)",
     r"usb 2-1: New USB device found, idVendor=05e3, idProduct=0620"),
    ("preloader", "modem preloader (0e8d:2000)",
     r"New USB device found, idVendor=0e8d, idProduct=2000"),
    ("preloader_gone", "preloader hands off",
     r"usb 1-1\.1: USB disconnect"),
    ("fm350", "FM350-GL on bus (0e8d:7127)",
     r"New USB device found, idVendor=0e8d, idProduct=7127"),
    ("ttyusb", "ttyUSB0 attached",
     r"GSM modem \(1-port\) converter now attached to ttyUSB0"),
    ("wdt_reset", "watchdog fired a reset",
     r"Target device is not live, triggering reset"),
]

TS = re.compile(r"^\[\s*(\d+\.\d+)\]")


def parse(dmesg):
    out = {}
    for line in dmesg.splitlines():
        m = TS.match(line.strip())
        if not m:
            continue
        t = float(m.group(1))
        for key, _label, pat in MILESTONES:
            if key not in out and re.search(pat, line):
                out[key] = t
    return out


def one_cycle(ser, timeout):
    """Reboot, wait for the console back, then read the log. Returns milestones."""
    ser.write(b"reboot\r\n")
    ser.flush()
    time.sleep(3.0)

    # Wait for the login prompt to come back, then give the modem chain time to
    # finish -- it lands ~28s in, long after the prompt at ~6.7s.
    deadline = time.monotonic() + timeout
    buf = b""
    while time.monotonic() < deadline:
        buf += ser.read(4096)
        flat = buf.decode("utf-8", "replace").replace("\r", "").replace("\n", "")
        if "Please press Enter to activate this console" in flat:
            break
    else:
        return None, "timed out waiting for the console to come back"

    time.sleep(38.0)          # let the FM350 finish enumerating
    wake(ser)
    dmesg, status = run(ser, "dmesg", 90.0, "DM", echo=False)
    if status is None:
        return None, "dmesg timed out"
    return parse(dmesg), None


def main():
    ap = argparse.ArgumentParser(description="Time the FM350's arrival on the USB bus.")
    ap.add_argument("-p", "--port", default="/dev/cu.usbserial-3110")
    ap.add_argument("-b", "--baud", type=int, default=1500000)
    ap.add_argument("--cycles", type=int, default=3)
    ap.add_argument("--timeout", type=float, default=180.0,
                    help="seconds to wait for a boot (default 180)")
    ap.add_argument("--label", default="", help="revision label for the output")
    ap.add_argument("--json", help="write the raw per-cycle results here")
    args = ap.parse_args()

    ser = open_port(args.port, args.baud)
    wake(ser)

    runs = []
    for i in range(args.cycles):
        print(f"--- cycle {i + 1}/{args.cycles}", file=sys.stderr, flush=True)
        got, err = one_cycle(ser, args.timeout)
        if err:
            print(f"    FAILED: {err}", file=sys.stderr, flush=True)
            continue
        runs.append(got)
        summary = "  ".join(
            f"{k}={got[k]:.2f}" for k, _l, _p in MILESTONES if k in got)
        print(f"    {summary}", file=sys.stderr, flush=True)
    ser.close()

    if not runs:
        print("no usable cycles", file=sys.stderr)
        return 1

    label = args.label or "(unlabelled)"
    print(f"\n=== FM350 bring-up, {label}, n={len(runs)} ===")
    print(f"{'milestone':<30} {'mean':>8} {'min':>8} {'max':>8}   {'step':>8}")
    prev = None
    for key, lab, _pat in MILESTONES:
        vals = [r[key] for r in runs if key in r]
        if not vals:
            continue
        mean = statistics.fmean(vals)
        step = f"+{mean - prev:.2f}" if prev is not None and key != "wdt_reset" else ""
        print(f"{lab:<30} {mean:>8.2f} {min(vals):>8.2f} {max(vals):>8.2f}   {step:>8}")
        if key != "wdt_reset":
            prev = mean

    if args.json:
        with open(args.json, "w") as fh:
            json.dump({"label": label, "runs": runs}, fh, indent=2)
        print(f"\nwrote {args.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
