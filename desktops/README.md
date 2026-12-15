# Desktops

`catalogue.tsv` is the list the installer will read: what to pass to dnf and
which session the login screen should start. KDE Plasma is the main desktop
and the default choice.

Not in the list yet:

- **Hyprland** is not in Fedora's repositories; it needs a Copr repository.
- **GNOME** depends on systemd's user session and is not expected to work
  with OpenRC.

The login screen is always sddm with the Serial Linux theme. Fedora's KDE
group brings its own (Plasma Login Manager, built on systemd user units);
it has to be disabled, sddm enabled, and `agetty.tty1` removed from the
default runlevel because sddm's Wayland greeter needs tty1. See
`docs/openrc-layer.md`.
