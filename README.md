# DupPickTool

**Find duplicate and similar pictures, compare them side by side, and sort them out safely.**
Windows desktop program written in plain Python — **no external packages**, no network access, no telemetry.

## Features

- **Four kinds of matches**
  - *Identical file* – byte-for-byte the same
  - *Identical image* – same pixels, different file (e.g. the same picture saved as BMP and PNG)
  - *Similar image* – resized, re-compressed, optionally rotated or mirrored versions
  - *Similar file* – partly matching content of any other file type (up to 20 MB, optional)
- **Fast on big collections** – indexed matching (checked against exhaustive comparison: no matches are lost),
  multi-core analysis, an SQLite signature cache so unchanged pictures are not analysed twice, and an optional
  "Fast JPG" mode (Windows WIC codec).
- **Mark duplicates** – one click marks the copies and keeps the best one
  (higher resolution → lossless format → larger file → name without "(1)" / "copy" → shorter name → older file).
  Nothing is deleted until you press *Delete*.
- **Compare** – preview, red **difference overlay** (small shifts, tilt and zoom are compensated automatically),
  full-screen two-sided viewer with zoom and a 1:1 mode.
- **Safe deletion** – Recycle Bin by default; permanent deletion only with *Shift + Del* and an explicit warning.
- **Sorter** (second window) – a picture browser: click to select, then copy / move / delete.
  *Import duplicates* takes over every picture of the duplicate groups found in the main window.
- English and Hungarian user interface.
- Formats: JPG, PNG, BMP, GIF, TIFF, WebP (see below).

## Requirements

- **Windows 10 / 11** (uses the built-in GDI+, WIC and Recycle Bin; other systems are not supported).
- To run from source or to build: **Python 3.9+** with Tcl/Tk (the python.org installer includes it). Developed with 3.14.

### WebP pictures

Windows can only read WebP with Microsoft's free **"WebP Image Extensions"** add-on. It is *not* bundled with
this program. If it is missing, DupPickTool skips the WebP files, tells you, and offers to open the Microsoft Store page
(<https://apps.microsoft.com/detail/9pg2dk419drg>). After installing it, load the folder / start the search again.

## Run from source

```
python kep_osszehasonlito.py
```

Keep `valogato.py` (the Sorter) in the same folder.

## Build the .exe

Double-click **`Build.bat`** (or run it from a command prompt):

| Command | Result |
|---|---|
| `Build.bat` | folder build: `dist\DupPickTool\DupPickTool.exe` (starts faster, fewer antivirus false alarms) |
| `Build.bat single` | single file: `dist\DupPickTool.exe` |

The script checks for Python 3.9+, creates a private virtual environment in `build\venv`, installs
[PyInstaller](https://pyinstaller.org) there (nothing is installed into your system Python), builds the program and prints the
SHA-256 of the result. Set `NOPAUSE=1` to skip the final "press any key".

> The executable is **not code-signed**. Windows SmartScreen or an antivirus may warn about it — this is common for
> PyInstaller programs. Publish the SHA-256 hash next to your release and build it yourself if in doubt.

## Quick start

1. Extract the downloaded `.zip` archive and run **`DupPickTool.exe`** (keep the `_internal` folder next to it).
2. **Add folder** (or **Add files**), set the similarity threshold, press **Start**.
3. Click a result to preview it; **Show differences** highlights what changed.
4. **Mark duplicates**, check the marks, then **Delete** (Recycle Bin).

The built-in **Help** button explains every control, key and mouse action.

## Speed measurement (optional)

```
python meres.py "C:\Pictures" [sample size]
```

Read-only: measures analysis speed on a random sample and estimates the time of a full search.

## Where files are stored

| What | Where |
|---|---|
| Language | `%APPDATA%\KepOsszehasonlito\settings.json` |
| Signature cache (may be deleted any time) | `%APPDATA%\KepOsszehasonlito\signatures.db` |
| Sorter settings | `valogato_beallitasok.json` next to the program (your user folder if that is not writable) |

## Please note

- Similar is not the same. Always look at the preview before deleting — quality is judged from resolution, format,
  file size and name, **not** from sharpness.
- The software is provided "as is", without warranty (see the license).

## Third-party code and licenses

The source code uses only the Python standard library and components that ship with Windows (GDI+, WIC, Shell);
no third-party source code is included. A built `.exe` additionally contains the Python runtime (PSF License) and
Tcl/Tk (BSD-style license), packed by PyInstaller (GPL-2.0-or-later with an exception that allows the packed program
to be distributed under any license).

## License

[MIT](LICENSE) — © 2026 szabiz

### Screenshots

![](DupPickTool_1.jpg)


![](DupPickTool_2.jpg)


![](DupPickTool_4.jpg)
