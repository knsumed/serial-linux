#!/bin/sh
# Pack layer/ as the source tarball for the spec. $1 = rpmbuild SOURCES dir.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
version=$(sed -n 's/^Version:[[:space:]]*//p' "$here/serial-openrc-layer.spec")
tar -C "$here/../.." --transform "s,^layer,serial-openrc-layer-$version," \
    -czf "$1/serial-openrc-layer-$version.tar.gz" layer
