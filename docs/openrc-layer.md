# The OpenRC layer

## Design

The `systemd` package stays installed. Too much of Fedora depends on its
libraries and helper tools (`systemd-tmpfiles`, `udevadm`, `systemd-udevd`)
to remove it. It is simply never started:

- `/usr/bin/init` is a symlink to `openrc-init`.
- `/usr/bin/systemctl` is a symlink to the layer's own script; the real one
  is kept in `/usr/lib/serial-openrc/real/`.
- RPM triggers redo both after every systemd update, because the systemd
  package puts its own files back. `rpm -V systemd` reports those two files
  as changed; that is expected.

Removing `serial-openrc-layer` restores both files.

### Boot: from the initramfs to OpenRC

Fedora's initramfs (dracut) runs systemd inside itself, and that stays so.
Two things had to be fixed for it to hand over to OpenRC, both done by the
dracut module `99serial-openrc`:

- dracut copies `/usr/bin/systemctl` into the initramfs, which on this
  system is the layer's script. The module puts the real one there instead,
  otherwise the switch to the real root never happens and the boot hangs.
- systemd in the initramfs starts the systemd it finds on the root
  filesystem. The module tells it to start `/usr/bin/openrc-init`, so no
  `init=` kernel argument is needed.

The initramfs must be rebuilt (`dracut -f`) after the layer is installed.

### Sessions: elogind

Display managers and desktops ask `org.freedesktop.login1` for seats,
sessions and device access. `packaging/elogind/` builds elogind 255.27, the
login manager of systemd as a standalone daemon, with an OpenRC service.
Fedora's PAM configuration names `pam_systemd.so` everywhere, so the layer
points that name at `pam_elogind.so` while elogind is installed.

elogind's `loginctl` is at `/usr/libexec/elogind-tools/loginctl`, because
`/usr/bin/loginctl` belongs to systemd and talks to the same bus name.

### Display manager

`sddm` works as packaged by Fedora: its unit is translated, the layer adds a
dependency on D-Bus and elogind, and Fedora's preset enables it. When sddm
is installed in the same transaction as the layer, `serial-rc-sync --adopt`
carries over the `display-manager.service` alias that the real `systemctl`
left behind.

## Unit translation

`serial-rc-sync` writes `/etc/init.d/NAME` for each `NAME.service`. Files it
writes carry `# serial-unit2rc:generated` on line 2. Delete that line to take
a script over; it is then never rewritten.

| systemd | OpenRC |
|---|---|
| `Type=simple/exec/notify/dbus` with `Restart=` | `supervise-daemon` |
| same, without `Restart=` | `start-stop-daemon`, backgrounded |
| `Type=forking` + `PIDFile=` | `start-stop-daemon` with that pidfile |
| `Type=oneshot` | `start()` runs the commands |
| `Type=notify` | `notify=socket:ready` |
| `ExecStartPre/Post`, `ExecStop`, `ExecReload` | `start_pre`, `start_post`, `stop`, `reload` |
| `User=`, `Group=`, `WorkingDirectory=`, `UMask=`, `Limit*=` | `command_user`, `directory`, `umask`, `rc_ulimit` |
| `Environment=`, `EnvironmentFile=` | exported before start |
| `RuntimeDirectory=` and friends | `checkpath` |
| `ConditionPathExists=` and friends | checked in `start()`, service skipped if unmet |
| `Requires=` / `Wants=` / `After=` / `Before=` | `need` / `use` / `after` / `before` |
| stdout and stderr | `/var/log/rc/NAME.log` |

Drop-ins in `NAME.service.d/` are honoured, and the layer ships its own in
`/usr/lib/serial-openrc/quirks/` for units that need help (sshd host keys).

Units listed in `/usr/lib/serial-openrc/unit2rc.skip` are never translated.
Add local patterns to `/etc/serial-openrc/unit2rc.skip`.

## Native services

For the daemons a desktop depends on, the layer carries OpenRC scripts
written by hand, under `/usr/lib/serial-openrc/native`: NetworkManager,
sddm, bluetooth, cups, avahi-daemon, rtkit-daemon, udisks2,
accounts-daemon, firewalld, polkit, smartd, sshd, chronyd, upower. When the
package that owns `NAME.service` is installed, `serial-rc-sync` installs the
native script as `/etc/init.d/NAME` instead of translating the unit. Each
runs under `supervise-daemon`, so it is restarted if it dies. Together with
the scripts OpenRC ships and the ones for udev, D-Bus and elogind, an
installed i3 system runs 43 native scripts out of 47 services; the rest are
one-shot jobs translated from their units.

`tests/vm/run.py` asks `rc-service NAME status` for every enabled service
and fails if one is not started.

## Known limits

- **Sandboxing is lost.** `ProtectSystem=`, `PrivateTmp=`,
  `CapabilityBoundingSet=` and the like have no OpenRC equivalent. Each
  generated script lists what was dropped. Services run with fewer
  restrictions than on stock Fedora.
- **No timers, sockets or path units.** A socket-activated service is run
  permanently instead when its preset enables the socket. Timers
  (`fstrim.timer`, `dnf-makecache.timer`, `logrotate.timer`) do not fire
  yet; they need a cron bridge.
