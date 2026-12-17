Name:           serial-branding
Version:        0.3.1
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

%package kde
Summary:        Serial Linux colours and wallpaper for KDE Plasma
Requires:       %{name} = %{version}-%{release}
Requires:       plasma-workspace

%description kde
Makes the Serial Linux look the default in KDE Plasma: a brown colour
scheme, the default wallpaper, and a global theme that selects both. Users
can still pick anything else in System Settings.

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

install -d %{buildroot}%{_datadir}/color-schemes %{buildroot}%{_sysconfdir}/xdg \
    %{buildroot}%{_datadir}/plasma/look-and-feel/org.seriallinux.desktop/contents \
    %{buildroot}%{_datadir}/wallpapers/SerialLinux/contents/images
install -m 644 kde/SerialLinux.colors %{buildroot}%{_datadir}/color-schemes/
install -m 644 kde/look-and-feel/org.seriallinux.desktop/metadata.json \
    %{buildroot}%{_datadir}/plasma/look-and-feel/org.seriallinux.desktop/
install -m 644 kde/look-and-feel/org.seriallinux.desktop/contents/defaults \
    %{buildroot}%{_datadir}/plasma/look-and-feel/org.seriallinux.desktop/contents/
install -m 644 kde/wallpaper/metadata.json %{buildroot}%{_datadir}/wallpapers/SerialLinux/
ln -s ../../../../backgrounds/serial-linux/wallpaper.png \
    %{buildroot}%{_datadir}/wallpapers/SerialLinux/contents/images/1920x1080.png
# /etc/xdg comes before Fedora's kde-settings profile in XDG_CONFIG_DIRS.
install -m 644 kde/kdeglobals %{buildroot}%{_sysconfdir}/xdg/kdeglobals

%post
if [ "$1" -eq 1 ]; then
    rc-update -q add vt-palette boot >/dev/null 2>&1 || :
fi
# Show our banner instead of /etc/issue on the virtual consoles, followed by
# /run/serial-linux/issue when something has a note for the login prompt
# (the sddm fallback does). agetty skips a file that does not exist.
if grep -q '^agetty_options="--issue-file %{_datadir}/serial-linux/issue"$' %{_sysconfdir}/conf.d/agetty 2>/dev/null; then
    sed -i 's|^agetty_options="--issue-file %{_datadir}/serial-linux/issue"$|agetty_options="--issue-file %{_datadir}/serial-linux/issue:/run/serial-linux/issue"|' %{_sysconfdir}/conf.d/agetty
elif ! grep -q '^agetty_options=' %{_sysconfdir}/conf.d/agetty 2>/dev/null; then
    echo 'agetty_options="--issue-file %{_datadir}/serial-linux/issue:/run/serial-linux/issue"' >> %{_sysconfdir}/conf.d/agetty
fi

%preun
if [ "$1" -eq 0 ]; then
    rc-update -q -a del vt-palette >/dev/null 2>&1 || :
    sed -i '\|^agetty_options="--issue-file %{_datadir}/serial-linux/issue\(:/run/serial-linux/issue\)\{0,1\}"$|d' %{_sysconfdir}/conf.d/agetty 2>/dev/null || :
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

%files kde
%{_datadir}/color-schemes/SerialLinux.colors
%{_datadir}/plasma/look-and-feel/org.seriallinux.desktop
%{_datadir}/wallpapers/SerialLinux
%config(noreplace) %{_sysconfdir}/xdg/kdeglobals

%changelog
* Thu Dec 17 2026 Serial Linux <noreply@serial-linux.invalid> - 0.3.1-1
- Console banner also shows /run/serial-linux/issue (notes such as the
  graphical login fallback)

* Tue Dec 15 2026 Serial Linux <noreply@serial-linux.invalid> - 0.3.0-1
- KDE Plasma colour scheme, wallpaper and global theme

* Tue Dec 15 2026 Serial Linux <noreply@serial-linux.invalid> - 0.2.0-1
- Lain palette, wallpaper, SDDM theme and GRUB theme

* Tue Dec 15 2026 Serial Linux <noreply@serial-linux.invalid> - 0.1.0-1
- Initial package
