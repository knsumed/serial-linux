Name:           serial-openrc-layer
Version:        0.5.3
Release:        1%{?dist}
Summary:        Makes a Fedora system boot and manage services with OpenRC

License:        GPL-3.0-or-later
URL:            https://github.com/knsumed/serial-linux
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch

Requires:       openrc >= 0.64.3-4
Requires:       util-linux
# OpenRC's hostname service calls it
Requires:       hostname
Requires:       diffutils
Requires:       /usr/bin/awk
Requires:       /usr/bin/systemd-tmpfiles
Requires:       dbus-daemon
Requires:       authselect
Recommends:     systemd-udev

%description
Fedora packages ship systemd units and call systemctl from their scriptlets.
This package lets them work on a machine whose init is OpenRC:

- serial-unit2rc translates systemd service units into OpenRC scripts, and
  serial-rc-sync runs it for every unit a package installs or removes
- a systemctl replacement forwards to rc-service and rc-update, honours
  Fedora's presets, and answers as reboot, poweroff, halt and shutdown
- native OpenRC services for D-Bus, udev, tmpfiles and the machine id
- /usr/bin/init is pointed at openrc-init
- lain, a single command for packages and services

The systemd package may stay installed for its libraries and tools. It is
simply never started.

%prep
%autosetup

%install
install -d %{buildroot}%{_bindir} %{buildroot}%{_libexecdir}/serial-openrc \
    %{buildroot}%{_prefix}/lib/serial-openrc/real %{buildroot}%{_sysconfdir}/init.d \
    %{buildroot}%{_sysconfdir}/serial-openrc
