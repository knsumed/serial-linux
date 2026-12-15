#!/usr/bin/env python3
"""Boot out/grub/menu.iso in QEMU and save a screenshot of the menu.

    tests/grub/shot.py OUT.png
"""
import json, os, socket, subprocess, sys, tempfile, time
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
iso = os.path.join(here, "..", "..", "out", "grub", "menu.iso")
tmp = tempfile.mkdtemp(prefix="serial-grub-")
qmp_path = os.path.join(tmp, "qmp")
accel = "kvm" if os.access("/dev/kvm", os.W_OK) else "tcg"
proc = subprocess.Popen(["qemu-system-x86_64", "-accel", accel, "-m", "512", "-cdrom", iso, "-display", "none",
                         "-vga", "std", "-nic", "none", "-qmp", "unix:%s,server=on,wait=off" % qmp_path])
try:
    time.sleep(2)
    s = socket.socket(socket.AF_UNIX)
    s.connect(qmp_path)
    f = s.makefile("rw")
    f.readline()

    def cmd(name, **args):
        f.write(json.dumps({"execute": name, "arguments": args}) + "\n")
        f.flush()
        while True:
            r = json.loads(f.readline())
            if "return" in r or "error" in r:
                return r

    cmd("qmp_capabilities")
    time.sleep(40 if accel == "tcg" else 8)
    cmd("send-key", keys=[{"type": "qcode", "data": "down"}])   # stops the countdown
    time.sleep(3)
    cmd("send-key", keys=[{"type": "qcode", "data": "up"}])
    time.sleep(5)
    ppm = os.path.join(tmp, "shot.ppm")
    cmd("screendump", filename=ppm)
    time.sleep(1)
    Image.open(ppm).save(sys.argv[1])
finally:
    proc.kill()
