#!/usr/bin/env python3
"""
serial-boot-monitor.py — capture a board's serial console with host-side
millisecond timestamps, tee to the screen while logging, split a fresh log per
boot, and auto-flag stalls.

Built for the RK3576 Photonicat2 (console 1500000 8N1) but works with any
serial console. Each detected boot (DDR / U-Boot / SPL banner) rolls a new log
file and resets the ELAPSED clock to 0, so every file reads as "time since
power-on" — the U-Boot phase has no printk timestamps of its own, so these
host timestamps are the only timing you get for it.

Per-line columns:
  WALL      host wall-clock, HH:MM:SS.mmm
  ELAPSED   seconds since this boot started            (+SSSS.mmm)
  DELTA     seconds since the previous line            (+0.mmm)   <- scan this
  | <raw line exactly as the board printed it>

Lines whose DELTA >= --gap get "  <<< N.NNNs gap" appended, and every boot's
log ends with a TOP STALLS summary sorted by gap — so the big boot-time sinks
(PCIe link training, PHY reset, regulator ramps) jump out when you skim.

Usage:
    ./serial-boot-monitor.py                       # /dev/ttyUSB0 @ 1500000
    ./serial-boot-monitor.py -p /dev/ttyUSB1
    ./serial-boot-monitor.py --gap 0.15            # flag gaps >= 150 ms
    ./serial-boot-monitor.py --list                # show available ports
    ./serial-boot-monitor.py --quiet               # log only, no screen echo

Needs read access to the serial device (be in the 'dialout' group or use sudo).
Uses pyserial if installed; otherwise falls back to stty + raw read (no deps).
Ctrl-C to stop.
"""

import argparse
import datetime as _dt
import glob
import os
import re
import select
import signal
import subprocess
import sys
import time

DEFAULT_PORT = "/dev/ttyUSB0"
DEFAULT_BAUD = 1500000

# First lines a Rockchip board prints on power-on / reset. Matching any of
# these starts a new boot log and zeroes the ELAPSED clock.
DEFAULT_BOOT_RE = r"(DDR (Version|V)?\d|U-Boot SPL|U-Boot 20|^SPL:|hwid:|## Booting)"