install -m 755 bin/serial-unit2rc bin/serial-rc-sync bin/serial-openrc-divert bin/serial-openrc-pam bin/lain %{buildroot}%{_bindir}/
install -m 755 bin/systemctl %{buildroot}%{_libexecdir}/serial-openrc/systemctl
install -m 755 libexec/sddm-fallback %{buildroot}%{_libexecdir}/serial-openrc/sddm-fallback
# udevadm is the udev daemon when called under a name ending in "udevd"
ln -s %{_bindir}/udevadm %{buildroot}%{_libexecdir}/serial-openrc/udevd
install -m 755 init.d/* %{buildroot}%{_sysconfdir}/init.d/
install -m 644 share/unit2rc.skip %{buildroot}%{_prefix}/lib/serial-openrc/
install -d %{buildroot}%{_prefix}/lib/serial-openrc/native
install -m 755 native/* %{buildroot}%{_prefix}/lib/serial-openrc/native/
cp -a quirks %{buildroot}%{_prefix}/lib/serial-openrc/
# per-user services, and their default runlevel for accounts created later
install -d %{buildroot}%{_sysconfdir}/user/init.d %{buildroot}%{_sysconfdir}/pam.d \
    %{buildroot}%{_sysconfdir}/skel/.config/rc/runlevels/default
install -m 755 user/init.d/* %{buildroot}%{_sysconfdir}/user/init.d/
install -m 644 pam/openrc-user %{buildroot}%{_sysconfdir}/pam.d/openrc-user
for s in pipewire wireplumber pipewire-pulse; do
    ln -s %{_sysconfdir}/user/init.d/$s %{buildroot}%{_sysconfdir}/skel/.config/rc/runlevels/default/$s
done
install -d %{buildroot}%{_sysconfdir}/dnf/libdnf5.conf.d
install -m 644 dnf/50-serial-openrc.conf %{buildroot}%{_sysconfdir}/dnf/libdnf5.conf.d/
# systemd starts hostnamed, localed and timedated on demand; Fedora's D-Bus
# files say Exec=/bin/false. These, in the directory dbus-daemon reads
# first, start them directly (System Settings: hostname, region, time).
install -d %{buildroot}%{_prefix}/local/share/dbus-1/system-services
install -m 644 dbus-services/*.service %{buildroot}%{_prefix}/local/share/dbus-1/system-services/
install -d %{buildroot}%{_prefix}/lib/dracut/modules.d
cp -a dracut/99serial-openrc %{buildroot}%{_prefix}/lib/dracut/modules.d/

%post
%{_bindir}/serial-openrc-divert apply || :
%{_bindir}/serial-openrc-pam apply || :
if [ "$1" -eq 1 ]; then
    for s in tmpfiles-dev udev udev-trigger udev-settle; do rc-update -q add $s sysinit || :; done
    for s in machine-id tmpfiles-setup; do rc-update -q add $s boot || :; done
    rc-update -q add dbus default || :
    # netmount needs a service providing "net" and fails the boot report
    # without one. Whoever sets up network filesystems adds it back.
    rc-update -q del netmount default || :
    for t in 1 2 3 4 5 6; do
        ln -sf agetty %{_sysconfdir}/init.d/agetty.tty$t
        rc-update -q add agetty.tty$t default || :
    done
fi >/dev/null 2>&1
# Translate what is already installed and carry over what was enabled.
%{_bindir}/serial-rc-sync --adopt >/dev/null 2>&1 || :

%posttrans
# An initramfs built before this package was installed cannot hand over to
# OpenRC (see the dracut module). Rebuild the ones that exist.
if [ -x %{_bindir}/dracut ] && ls /boot/initramfs-*.img >/dev/null 2>&1 && \
   ! lsinitrd -f etc/systemd/system/initrd-switch-root.service.d/10-openrc.conf \
       "$(ls /boot/initramfs-*.img | head -1)" 2>/dev/null | grep -q openrc; then
    dracut -f --regenerate-all >/dev/null 2>&1 || :
fi

%preun
if [ "$1" -eq 0 ]; then
    %{_bindir}/serial-openrc-divert restore || :
    %{_bindir}/serial-openrc-pam restore || :
fi

# systemd puts its own systemctl and init back on every install or update.
%triggerin -- systemd, systemd-pam, elogind
%{_bindir}/serial-openrc-divert apply || :

%triggerpostun -- systemd, systemd-pam
%{_bindir}/serial-openrc-divert apply || :

# Any package that adds, changes or removes a unit.
%transfiletriggerin -- /usr/lib/systemd/system /etc/systemd/system
%{_bindir}/serial-rc-sync >/dev/null 2>&1 || :

%transfiletriggerpostun -- /usr/lib/systemd/system /etc/systemd/system
%{_bindir}/serial-rc-sync >/dev/null 2>&1 || :

%files
%{_bindir}/serial-unit2rc
%{_bindir}/serial-rc-sync
%{_bindir}/serial-openrc-divert
%{_bindir}/serial-openrc-pam
%{_bindir}/lain
%{_libexecdir}/serial-openrc
%{_prefix}/lib/serial-openrc
%dir %{_sysconfdir}/serial-openrc
%{_sysconfdir}/user
%config(noreplace) %{_sysconfdir}/pam.d/openrc-user
%{_sysconfdir}/skel/.config/rc
%{_prefix}/lib/dracut/modules.d/99serial-openrc
%config(noreplace) %{_sysconfdir}/dnf/libdnf5.conf.d/50-serial-openrc.conf
%{_sysconfdir}/init.d/dbus
%{_sysconfdir}/init.d/machine-id
%{_sysconfdir}/init.d/udev
%{_sysconfdir}/init.d/udev-trigger
%{_sysconfdir}/init.d/udev-settle
%{_sysconfdir}/init.d/tmpfiles-dev
%{_sysconfdir}/init.d/tmpfiles-setup
%{_prefix}/local/share/dbus-1/system-services/org.freedesktop.*.service

%changelog
* Thu Dec 17 2026 Serial Linux <noreply@serial-linux.invalid> - 0.5.3-1
- Translated services that run as their own user (sssd-kcm) get a log file
  they can write; they failed with "Permission denied" before
- dnf keeps out systemd-resolved and systemd-networkd, which need systemd
- hostnamed, localed and timedated start on D-Bus demand: System Settings
  can set the hostname, keyboard, locale and time zone again
- sddm waits for the real graphics driver instead of starting on the
  firmware framebuffer, which goes black when the driver takes over
- If no login screen or session is up two minutes after sddm started,
  tty1 gets a text login with a note on where the logs are
- Login no longer prints "Caching service dependencies" and the user
  service starts (pam_openrc quiet, needs openrc 0.64.3-4)

* Tue Dec 15 2026 Serial Linux <noreply@serial-linux.invalid> - 0.5.2-1
- udev runs under the name "udevd", no systemd in the process list
- Tools that need systemd as PID 1 (systemd-run, -analyze, -cgls, -cgtop,
  -mount, -umount) are moved out of PATH
- Scripts of units that join the skip list are removed; *-systemd-* is skipped

* Tue Dec 15 2026 Serial Linux <noreply@serial-linux.invalid> - 0.5.1-1
- Do not wait for the network during boot (NetworkManager-wait-online)

* Tue Dec 15 2026 Serial Linux <noreply@serial-linux.invalid> - 0.5.0-1
- Native OpenRC scripts for the main daemons (network, login screen,
  Bluetooth, printing, polkit, disks, firewall, ssh, clock), preferred over
  translated units
- Skip services that only work with the systemd journal or cgroups

* Tue Dec 15 2026 Serial Linux <noreply@serial-linux.invalid> - 0.4.2-1
- Requires diffutils (serial-rc-sync uses cmp)
- systemctl --root on a tree without this layer uses the real systemctl
  (dracut building an initramfs)

* Tue Dec 15 2026 Serial Linux <noreply@serial-linux.invalid> - 0.4.1-1
- Do not start D-Bus activated services (dbus-*.service aliases) at boot

* Tue Dec 15 2026 Serial Linux <noreply@serial-linux.invalid> - 0.4.0-1
- Per-user OpenRC services started at login (pam_openrc), with PipeWire,
  WirePlumber and pipewire-pulse enabled for new accounts

* Tue Dec 15 2026 Serial Linux <noreply@serial-linux.invalid> - 0.3.0-1
- dracut module: the initramfs keeps the real systemctl and hands over to openrc-init

* Tue Dec 15 2026 Serial Linux <noreply@serial-linux.invalid> - 0.2.0-1
- Route pam_systemd.so to elogind when it is installed
- Make sddm ask for the bus and the login manager

* Tue Dec 15 2026 Serial Linux <noreply@serial-linux.invalid> - 0.1.0-1
- Initial package
