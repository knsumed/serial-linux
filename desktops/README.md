# Desktops

`catalogue.tsv` is the list the installer will read: what to pass to dnf and
which session the login screen should start. KDE Plasma is the main desktop
and the default choice.

Not in the list yet:

- **Hyprland** is not in Fedora's repositories; it needs a Copr repository.
- **GNOME** depends on systemd's user session and is not expected to work
  with OpenRC.

Every desktop here is installed without a display manager of its own: the
login screen is always sddm with the Serial Linux theme.
