#!/bin/sh
# Build out/iso/serial-linux-VERSION-x86_64.iso: a live medium that boots to
# the installer on the console (BIOS and UEFI, no Secure Boot).
# Needs docker only, and the packages in out/repo (scripts/build-rpms.sh).
#
#   iso/build.sh [VERSION]
#
# DOCKER_BUILD_ARGS / DOCKER_RUN_ARGS pass extra flags to docker (proxy).
# BUILDER is a Fedora image to assemble the ISO in. DNF_OPTS goes to dnf.

set -eu
cd "$(dirname "$0")/.."
version=${1:-0.1-alpha}
label=SERIAL_LIVE
out=out/iso
img=serial-iso:rootfs
mkdir -p "$out/repo"

# Only the newest build of each package goes on the medium.
find "$out/repo" -mindepth 1 -delete
for name in $(ls out/repo/*.rpm | sed 's|.*/||; s/-[^-]*-[^-]*\.rpm$//' | sort -u); do
    case $name in *-debuginfo|*-debugsource|*-devel) continue ;; esac
    cp "$(ls -v out/repo/"$name"-[0-9]*.rpm | tail -1)" "$out/repo/"
done

# shellcheck disable=SC2086
docker run --rm ${DOCKER_RUN_ARGS:-} -v "$PWD/$out/repo:/repo" "${BUILDER:-registry.fedoraproject.org/fedora:45}" \
    sh -ec 'dnf -y -q install createrepo_c >/dev/null; createrepo_c -q /repo'

# shellcheck disable=SC2086
docker build ${DOCKER_BUILD_ARGS:-} --build-arg DNF_OPTS="${DNF_OPTS:-}" -f iso/Dockerfile -t "$img" . \
    > "$out/docker-build.log" 2>&1 || { tail -30 "$out/docker-build.log"; exit 1; }

id=$(docker create "$img")
# shellcheck disable=SC2086
docker export "$id" | docker run --rm -i ${DOCKER_RUN_ARGS:-} -v "$PWD:/src" -e VERSION="$version" -e LABEL="$label" \
    "${BUILDER:-registry.fedoraproject.org/fedora:45}" sh -euc '
    dnf -y -q install squashfs-tools xorriso mtools grub2-tools grub2-tools-extra grub2-pc-modules \
        grub2-efi-x64-modules >/dev/null
    mkdir -p /work/root /work/iso/LiveOS /work/iso/boot/grub/themes/serial /work/iso/boot/grub/fonts
    tar -x --exclude=.dockerenv -C /work/root
    cd /work/root
    printf "127.0.0.1 localhost serial-live\n::1 localhost serial-live\n" > etc/hosts
    echo serial-live > etc/hostname
    mv boot/vmlinuz-live /work/iso/boot/vmlinuz
    mv boot/initramfs-live.img /work/iso/boot/initramfs.img
    mksquashfs /work/root /work/iso/LiveOS/squashfs.img -comp xz -Xbcj x86 -b 1M -noappend -quiet -no-progress

    cp /src/branding/grub/serial/theme.txt /work/iso/boot/grub/themes/serial/
    cp /src/branding/artwork/grub.png /work/iso/boot/grub/themes/serial/background.png
    cp /usr/share/grub/unicode.pf2 /work/iso/boot/grub/fonts/
    args="root=live:CDLABEL=$LABEL rd.live.image rd.live.overlay.overlayfs=1"
    cat > /work/iso/boot/grub/grub.cfg <<CFG
insmod all_video
insmod gfxterm
insmod png
loadfont /boot/grub/fonts/unicode.pf2
set gfxmode=1280x800,1024x768,auto
terminal_output gfxterm
set theme=/boot/grub/themes/serial/theme.txt
set timeout=10
search --no-floppy --set=root --label $LABEL
menuentry "Install Serial Linux $VERSION" {
    linux /boot/vmlinuz $args quiet
    initrd /boot/initramfs.img
}
menuentry "Install Serial Linux $VERSION (show boot messages, serial console)" {
    linux /boot/vmlinuz $args console=tty0 console=ttyS0,115200
    initrd /boot/initramfs.img
}
CFG
    grub2-mkrescue -o "/src/out/iso/serial-linux-$VERSION-x86_64.iso" /work/iso -- -volid "$LABEL" >/dev/null 2>&1
    cd /src/out/iso && sha256sum "serial-linux-$VERSION-x86_64.iso" > "serial-linux-$VERSION-x86_64.iso.sha256"
'
docker rm "$id" >/dev/null
ls -lh "$out"/*.iso
cat "$out"/*.sha256
