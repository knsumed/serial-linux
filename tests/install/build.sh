#!/bin/sh
# Run the installer backend against a disk image, in a privileged container.
# Needs docker only. The image, out/install/disk.img, boots in QEMU:
#
#   tests/install/build.sh [DESKTOP]          (default: kde)
#   tests/install/run.py --shots out/shots-install
#
# IMAGE is a Fedora image to run in (default the Fedora 45 base image).
# DOCKER_RUN_ARGS passes extra flags to docker run (proxy, network).
# DNF_OPTS passes extra options to the installer's dnf.
# FIRMWARE=efi installs for UEFI; GRAPHICS picks the driver set (default vm).
# The accounts are test accounts (lain:lain, root:root). Never ship this image.

set -eu
cd "$(dirname "$0")/../.."
desktop=${1:-kde}
out=out/install
mkdir -p "$out"
truncate -s 0 "$out/disk.img"
truncate -s "${DISK_SIZE:-24G}" "$out/disk.img"

opts=$(for o in ${DNF_OPTS:-}; do printf '"%s",' "$o"; done)
cat > "$out/answers.json" <<EOF
{
  "keyboard": "us", "language": "en_US.UTF-8", "timezone": "Europe/Paris",
  "disk": "@DISK@", "partitioning": "auto", "snapshots": "yes", "swap": "file",
  "hostname": "serial", "root_password": "root", "user": "lain", "user_password": "lain", "user_admin": "yes",
  "desktop": "$desktop", "graphics": "${GRAPHICS:-vm}", "browser": "none", "devtools": "no",
  "repo": "/src/out/repo", "releasever": "45", "firmware": "${FIRMWARE:-bios}", "console": "ttyS0", "dnf_opts": [${opts%,}]
}
EOF

# shellcheck disable=SC2086
docker run --rm --privileged ${DOCKER_RUN_ARGS:-} -v "$PWD:/src" "${IMAGE:-registry.fedoraproject.org/fedora:45}" sh -euc '
    dnf -y -q install btrfs-progs dosfstools util-linux python3 e2fsprogs >/dev/null
    disk=$(losetup -fP --show /src/out/install/disk.img)
    trap "losetup -d $disk" EXIT
    sed "s|@DISK@|$disk|" /src/out/install/answers.json > /tmp/answers.json
    /src/installer/serial-install-backend /tmp/answers.json
' > "$out/install.log" 2>&1 || { tail -40 "$out/install.log"; exit 1; }
tail -3 "$out/install.log"
ls -lh "$out/disk.img"
