#!/usr/bin/env python3
"""probe-pxe.py — prove the netboot server answers, without the box.

Sends a synthetic UEFI x86-64 PXE DHCPDISCOVER on the live interface and then
reads run/dnsmasq.log to see what dnsmasq sent back. Needs root, because it
binds the DHCP client port 68.

    sudo ./probe-pxe.py            # UEFI x86-64 (client-arch 7)
    sudo ./probe-pxe.py 0          # legacy BIOS (client-arch 0)

Why it reads the log instead of the reply: the answer is a broadcast this Mac
originates, and macOS does not deliver a locally-generated broadcast back to a
local socket, so a plain UDP socket never sees it even when dnsmasq did reply.
The log is dnsmasq's own record of what it sent, so it is the honest source.

Exit 0 = dnsmasq sent a boot file. Exit 1 = it did not (then the config is wrong,
not the firmware).
"""
import os
import random
import re
import socket
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "run", "dnsmasq.log")

ARCH = int(sys.argv[1]) if len(sys.argv) > 1 else 7
FAKE_MAC = bytes.fromhex("0200000000aa")


def iface():
    out = subprocess.run(["route", "-n", "get", "default"], capture_output=True, text=True).stdout
    m = re.search(r"interface:\s*(\S+)", out)
    if not m:
        sys.exit("cannot find the default-route interface; is the Mac on a network?")
    return m.group(1)


def opt(code, data):
    return bytes([code, len(data)]) + data


def main():
    if os.geteuid() != 0:
        sys.exit("needs root: it binds the DHCP client port 68")
    dev = iface()

    params = [1, 2, 3, 4, 5, 6, 12, 13, 15, 17, 18, 22, 23, 28, 40, 41, 42, 43,
              50, 51, 54, 58, 59, 60, 66, 67, 97, 128, 129, 130, 131, 132, 133, 134, 135]
    xid = random.randint(1, 0xFFFFFFFF)
    pkt = struct.pack("!BBBBIHH", 1, 1, 6, 0, xid, 0, 0x8000)
    pkt += struct.pack("!IIII", 0, 0, 0, 0)
    pkt += FAKE_MAC + b"\x00" * 10 + b"\x00" * 64 + b"\x00" * 128
    pkt += b"\x63\x82\x53\x63"
    pkt += opt(53, b"\x01")                                     # DHCPDISCOVER
    pkt += opt(55, bytes(params))                               # param request
    pkt += opt(93, struct.pack("!H", ARCH))                     # client architecture
    pkt += opt(60, f"PXEClient:Arch:{ARCH:05d}:UNDI:003016".encode())
    pkt += opt(94, bytes([1, 3, 16]))                           # UNDI
    pkt += opt(97, b"\x00" + FAKE_MAC)                          # client identifier
    pkt += b"\xff"

    before = os.path.getsize(LOG) if os.path.exists(LOG) else 0
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    s.bind(("0.0.0.0", 68))
    s.sendto(pkt, ("255.255.255.255", 67))
    print(f"sent PXE DISCOVER xid={xid} arch={ARCH} on {dev}")

    time.sleep(3)
    with open(LOG) as fh:
        fh.seek(before)
        tail = fh.read()

    mine = [ln for ln in tail.splitlines() if f" {xid} " in ln]
    sent = [ln for ln in mine if " option: 67 " in ln]
    if sent:
        print("PASS: dnsmasq answered with a boot file")
        for ln in mine:
            print("  " + ln)
        return 0
    if mine:
        print("FAIL: dnsmasq saw the request but sent no boot file")
        for ln in mine:
            print("  " + ln)
        return 1
    print("FAIL: dnsmasq logged nothing at all for this request")
    print(f"  (is serve.sh running, and is it listening on {dev}?)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
