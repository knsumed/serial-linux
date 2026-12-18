#!/usr/bin/env python3
"""Boot the image from tests/vm/build.sh in QEMU and check the login path.

    tests/vm/run.py [--shots DIR] [--graphical]

Without KVM this runs under emulation and takes a few minutes.
"""
import argparse, json, os, re, socket, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "out", "vm")
fails = 0


def ok(msg):
    print("ok   " + msg, flush=True)


def no(msg):
    global fails
    fails += 1
    print("FAIL " + msg, flush=True)


class VM:
    def __init__(self, disk=None, mem=os.environ.get("VM_MEM", "3072")):
        self.dir = tempfile.mkdtemp(prefix="serial-vm-")
        self.ser_path = os.path.join(self.dir, "serial")
        self.qmp_path = os.path.join(self.dir, "qmp")
        self.log = b""
        accel = "kvm" if os.access("/dev/kvm", os.W_OK) else "tcg,thread=multi"
        if disk:
            # an installed system: the firmware starts GRUB from the disk
            boot = ["-drive", "file=%s,if=virtio,format=raw,snapshot=on" % disk]
        else:
            boot = ["-kernel", os.path.join(OUT, "vmlinuz"), "-initrd", os.path.join(OUT, "initramfs.img"),
                    "-append", "root=/dev/vda rw console=tty0 console=ttyS0,115200",
                    "-drive", "file=%s,if=virtio,format=raw,snapshot=on" % os.path.join(OUT, "disk.img")]
        cmd = [
            "qemu-system-x86_64", "-accel", accel, "-cpu", "SandyBridge", "-smp", "4", "-m", mem,
            *boot,
            "-display", "none", "-vga", os.environ.get("VM_VGA", "std"), "-nic", "user,model=virtio-net-pci",
            "-audiodev", "none,id=snd", "-device", "intel-hda", "-device", "hda-duplex,audiodev=snd",
            "-serial", "unix:%s,server=on,wait=off" % self.ser_path,
            "-qmp", "unix:%s,server=on,wait=off" % self.qmp_path,
        ]
        self.proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        os.makedirs(OUT, exist_ok=True)
        self.logf = open(os.path.join(OUT, "serial.log"), "wb")
        self.ser = self._connect(self.ser_path)
        self.qmp = self._connect(self.qmp_path)
        self.qmpf = self.qmp.makefile("rw")
        self.qmpf.readline()
        self.cmd("qmp_capabilities")

    def _connect(self, path):
        for _ in range(100):
            try:
                s = socket.socket(socket.AF_UNIX)
                s.connect(path)
                return s
            except OSError:
                time.sleep(0.1)
        raise SystemExit("qemu did not start: " + self.proc.stderr.read().decode())

    def cmd(self, name, **args):
        self.qmpf.write(json.dumps({"execute": name, "arguments": args}) + "\n")
        self.qmpf.flush()
        while True:
            r = json.loads(self.qmpf.readline())
            if "return" in r or "error" in r:
                return r

    # colour and cursor sequences, and the OSC marks bash prints around commands
    ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b\][^\x07\x1b]*(\x07|\x1b\\)")

    def text(self, start):
        return self.ANSI.sub("", self.log[start:].decode(errors="replace"))

    def wait(self, pattern, timeout):
        """Read the serial console until pattern shows up. Returns the text since the last call."""
        start = len(self.log)
        end = time.time() + timeout
        self.ser.settimeout(1)
        while time.time() < end:
            if re.search(pattern, self.text(start)):
                return self.text(start)
            try:
                data = self.ser.recv(65536)
                if not data:
                    break
                self.log += data
                self.logf.write(data)
                self.logf.flush()
            except socket.timeout:
                pass
        return None

    def send(self, text):
        self.ser.sendall(text.encode())

    def run(self, command, timeout=120):
        """Run a shell command on the serial console, return (status, output)."""
        self.send(command + "; echo __rc=$?__\n")
        got = self.wait(r"__rc=\d+__", timeout)
        if got is None:
            return None, ""
        got = got.replace("\r", "")
        m = re.search(r"__rc=(\d+)__", got)
        return int(m.group(1)), got[: m.start()].strip()

    KEYS = {" ": "spc", "\n": "ret", "-": "minus", ".": "dot", "/": "slash", "=": "equal", ";": "semicolon"}

    def type(self, text):
        for ch in text:
            key = self.KEYS.get(ch, ch)
            self.cmd("send-key", keys=[{"type": "qcode", "data": key}])
            time.sleep(0.15)

    def shot(self, path):
        from PIL import Image
        ppm = os.path.join(self.dir, "shot.ppm")
        self.cmd("screendump", filename=ppm)
        time.sleep(0.5)
        Image.open(ppm).save(path)

    def wait_picture(self, timeout):
        """Wait until the screen shows a picture rather than a console."""
        from PIL import Image
        ppm = os.path.join(self.dir, "probe.ppm")
        end = time.time() + timeout
        while time.time() < end:
            self.cmd("screendump", filename=ppm)
            time.sleep(1)
            # a console has a handful of colours, a drawn login screen thousands
            if len(Image.open(ppm).convert("RGB").getcolors(1 << 24)) > 500:
                return True
            time.sleep(9)
        return False

    def stop(self):
        self.proc.kill()
        self.logf.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", help="directory for screenshots")
    ap.add_argument("--graphical", action="store_true", help="also check the display manager")
    ap.add_argument("--disk", help="boot this installed disk image instead of out/vm (see tests/install)")
    a = ap.parse_args()
    vm = VM(a.disk)
    try:
        checks(vm, a)
    finally:
        vm.stop()
    print("all VM checks passed" if not fails else "%d VM check(s) failed, serial log in out/vm/serial.log" % fails)
    sys.exit(1 if fails else 0)


