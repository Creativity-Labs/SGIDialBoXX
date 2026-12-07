#!/usr/bin/env python3
"""SGI Dial Box monitor / protocol tester.

Decodes the 9600 8N1 stream of an SGI dial box (Danaher DLS80 family):

    host -> box : 20 50 00 FF          initialization
    box  -> host: 0x30+d HH LL         dial d, absolute position, int16 BE
    box  -> host: 0xC0+n               button n pressed
    box  -> host: 0xE0+n               button n released

Examples
--------
    # live monitor on a USB-RS232 adapter, sending the init sequence first
    python3 sgi_dialbox_monitor.py --port /dev/tty.usbserial-1420 --init

    # log to CSV, 30 s
    python3 sgi_dialbox_monitor.py --port COM7 --init --csv --duration 30

    # no hardware: verify the decoder against a synthetic stream
    python3 sgi_dialbox_monitor.py --selftest

Exit code 0 on success, 2 on protocol self-test failure.
"""

from __future__ import annotations

import argparse
import struct
import sys
import time

DIAL_BASE = 0x30
DIAL_COUNT = 8
BTN_PRESS_BASE = 0xC0
BTN_RELEASE_BASE = 0xE0
INIT_SEQ = bytes((0x20, 0x50, 0x00, 0xFF))


class Decoder:
    """Byte-stream decoder with resynchronisation on unknown bytes."""

    def __init__(self) -> None:
        self.buf = bytearray()
        self.pos = [0] * DIAL_COUNT
        self.buttons = [False] * 32
        self.errors = 0

    def feed(self, data: bytes) -> list[tuple]:
        self.buf.extend(data)
        events: list[tuple] = []

        while self.buf:
            b = self.buf[0]

            if DIAL_BASE <= b < DIAL_BASE + DIAL_COUNT:
                if len(self.buf) < 3:
                    break
                dial = b - DIAL_BASE
                value = struct.unpack(">h", bytes(self.buf[1:3]))[0]
                delta = value - self.pos[dial]
                self.pos[dial] = value
                events.append(("dial", dial, delta, value))
                del self.buf[:3]

            elif BTN_PRESS_BASE <= b < BTN_PRESS_BASE + 32:
                n = b - BTN_PRESS_BASE
                self.buttons[n] = True
                events.append(("button", n, True))
                del self.buf[:1]

            elif BTN_RELEASE_BASE <= b < BTN_RELEASE_BASE + 32:
                n = b - BTN_RELEASE_BASE
                self.buttons[n] = False
                events.append(("button", n, False))
                del self.buf[:1]

            elif b == 0x20:
                if len(self.buf) < 4:
                    break
                if bytes(self.buf[:4]) == INIT_SEQ:
                    events.append(("init",))
                    del self.buf[:4]
                else:
                    events.append(("init_ack",))
                    del self.buf[:1]

            else:
                self.errors += 1
                events.append(("unknown", b))
                del self.buf[:1]

        return events


def format_event(ev: tuple) -> str:
    kind = ev[0]
    if kind == "dial":
        _, dial, delta, value = ev
        arrow = "CW " if delta > 0 else ("CCW" if delta < 0 else "   ")
        return f"dial {dial}  {arrow}  delta {delta:+6d}  abs {value:6d}"
    if kind == "button":
        _, n, pressed = ev
        return f"button {n}  {'PRESS  ' if pressed else 'release'}"
    if kind == "init":
        return "init (20 50 00 FF)"
    if kind == "init_ack":
        return "init ack (0x20)"
    return f"unknown byte 0x{ev[1]:02X}"


def selftest() -> int:
    """Decoder unit test with a hand-built stream, no hardware."""
    dec = Decoder()
    stream = (
        INIT_SEQ
        + bytes((0x30, 0x00, 0x00))
        + bytes((0x30, 0x00, 0x01))
        + bytes((0x30, 0x00, 0x05))
        + bytes((0x31, 0xFF, 0xFF))   # dial 1 -> -1
        + bytes((0xC3, 0xE3))          # button 3 press/release
    )
    events = dec.feed(stream)

    dial_events = [e for e in events if e[0] == "dial"]
    assert dial_events == [
        ("dial", 0, 0, 0),
        ("dial", 0, 1, 1),
        ("dial", 0, 4, 5),
        ("dial", 1, -1, -1),
    ], dial_events
    assert ("button", 3, True) in events
    assert ("button", 3, False) in events
    assert ("init",) in events
    assert dec.errors == 0

    # Split delivery must not change the result.
    dec2 = Decoder()
    got = []
    for byte in stream[4:]:
        got.extend(dec2.feed(bytes([byte])))
    assert [e for e in got if e[0] == "dial"][-1] == ("dial", 1, -1, -1)

    print("selftest: OK (4 dial reports, 2 button events, byte-split tolerant)")
    return 0


def run_monitor(args: argparse.Namespace) -> int:
    try:
        import serial  # pyserial, imported lazily so --selftest works anywhere
    except ImportError:
        print("error: pyserial missing.  pip install pyserial", file=sys.stderr)
        return 2

    try:
        port = serial.Serial(args.port, args.baud, timeout=0.05)
    except serial.SerialException as exc:
        print(f"error: cannot open {args.port}: {exc}", file=sys.stderr)
        return 2

    dec = Decoder()
    started = time.monotonic()

    print(f"listening on {args.port} @ {args.baud} 8N1 (Ctrl-C to stop)")
    if args.init:
        port.write(INIT_SEQ)
        port.flush()
        print("sent init: " + INIT_SEQ.hex(" "))

    if args.csv:
        print("t_ms,dial,delta,abs,button,pressed")

    last_status = 0.0
    try:
        while True:
            if args.duration and time.monotonic() - started >= args.duration:
                break

            chunk = port.read(64)
            if chunk:
                for ev in dec.feed(chunk):
                    if ev[0] == "unknown":
                        continue
                    if args.csv:
                        t_ms = int((time.monotonic() - started) * 1000)
                        if ev[0] == "dial":
                            _, dial, delta, value = ev
                            print(f"{t_ms},{dial},{delta},{value},,")
                        elif ev[0] == "button":
                            _, n, pressed = ev
                            print(f"{t_ms},,,,{n},{int(pressed)}")
                    else:
                        print(format_event(ev))

            if time.monotonic() - last_status >= 2.0:
                last_status = time.monotonic()
                active = [f"{i}:{v}" for i, v in enumerate(dec.pos) if v]
                print(
                    f"[status] pos={active or 'all 0'} "
                    f"buttons={[i for i, b in enumerate(dec.buttons) if b]} "
                    f"errors={dec.errors}",
                    file=sys.stderr,
                )
    except KeyboardInterrupt:
        pass
    finally:
        port.close()

    print(f"\nbye: {dec.errors} unknown byte(s)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", help="serial device (e.g. /dev/tty.usbserial-1420)")
    ap.add_argument("--baud", type=int, default=9600)
    ap.add_argument("--init", action="store_true", help="send the 20 50 00 FF init")
    ap.add_argument("--csv", action="store_true", help="machine-readable output")
    ap.add_argument("--duration", type=float, default=0, help="seconds, 0 = forever")
    ap.add_argument("--selftest", action="store_true", help="run the decoder test")
    args = ap.parse_args()

    if args.selftest:
        return selftest()
    if not args.port:
        ap.error("--port is required (or use --selftest)")
    return run_monitor(args)


if __name__ == "__main__":
    raise SystemExit(main())
