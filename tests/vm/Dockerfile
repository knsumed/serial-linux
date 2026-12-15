# Root filesystem for the VM boot test: Fedora 45, a kernel, the OpenRC layer.
# tests/vm/build.sh turns it into a disk image. Repository root is the context.
ARG BASE=registry.fedoraproject.org/fedora:45
FROM ${BASE}
ARG EXTRA_PACKAGES=""
ARG DNF_OPTS=""
COPY out/repo /opt/serial-repo
RUN printf '[serial]\nname=Serial Linux (local build)\nbaseurl=file:///opt/serial-repo\ngpgcheck=0\nenabled=1\n' > /etc/yum.repos.d/serial.repo
RUN dnf -y install kernel-core kernel-modules dracut systemd systemd-udev util-linux shadow-utils passwd \
        e2fsprogs tar procps-ng iproute kbd less sudo fastfetch && \
    dnf -y ${DNF_OPTS} install serial-openrc-layer serial-branding ${EXTRA_PACKAGES} && dnf clean all
# Test accounts. Never ship these.
# (useradd copies /etc/skel, which enables the user's sound services)
RUN useradd -m -G wheel lain && echo 'lain:lain' | chpasswd && echo 'root:root' | chpasswd
# With i3 in the image, give the test user a ready session showing the wallpaper.
RUN if [ -f /etc/i3/config ]; then \
        install -d -o lain -g lain /home/lain/.config /home/lain/.config/i3 && \
        { cat /etc/i3/config; echo 'exec --no-startup-id feh --bg-fill /usr/share/backgrounds/serial-linux/wallpaper.png'; } \
            > /home/lain/.config/i3/config && chown lain:lain /home/lain/.config/i3/config; \
    fi
# Under emulation without a GPU the greeter's OpenGL path (llvmpipe) is slow
# and has crashed; draw it in software here. Real installs are not changed.
RUN if [ -d /etc/sddm.conf.d ]; then \
        env=QT_QUICK_BACKEND=software; \
        if [ -f /usr/lib/sddm/sddm.conf.d/plasma-wayland.conf ] || grep -qs DisplayServer=wayland /usr/lib/sddm/sddm.conf.d/*; then \
            env=QT_WAYLAND_SHELL_INTEGRATION=layer-shell,$env; fi; \
        printf '[General]\nGreeterEnvironment=%s\n' "$env" > /etc/sddm.conf.d/90-test-vm.conf; fi
# Fedora's KDE group brings Plasma Login Manager, which is built on systemd
# user units. Keep sddm as the only display manager, and skip the first-run
# wizard (the test user already exists).
RUN if [ -e /etc/init.d/plasmalogin ]; then \
        rc-update del plasmalogin default; rc-update del plasma-setup default; touch /etc/plasma-setup-done; \
        rc-update add sddm default; \
        install -d -o lain -g lain /home/lain/.config && \
        printf '[General]\nShouldShow=false\n' > /home/lain/.config/plasma-welcomerc && chown lain:lain /home/lain/.config/plasma-welcomerc; \
    fi; true
# On Wayland sddm takes tty1 for its greeter (its unit conflicts with
# getty@tty1), so the text login cannot sit there.
RUN if grep -qs DisplayServer=wayland /usr/lib/sddm/sddm.conf.d/* /etc/sddm.conf.d/*; then rc-update del agetty.tty1 default; fi; true
RUN echo '/dev/vda / ext4 defaults 0 1' > /etc/fstab && \
    ln -sf agetty /etc/init.d/agetty.ttyS0 && rc-update add agetty.ttyS0 default
RUN kver=$(ls /lib/modules | head -1) && \
    dracut --no-hostonly --force --omit plymouth --add-drivers "virtio_blk virtio_pci ext4" /boot/initramfs-test.img "$kver" && \
    cp "/lib/modules/$kver/vmlinuz" /boot/vmlinuz-test
