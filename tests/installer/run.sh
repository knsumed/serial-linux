#!/bin/sh
# Drives installer/serial-install through a whole dry run inside tmux and
# checks the answers it writes. Needs tmux and python3. Nothing is installed.
#
#   tests/installer/run.sh [DIR]    DIR receives the screens as *.ansi files
set -u
cd "$(dirname "$0")/../.." || exit 1
shots=${1:-}
tmp=$(mktemp -d)
s=serial-install-test
fail=0

screen() { tmux capture-pane -t "$s" -p; }
keys() { for k in "$@"; do tmux send-keys -t "$s" "$k"; sleep 0.15; done; }
expect() { # text that must show up on the screen
    i=0
    while [ $i -lt 40 ]; do
        if screen | grep -qF -- "$1"; then echo "ok   $1"; return 0; fi
        sleep 0.25; i=$((i + 1))
    done
    echo "FAIL expected on screen: $1"; screen; fail=1; return 1
}
snap() { [ -n "$shots" ] && tmux capture-pane -t "$s" -e -p > "$shots/$1.ansi"; return 0; }

tmux kill-session -t "$s" 2>/dev/null
tmux new-session -d -s "$s" -x 100 -y 32 \
    "SERIAL_INSTALL_ASSUME_ONLINE=1 SERIAL_INSTALL_DISKS=/dev/testdisk TERM=xterm-256color python3 installer/serial-install --dry-run --config $tmp/answers.json; sleep 2"

expect "Configure each entry, then choose Install."
keys Down Down Down
expect "> Timezone"
expect "Timezone: UTC"
snap main

keys Enter
expect "─ Timezone "
keys / p a r i s
expect "Search: paris"
snap search
keys Enter
expect "Timezone: Europe/Paris"

keys / d i s k Enter
expect "Disk: Not chosen"
keys Enter
expect "/dev/testdisk"
keys Enter
expect "Disk: /dev/testdisk"

keys / d e s k Enter
expect "Desktop: KDE Plasma"
keys Enter
expect "window manager"
snap desktop
keys Escape

keys / i n s t a l l Enter
expect "No user account."
keys Enter
expect "Not ready yet"
keys Enter

keys / u s e r Enter Enter
expect "Login name"
keys l a i n Enter
expect "Password for lain."
keys s e c r e t Enter
expect "Type it once more."
keys s e c r e t Enter
expect "May lain administer"
keys Enter
expect "User account: lain  (administrator)"

keys / i n s t a l l Enter
expect "Ready."
snap summary
keys Enter
expect "Everything on /dev/testdisk will be erased."
snap confirm
keys Down Enter

i=0; while [ ! -s "$tmp/answers.json" ] && [ $i -lt 20 ]; do sleep 0.25; i=$((i + 1)); done
if python3 - "$tmp/answers.json" <<'PY'
import json, os, stat, sys
d = json.load(open(sys.argv[1]))
want = {"timezone": "Europe/Paris", "disk": "/dev/testdisk", "desktop": "kde", "user": "lain",
        "user_password": "secret", "user_admin": "yes", "keyboard": "us", "language": "en_US.UTF-8"}
bad = {k: d.get(k) for k, v in want.items() if d.get(k) != v}
mode = stat.S_IMODE(os.stat(sys.argv[1]).st_mode)
if bad or mode != 0o600:
    print("wrong answers:", bad, "mode", oct(mode)); sys.exit(1)
PY
then echo "ok   answers file is right and private"; else echo "FAIL answers file"; fail=1; fi

tmux kill-session -t "$s" 2>/dev/null

# The network comes up after the installer has started (DHCP is slower than
# the autologin): the installer notices without a key being pressed.
rm -f "$tmp/online"
tmux new-session -d -s "$s" -x 100 -y 32 \
    "SERIAL_INSTALL_ONLINE_FILE=$tmp/online SERIAL_INSTALL_DISKS=/dev/testdisk TERM=xterm-256color python3 installer/serial-install --dry-run --config $tmp/late.json; sleep 2"
expect "Configure each entry, then choose Install."
keys Up Up
expect "No internet connection."
touch "$tmp/online"
if expect "Internet connection:  Connected"; then
    screen | grep -qF "No internet connection." && { echo "FAIL still says no internet connection"; fail=1; }
fi
tmux kill-session -t "$s" 2>/dev/null
[ $fail = 0 ] && echo "installer checks passed"
exit $fail