def checks(vm, a):
    def shot(name):
        if a.shots:
            os.makedirs(a.shots, exist_ok=True)
            vm.shot(os.path.join(a.shots, name))

    if a.disk:
        time.sleep(20)
        shot("vm-grub.png")
    print("--- boot")
    if vm.wait(r"OpenRC [\d.]+ is starting up", 600) is None:
        return no("OpenRC never started (kernel or initramfs problem)")
    ok("the initramfs hands over to OpenRC")
    if vm.wait(r"serial login: $", 900) is None:
        return no("no login prompt on the serial console")
    ok("login prompt on the serial console")
    time.sleep(5)
    shot("vm-login-prompt.png")

    print("--- console login")
    vm.send("lain\n")
    if vm.wait(r"Password: ", 60) is None:
        return no("no password prompt")
    vm.send("lain\n")
    if vm.wait(r"\$ $", 60) is None:
        return no("password accepted and shell started")
    ok("lain can log in with a password")
    vm.send("unset PROMPT_COMMAND; trap - DEBUG; export PS0='' PS1='' TERM=dumb; stty -echo\n")
    time.sleep(2)

    def expect(desc, command, want=None, timeout=120):
        rc, out = vm.run(command, timeout)
        if rc == 0 and (want is None or out.splitlines()[-1:] == [want]):
            ok(desc)
        else:
            no("%s (exit %s, output: %s)" % (desc, rc, out[-300:]))

    expect("PID 1 is openrc-init", "readlink /proc/1/exe 2>/dev/null || ps -p 1 -o comm=", None)
    expect("PID 1 is named init", "ps -p 1 -o args=", "/usr/bin/openrc-init")
    expect("default runlevel reached", "rc-status -r", "default")
    expect("no service crashed", 'test -z "$(rc-status --crashed 2>/dev/null)"')
    expect("no service failed to start", "! ls /run/openrc/failed/* >/dev/null 2>&1")
    services(vm, expect)
    expect("udev is running", "rc-service udev status >/dev/null")
    expect("dbus is running", "rc-service dbus status >/dev/null")
    expect("root filesystem is mounted read-write", "findmnt -no OPTIONS / | grep -qw rw")
    expect("hostname is set", "hostname", "serial")
    expect("NetworkManager has a connection",
           "for i in $(seq 30); do nmcli -t -f STATE general | grep -q '^connected' && break; sleep 2; done; nmcli -t -f STATE general | grep -q '^connected'",
           timeout=100)
    expect("hostnamed answers on the bus (System Settings)",
           "dbus-send --system --print-reply=literal --dest=org.freedesktop.hostname1 /org/freedesktop/hostname1 "
           "org.freedesktop.DBus.Properties.Get string:org.freedesktop.hostname1 string:StaticHostname | grep -q serial")
    # timedatectl and localectl refuse to run without systemd; the daemons
    # behind them (what System Settings talks to) are asked directly.
    expect("timedated knows the time zone (System Settings)",
           "dbus-send --system --print-reply=literal --dest=org.freedesktop.timedate1 /org/freedesktop/timedate1 "
           "org.freedesktop.DBus.Properties.Get string:org.freedesktop.timedate1 string:Timezone | grep -q Europe/Paris")
    expect("localed answers on the bus (System Settings)",
           "dbus-send --system --print-reply=literal --dest=org.freedesktop.locale1 /org/freedesktop/locale1 "
           "org.freedesktop.DBus.Properties.Get string:org.freedesktop.locale1 string:Locale | grep -q LANG")
    expect("sudo works for wheel", "echo lain | sudo -S -p '' id -u", "0")

    if a.graphical:
        graphical(vm, expect, shot)
        # the display is on the first console without a login prompt (tty7)
    # A Wayland sddm owns tty1, so the text login is checked on tty2 there.
    rc, _ = vm.run("rc-service agetty.tty1 status >/dev/null", 30)
    tty = 1 if rc == 0 else 2
    if a.graphical:
        expect("switch to a text console", "echo lain | sudo -S -p '' chvt %d" % tty)
        time.sleep(5)

    print("--- virtual console login")
    vm.type("lain\n")
    time.sleep(3)
    vm.type("lain\n")
    time.sleep(8)
    expect("lain is logged in on tty%d too" % tty, "who | grep -c 'lain *tty%d'" % tty, "1")
    vm.type("lain fetch\n")
    time.sleep(15)
    shot("vm-tty-session.png")

    if os.environ.get("VM_DIAG"):
        diag(vm)

    print("--- shutdown")
    if a.graphical:
        # what Plasma's "Shut Down" does: logind's PowerOff over D-Bus, from
        # the active session (the console login on that tty; the serial one
        # is on no seat). The call is put in a script: type() has no shift.
        vm.run("printf '%s\\n' 'dbus-send --system --print-reply --dest=org.freedesktop.login1 "
               "/org/freedesktop/login1 org.freedesktop.login1.Manager.PowerOff boolean:true "
               ">/tmp/plasma-poweroff.out 2>&1' > /tmp/plasma-poweroff", 30)
        vm.type("sh /tmp/plasma-poweroff\n")
    else:
        vm.send("echo lain | sudo -S -p '' poweroff\n")
    try:
        vm.proc.wait(timeout=300)
        ok("poweroff turns the machine off")
    except subprocess.TimeoutExpired:
        no("poweroff did not turn the machine off")
        loginctl = "/usr/libexec/elogind-tools/loginctl"
        rc, out = vm.run("cat /tmp/plasma-poweroff.out; for s in $(%s list-sessions --no-legend | awk '{print $1}'); do "
                         "%s show-session $s -p Id -p Name -p Class -p Active -p VTNr -p State | tr '\\n' ' '; echo; done; "
                         "echo lain | sudo -S -p '' fgconsole" % (loginctl, loginctl), 60)
        print(out, flush=True)


