# Serial Linux live medium: the first console goes straight to the installer.
[ -f ~/.bashrc ] && . ~/.bashrc
if [ "$(tty)" = /dev/tty1 ] && [ -z "${SERIAL_INSTALL_SHOWN:-}" ]; then
    export SERIAL_INSTALL_SHOWN=1
    serial-install
    echo
    echo "Type serial-install to open the installer again, nmtui for the network,"
    echo "reboot or poweroff to leave."
fi
