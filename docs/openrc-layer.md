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

## Known limits

- **Sandboxing is lost.** `ProtectSystem=`, `PrivateTmp=`,
  `CapabilityBoundingSet=` and the like have no OpenRC equivalent. Each
  generated script lists what was dropped. Services run with fewer
  restrictions than on stock Fedora.
- **No timers, sockets or path units.** A socket-activated service is run
  permanently instead when its preset enables the socket. Timers
  (`fstrim.timer`, `dnf-makecache.timer`, `logrotate.timer`) do not fire
  yet; they need a cron bridge.
- **No user services** (`systemctl --user`). PipeWire and desktop session
  services need another way to start.
- **No logind.** Fedora does not package elogind. Desktops that need a
  session manager will not work until it is packaged; sway and Hyprland can
  use seatd.
- **No journal.** `journalctl` has nothing to show. Logs go to
  `/var/log/rc/` and to a syslog daemon if one is installed.
- **SELinux.** OpenRC is built without SELinux support and Fedora's policy
  has no rules for it. Expect to need permissive mode on a real install.
- **Offline updates** (`dnf system-upgrade`, `dnf offline`) rely on
  `system-update.target` and are disabled.
- `hostnamectl`, `timedatectl` and `localectl` need systemd services and do
  not work.

## Tested so far

Only in a Fedora 45 container, x86_64 (`tests/boot/run.sh`). Not yet tested:
a real kernel boot (initramfs handover, udev, virtual consoles, fsck), any
desktop, and aarch64.

## OpenRC patches

Two bugs in OpenRC 0.64.3 showed up in testing and are patched in the RPM:

- `openrc-init` created its control fifo before `/run/openrc` existed, so
  `openrc-shutdown` could never reach it and reboot/poweroff did nothing.
- `notify=socket:ready` left its socket behind, so a service using it could
  be started only once.

Neither has been reported upstream yet.