def diag(vm):
    """VM_DIAG=1: dump what usually hides bugs (not checks, just output)."""
    print("--- diagnostics")
    sudo = "echo lain | sudo -S -p '' "
    for c in ("sh -c 'for f in /var/log/rc/*.log; do e=$(grep -aiE \"error|fail|denied|cannot|not found|segfault\" $f | sort | uniq -c | sort -rn | head -5); [ -n \"$e\" ] && printf \"== %s\\n%s\\n\" $f \"$e\"; done'",
              "sh -c 'dmesg --level=err,warn | grep -vE \"ACPI|PCI|e820|x86/|Spectre|MDS|TAA|MMIO|RETBleed\" | tail -40'",
              "sh -c 'rc-status -a 2>/dev/null | grep -vE \"started|Runlevel|^ *$\"'",
              "sh -c 'ls /run/openrc/user/*/ 2>/dev/null; for d in /run/openrc/user/*; do XDG_RUNTIME_DIR=/run/user/1000 su lain -c \"rc-status --user 2>&1\" | head -30; done'",
              "sh -c 'tail -n 80 /root/journal.log 2>/dev/null | grep -aiE \"error|fail|warn|denied|cannot\" | cut -c1-300 | sort | uniq -c | sort -rn | head -40'"):
        rc, out = vm.run(sudo + c, 120)
        print("### %s\n%s" % (c, out), flush=True)


