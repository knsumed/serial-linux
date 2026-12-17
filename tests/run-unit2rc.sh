#!/bin/sh
# Golden tests for serial-unit2rc. Run with --update to rewrite expectations.
set -u
cd "$(dirname "$0")/unit2rc" || exit 1
gen=../../layer/bin/serial-unit2rc
export SERIAL_UNIT_DIRS=/nonexistent SERIAL_INITD=/nonexistent
fail=0

check() { # name, then translator arguments
    n=$1; shift
    out=$("$gen" "$@") || { echo "FAIL $n: translator exited $?"; fail=1; return; }
    if [ "${UPDATE:-}" = 1 ]; then printf '%s\n' "$out" > "$n.expected"; fi
    if ! printf '%s\n' "$out" | diff -u "$n.expected" - ; then echo "FAIL $n: output differs"; fail=1; return; fi
    if ! printf '%s\n' "$out" | sh -n; then echo "FAIL $n: not valid shell"; fail=1; return; fi
    echo "ok   $n"
}

[ "${1:-}" = --update ] && UPDATE=1
check sshd sshd.service
check oneshot oneshot.service
check forking forking.service
check sshd-override sshd.service sshd-override.conf
check tmpl-inst --name tmpl@abc.service tmpl@.service
check dm dm.service
check user-log user-log.service

"$gen" empty.service >/dev/null 2>&1; rc=$?
if [ "$rc" = 3 ]; then echo "ok   empty unit is skipped (exit 3)"; else echo "FAIL empty: exit $rc, wanted 3"; fail=1; fi

exit $fail
