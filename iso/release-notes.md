First test image of Serial Linux: Fedora 45 with OpenRC instead of systemd.

**This is an alpha for virtual machines.** It has only been run in QEMU, never on a real computer. Do not install it on a disk whose contents you want to keep: the installer erases the whole disk you select.

What the image does: it boots (BIOS or UEFI, Secure Boot off) to a console installer, which partitions the disk (btrfs), installs the system with dnf over the network, and installs GRUB. KDE Plasma is the default desktop.

Checked in QEMU:
- this ISO boots to the installer;
- the installer's backend, run outside the ISO, produces a KDE system that boots from GRUB to the desktop under OpenRC, with sound and every service started.

Not checked:
- an installation started from this ISO, from start to finish;
- UEFI boot of the ISO and of the installed system;
- real hardware, Wi-Fi, suspend;
- the Flatpak browser choice and manual partitioning (manual is refused).

Known gaps: scheduled jobs (systemd timers) do not run, `journalctl` is empty, and the Serial Linux packages have no online repository yet, so they are not updated by `dnf upgrade`.

SHA-256: `@SHA256@`
