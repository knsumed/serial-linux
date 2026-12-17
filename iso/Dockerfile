# Root filesystem of the Serial Linux live/installation medium.
# iso/build.sh turns it into an ISO. Repository root is the context.
ARG BASE=registry.fedoraproject.org/fedora:45
FROM ${BASE}
ARG DNF_OPTS=""
COPY out/iso/repo /opt/serial-repo
RUN printf '[serial]\nname=Serial Linux (on this medium)\nbaseurl=file:///opt/serial-repo\ngpgcheck=0\nenabled=1\n' > /etc/yum.repos.d/serial.repo
RUN dnf -y ${DNF_OPTS} install kernel-core kernel-modules dracut dracut-live systemd systemd-udev util-linux \
        shadow-utils passwd sudo kbd less iproute procps-ng hostname which tar vim-minimal fastfetch \
        e2fsprogs btrfs-progs dosfstools python3 dnf5 rpm \
        NetworkManager NetworkManager-wifi NetworkManager-tui wpa_supplicant linux-firmware \
        iwlwifi-mvm-firmware iwlwifi-mld-firmware iwlwifi-dvm-firmware atheros-firmware \
        brcmfmac-firmware mediatek-firmware mt7xxx-firmware realtek-firmware \
        amd-gpu-firmware intel-gpu-firmware nvidia-gpu-firmware \
        serial-openrc-layer serial-branding && dnf clean all && rm -rf /var/cache/libdnf5 /var/cache/dnf
COPY installer/serial-install installer/serial-install-backend /usr/bin/
COPY desktops/catalogue.tsv /usr/share/serial-linux/desktops.tsv
COPY iso/live/ /
# The medium logs in as root on the first console and starts the installer.
RUN passwd -d root && echo serial-live > /etc/hostname && : > /etc/fstab && \
    printf 'agetty_options="--autologin root --noclear --issue-file /usr/share/serial-linux/issue"\n' > /etc/conf.d/agetty.tty1 && \
    rc-update add NetworkManager default
RUN kver=$(ls /lib/modules | head -1) && \
    dracut --no-hostonly --force --omit plymouth --add "dmsquash-live" /boot/initramfs-live.img "$kver" && \
    cp "/lib/modules/$kver/vmlinuz" /boot/vmlinuz-live