SERVICES_CHECK = r"""
bad=''; n=0; native=0
for s in $(rc-update show boot default sysinit | awk '{print $1}' | sort -u); do
    f=/etc/init.d/$s; n=$((n+1))
    sed -n 2p "$f" | grep -q 'serial-unit2rc:generated' || native=$((native+1))
    st=$(rc-service "$s" status 2>&1)
    case $st in *started*) ;; *) bad="$bad $s(${st##*: })"; continue ;; esac
done
echo "$n services, $native native OpenRC scripts, $((n-native)) translated from units"
[ -z "$bad" ] || { echo "NOT RUNNING:$bad"; exit 1; }
"""


def services(vm, expect):
    """Every enabled service, one by one (rc-service status also notices a dead supervised daemon)."""
    import base64
    vm.run("echo %s | base64 -d > /tmp/services.sh" % base64.b64encode(SERVICES_CHECK.encode()).decode(), 30)
    rc, out = vm.run("echo lain | sudo -S -p '' sh /tmp/services.sh", 300)
    for line in out.splitlines():
        if "services," in line:
            print("     " + line.strip(), flush=True)
    if rc == 0:
        ok("every enabled service is started")
    else:
        no("every enabled service is started (%s)" % (out.strip().splitlines() or ["?"])[-1][:400])


def sound(vm, expect):
    """PipeWire as per-user OpenRC services, and the Bluetooth daemon."""
    print("--- sound and bluetooth")
    rc, _ = vm.run("command -v pipewire >/dev/null", 30)
    if rc != 0:
        return print("skip (pipewire is not in the image)")
    expect("the user's OpenRC session is running", "rc-service user.lain status >/dev/null")
    for s in ("pipewire", "wireplumber", "pipewire-pulse"):
        expect("user service %s is started" % s, "rc-service --user %s status >/dev/null" % s)
    expect("PipeWire answers", "wpctl status | grep -q PipeWire", timeout=60)
    expect("PulseAudio clients get PipeWire", "pactl info | grep -q 'Server Name: PulseAudio (on PipeWire'", timeout=60)
    expect("the sound card is an output", "wpctl status | sed -n '/Sinks:/,/Sources:/p' | grep -qi 'audio\\|analog\\|hda'", timeout=60)
    # The VM has no controller, so nothing loads the module and the unit's
    # ConditionPathIsDirectory=/sys/class/bluetooth skips the daemon at boot.
    expect("bluetooth starts once the kernel module is there",
           "echo lain | sudo -S -p '' sh -c 'modprobe bluetooth && rc-service bluetooth restart' >/dev/null && sleep 5 && pgrep -x bluetoothd >/dev/null",
           timeout=90)
    expect("BlueZ is on the system bus",
           "dbus-send --system --print-reply --dest=org.freedesktop.DBus /org/freedesktop/DBus "
           "org.freedesktop.DBus.NameHasOwner string:org.bluez | grep -q 'boolean true'")


