Name:           elogind
Version:        255.27
Release:        2%{?dist}
Summary:        The systemd login manager, standalone

License:        LGPL-2.1-or-later AND GPL-2.0-or-later
URL:            https://github.com/elogind/elogind
Source0:        %{url}/archive/refs/tags/v%{version}/%{name}-%{version}.tar.gz
Source1:        elogind.init

BuildRequires:  gcc
BuildRequires:  meson
BuildRequires:  gperf
BuildRequires:  gettext
BuildRequires:  m4
BuildRequires:  python3-jinja2
BuildRequires:  libcap-devel
BuildRequires:  libmount-devel
BuildRequires:  libacl-devel
BuildRequires:  audit-libs-devel
BuildRequires:  pam-devel
BuildRequires:  libxcrypt-devel
BuildRequires:  systemd-devel
BuildRequires:  polkit-devel
BuildRequires:  dbus-devel

Requires:       openrc
Requires:       dbus-daemon
# The D-Bus policy, polkit actions and udev seat rules for login1 are the
# ones systemd ships; elogind's own copies would conflict file for file.
Requires:       systemd
Requires:       systemd-udev

%description
elogind is systemd-logind extracted to run on its own. It gives display
managers and desktops the org.freedesktop.login1 service they expect on a
machine that boots with OpenRC.

It installs next to systemd: its client tools live in %{_libexecdir}/elogind-tools
and the files it shares with systemd-logind are left to the systemd package.

%package devel
Summary:        Development files for elogind
Requires:       %{name}%{?_isa} = %{version}-%{release}

%description devel
Headers and pkg-config file for libelogind.

%prep
%autosetup -p1

# Newer kernel headers list some errno values twice; elogind turns the
# resulting warning into an error.
%global _distro_extra_cflags -Wno-error=override-init

%build
%meson \
    -Dmode=release \
    -Dcgroup-controller=openrc \
    -Ddefault-hierarchy=unified \
    -Ddefault-kill-user-processes=false \
    -Dpamlibdir=%{_libdir}/security \
    -Dpamconfdir=%{_sysconfdir}/pam.d \
    -Dudevrulesdir=%{_prefix}/lib/udev/rules.d \
    -Dhalt-path=%{_bindir}/halt \
    -Dpoweroff-path=%{_bindir}/poweroff \
    -Dreboot-path=%{_bindir}/reboot \
    -Dpam=enabled \
    -Dpolkit=enabled \
    -Dacl=enabled \
    -Daudit=enabled \
    -Dselinux=disabled \
    -Dsmack=false \
    -Dxenctrl=disabled \
    -Dutmp=true \
    -Dman=disabled \
    -Dhtml=disabled \
    -Dtests=false
%meson_build

%install
%meson_install
install -D -m 755 %{SOURCE1} %{buildroot}%{_sysconfdir}/init.d/elogind

# Client tools that systemd also ships go to a private directory.
mkdir -p %{buildroot}%{_libexecdir}/elogind-tools
for t in loginctl busctl; do
    if [ -e %{buildroot}%{_bindir}/$t ]; then mv %{buildroot}%{_bindir}/$t %{buildroot}%{_libexecdir}/elogind-tools/; fi
done

# Shared with systemd-logind and already provided by the systemd packages.
rm -f  %{buildroot}%{_datadir}/dbus-1/system.d/org.freedesktop.login1.conf
rm -f  %{buildroot}%{_datadir}/dbus-1/system-services/org.freedesktop.login1.service
rm -f  %{buildroot}%{_datadir}/dbus-1/interfaces/org.freedesktop.login1.*.xml
rm -f  %{buildroot}%{_datadir}/polkit-1/actions/org.freedesktop.login1.policy
rm -rf %{buildroot}%{_prefix}/lib/udev/rules.d
rm -rf %{buildroot}%{_datadir}/bash-completion %{buildroot}%{_datadir}/zsh
rm -rf %{buildroot}%{_datadir}/factory %{buildroot}%{_docdir}/elogind

%find_lang %{name}

%post
if [ "$1" -eq 1 ]; then
    rc-update -q add elogind boot >/dev/null 2>&1 || :
fi

%preun
if [ "$1" -eq 0 ]; then
    rc-update -q -a del elogind >/dev/null 2>&1 || :
fi

%files -f %{name}.lang
%license LICENSE.GPL2 LICENSE.LGPL2.1
%doc README.md
%dir %{_sysconfdir}/elogind
%config(noreplace) %{_sysconfdir}/elogind/*.conf
%dir %{_sysconfdir}/elogind/logind.conf.d
%dir %{_sysconfdir}/elogind/sleep.conf.d
%config(noreplace) %{_sysconfdir}/elogind/*.conf.d/*.conf
%{_sysconfdir}/init.d/elogind
%{_bindir}/elogind-inhibit
%{_libexecdir}/elogind*
%{_libexecdir}/system-shutdown
%{_libexecdir}/system-sleep
%dir %{_sharedstatedir}/elogind
%{_libdir}/libelogind.so.*
%{_libdir}/elogind
%{_libdir}/security/pam_elogind.so

%files devel
%{_includedir}/elogind
%{_libdir}/libelogind.so
%{_libdir}/pkgconfig/libelogind.pc

%changelog
* Thu Dec 17 2026 Serial Linux <noreply@serial-linux.invalid> - 255.27-2
- Log to /var/log/rc/elogind.log; stop respawning after five crashes a minute

* Tue Dec 15 2026 Serial Linux <noreply@serial-linux.invalid> - 255.27-1
- Initial package for Serial Linux (Fedora 45)