def list_ports():
    ports = sorted(glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*"))
    if not ports:
        print("No /dev/ttyUSB* or /dev/ttyACM* devices found.", file=sys.stderr)
        return
    print("Available serial ports:")
    for p in ports:
        print("  ", p)


# --------------------------------------------------------------------------
# Byte sources: pyserial if available, else stty + non-blocking raw read.
# Each returns a callable read(timeout) -> bytes (possibly empty) and close().
# --------------------------------------------------------------------------
def open_pyserial(port, baud):
    import serial  # type: ignore

    ser = serial.Serial(port, baud, timeout=0.1)

    def read(_timeout):
        return ser.read(ser.in_waiting or 1)

    return read, ser.close


def open_stty(port, baud):
    # Put the line in raw mode at the requested baud; stty takes the bare
    # number, so odd rates like 1500000 work without termios baud constants.
    subprocess.run(
        ["stty", "-F", port, str(baud), "raw", "-echo", "-echoe", "-echok",
         "-icanon", "-ixon", "-crtscts"],
        check=True,
    )
    fd = os.open(port, os.O_RDONLY | os.O_NONBLOCK)

    def read(timeout):
        r, _, _ = select.select([fd], [], [], timeout)
        if not r:
            return b""
        try:
            return os.read(fd, 4096)
        except BlockingIOError:
            return b""

    return read, lambda: os.close(fd)


def open_source(port, baud):
    try:
        import serial  # noqa: F401
        return ("pyserial",) + open_pyserial(port, baud)
    except ImportError:
        return ("stty",) + open_stty(port, baud)


# --------------------------------------------------------------------------
class BootLogger:
    def __init__(self, logdir, port, baud, gap, echo, boot_re, min_boot_gap):
        self.logdir = logdir
        self.port = port
        self.baud = baud
        self.gap = gap
        self.echo = echo
        self.boot_re = re.compile(boot_re, re.MULTILINE)
        self.min_boot_gap = min_boot_gap   # ignore repeat markers within this many s
        self.seen_marker = False           # has a real boot banner been seen yet?
        os.makedirs(logdir, exist_ok=True)
        self.fh = None
        self.path = None
        self.boot_start = None   # monotonic zero for ELAPSED
        self.prev = None         # monotonic of previous line for DELTA
        self.gaps = []           # (elapsed, delta, text) for the summary footer
        self.boot_no = 0
        self._open_new(reason="session start")

    def _open_new(self, reason):
        self._write_footer()
        if self.fh:
            self.fh.close()
        self.boot_no += 1
        wall = _dt.datetime.now()
        stamp = wall.strftime("%Y%m%d-%H%M%S-") + f"{wall.microsecond // 1000:03d}"
        # boot_no keeps the name unique even if two rolls land in the same ms.
        self.path = os.path.join(self.logdir, f"boot-{stamp}-{self.boot_no:03d}.log")
        self.fh = open(self.path, "w", buffering=1)  # line-buffered
        now = time.monotonic()
        self.boot_start = now
        self.prev = now
        self.gaps = []
        header = (
            f"# serial-boot-monitor  boot #{self.boot_no}  ({reason})\n"
            f"# port={self.port} baud={self.baud} gap>={self.gap}s\n"
            f"# started {wall.isoformat(timespec='milliseconds')}\n"
            f"# columns: WALL  +ELAPSED  +DELTA | line\n"
        )
        self.fh.write(header)
        banner = f"\n=== boot #{self.boot_no} -> {self.path}  ({reason}) ===\n"
        if self.echo:
            sys.stdout.write(banner)
            sys.stdout.flush()

    def _write_footer(self):
        if not self.fh or not self.gaps:
            return
        top = sorted(self.gaps, key=lambda g: g[1], reverse=True)[:15]
        self.fh.write("\n# ---- TOP STALLS (largest gaps this boot) ----\n")
        for elapsed, delta, text in top:
            self.fh.write(f"#   +{delta:7.3f}s  at +{elapsed:8.3f}s | {text[:90]}\n")

    def line(self, text):
        now = time.monotonic()
        wall = _dt.datetime.now().strftime("%H:%M:%S.") + \
            f"{_dt.datetime.now().microsecond // 1000:03d}"

        # A power-on prints several banner lines (DDR, SPL, U-Boot) within a few
        # ms, all of which match. Roll only on the FIRST marker of a boot: the
        # very first ever seen, or one arriving >= min_boot_gap after the current
        # boot started (i.e. a genuine reset), never on the trailing banners.
        if self.boot_re.search(text):
            if (not self.seen_marker) or (now - self.boot_start) >= self.min_boot_gap:
                self.seen_marker = True
                self._open_new(reason=f"matched: {text[:40]!r}")
                now = time.monotonic()

        elapsed = now - self.boot_start
        delta = now - self.prev
        self.prev = now

        marker = ""
        if delta >= self.gap:
            marker = f"  <<< {delta:.3f}s gap"
            self.gaps.append((elapsed, delta, text))

        out = f"{wall}  +{elapsed:8.3f}  +{delta:6.3f} | {text}{marker}"
        self.fh.write(out + "\n")
        if self.echo:
            sys.stdout.write(out + "\n")
            sys.stdout.flush()

    def close(self):
        self._write_footer()
        if self.fh:
            self.fh.close()


def main():
    ap = argparse.ArgumentParser(description="Serial boot monitor with ms timestamps.")
    ap.add_argument("-p", "--port", default=DEFAULT_PORT, help=f"serial device (default {DEFAULT_PORT})")
    ap.add_argument("-b", "--baud", type=int, default=DEFAULT_BAUD, help=f"baud rate (default {DEFAULT_BAUD})")
    ap.add_argument("-d", "--logdir", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs"),
                    help="directory for per-boot log files")
    ap.add_argument("--gap", type=float, default=0.25, help="flag lines with a gap >= this many seconds (default 0.25)")
    ap.add_argument("--boot-regex", default=DEFAULT_BOOT_RE, help="regex whose first match per boot starts a new log")
    ap.add_argument("--min-boot-gap", type=float, default=5.0,
                    help="ignore repeat boot-banner matches within this many seconds (default 5)")
    ap.add_argument("-q", "--quiet", action="store_true", help="log only; do not echo to the screen")
    ap.add_argument("--list", action="store_true", help="list serial ports and exit")
    args = ap.parse_args()

    if args.list:
        list_ports()
        return 0

    logger = BootLogger(args.logdir, args.port, args.baud, args.gap, echo=not args.quiet,
                        boot_re=args.boot_regex, min_boot_gap=args.min_boot_gap)
    stop = {"flag": False}
    signal.signal(signal.SIGINT, lambda *_: stop.update(flag=True))
    signal.signal(signal.SIGTERM, lambda *_: stop.update(flag=True))

    print(f"[monitor] {args.port} @ {args.baud}  logdir={args.logdir}  gap>={args.gap}s  (Ctrl-C to stop)",
          file=sys.stderr)

    buf = bytearray()
    while not stop["flag"]:
        try:
            backend, read, close = open_source(args.port, args.baud)
            print(f"[monitor] connected via {backend}", file=sys.stderr)
        except FileNotFoundError:
            print(f"[monitor] {args.port} not present, retrying in 2s...", file=sys.stderr)
            time.sleep(2)
            continue
        except PermissionError:
            print(f"[monitor] permission denied on {args.port} — add yourself to 'dialout' or use sudo",
                  file=sys.stderr)
            return 1
        except Exception as e:  # noqa: BLE001
            print(f"[monitor] open failed: {e}; retrying in 2s...", file=sys.stderr)
            time.sleep(2)
            continue

        try:
            while not stop["flag"]:
                chunk = read(0.1)
                if not chunk:
                    continue
                buf.extend(chunk)
                while True:
                    nl = buf.find(b"\n")
                    if nl < 0:
                        break
                    raw = bytes(buf[:nl])
                    del buf[:nl + 1]
                    text = raw.decode("utf-8", "replace").rstrip("\r")
                    logger.line(text)
        except (OSError, Exception) as e:  # noqa: BLE001
            if not stop["flag"]:
                print(f"\n[monitor] read error ({e}); reconnecting in 2s...", file=sys.stderr)
                time.sleep(2)
        finally:
            try:
                close()
            except Exception:  # noqa: BLE001
                pass

    logger.close()
    print(f"\n[monitor] stopped. logs in {args.logdir}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