def graphical(vm, expect, shot):
    loginctl = "/usr/libexec/elogind-tools/loginctl"
    print("--- graphical login")
    # sddm logs to the journal only. Catch what it sends, to have something
    # to show when a check fails.
    listener = (
        "import socket,os\n"
        "s=socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM)\n"
        "os.makedirs('/run/systemd/journal',exist_ok=True)\n"
        "s.bind('/run/systemd/journal/socket'); os.chmod('/run/systemd/journal/socket',0o666)\n"
        "f=open('/root/journal.log','ab',0)\n"
        "while True:\n"
        "    d=s.recv(65536)\n"
        "    f.write(b' '.join(l for l in d.split(b'\\n') if l.startswith((b'MESSAGE=',b'SYSLOG_IDENTIFIER=')))+b'\\n')\n")
    import base64
    vm.run("echo %s | base64 -d > /tmp/journal.py; echo lain | sudo -S -p '' sh -c 'nohup python3 /tmp/journal.py >/dev/null 2>&1 &'"
           % base64.b64encode(listener.encode()).decode(), 60)
    expect("elogind is running", "rc-service elogind status >/dev/null")
    expect("display manager is running", "rc-service sddm status >/dev/null")
    # sddm draws its greeter on Xorg, or on a Wayland compositor (kwin) when
    # the image carries sddm-wayland-plasma.
    disp = "pgrep -x Xorg >/dev/null || pgrep -x kwin_wayland >/dev/null"
    expect("a display server is up", "for i in $(seq 150); do { %s; } && break; sleep 2; done; %s" % (disp, disp), timeout=400)
    expect("the greeter is up", "for i in $(seq 150); do pgrep -f sddm-greeter >/dev/null && break; sleep 2; done; pgrep -f sddm-greeter >/dev/null", timeout=400)
    if vm.wait_picture(600):
        ok("the login screen is drawn")
    else:
        no("the login screen is drawn (screen stays blank)")
    time.sleep(20)
    shot("vm-sddm.png")
    # user name, Enter, password, Enter
    vm.type("lain\n")
    time.sleep(2)
    vm.type("lain\n")
    rc, _ = vm.run("command -v plasmashell >/dev/null", 30)
    name, proc, tries = ("KDE Plasma", "plasmashell", 450) if rc == 0 else ("i3", "i3bar", 150)
    expect("logging in starts the %s session" % name,
           "for i in $(seq %d); do pgrep -u lain %s >/dev/null && break; sleep 2; done; pgrep -u lain %s >/dev/null" % (tries, proc, proc),
           timeout=tries * 2 + 100)
    expect("elogind knows the graphical session", loginctl + " list-sessions --no-legend | grep -q 'lain.*seat0'")
    expect("the session has a runtime directory", "test -d /run/user/$(id -u)")
    expect("a font draws the braille fastfetch logo", "fc-list ':charset=2800' family | grep -q .")
    expect("power profiles answer (Plasma battery applet)",
           "command -v powerprofilesctl >/dev/null || exit 0; powerprofilesctl get")
    time.sleep(240 if rc == 0 else 45)
    shot("vm-session.png")
    sound(vm, expect)
    if fails:
        sudo = "echo lain | sudo -S -p '' "
        for c in ("tail -n 60 /root/journal.log", "sh -c 'grep -E \"EE|WW\" /var/log/Xorg.0.log | tail -n 20'",
                  "sh -c 'ps -eo pid,tty,user,args | grep -E \"[s]ddm|[X]org|[i]3|[e]logind\"; fgconsole'",
                  loginctl + " list-sessions"):
            rc, out = vm.run(sudo + c, 60)
            print("### %s\n%s" % (c, out), flush=True)


if __name__ == "__main__":
    main()
