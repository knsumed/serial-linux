#!/bin/sh
# Build out/grub/menu.iso: a bootable GRUB showing the Serial Linux theme.
# Run on Fedora with grub2-pc-modules, grub2-tools, grub2-tools-extra, xorriso, mtools.
# Boot it with: qemu-system-x86_64 -cdrom out/grub/menu.iso
set -eu
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
mkdir -p out/grub "$work/boot/grub/themes/serial" "$work/boot/grub/fonts"
cp branding/grub/serial/theme.txt "$work/boot/grub/themes/serial/"
cp branding/artwork/grub.png "$work/boot/grub/themes/serial/background.png"
cp /usr/share/grub/unicode.pf2 "$work/boot/grub/fonts/"
cat > "$work/boot/grub/grub.cfg" <<'CFG'
insmod all_video
insmod gfxterm
insmod png
loadfont /boot/grub/fonts/unicode.pf2
set gfxmode=1280x800,1024x768,auto
terminal_output gfxterm
set theme=/boot/grub/themes/serial/theme.txt
set timeout=30
menuentry "Serial Linux (Present Day)" { true }
menuentry "Serial Linux (Present Day), previous kernel" { true }
menuentry "Snapshots" { true }
menuentry "UEFI Firmware Settings" { true }
CFG
grub2-mkrescue -o out/grub/menu.iso "$work" >/dev/null 2>&1
ls -lh out/grub/menu.iso
