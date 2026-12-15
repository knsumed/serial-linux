# A Fedora 45 root with the OpenRC layer, booted with openrc-init as PID 1.
# Built by tests/boot/run.sh; the repository root is the build context.
ARG BASE=registry.fedoraproject.org/fedora:45
FROM ${BASE}
COPY out/repo /opt/serial-repo
RUN printf '[serial]\nname=Serial Linux (local build)\nbaseurl=file:///opt/serial-repo\ngpgcheck=0\nenabled=1\n' > /etc/yum.repos.d/serial.repo
# systemd first, on purpose: the layer has to take over from it.
RUN dnf -y install systemd procps-ng iproute && \
    dnf -y install serial-openrc-layer && dnf clean all
# No virtual consoles or kernel knobs inside a container.
RUN for t in 1 2 3 4 5 6; do rc-update del agetty.tty$t default; done; \
    for s in hwclock keymaps save-keymaps termencoding save-termencoding modules sysctl swap fsck root binfmt; do rc-update -q del $s boot || :; done; \
    rc-update -q del dmesg sysinit || :
STOPSIGNAL SIGINT
CMD ["/usr/bin/init"]
