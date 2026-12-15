#!/bin/sh
# Boot test: start a Fedora container whose PID 1 is openrc-init, then check
# that Fedora packages behave on it. Needs docker and out/repo (see
# scripts/build-rpms.sh).
#
#   tests/boot/run.sh            build, boot, check, shut down
#   KEEP=1 tests/boot/run.sh     leave the container running afterwards
#
# DOCKER_BUILD_ARGS / DOCKER_RUN_ARGS pass extra flags (proxy, base image).

set -u
cd "$(dirname "$0")/../.." || exit 1
img=serial-boot:test
c=serial-boot
fail=0

# shellcheck disable=SC2086
docker build -q ${DOCKER_BUILD_ARGS:-} -f tests/boot/Dockerfile -t "$img" . >/dev/null || { echo "image build failed"; exit 1; }
docker rm -f "$c" >/dev/null 2>&1
# shellcheck disable=SC2086
docker run -d --name "$c" --privileged --tmpfs /run --tmpfs /tmp ${DOCKER_RUN_ARGS:-} "$img" >/dev/null || exit 1

inside() { docker exec "$c" sh -c "$1"; }
ok() { echo "ok   $1"; }
no() { echo "FAIL $1"; fail=1; }
check() { # description, command that must succeed
    if inside "$2" >/dev/null 2>&1; then ok "$1"; else no "$1"; fi
}
is() { # description, command, expected output
    got=$(inside "$2" 2>&1)
    if [ "$got" = "$3" ]; then ok "$1"; else no "$1 (got: $got)"; fi
}

# wait for the default runlevel
i=0
until inside 'rc-status -r 2>/dev/null | grep -qx default && rc-service local status' >/dev/null 2>&1; do
    i=$((i + 1)); [ $i -gt 30 ] && { no "default runlevel reached"; break; }
    sleep 1
done

echo "--- init"
is    "PID 1 is openrc-init"                 'readlink /proc/1/exe'                    /usr/bin/openrc-init
is    "/usr/bin/init points at openrc-init"   'readlink /usr/bin/init'                  openrc-init
check "systemd package is still installed"    'rpm -q systemd'
is    "systemctl is the OpenRC one"           'systemctl --version | head -1'           'systemd 262 (serial-openrc shim)'
is    "system reports running"                'systemctl is-system-running'             running
check "every script in /etc/init.d parses"    'for f in /etc/init.d/*; do sh -n "$f" || exit 1; done'
check "no service crashed during boot"        'test -z "$(rc-status --crashed 2>/dev/null)"'

echo "--- core services"
is    "dbus is active"                        'systemctl is-active dbus.service'        active
check "the system bus answers"                'dbus-send --system --print-reply --dest=org.freedesktop.DBus / org.freedesktop.DBus.ListNames'
check "machine-id exists"                     'test -s /etc/machine-id'
check "tmpfiles ran (/run/lock exists)"       'test -d /run/lock'

echo "--- installing a Fedora service package"
check "dnf install openssh-server"            'dnf -y -q install openssh-server'
check "its unit became an OpenRC script"      'sed -n 2p /etc/init.d/sshd | grep -q serial-unit2rc:generated'
is    "sshd is enabled by Fedora's preset"    'systemctl is-enabled sshd'               enabled
check "systemctl enable --now sshd"           'systemctl enable --now sshd'
is    "sshd is active"                        'systemctl is-active sshd'                active
is    "sshd is enabled"                       'systemctl is-enabled sshd.service'       enabled
check "host keys were generated"              'test -s /etc/ssh/ssh_host_ed25519_key'
check "sshd listens on port 22"               'ss -ltn | grep -q ":22 "'
check "systemctl reload sshd"                 'systemctl reload sshd'
is    "sshd survives the reload"              'systemctl is-active sshd'                active
check "sshd comes back after being killed"    'pkill -x sshd; i=0; until ss -ltn | grep -q ":22 "; do i=$((i+1)); [ $i -gt 70 ] && exit 1; sleep 1; done'
check "systemctl restart sshd"                'systemctl restart sshd'
is    "sshd is active after the restart"      'systemctl is-active sshd'                active
check "lain stop sshd"                        'lain stop sshd'
is    "sshd is inactive"                      'systemctl is-active sshd'                inactive
check "dnf remove openssh-server"             'dnf -y -q remove openssh-server'
check "the script went away with the package" 'test ! -e /etc/init.d/sshd'
check "reinstalling brings it back"           'dnf -y -q install openssh-server && systemctl start sshd && systemctl is-active sshd'

echo "--- presets"
check "dnf install cronie"                    'dnf -y -q install cronie'
is    "crond is enabled by Fedora's preset"   'systemctl is-enabled crond'              enabled
check "systemctl start crond"                 'systemctl start crond'
is    "crond is active"                       'systemctl is-active crond'               active

echo "--- shutdown"
if [ "${KEEP:-}" = 1 ]; then
    echo "container left running: docker exec -it $c bash"
else
    inside poweroff >/dev/null 2>&1
    # In a PID namespace the kernel turns "power off" into SIGINT for init,
    # which docker reports as exit status 130.
    code=$(timeout 60 docker wait "$c" 2>/dev/null)
    if [ "$code" = 130 ] || [ "$code" = 0 ]; then ok "poweroff stops the machine"; else no "poweroff (exit: ${code:-timeout})"; fi
    if docker logs "$c" 2>&1 | grep -q "Stopping dbus"; then ok "services were stopped in order first"; else no "shutdown runlevel did not run"; fi
    docker rm -f "$c" >/dev/null 2>&1
fi

[ $fail = 0 ] && echo "all boot checks passed"
exit $fail
