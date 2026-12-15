# Serial Linux

A Fedora-based distribution themed after *Serial Experiments Lain*, booting
with **OpenRC** instead of systemd. Codename for 1.0: **Present Day**.

Status: early work in progress. There is no installable image yet. What
exists today is the OpenRC layer, tested in a Fedora 45 container.

![Fedora 45 running under OpenRC](docs/screenshots/05-openrc-running.png)

## What is here

| Path | What |
|---|---|
| `packaging/openrc/` | RPM of OpenRC 0.64.3 for Fedora 45, with two fixes |
| `packaging/serial-openrc-layer/` | RPM of the compatibility layer |
| `layer/` | the layer itself: tools, native services, quirks |
| `branding/fastfetch/` | fastfetch logos and configs |
| `tests/` | translator tests and the container boot test |
| `docs/` | notes and screenshots of each step |

## How the OpenRC layer works

Fedora packages ship systemd units and call `systemctl` in their scriptlets.
The layer makes both work when OpenRC is PID 1. Details and limits are in
[docs/openrc-layer.md](docs/openrc-layer.md).

- `serial-unit2rc` translates a systemd service unit into an OpenRC script.
- `serial-rc-sync` runs it for every unit; an RPM file trigger calls it
  whenever a package adds or removes one.
- `systemctl` is replaced by a script that talks to `rc-service` and
  `rc-update`, applies Fedora's presets, and also answers as `reboot`,
  `poweroff`, `halt` and `shutdown`.
- D-Bus, udev, tmpfiles and the machine id have native OpenRC services.
- `lain` wraps dnf and the service commands: `lain install`, `lain update`,
  `lain start sshd`, `lain services`, `lain fetch`.

## Build and test

On Fedora 45 with `rpm-build meson gcc pam-devel libcap-devel audit-libs-devel
libxcrypt-devel createrepo_c`:

    scripts/build-rpms.sh       # RPMs and a dnf repo in out/repo
    tests/run-unit2rc.sh        # translator tests
    tests/boot/run.sh           # boots a container with openrc-init (needs docker)

## License

GPL-3.0-or-later for the code in this repository. OpenRC is BSD-2-Clause.
