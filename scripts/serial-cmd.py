#!/usr/bin/env python3
"""
serial-cmd.py — run shell commands on a board's serial console and print what
came back, so a host-side script can drive the target without ssh.

The console is a plain getty, not a protocol: there is no framing and no way to
ask "did that finish?". So each command is wrapped in a unique sentinel —

    <cmd> ; echo __DONE_<tag>_$?__

— and the reader stops at the sentinel. That makes the exit status available and
keeps a slow command (sysupgrade, wget) from being truncated at a fixed timeout.

Usage:
    serial-cmd.py -p /dev/cu.usbserial-3110 'uname -a' 'uptime'
    serial-cmd.py --timeout 300 'sysupgrade -c -p /tmp/fw.img'   # long jobs
    serial-cmd.py --raw 'reboot'          # fire and forget, no sentinel wait
"""

import argparse
import re
import sys
import time

DEFAULT_PORT = "/dev/cu.usbserial-3110"
DEFAULT_BAUD = 1500000


def open_port(port, baud):
    import serial
    return serial.Serial(port, baud, timeout=0.1)


def drain(ser, secs=0.6):
    """Swallow whatever is already in flight so it is not mistaken for output."""
    end = time.monotonic() + secs
    out = b""
    while time.monotonic() < end:
        out += ser.read(4096)
    return out


def wake(ser):
    """Get a prompt. A fresh console sits at 'press Enter to activate'."""
    ser.write(b"\r\n")
    time.sleep(0.4)
    drain(ser, 0.4)


def run(ser, cmd, timeout, tag, echo=True):
    """Send one command, return (output, exit_status_or_None)."""
    sentinel = f"__DONE_{tag}_"
    # The console echoes the command back and wraps it at its own idea of the
    # terminal width (~52 columns here), injecting CR/LF mid-token. So never
    # match the sentinel per line: strip all newlines first and search the flat
    # text. The echoed command carries the sentinel too, but with a literal
    # "$?" rather than digits, so requiring \d+ tells the two apart.
    done_re = re.compile(re.escape(sentinel) + r"(\d+)__")
    ser.write(f"{cmd} ; echo {sentinel}$?__\r\n".encode())
    ser.flush()
    buf = b""
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        chunk = ser.read(4096)
        if chunk:
            buf += chunk
            if echo:
                sys.stdout.write(chunk.decode("utf-8", "replace"))
                sys.stdout.flush()
            text = buf.decode("utf-8", "replace")
            m = done_re.search(text.replace("\r", "").replace("\n", ""))
            if m:
                return text, int(m.group(1))
    return buf.decode("utf-8", "replace"), None


def main():
    ap = argparse.ArgumentParser(description="Run commands over a serial console.")
    ap.add_argument("-p", "--port", default=DEFAULT_PORT)
    ap.add_argument("-b", "--baud", type=int, default=DEFAULT_BAUD)
    ap.add_argument("-t", "--timeout", type=float, default=30.0,
                    help="seconds to wait for each command (default 30)")
    ap.add_argument("--raw", action="store_true",
                    help="send the line verbatim and do not wait for a sentinel")
    ap.add_argument("-q", "--quiet", action="store_true", help="do not echo output live")
    ap.add_argument("cmds", nargs="+")
    args = ap.parse_args()

    ser = open_port(args.port, args.baud)
    wake(ser)
    rc = 0
    for i, cmd in enumerate(args.cmds):
        if args.raw:
            print(f"\n--- send (raw): {cmd}", file=sys.stderr)
            ser.write(cmd.encode() + b"\r\n")
            ser.flush()
            time.sleep(1.0)
            out = drain(ser, args.timeout)
            if not args.quiet:
                sys.stdout.write(out.decode("utf-8", "replace"))
            continue
        print(f"\n--- run: {cmd}", file=sys.stderr)
        _, status = run(ser, cmd, args.timeout, f"C{i}", echo=not args.quiet)
        if status is None:
            print(f"--- TIMEOUT after {args.timeout}s", file=sys.stderr)
            rc = 124
        elif status != 0:
            print(f"--- exit {status}", file=sys.stderr)
            rc = status
    ser.close()
    return rc


if __name__ == "__main__":
    sys.exit(main())
