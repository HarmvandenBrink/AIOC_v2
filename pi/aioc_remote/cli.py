"""aiocctl: small command line tool to test PTT and radio power."""
import argparse
import sys
import time

from .hid import AiocGpio, find_hidraw


def main(argv=None):
    p = argparse.ArgumentParser(prog="aiocctl", description="Control AIOC PTT and radio power (CM108 GPIO over hidraw)")
    p.add_argument("--device", help="hidraw device, default: autodetect")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("find", help="print the AIOC hidraw device")
    pw = sub.add_parser("power", help="switch the radio supply (needs your own switch on OUT2)")
    pw.add_argument("state", choices=["on", "off"])
    pt = sub.add_parser("ptt", help="key the transmitter for a short time (default 1 s, max 10 s); radio power stays on")
    pt.add_argument("seconds", nargs="?", type=float, default=1.0)
    a = p.parse_args(argv)
    if a.cmd == "find":
        dev = a.device or find_hidraw()
        print(dev or "not found")
        return 0 if dev else 1
    g = AiocGpio(a.device)
    if a.cmd == "power":
        g.power(a.state == "on")
        print("radio power", a.state)
    elif a.cmd == "ptt":
        secs = max(0.1, min(a.seconds, 10.0))
        g.state |= g.power_mask
        g.ptt(True)
        try:
            time.sleep(secs)
        finally:
            g.ptt(False)
        print("keyed for %.1f s" % secs)
    return 0


if __name__ == "__main__":
    sys.exit(main())
