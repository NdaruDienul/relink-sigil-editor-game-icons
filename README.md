# Relink Sigil Editor (game icons)

**Private copy. The icons in `data/ikon` are from the game and belong to Cygames. Do not make this repository public.**

Windows app that makes sigils, summons and imbued traits for Granblue Fantasy: Relink v2.1.1. Solo play only.

## Build

Needs Windows 10/11 64-bit and an internet connection. Python does not have to be installed.

1. Download this repository.
2. Run `install.bat`. It downloads the official portable Python 3.11.9 from nuget.org (checked by SHA-256), installs the packages from `requirements.txt` in a temporary folder, runs PyInstaller and removes the temporary folder.
3. The app is in the `App` folder.

To run it without building: `python relink\ui.py` (needs PySide6-Essentials).

## What it does on your PC

- **Add** backs up the saves, then writes a new save file (`core.py`, `tulis.py`, `format.py`).
- **Swap** edits items in the memory of the running game and calls the game's own function so the change is saved (`live.py`, `memori.py`).
- **Easy Loop** changes one timing value for Zeta in memory. A small helper process clears her "pressed too early" mark (`loop.py`, `keeper.py`).
- It has no network code. It does not change the game's own files.

`_internal\base_library.zip` in the release is Python's standard library, added by PyInstaller.

## Credits

See `licenses/NOTICES.txt`. AI-assisted (Claude). Bug reports: ndarudienul on Discord.

Unofficial fan-made tool. Granblue Fantasy: Relink belongs to Cygames.
