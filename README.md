<div align="center">

# DIGITAL EYE · Linux

**A living digital eye for your Cinnamon desktop.**

![Digital Eye in action](docs/demo.gif)

[![Release](https://img.shields.io/badge/release-v1.0.0-38b86b)](https://github.com/Msboots/digital-eye-linux/releases/latest)
![Platform](https://img.shields.io/badge/Linux-X11-333333)
![Cinnamon](https://img.shields.io/badge/desktop-Cinnamon-70a43d)
[![License: MIT](https://img.shields.io/badge/license-MIT-38b86b)](LICENSE)

[Русский](README.ru.md) · [Releases](https://github.com/Msboots/digital-eye-linux/releases)

</div>

## A desktop that looks back

- **Live eye:** red iris, white digital glyphs and green falling columns, rendered by OpenGL.
- **Responsive gaze:** follows your pointer, blinks (occasionally twice), constricts nearby; after two seconds of inactivity, it returns to autonomous motion.
- **Four masks:** almond, circle, rounded triangle and rectangle.
- **Independent Mini:** a lightweight animated Cinnamon desklet, with a clean eye-only background.
- **Your desktop stays yours:** no Cinnamon restart, optional black backdrop, adjustable monitor, position, scale, opacity, FPS and rain.

The GIF above uses the actual shader with a synthetic pointer in an isolated test window. No recording of a personal desktop.

## Install with one command

Linux Mint / Ubuntu with Cinnamon on **X11**; GTK 3 and an OpenGL 3.3-capable driver. Wayland is not supported by this release. Run as a regular desktop user (sudo is used only if dependencies are missing).

```bash
curl -fsSL https://github.com/Msboots/digital-eye-linux/releases/download/v1.0.0/install-online.sh | bash
```

The bootstrap checks the release archive's SHA-256 before extracting and running the installer. To review the scripts first, download the assets from [Releases](https://github.com/Msboots/digital-eye-linux/releases). For offline/manual install, unpack the archive and run `./install.sh`. Options: `--no-deps`, `--no-start`, `--autostart` (opt-in).

### Start or configure
```bash
~/.local/bin/digital-eye settings
~/.local/bin/digital-eye toggle
~/.local/bin/digital-eye status
```

Open **Digital Eye — settings** in the application menu; the GTK settings UI is currently in Russian. Changes apply when you press **Применить**. The original profile button restores default values after applying. The Mini is separate: right-click desktop → **Desklets** → **Digital Eye Mini** → Add. Configure its size in Cinnamon.

Optional keyboard shortcuts: assign `~/.local/bin/digital-eye toggle` to Super+Alt+E and `~/.local/bin/digital-eye settings` to Super+Alt+Shift+E in Cinnamon's keyboard settings. The installer does not overwrite your existing shortcuts.

## Uninstall

```bash
~/.local/bin/digital-eye uninstall
```

This stops and removes only the packaged application, Mini desklet, menu launcher and optional autostart entry. User preferences are retained. Desktop wallpaper is preserved by default and restored on uninstall if the optional black backdrop is active.

## Credits and privacy

Original **Digital Eye** OWL shader by **daniil43ru**, from [omarchy-widgets](https://github.com/SimonSchubert/omarchy-widgets/tree/main/faces/daniil43ru/digital-eye), MIT. The Linux port adds desktop interaction, settings and Mini. The original MIT notice and [JetBrains Mono OFL](OFL-JetBrainsMono.txt) are retained. This is an independent port, not an official OMA Launcher or Cinnamon project.

Pointer coordinates are processed locally in memory; there is no camera, microphone, account, telemetry or cloud service required for runtime.
