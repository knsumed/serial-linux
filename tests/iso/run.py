#!/usr/bin/env python3
"""Boot the ISO from iso/build.sh in QEMU and check it reaches the installer.

    tests/iso/run.py ISO [--shots DIR]

Takes the boot menu's second entry (boot messages on the serial console),
waits for OpenRC there, then for the installer to appear on the first
console, and takes pictures of both. Then logs in as root on the second
console and checks that the wired network (an Intel e1000e card) is up.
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
        "-cdrom", iso, "-boot", "d", "-display", "none", "-vga", "std", "-nic", "user,model=e1000e",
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
        # The installer draws a bar in the accent colour across the top of the
        # first console once root is logged in there.
        shown = False
        for _ in range(90):
            cmd("screendump", filename=d + "/t.ppm"); time.sleep(1)
            im = Image.open(d + "/t.ppm").convert("RGB")
            r, g, b = im.getpixel((im.width // 4, 24 * im.height // 800))
            if abs(r - 0xb8) < 30 and abs(g - 0x9b) < 30 and abs(b - 0x8f) < 30:
                shown = True
                break
            time.sleep(9)
        check("the installer is on the first console", shown)
        shot("iso-installer.png")

        # Wired network: log in on tty2 and have it report NetworkManager's state.
        def typ(text):
            shifted = {">": "dot", "|": "backslash", "_": "minus", ":": "semicolon"}
            plain = {" ": "spc", "\n": "ret", "-": "minus", "/": "slash", ".": "dot", ",": "comma"}
            for ch in text:
                if ch in shifted or ch.isupper():
                    keys = [{"type": "qcode", "data": "shift"},
                            {"type": "qcode", "data": shifted.get(ch, ch.lower())}]
                else:
                    keys = [{"type": "qcode", "data": plain.get(ch, ch)}]
                cmd("send-key", keys=keys); time.sleep(0.08)
        # Switch to tty2 and log in; keys typed while the installer still has
        # the screen land in it, so check the shell answers before going on.
        on_tty2 = False
        for attempt in range(4):
            cmd("send-key", keys=[{"type": "qcode", "data": "esc"}]); time.sleep(2)
            cmd("send-key", keys=[{"type": "qcode", "data": k} for k in ("ctrl", "alt", "f2")]); time.sleep(5)
            typ("root\n"); time.sleep(10)
            typ("echo tty2-shell-%d >/dev/ttyS0\n" % attempt)
            if wait(r"tty2-shell-%d" % attempt, 30):
                on_tty2 = True
                break
        check("a root shell answers on the second console", on_tty2)
        net = False
        for _ in range(12):
            typ("nmcli -t -f state,connectivity general >/dev/ttyS0\n")
            if wait(r"\nconnected:full", 20):
                net = True
                break
        check("the wired network is connected (NetworkManager)", net)
        shot("iso-tty2-network.png")
    finally:
        open(os.path.join(shots or d, "serial.log"), "wb").write(log)
        proc.kill()
    print("all ISO checks passed" if not fails else "%d ISO check(s) failed" % fails)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