- **`systemctl --user` units are not translated.** Sound is handled by
  hand-written OpenRC user services instead (`/etc/user/init.d/pipewire`,
  `wireplumber`, `pipewire-pulse`), enabled for new users through
  `/etc/skel/.config/rc/runlevels/default` and started at login by
  `pam_openrc` (added to the `custom/serial` authselect profile). Checked
  in the VM: `wpctl status` answers, `pactl info` reports PulseAudio on
  PipeWire, the sound card shows up as an output. Other user units
  (desktop portals and the like) still rely on D-Bus activation.
- **Bluetooth is only half checked.** `bluetoothd` starts and takes
  `org.bluez` once the `bluetooth` kernel module is loaded, but the VM has
  no controller, so pairing and audio over Bluetooth are untested. The
  unit is skipped at boot when `/sys/class/bluetooth` does not exist yet;
  whether a real adapter's module is loaded early enough is unknown.
- **polkit and elogind.** Fedora's polkit is built against libsystemd and
  has not been checked against elogind sessions yet. Desktop actions that
  ask polkit (mounting, network settings) may be refused.
- **No journal.** `journalctl` has nothing to show, and programs that log
  only to the journal (sddm) leave no log. Other logs go to
  `/var/log/rc/` and to a syslog daemon if one is installed.
- **SELinux.** OpenRC is built without SELinux support and Fedora's policy
  has no rules for it. Expect to need permissive mode on a real install.
- **Offline updates** (`dnf system-upgrade`, `dnf offline`) rely on
  `system-update.target` and are disabled.
- `hostnamectl`, `timedatectl` and `localectl` need systemd services and do
  not work.

## Tested so far

On x86_64 only, with Fedora 45:

- `tests/boot/run.sh`: a container with `openrc-init` as PID 1. Package
  installs, presets, service start, stop, reload, respawn and poweroff.
- `tests/vm/run.py --graphical`: the real kernel in QEMU. The initramfs
  hands over to OpenRC, password login on the serial and virtual consoles,
  udev, D-Bus, sudo, elogind, sddm on Xorg with the Serial Linux theme, login
  into an i3 session registered with elogind, poweroff.
- `tests/grub`: the GRUB theme, as a bootable menu in QEMU.

The greeter crash seen earlier in the emulated machine is a QEMU problem,
not ours: llvmpipe's generated code uses the AVX2 `vpgatherdd` instruction,
which QEMU's emulation (TCG, `-cpu max`) gets wrong, and kwin and the
greeter died with SIGSEGV inside it. The tests now emulate a CPU without
AVX2 (`-cpu SandyBridge`). The login screen is still drawn in software in
the test image (`QT_QUICK_BACKEND=software`) because it is faster there.

KDE Plasma (Fedora's `@kde-desktop`, Wayland session) passes
`tests/vm/run.py --graphical` too, sound and Bluetooth daemon included: sddm's Wayland greeter with the Serial Linux theme, then
kwin, plasmashell, the panel and the Welcome Center, with no systemd user
session. Three things had to be done, which the installer must do too:

- Fedora's KDE group makes Plasma Login Manager the display manager. It is
  built on systemd user units; it is disabled, sddm is enabled instead, and
  the first-run wizard (`plasma-setup`) is skipped.
- With `sddm-wayland-plasma`, sddm puts its greeter on tty1 and refuses to
  start while a getty holds it, so `agetty.tty1` is taken out of the
  default runlevel (text logins stay on tty2 to tty6).
- Nothing else: `startplasma-wayland` falls back to its own startup when
  there is no systemd user manager.

Not tested: installation to a disk with GRUB actually booting the system,
real hardware, sway and the other desktops in the catalogue, suspend, and
aarch64.

## OpenRC patches

Two bugs in OpenRC 0.64.3 showed up in testing and are patched in the RPM:

- `openrc-init` created its control fifo before `/run/openrc` existed, so
  `openrc-shutdown` could never reach it and reboot/poweroff did nothing.
- `notify=socket:ready` left its socket behind, so a service using it could
  be started only once.

Neither has been reported upstream yet.

## No systemd in sight

On a running system PID 1 is `openrc-init` and no systemd daemon is started.
What is left of systemd is libraries and tools that work without it.

- udev is `udevadm` from systemd-udev. It is started through the link
  `/usr/libexec/serial-openrc/udevd`, so the process is called `udevd`.
- `serial-openrc-divert` moves the tools that can only talk to systemd as PID 1
  (`systemd-run`, `systemd-analyze`, `systemd-cgls`, `systemd-cgtop`,
  `systemd-mount`, `systemd-umount`) to `/usr/lib/serial-openrc/real/bin`.
  `systemd-tmpfiles`, `systemd-sysusers`, `systemd-hwdb` and the like stay in
  `/usr/bin`: they work here and package scriptlets call them.
- Units named `*-systemd-*` are never turned into services, and the script of a
  unit that joins the skip list is removed at the next `serial-rc-sync`.
- `/run/systemd` exists because elogind keeps its seats and sessions there.
