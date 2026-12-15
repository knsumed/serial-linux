# Serial Linux

A Fedora-based distribution themed after *Serial Experiments Lain*, booting
with **OpenRC** instead of systemd. Codename for 1.0: **Present Day**.

Status: early work in progress. There is no installable image yet. What
exists today: Fedora 45 booting with OpenRC in a virtual machine up to a
graphical login (SDDM) and an i3 session, and the theme.

| Boot menu | Login | Session |
|---|---|---|
| ![GRUB](docs/screenshots/06-grub.png) | ![SDDM](docs/screenshots/07-sddm.png) | ![i3](docs/screenshots/08-session.png) |

KDE Plasma, the main desktop, with the Serial Linux colours and wallpaper
(`serial-branding-kde`), under OpenRC in the VM:

![KDE Plasma](docs/screenshots/15-kde-serial-theme.png)

## What is here

| Path | What |
|---|---|
| `packaging/openrc/` | RPM of OpenRC 0.64.3 for Fedora 45, with two fixes |
| `packaging/serial-openrc-layer/` | RPM of the compatibility layer |
| `packaging/elogind/` | RPM of elogind 255.27 (sessions and seats without systemd) |
| `packaging/serial-branding/` | RPMs of the theme: console, fastfetch, SDDM, GRUB, wallpaper |
| `layer/` | the layer itself: tools, native services, quirks, dracut module |
| `branding/` | palette, logos, artwork, SDDM and GRUB themes |
| `installer/` | the installer: the menu (`serial-install`) and the part that writes to the disk (`serial-install-backend`) |
| `desktops/` | the desktops and window managers the installer offers |
| `website/` | the website: three static pages |
| `tests/` | translator tests, container boot test, VM boot test, GRUB menu test |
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
    tests/vm/build.sh elogind sddm sddm-x11 xorg-x11-server-Xorg i3 xterm feh serial-branding-sddm
    tests/vm/run.py --graphical # boots that image in QEMU: console login, SDDM, i3
    tests/installer/run.sh      # drives the installer menu through a dry run (needs tmux)
    tests/install/build.sh i3   # installs onto a disk image with the installer backend (needs docker)
    tests/vm/run.py --graphical --disk out/install/disk.img   # boots that disk through GRUB
    tests/grub/build.sh && tests/grub/shot.py grub.png   # GRUB menu with the theme

## License

GPL-3.0-or-later for the code in this repository. OpenRC is BSD-2-Clause,
elogind is LGPL-2.1-or-later.

The pictures in `branding/artwork/` are **not** covered by that licence.
They show a character from *Serial Experiments Lain* and belong to their
rights holders; see `branding/artwork/README.md` before redistributing.
