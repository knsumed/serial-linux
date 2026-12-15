#!/bin/sh
# Build out/vm/{disk.img,vmlinuz,initramfs.img} for tests/vm/run.py.
# Needs docker only.
#
#   tests/vm/build.sh [EXTRA_PACKAGE ...]
#
# DOCKER_BUILD_ARGS passes extra flags to docker build (proxy, base image).
# DISK_SIZE sets the size of the disk image (default 8G).
# DNF_OPTS passes extra options to the dnf that installs our packages.

set -eu
cd "$(dirname "$0")/../.."
out=out/vm
img=serial-vm:test
mkdir -p "$out"

# shellcheck disable=SC2086
docker build ${DOCKER_BUILD_ARGS:-} --build-arg EXTRA_PACKAGES="$*" --build-arg DNF_OPTS="${DNF_OPTS:-}" -f tests/vm/Dockerfile -t "$img" . >"$out/docker-build.log" 2>&1 || { tail -30 "$out/docker-build.log"; exit 1; }

# Unpack and pack inside a container, so the host needs neither mke2fs nor
# root-owned scratch space, and file ownership survives.
id=$(docker create "$img")
docker export "$id" | docker run --rm -i -v "$PWD/$out:/out" "$img" sh -ec '
    mkdir /tmp/root
    tar -x -C /tmp/root
    cd /tmp/root
    # docker bind-mounts these, so the export has them empty
    echo serial > etc/hostname
    printf "127.0.0.1 localhost serial\n::1 localhost serial\n" > etc/hosts
    rm -f .dockerenv
    mv boot/vmlinuz-test /out/vmlinuz
    mv boot/initramfs-test.img /out/initramfs.img
    chmod 644 /out/initramfs.img
    rm -f /out/disk.img
    mke2fs -q -t ext4 -L serial-root -d /tmp/root /out/disk.img '"${DISK_SIZE:-8G}"'
'
docker rm "$id" >/dev/null
ls -lh "$out"
