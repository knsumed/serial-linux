#!/bin/sh
# Pack branding/ as the source tarball for the spec. $1 = rpmbuild SOURCES dir.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
version=$(sed -n 's/^Version:[[:space:]]*//p' "$here/serial-branding.spec")
tar -C "$here/../.." --transform "s,^branding,serial-branding-$version," \
    -czf "$1/serial-branding-$version.tar.gz" branding
