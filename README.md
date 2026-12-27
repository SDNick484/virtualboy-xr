# virtualboy-xr

Play Nintendo Virtual Boy games in stereoscopic 3D on XR glasses (VITURE, XREAL) on Linux.

The Virtual Boy drew a separate picture for each eye. Two stock emulators can already draw those
two pictures side by side: [RetroArch](https://www.retroarch.com) with the Beetle VB core, and
[Mednafen](https://mednafen.github.io). `virtualboy-xr` is a small launcher that does the rest: it
puts the glasses in their 3840x1080 side by side (SBS) mode, gives the emulator the stereo
settings for that one run, sends the game full screen to the glasses, and switches the glasses
back when you quit. The emulator is not patched, and its own configuration is not changed.

The picture is fixed to your head, like the original console on its stand. There is no head
tracking yet.

## Status

Early. Written and unit tested on a ThinkPad (Gentoo, Xorg, MATE) for the VITURE Pro XR.

| | State |
|---|---|
| Output detection, SBS switch checks, session files for both emulators | unit tested |
| Stereo picture on VITURE Pro XR, RetroArch | confirmed 2026-12-24 with Mario's Tennis (Xorg, RetroArch 1.22.2 AppImage, default fit) |
| Stereo picture on VITURE Pro XR, Mednafen | untested |
| Opening on the glasses (X11) | confirmed 2026-12-24 with RetroArch (Xorg, MATE) |
| XREAL | untested; nothing in the launcher is VITURE specific |
| Steam Deck, Game Mode | confirmed 2026-12-24 with Mario's Tennis (SteamOS 3.9.10, RetroArch 1.22.2 Flatpak, `crop` fit); see below |
| Steam Deck, Desktop Mode | untested |

## Requirements

- Linux and Python 3.11 or later (standard library only).
- One emulator:
  - RetroArch 1.22 or later with the Beetle VB core (Online Updater, Core Downloader, "Nintendo -
    Virtual Boy (Beetle VB)"). The core must be from February 2026 or later for the default fit.
    A native install or the Flatpak `org.libretro.RetroArch` are both found; pass the official
    AppImage with `--retroarch`. The AppImage needs a JACK library: with PipeWire, start the
    launcher with `LD_LIBRARY_PATH` set to PipeWire's JACK folder (on Gentoo,
    `/usr/lib64/pipewire-0.3/jack`).
  - Mednafen 1.32, either a native install or the Flatpak `com.github.AmatCoder.mednaffe`, which
    carries it.
- XR glasses with a 3840x1080 SBS mode.
- Optional: [XRLinuxDriver](https://github.com/wheaney/XRLinuxDriver), so that the launcher can
  switch the glasses to SBS and back for you. Without it, switch them with the glasses' own
  button before you start.
- For placing the window: an X11 session with `xrandr` and `libX11`.
- Your own game files. None are included.

## Install

```
curl -fsSL https://raw.githubusercontent.com/SDNick484/virtualboy-xr/main/install.sh | sh
```

That puts the one script in `~/.local/bin` and touches nothing else. Run it again to update. Or
copy `virtualboy-xr` from this repository to anywhere you like.

## Use

```
./virtualboy-xr path/to/game.vb
./virtualboy-xr --color white path/to/game.vb
./virtualboy-xr --emulator mednafen --swap-eyes path/to/game.vb
```

| Option | What it does |
|---|---|
| `--emulator auto\|retroarch\|mednafen` | `auto` uses RetroArch when it is installed, otherwise Mednafen. |
| `--separation PIXELS` | The black gap between the two eyes, in Virtual Boy pixels. Default 96. More pushes the whole picture away from you, less pulls it closer. RetroArch rounds to a multiple of 4. |
| `--fit integer\|crop\|stretch` | How each eye fills its half of the screen. See below. |
| `--color NAME` | `red` (default), `white`, `blue`, `cyan`, `green`, `magenta`, or `yellow`, on black. |
| `--swap-eyes` | Swap the two eyes, for when depth looks inside out. Mednafen only. |
| `--output NAME` | Use this `xrandr` output, whatever its size. Default: the 3840x1080 one. |
| `--sbs-switch auto\|off` | Ask XRLinuxDriver to switch the glasses to SBS when needed. Default `auto`. |
| `--steam-shortcut` | Do not start the game: add it to Steam as a non-Steam game that starts it with the options given. Put the game last on the command line. |
| `--no-place` | Do not look for an output or place the window. Automatic under gamescope and Wayland. |
| `--retroarch PATH`, `--core PATH`, `--mednafen PATH` | Where the emulator or the core is, when it is not found. |

## How the picture fits

Each eye of the Virtual Boy is 384x224. Each eye of the glasses is 1920x1080.

- `integer` (default): 4x, so each eye is 1536x896 with sharp, even pixels. The emulators draw the
  two eyes as one picture, so the launcher asks for a 96 pixel gap between them. That gap is what
  puts each eye in the middle of its own half: (384 + 96) x 4 = 1920. Without it, both eyes would
  sit 192 pixels toward the middle of the screen and everything would look too close.
- `crop` (RetroArch): 5x, so each eye fills its half from edge to edge, and 4 rows are cut off at
  the top and at the bottom. The launcher picks it by itself when the Beetle VB core is too old
  to have the gap setting (before February 2026).
- `stretch`: each eye fills its half exactly, squashed by about 4% and with uneven pixel rows.

## What it writes

- RetroArch: two files in a `virtualboy-xr` folder inside RetroArch's own configuration folder
  (for a portable AppImage, the `.home` folder beside it).
  One is passed with `--appendconfig`; the other holds the core options for the run, starting
  from your own Beetle VB options. The appended file turns off "save configuration on exit" for
  that run, so nothing reaches your `retroarch.cfg`. Settings you change in RetroArch's menu
  during the run are not saved either.
- Mednafen: one file, `~/.cache/virtualboy-xr/mednafen-session.cfg`, passed with `-ovconfig`.
  Mednafen never writes those settings back to `mednafen.cfg`.
- The glasses: if the launcher switched them to SBS, it switches them back to 1080p at exit. If it
  is stopped from outside, as Steam does when you quit a game from its menu, it stops the emulator
  and does the same.

## Steam Deck

Tried on 2026-12-24 on a Steam Deck OLED with SteamOS 3.9.10, RetroArch 1.22.2 from Flathub (as
set up by EmuDeck), and a VITURE Pro XR.

Set up, in Desktop Mode or over SSH:

1. Have RetroArch and its Beetle VB core. EmuDeck installs both.
2. Install `virtualboy-xr` with the line under [Install](#install).
3. `~/.local/bin/virtualboy-xr --steam-shortcut path/to/game.vb` for each game. The shortcut
   appears in your library under Non-Steam, named after the game with "(3D)" added.

**Game Mode** works. With the glasses in SBS, gamescope gives the game a 3840x1080 window and
each eye gets its half. The launcher notices gamescope and does not look for an output or place
the window.

- Have the glasses in SBS when you start the game. The Steam interface is drawn across the whole
  3840x1080 frame while they are, so find the game with the glasses in 1080p, switch them to SBS,
  then press A to start it.
- The Beetle VB core that EmuDeck installed here was from April 2024, too old for the gap
  setting, so this run used the `crop` fit. Updating the core in RetroArch (Online Updater, Core
  Downloader) gives the default fit; that has not been tried on the Deck.

**Desktop Mode** is a Wayland session and has not been tried. The launcher does not place the
window there.

## Tests

```
python3 -m pytest -q
```

## License

GPL-2.0, see `LICENSE`. Not affiliated with RetroArch, libretro, Mednafen, VITURE, XREAL, or
Nintendo.
