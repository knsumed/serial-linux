Name:           serial-branding
Version:        0.2.0
Release:        1%{?dist}
Summary:        Serial Linux colours, logos and login banner

License:        GPL-3.0-or-later
URL:            https://github.com/knsumed/serial-linux
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch

Requires:       openrc
Recommends:     fastfetch

%description
The Serial Linux look: the 16-colour console palette, the banner shown above
the console login prompt, and the fastfetch logos and configuration.

%package sddm
Summary:        Serial Linux login screen for SDDM
Requires:       %{name} = %{version}-%{release}
Requires:       sddm

%description sddm
The Serial Linux theme for the SDDM display manager, and the configuration
that selects it.

%package grub
Summary:        Serial Linux boot menu theme for GRUB
Requires:       %{name} = %{version}-%{release}

%description grub
The Serial Linux theme for the GRUB boot menu. Select it with
GRUB_THEME=%{_datadir}/grub/themes/serial/theme.txt in /etc/default/grub.

%prep
%autosetup

%install
install -d %{buildroot}%{_datadir}/serial-linux/fastfetch %{buildroot}%{_sysconfdir}/xdg/fastfetch \
    %{buildroot}%{_sysconfdir}/init.d
install -m 644 fastfetch/logo.txt fastfetch/logo-small.txt %{buildroot}%{_datadir}/serial-linux/fastfetch/
install -m 644 fastfetch/config.jsonc fastfetch/small.jsonc %{buildroot}%{_sysconfdir}/xdg/fastfetch/
install -m 644 console/issue %{buildroot}%{_datadir}/serial-linux/issue
install -m 755 console/vt-palette %{buildroot}%{_sysconfdir}/init.d/vt-palette

install -d %{buildroot}%{_datadir}/backgrounds/serial-linux
install -m 644 artwork/wallpaper.png artwork/login.png artwork/grub.png %{buildroot}%{_datadir}/backgrounds/serial-linux/

install -d %{buildroot}%{_datadir}/sddm/themes/serial %{buildroot}%{_sysconfdir}/sddm.conf.d
install -m 644 sddm/serial/Main.qml sddm/serial/metadata.desktop sddm/serial/theme.conf %{buildroot}%{_datadir}/sddm/themes/serial/
ln -s ../../../backgrounds/serial-linux/login.png %{buildroot}%{_datadir}/sddm/themes/serial/background.png
install -m 644 sddm/10-serial-theme.conf %{buildroot}%{_sysconfdir}/sddm.conf.d/

install -d %{buildroot}%{_datadir}/grub/themes/serial
install -m 644 grub/serial/theme.txt %{buildroot}%{_datadir}/grub/themes/serial/
# GRUB cannot follow symlinks into another directory at boot: real copy.
install -m 644 artwork/grub.png %{buildroot}%{_datadir}/grub/themes/serial/background.png

%post
if [ "$1" -eq 1 ]; then
    rc-update -q add vt-palette boot >/dev/null 2>&1 || :
    # Show our banner instead of /etc/issue on the virtual consoles.
    if ! grep -q '^agetty_options=' %{_sysconfdir}/conf.d/agetty 2>/dev/null; then
        echo 'agetty_options="--issue-file %{_datadir}/serial-linux/issue"' >> %{_sysconfdir}/conf.d/agetty
    fi
fi

%preun
if [ "$1" -eq 0 ]; then
    rc-update -q -a del vt-palette >/dev/null 2>&1 || :
    sed -i '\|^agetty_options="--issue-file %{_datadir}/serial-linux/issue"$|d' %{_sysconfdir}/conf.d/agetty 2>/dev/null || :
fi

%files
%doc palette.md artwork/README.md
%{_datadir}/serial-linux
%{_datadir}/backgrounds/serial-linux
%config(noreplace) %{_sysconfdir}/xdg/fastfetch/config.jsonc
%config(noreplace) %{_sysconfdir}/xdg/fastfetch/small.jsonc
%{_sysconfdir}/init.d/vt-palette

%files sddm
%{_datadir}/sddm/themes/serial
%config(noreplace) %{_sysconfdir}/sddm.conf.d/10-serial-theme.conf

%files grub
%{_datadir}/grub/themes/serial

%changelog
* Tue Dec 15 2026 Serial Linux <noreply@serial-linux.invalid> - 0.2.0-1
- Lain palette, wallpaper, SDDM theme and GRUB theme

* Tue Dec 15 2026 Serial Linux <noreply@serial-linux.invalid> - 0.1.0-1
- Initial package
