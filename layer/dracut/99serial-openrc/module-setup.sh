#!/usr/bin/bash
# dracut module: lets Fedora's systemd-based initramfs hand over to OpenRC.
#
# dracut copies /usr/bin/systemctl from the installed system, where it is the
# OpenRC shim. Inside the initramfs systemd really is PID 1 and needs its own
# systemctl, or the switch to the real root never happens. The hand-over is
# also told to start openrc-init, because systemd would otherwise prefer the
# systemd binary it finds on the root filesystem.

# shellcheck disable=SC2154  # initdir comes from dracut
real=/usr/lib/serial-openrc/real/systemctl

check() {
    [[ -x $real ]] || return 1
    return 0
}

depends() {
    echo systemd
}

install() {
    rm -f "${initdir}/usr/bin/systemctl"
    cp -f --preserve=mode "$real" "${initdir}/usr/bin/systemctl"
    mkdir -p "${initdir}/etc/systemd/system/initrd-switch-root.service.d"
    printf '%s\n' '[Service]' 'ExecStart=' \
        'ExecStart=systemctl --no-block switch-root /sysroot /usr/bin/openrc-init' \
        > "${initdir}/etc/systemd/system/initrd-switch-root.service.d/10-openrc.conf"
}
