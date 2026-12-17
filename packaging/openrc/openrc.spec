Name:           openrc
Version:        0.64.3
Release:        4%{?dist}
Summary:        Dependency-based init system

License:        BSD-2-Clause
URL:            https://github.com/OpenRC/openrc
Source0:        %{url}/archive/refs/tags/%{version}/%{name}-%{version}.tar.gz
# openrc-init creates /run/openrc/init.ctl before /run/openrc exists, so
# openrc-shutdown (reboot, poweroff) never reaches it. Not yet sent upstream.
Patch0:         openrc-init-fifo-after-sysinit.patch
# notify=socket:ready binds a socket that is never removed, so a service
# using it starts once and then fails with "Address already in use".
Patch1:         openrc-notify-socket-stale.patch
# pam_openrc printed "Caching service dependencies" and every user service
# start on the login terminal. The "quiet" option keeps those to the log.
Patch2:         openrc-pam-quiet.patch

BuildRequires:  gcc
BuildRequires:  meson
BuildRequires:  pam-devel
BuildRequires:  libcap-devel
BuildRequires:  audit-libs-devel
BuildRequires:  libxcrypt-devel

# agetty, mount, fsck, swapon, hwclock, logger
Requires:       util-linux
# sysctl, pkill
Requires:       procps-ng
# modprobe
Requires:       kmod

# OpenRC owns /etc/init.d as a real directory; chkconfig ships it as a symlink.
Conflicts:      chkconfig
Conflicts:      initscripts

%description
OpenRC is a dependency-based init system. This build installs openrc-init
and openrc-shutdown next to systemd without replacing /usr/bin/init: the
serial-openrc-layer package is what switches the machine over.

%package devel
Summary:        Development files for OpenRC
Requires:       %{name}%{?_isa} = %{version}-%{release}

%description devel
Headers and pkg-config files for librc and libeinfo.

%prep
%autosetup -p1

%build
%meson \
    -Dbranding='"Serial Linux"' \
    -Dpam=true \
    -Dpam_libdir=%{_libdir}/security \
    -Daudit=enabled \
    -Duucp_group=lock \
    -Dselinux=disabled \
    -Dsysvinit=false \
    -Dnewnet=false \
    -Dpkgconfig=true \
    -Dbash-completions=true \
    -Dzsh-completions=false
%meson_build

%install
%meson_install
# Kept for local admin scripts; ship the directories empty.
mkdir -p %{buildroot}%{_sysconfdir}/local.d

%check
# The upstream test suite needs an installed tree and a real /proc; it is run
# by the container boot test in this repository instead.

%files
%license LICENSE
%doc README.md NEWS.md user-guide.md service-script-guide.md supervise-daemon-guide.md
%config(noreplace) %{_sysconfdir}/rc.conf
%dir %{_sysconfdir}/conf.d
%config(noreplace) %{_sysconfdir}/conf.d/*
%dir %{_sysconfdir}/init.d
%{_sysconfdir}/init.d/*
%dir %{_sysconfdir}/local.d
%{_sysconfdir}/local.d/*
%dir %{_sysconfdir}/runlevels
%config(noreplace) %{_sysconfdir}/runlevels/*
%dir %{_sysconfdir}/sysctl.d
%config(noreplace) %{_sysconfdir}/sysctl.d/README
%config(noreplace) %{_sysconfdir}/pam.d/start-stop-daemon
%config(noreplace) %{_sysconfdir}/pam.d/supervise-daemon
%{_bindir}/*
%{_libdir}/libeinfo.so.*
%{_libdir}/librc.so.*
%{_libdir}/security/pam_openrc.so
%{_libexecdir}/rc
%{_datadir}/openrc
%{_datadir}/bash-completion/completions/*
%{_mandir}/man8/*

%files devel
%{_includedir}/einfo.h
%{_includedir}/rc.h
%{_libdir}/libeinfo.so
%{_libdir}/librc.so
%{_libdir}/pkgconfig/*.pc
%{_mandir}/man3/*

%changelog
* Thu Dec 17 2026 Serial Linux <noreply@serial-linux.invalid> - 0.64.3-4
- pam_openrc: "quiet" option hides service start messages at login

* Tue Dec 15 2026 Serial Linux <noreply@serial-linux.invalid> - 0.64.3-3
- Remove the stale readiness socket so notify services can start again

* Tue Dec 15 2026 Serial Linux <noreply@serial-linux.invalid> - 0.64.3-2
- Create the init control fifo after sysinit so openrc-shutdown works
- Use Fedora's lock group for /run/lock

* Tue Dec 15 2026 Serial Linux <noreply@serial-linux.invalid> - 0.64.3-1
- Initial package for Serial Linux (Fedora 45)
