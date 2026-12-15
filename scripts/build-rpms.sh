#!/bin/sh
# Build every package under packaging/ into out/repo (a dnf repository).
# Run on Fedora 45 with rpm-build, meson, gcc and createrepo_c installed.
set -eu
cd "$(dirname "$0")/.."
top=$(mktemp -d)
mkdir -p "$top/SOURCES" out/repo sources

# name version sha256 fallback-url
fetch() {
    f="sources/$1"
    if [ ! -f "$f" ]; then
        curl -fsSL -o "$f" "$2" || curl -fsSL -o "$f" "$3"
    fi
    echo "$4  $f" | sha256sum -c - >/dev/null || { echo "checksum mismatch: $f" >&2; exit 1; }
    cp "$f" "$top/SOURCES/"
}

fetch openrc-0.64.3.tar.gz \
    https://github.com/OpenRC/openrc/archive/refs/tags/0.64.3/openrc-0.64.3.tar.gz \
    https://distfiles.alpinelinux.org/distfiles/edge/openrc-0.64.3.tar.gz \
    bc956613454ef09b53d8080e6d1d2634d19276ab3c2195ef7fbcfda56e5b9f75

fetch elogind-255.27.tar.gz \
    https://github.com/elogind/elogind/archive/refs/tags/v255.27/elogind-255.27.tar.gz \
    https://distfiles.gentoo.org/distfiles/52/elogind-255.27.tar.gz \
    1ef0dffaad77e8d8ded047895fc5e60b7ab5cf7137d356cebd821cc5a0d566c9

# Build one package with: scripts/build-rpms.sh NAME
# shellcheck disable=SC2231  # the default has to stay a glob
for spec in packaging/${1:-*}/*.spec; do
    dir=$(dirname "$spec")
    find "$dir" -maxdepth 1 -type f ! -name '*.spec' -exec cp {} "$top/SOURCES/" \;
    if [ -x "$dir/mksource.sh" ]; then "$dir/mksource.sh" "$top/SOURCES"; fi
    dnf -q -y builddep "$spec" >/dev/null 2>&1 || :
    rpmbuild -bb --define "_topdir $top" "$spec"
done

find "$top/RPMS" -name '*.rpm' -exec cp {} out/repo/ \;
createrepo_c -q out/repo
rm -rf "$top"
ls -1 out/repo/*.rpm
