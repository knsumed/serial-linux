#!/usr/bin/env python3
"""Boot the ISO from iso/build.sh in QEMU and check it reaches the installer.

    tests/iso/run.py ISO [--shots DIR]

Takes the boot menu's second entry (boot messages on the serial console),
waits for OpenRC and a login prompt there, and takes pictures of the boot
menu and of the first console, where the installer starts by itself.
"""
import json, os, re, socket, subprocess, sys, tempfile, time

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b\][^\x07\x1b]*(\x07|\x1b\\)")


def main():
    iso = sys.argv[1]
    shots = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else None
    d = tempfile.mkdtemp(prefix="serial-iso-")
    accel = "kvm" if os.access("/dev/kvm", os.W_OK) else "tcg,thread=multi"
    proc = subprocess.Popen([
        "qemu-system-x86_64", "-accel", accel, "-cpu", "SandyBridge", "-smp", "4", "-m", "3072",
        "-cdrom", iso, "-boot", "d", "-display", "none", "-vga", "std", "-nic", "none",
        "-serial", "unix:%s/serial,server=on,wait=off" % d, "-qmp", "unix:%s/qmp,server=on,wait=off" % d])

    def connect(name):
        for _ in range(100):
            try:
                s = socket.socket(socket.AF_UNIX); s.connect("%s/%s" % (d, name)); return s
            except OSError:
                time.sleep(0.1)
        raise SystemExit("qemu did not start")

    ser, qmp = connect("serial"), connect("qmp").makefile("rw")
    qmp.readline()

    def cmd(name, **args):
        qmp.write(json.dumps({"execute": name, "arguments": args}) + "\n"); qmp.flush()
        while True:
            r = json.loads(qmp.readline())
            if "return" in r or "error" in r:
                return r

    def shot(name):
        if shots:
            from PIL import Image
            os.makedirs(shots, exist_ok=True)
            cmd("screendump", filename=d + "/s.ppm"); time.sleep(1)
            Image.open(d + "/s.ppm").save(os.path.join(shots, name))

    log = b""

    def wait(pattern, timeout):
        nonlocal log
        ser.settimeout(1)
        end = time.time() + timeout
        while time.time() < end:
            if re.search(pattern, ANSI.sub("", log.decode(errors="replace")).replace("\r", "")):
                return True
            try:
                log += ser.recv(65536)
            except socket.timeout:
                pass
        return False

    fails = 0

    def check(desc, good):
        nonlocal fails
        print(("ok   " if good else "FAIL ") + desc, flush=True)
        fails += not good

    cmd("qmp_capabilities")
    try:
        # the menu is there once the screen shows the picture (many colours)
        from PIL import Image
        drawn = False
        for _ in range(120):
            cmd("screendump", filename=d + "/m.ppm"); time.sleep(0.7)
            if len(Image.open(d + "/m.ppm").convert("RGB").getcolors(1 << 24)) > 200:
                drawn = True
                break
        check("the boot menu is drawn with the theme", drawn)
        cmd("send-key", keys=[{"type": "qcode", "data": "down"}]); time.sleep(1)   # stops the countdown
        shot("iso-grub.png")
        cmd("send-key", keys=[{"type": "qcode", "data": "ret"}])
        check("the kernel starts from the ISO", wait(r"Linux version", 300))
        check("the live root is found and OpenRC starts", wait(r"OpenRC [\d.]+ is starting up", 900))
        check("the default runlevel is reached (login prompt on the serial console)", wait(r"serial-live login: ", 900))
        time.sleep(60)
        shot("iso-installer.png")
        ser.sendall(b"root\n")
        check("root logs in without a password on the live medium", wait(r"# $", 60))
        ser.sendall(b"pgrep -f serial-install >/dev/null && echo INSTALLER-RUNNING; rc-status -r; ls /opt/serial-repo | grep -c rpm\n")
        check("the installer is running on the first console", wait(r"INSTALLER-RUNNING", 60))
    finally:
        open(os.path.join(shots or d, "serial.log"), "wb").write(log)
        proc.kill()
    print("all ISO checks passed" if not fails else "%d ISO check(s) failed" % fails)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
