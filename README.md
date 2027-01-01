![dosi-dosi](docs/dosi-dosi-logo.svg)

# dosi-dosi

**A graphical, lightweight, controller-first frontend for [MiSTer FPGA](https://github.com/MiSTer-devel).**

*dosi-dosi* (どしどし) is Japanese for "one after another, go right ahead" — which is what it is for: pick a system, flip through your games one by one, and play.

![Systems](docs/home.png)

dosi-dosi replaces the stock text menu with a clean, pixel-art interface: systems as tiles, one game per screen with its box art, year and publisher, and every MiSTer setting you actually touch in one place. It starts at power-on, launches games directly, and a button combo brings you back from any game.

It is a single Python file on your SD card. It does not replace the MiSTer's own program, and one uninstall puts everything back the way it was.

[Download latest release](https://github.com/rhidvegi/dosi-dosi/releases/latest)


## Screenshots

| Game view | Settings |
|---|---|
| ![Game view](docs/game-view.png) | ![Settings](docs/settings.png) |

| Video settings |
|---|
| ![Video settings](docs/video-settings.png) |


## Features

### Browse and play
- **Systems grid** with pixel-art icons and game counts. Only systems that actually have games are shown.
- **One game per screen:** box art, logo, title, year and publisher (for arcade games also the core it runs on, in brackets), and a big Play button. Left and right flip through the list.
- **A–Z bar** at the bottom jumps straight to a letter; **#** jumps to titles that start with a number (like *1941* or *1944*).
- **Search** inside a system with an on-screen keyboard you type with the controller.
- **Arcade filter** that hides clones, bootlegs and BIOS sets.
- **"New" badges** for what the last Update All added.
- Total games and the time at the bottom of the home screen.

### Box art and info
- Box art, logos, year and publisher are downloaded on request from [libretro-thumbnails](https://github.com/libretro-thumbnails) and [libretro-database](https://github.com/libretro/libretro-database), only for the systems you show. Arcade data comes from the MRA files.
- The settings tile shows **Everything available downloaded** once nothing more can be found for the shown systems.

### Button combos (any USB controller)
- **Exit game combo:** hold your chosen buttons for 2 seconds in any game to return to the menu.
- **Screenshot combo:** press your chosen buttons anywhere — in a game or in the menu — and the screen is saved as a PNG at that moment.

### Settings in one place
- **Customize:** hide systems, arrange them by game count or A–Z, hide or show all at once.
- **Video:** resolution (with a 15-second Keep / Revert safety check), scaling, low latency, HDMI color range, DVI mode, and a **shadow mask for every system** (Off, 1x, 2x, 1x rotated, 2x rotated, any mask from `Shadow_Masks`).
- **Controllers:** fixed player numbers per controller, stick deadzone, button layout, button map popup, stick as d-pad, autofire, Bluetooth sleep.
- **System:** network info, Update All, file sharing (Samba), time zone, start with the last core, recent files.
- Restart and exit right from the header.

### Made for the MiSTer
- One pixel-perfect 320×240 design, scaled by whole numbers: 3x at 1024×768, 5x at 1600×1200, and native on a 15 kHz CRT (240p).
- The shidosi pixel font (Regular and Bold) and matching icons.
- Page changes slide in with a short eight-column mask transition; flipping through games stays instant.
- The MiSTer resolution popup is hidden in the menu and still shows in games.
- Starts within about a second of power-on and comes back from a game without flashing the stock menu.
- All settings are also kept in a plain, hand-editable **`dosi-dosi.ini`** you can back up or copy to another MiSTer.


## Install

1. Download **`dosi-dosi.zip`** from [Releases](../../releases) and unzip it.
2. Copy everything in the **`Scripts`** folder to **`/media/fat/Scripts`** on your SD card.
3. On the MiSTer, open the stock menu's **Scripts** page and run **dosi-dosi-install**.
4. The MiSTer restarts by itself, and dosi-dosi appears.

On the first start the menu counts your games (a short "Loading" screen). Then open **Settings → Box art, logos and info** to download the images.

**Requirements:** a MiSTer with an up-to-date Main and Linux (Python 3 is included). The box art download needs an internet connection.

### What the installer changes
- adds a clearly marked block to `linux/user-startup.sh` and leaves the rest of the file untouched,
- adds an early start script `/etc/init.d/S03dosi-dosi`, so the stock menu is visible for as short a time as possible,
- sets `video_info=0` in the `[Menu]` part of `MiSTer.ini` (menu only), so the resolution popup does not cover dosi-dosi.

What existed before is recorded, so the uninstall can put it back exactly.


### Back to dosi-dosi
The **×** in the header closes dosi-dosi completely and leaves you in the stock MiSTer menu. To get back, run **dosi-dosi-start** from its **Scripts** page (or just restart the MiSTer).

## Controls

| Where | Button | Action |
|---|---|---|
| Everywhere | D-pad / stick | Move |
| Everywhere | A | Select / Play |
| Everywhere | B | Back (in a search: clear the search) |
| Game view | Left / Right | Previous / next game |
| Game view | Down | A–Z bar |
| In a game | Exit game combo, held 2 s | Back to the menu |
| Anywhere | Screenshot combo | Save a screenshot |

Both combos are taught once in **Settings**: hold the buttons you want for 2 seconds.


## Where things are

Everything dosi-dosi keeps lives in one folder, **`/media/fat/dosi-dosi`**:

```
/media/fat/dosi-dosi/
  dosi-dosi.ini     your settings (hand-editable)
  boxart/           box art and logos, per system
  screenshots/      your screenshots
  dosi-dosi.log     the log
```

The scripts stay in `/media/fat/Scripts`, because the MiSTer only runs scripts from there.

### The settings file

`dosi-dosi.ini` is rewritten whenever you change something in the menu: shown systems, arrangement, arcade clones, both button combos, and the Video, Controller and System settings. Every line notes the values it accepts.

Edit it by hand and restart: the menu applies it on the next start. It only does so when the file was really edited, so changes you make directly in `MiSTer.ini` are never overwritten.


## Uninstall

In the menu go to **Settings → Uninstall**, or run **dosi-dosi-uninstall** from the Scripts page.

- **Remove, keep box art** keeps your box art, screenshots and `dosi-dosi.ini`, so a later install picks everything up again.
- **Remove everything** deletes the whole `dosi-dosi` folder too.

Either way the MiSTer restarts with the stock menu, and:
- the start block in `user-startup.sh` and the early start script are removed,
- every line dosi-dosi changed in `MiSTer.ini` is restored, along with the Samba and time zone state and any per-system shadow masks it set aside.

Your games, cores and saves are never touched.


## Files in this repository

| Path | What it is |
|---|---|
| `Scripts/dosi-dosi.py` | The menu. One file with the fonts, icons, system catalog and the early-start helper built in. |
| `Scripts/dosi-dosi-install.sh`, `Scripts/dosi-dosi-uninstall.sh` | Install and uninstall. |
| `Scripts/dosi-dosi-start.sh` | Back to dosi-dosi from the stock menu. |
| `Scripts/dosi-dosi-tools.sh`, `Scripts/dosi-dosi-update.sh` | Run Update All and mark what it added as new. |
| `fonts/shidosi-Regular.ttf`, `fonts/shidosi-Bold.ttf` | The shidosi pixel font (7 px capitals; 1:1 at size 10), for design tools. |
| `icons/*.svg` | The pixel-art system icons, for design tools. |
| `src/fast_switch.c` | Source of the early-start helper. Build: `zig cc -target arm-linux-musleabihf -mcpu=cortex_a9 -Os -static -s -o fast_switch fast_switch.c` |
| `docs/` | Screenshots for this page. |


## Known limitations

- At power-on the stock menu is visible for about one second: the MiSTer draws it before anything else can run.
- Box art matching uses No-Intro and Redump file names; differently named files may not find their art.
- Screenshots taken in a game are the raw core picture, without the shadow mask.
- If something goes wrong, the log is at `/media/fat/dosi-dosi/dosi-dosi.log`.


## Credits

- [MiSTer FPGA](https://github.com/MiSTer-devel) and everyone who builds its cores.
- Box art and logos: [libretro-thumbnails](https://github.com/libretro-thumbnails). Game data: [libretro-database](https://github.com/libretro/libretro-database).
- Shadow masks: [MiSTer-devel/ShadowMasks_MiSTer](https://github.com/MiSTer-devel/ShadowMasks_MiSTer).
- Fonts and icons: original pixel art made for dosi-dosi.

dosi-dosi is an independent project and is not affiliated with the MiSTer project.

## License

dosi-dosi © 2026 Roland Hidvegi. It is **free to download and use** for personal, non-commercial use.

It is **not open source**: modifying it, reusing any part of it (code, fonts, icons, artwork), redistributing it or selling it is not allowed without written permission. Please get it only from this repository — sharing the link is welcome.

See [LICENSE](LICENSE) for the full terms. Bug reports and suggestions are welcome in Issues.
