#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
data="${XDG_DATA_HOME:-$HOME/.local/share}"
config="${XDG_CONFIG_HOME:-$HOME/.config}"
app="$data/digital-eye-linux"
mini="$data/cinnamon/desklets/digital-eye-mini@digitaleye"
start=1; deps=1; autostart=0
for opt in "$@"; do case "$opt" in --no-start) start=0;; --no-deps) deps=0;; --autostart) autostart=1;; *) echo "Unknown option: $opt" >&2; exit 2;; esac; done
if [[ "$EUID" == 0 ]]; then echo "Run this as your regular desktop user, not root." >&2; exit 1; fi
if [[ ! -f "$root/app/digital-eye-live.py" ]]; then echo 'Extract the release archive before running install.sh.' >&2;exit 1;fi
for target in "$app" "$mini"; do
    if [[ -e "$target" && ! -f "$target/.digital-eye-linux-installed" ]]; then echo "Refusing to overwrite existing directory: $target" >&2;exit 1;fi
done
existing="$HOME/.local/bin/digital-eye"
if [[ -e "$existing" || -L "$existing" ]]; then
    if [[ ! -L "$existing" || "$(readlink "$existing")" != "$app/digital-eye" ]]; then echo "Existing command conflict: digital-eye" >&2;exit 1;fi
fi
if [[ "$deps" == 1 ]]; then
    command -v apt-get >/dev/null || { echo 'Install Python GTK 3, PyOpenGL, NumPy, Pillow, Xlib, xrandr, wmctrl manually. Then use --no-deps.'; exit 1; }
    missing=()
    for pkg in python3-gi python3-gi-cairo python3-opengl python3-numpy python3-pil python3-xlib gir1.2-gtk-3.0 wmctrl x11-xserver-utils; do
        dpkg-query -W -f='${Status}' "$pkg" 2>/dev/null | grep -q 'install ok installed' || missing+=("$pkg")
    done
    if (( ${#missing[@]} )); then
        if [[ ! -t 0 ]]; then echo 'Installing missing dependencies (sudo may prompt in your terminal).'; fi
        sudo apt-get update </dev/tty
        sudo apt-get install -y "${missing[@]}" </dev/tty
    fi
fi
mkdir -p "$app" "$mini" "$data/applications" "$HOME/.local/bin" "$config/digital-eye-linux"
# Only packaged files; user config and other desklets remain unchanged.
cp -a "$root/app/." "$app/"
cp -a "$root/mini/digital-eye-mini@digitaleye/." "$mini/"
cp "$root/LICENSE" "$root/NOTICE" "$root/OFL-JetBrainsMono.txt" "$app/"
touch "$app/.digital-eye-linux-installed" "$mini/.digital-eye-linux-installed"
chmod +x "$app/digital-eye" "$app/uninstall.sh"
ln -sfn "$app/digital-eye" "$existing"
if [[ ! -f "$config/digital-eye-linux/settings.json" ]]; then cp "$app/eye-settings-original.json" "$config/digital-eye-linux/settings.json";fi
cat > "$data/applications/digital-eye-linux-settings.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Digital Eye — settings
Name[ru]=Digital Eye — настройки
Comment=Animated desktop eye settings
Exec="$app/digital-eye" settings
Icon=applications-graphics
Terminal=false
Categories=Settings;DesktopSettings;
DESKTOP
if [[ "$autostart" == 1 ]]; then
mkdir -p "$config/autostart"
cat > "$config/autostart/digital-eye-linux.desktop" <<AUTO
[Desktop Entry]
Type=Application
Name=Digital Eye
Exec="$app/digital-eye" start
Terminal=false
AUTO
fi
if [[ "$start" == 1 && -n "${DISPLAY:-}" && "${XDG_SESSION_TYPE:-x11}" != "wayland" ]]; then
    "$existing" start || echo 'Installed. Start later: ~/.local/bin/digital-eye start'
fi
echo 'Digital Eye installed. Settings: Digital Eye in the Applications menu.'
echo 'Mini: Cinnamon Desktop -> Desklets -> Digital Eye Mini.'
echo 'Commands: ~/.local/bin/digital-eye settings | start | stop | uninstall'
