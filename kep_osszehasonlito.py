# -*- coding: utf-8 -*-
"""
DupPickTool 1.0 – kép- és fájl-összehasonlító
Csak a Python alapkönyvtárát és a Windows beépített GDI+ komponensét használja.
Nincs külső csomag, nincs átvett forráskód.

MIT License

Copyright (c) 2026 szabiz

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""
import csv
import ctypes
import ctypes.util
import hashlib
import json
import math
import multiprocessing
import operator
import os
import queue
import random
import re
import sqlite3
import subprocess
import sys
import threading
import time
import traceback
import tkinter.font
import tkinter as tk
import uuid
import webbrowser
from bisect import bisect_right
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from concurrent.futures.process import BrokenProcessPool
from tkinter import filedialog, messagebox, ttk

WINDOWS = sys.platform == "win32"
IMAGE_EXT = {".jpg", ".jpeg", ".jpe", ".jfif", ".bmp", ".dib", ".png", ".gif", ".tif", ".tiff", ".webp"}
SIMILAR_FILE_LIMIT = 20 * 1024 * 1024   # hasonlóság-vizsgálat egyéb fájloknál eddig a méretig
BLOCK = 1024 * 1024


APP_NAME = "DupPickTool"
VERSION = "1.0"                # a projekt végéig 1.0 marad
LICENSE_TEXT = __doc__[__doc__.index("MIT License"):].strip() if __doc__ and "MIT License" in __doc__ \
    else "MIT License - see the LICENSE file."

# ───────────────────────── nyelvek ─────────────────────────

LANG = "en"
LANGUAGES = {"English": "en", "Magyar": "hu"}
TEXT = {   # kulcs: (angol, magyar)
    "title": ("Photo and File Comparer", "Kép- és fájl-összehasonlító"),
    "add_folder": ("Add folder", "Mappa hozzáadása"),
    "add_files": ("Add files", "Fájlok hozzáadása"),
    "remove_folder": ("Remove selected", "Kijelöltek elvétele"),
    "pick_files": ("Select files", "Fájlok kiválasztása"),
    "type_images": ("Pictures", "Képek"),
    "type_all": ("All files", "Minden fájl"),
    "files_added": ("{n} file(s) added. Press Start.", "{n} fájl hozzáadva. Nyomd meg az Indítás gombot."),
    "about": ("About", "Egyéb"),
    "about_license": ("License: MIT", "Licenc: MIT"),
    "about_dedication": ("Dedicated to Gabi", "Gabinak ajánlva"),
    "two_files": ("Compare two files…", "Két fájl összevetése…"),
    "recursive": ("Subfolders", "Almappák is"),
    "images": ("Similar images", "Hasonló képek"),
    "rotations": ("Rotated/mirrored", "Forgatott/tükrözött is"),
    "other": ("Other files too", "Egyéb fájlok is"),
    "pics_only": ("Pictures only", "Csak képek"),
    "no_ask": ("Don't ask", "Ne kérdezzen"),
    "threshold": ("Threshold:", "Küszöb:"),
    "stop": ("Stop", "Leállítás"),
    "start": ("Start", "Indítás"),
    "clear": ("Clear list", "Lista ürítése"),
    "cleared": ("List cleared. No file was deleted from the computer.",
                "A lista kiürítve. A gépről semmi nem törlődött."),
    "diff_aligned": ("(movement compensated)", "(elmozdulás kiegyenlítve)"),
    "delete": ("Delete", "Törlés"),
    "marked": ("Marked: {n}", "Megjelölve: {n}"),
    "language": ("Language:", "Nyelv:"),
    "help": ("Help", "Súgó"),
    "sorter": ("Sorter", "Válogató"),
    "open": ("Open", "Megnyitás"),
    "open_folder": ("Open folder", "Mappa megnyitása"),
    "export": ("Save as CSV", "Mentés CSV-be"),
    "col_file": ("File", "Fájl"),
    "col_score": ("Match", "Egyezés"),
    "col_size": ("Size", "Méret"),
    "col_folder": ("Folder", "Mappa"),
    "col_dims": ("Dimensions", "Képméret"),
    "p_info": ("Reading picture dimensions", "Képméretek beolvasása"),
    "prev_first": ("First item of group", "Csoport első eleme"),
    "prev_sel": ("Compared file", "Összehasonlított fájl"),
    "ready": ("Add a folder or files, then start the search.", "Adj hozzá mappát vagy fájlokat, majd indítsd a keresést."),
    "stopped": ("Stopped.", "Leállítva."),
    "error_status": ("Error: {e}", "Hiba: {e}"),
    "error": ("Error", "Hiba"),
    "no_folder_title": ("Nothing to search", "Nincs mit vizsgálni"),
    "no_folder": ("Add at least one folder or file first.", "Előbb adj hozzá legalább egy mappát vagy fájlt."),
    "first_file": ("First file", "Első fájl"),
    "second_file": ("Second file", "Második fájl"),
    "comparing": ("Comparing…", "Összevetés…"),
    "comparison": ("Comparison", "Összevetés"),
    "done": ("Done.", "Kész."),
    "summary": ("Done: {files} files, {groups} groups, {errors} errors.",
                "Kész: {files} fájl, {groups} csoport, {errors} hiba."),
    "unreadable_title": ("Unreadable files", "Nem olvasható fájlok"),
    "more": ("… and {n} more", "… és még {n}"),
    "group": ("{n}. {kind} ({count} files)", "{n}. {kind} ({count} db)"),
    "same_file": ("IDENTICAL FILE", "AZONOS FÁJL"),
    "same_image": ("IDENTICAL IMAGE", "AZONOS KÉP"),
    "sim_image": ("SIMILAR IMAGE", "HASONLÓ KÉP"),
    "sim_file": ("SIMILAR FILE", "HASONLÓ FÁJL"),
    "opt_cache": ("Cache", "Gyorsítótár"),
    "opt_cores": ("All cores", "Több mag"),
    "opt_fast": ("Fast JPG", "Gyors JPG"),
    "p_list": ("Listing files", "Fájlok összegyűjtése"),
    "p_cache": ("Reading cache", "Gyorsítótár olvasása"),
    "eta_wait": ("estimating time…", "idő becslése…"),
    "eta_step": ("this step: {t} left", "ebből a lépésből hátra: {t}"),
    "eta_all": ("whole search: about {t} left", "a teljes keresésből hátra: kb. {t}"),
    "elapsed": ("elapsed {t}", "eltelt {t}"),
    "t_sec": ("{s} s", "{s} mp"),
    "t_min": ("{m} min", "{m} perc"),
    "t_hour": ("{h} h {m:02d} min", "{h} óra {m:02d} perc"),
    "took": ("{summary}   Time: {t}, from cache: {cached}.", "{summary}   Idő: {t}, tárból: {cached}."),
    "mark_dups": ("Mark duplicates", "Másodpéldányok jelölése"),
    "unmark": ("Unmark", "Jelölés megszüntetése"),
    "unmark_title": ("Remove marks", "Jelölések megszüntetése"),
    "unmark_ask": ("Which marks should be removed?\n\nAll marks: {total}\nOn fully highlighted (blue) rows: {n}",
                   "Melyik jelöléseket szüntessem meg?\n\nÖsszes jelölés: {total}\nA kékkel kijelölt sorokon: {n}"),
    "unmark_btn_all": ("All", "Mind"),
    "unmark_btn_sel": ("Highlighted only", "Csak teljesen kijelöltek"),
    "unmark_empty": ("There are no marks.", "Nincs egyetlen jelölés sem."),
    "unmark_none_sel": ("None of the highlighted files is marked. Nothing was changed.",
                        "A kijelölt sorok közül egyik sincs megjelölve. Semmi nem változott."),
    "unmarked": ("{n} mark(s) removed. No file was deleted.", "{n} jelölés megszüntetve. Fájl nem törlődött."),
    "ask_clear": ("Clear the whole list?\nResults, marks and added folders/files are removed from the program.\n"
                  "Nothing is deleted from the computer.",
                  "Kiürítsem az egész listát?\nA találatok, jelölések és a hozzáadott mappák/fájlok kikerülnek a programból.\n"
                  "A gépről semmi nem törlődik."),
    "ask_remove": ("Remove {n} selected folder(s)/file(s) from the search list?\nNothing is deleted from the computer.",
                   "Elvegyem a kijelölt {n} mappát/fájlt a keresési listából?\nA gépről semmi nem törlődik."),
    "p_quality": ("Comparing quality", "Minőség összevetése"),
    "dups_title": ("Mark duplicates", "Másodpéldányok jelölése"),
    "dups_ask": ("There are SIMILAR pictures too. Similar is not always the same picture "
                 "(burst shots, edited versions).\n\nWhich ones should be marked? The best quality is always kept.",
                 "HASONLÓ képek is vannak. A hasonló nem mindig ugyanaz a kép "
                 "(sorozatfotó, szerkesztett változat).\n\nMelyeket jelöljem? A legjobb minőségű mindig megmarad."),
    "dups_exact": ("Identical only (safe)", "Csak az azonosak (biztonságos)"),
    "dups_all": ("Similar too", "A hasonlók is"),
    "dups_done": ("{n} duplicate(s) marked ({size}), the best one is kept. Nothing is deleted yet.",
                  "{n} másodpéldány megjelölve ({size}), a legjobb megmarad. Még semmi nem törlődött."),
    "dups_none": ("There is nothing to mark.", "Nincs mit megjelölni."),
    "dups_off": ("Marks removed.", "A jelölések visszavonva."),
    "p_quick": ("Quick pre-check", "Gyors előszűrés"),
    "p_full": ("Full check (SHA-256)", "Teljes ellenőrzés (SHA-256)"),
    "p_analyse": ("Analysing images", "Képek elemzése"),
    "p_pixels": ("Comparing pixels", "Képpontok összevetése"),
    "p_pair": ("Matching images", "Képek párosítása"),
    "p_other": ("Analysing other files", "Egyéb fájlok elemzése"),
    "p_pair_other": ("Matching files", "Fájlok párosítása"),
    "pixels": ("{w} x {h} pixels", "{w} x {h} képpont"),
    "enlarged": (" (enlarged {k}x)", " ({k}x nagyítva)"),
    "no_preview": ("(no preview: {e})", "(nincs előnézet: {e})"),
    "unreadable": ("(cannot read: {e})", "(nem olvasható: {e})"),
    "binary": ("(binary file, no preview)", "(bináris fájl, nincs előnézet)"),
    "c_same": ("RESULT: byte-for-byte IDENTICAL files (100%).", "EREDMÉNY: bájtra pontosan AZONOS fájlok (100%)."),
    "c_differ": ("The files DIFFER at byte level.", "A fájlok bájtszinten KÜLÖNBÖZNEK."),
    "c_resolution": ("Resolution: {a}  /  {b}", "Felbontás: {a}  /  {b}"),
    "c_pixels": ("RESULT: the IMAGE is pixel-for-pixel identical (100%).", "EREDMÉNY: a KÉP képpontra azonos (100%)."),
    "c_visual": ("RESULT: visual similarity about {score:.1f}% – {word}.",
                 "EREDMÉNY: vizuális hasonlóság kb. {score:.1f}% – {word}."),
    "w_almost": ("almost the same image", "szinte ugyanaz a kép"),
    "w_very": ("very similar", "nagyon hasonló"),
    "w_partly": ("partly similar", "részben hasonló"),
    "w_different": ("different images", "eltérő képek"),
    "c_not_image": ("Cannot be read as an image: {e}", "Képként nem olvasható: {e}"),
    "c_too_big": ("Too large to measure content similarity (over 20 MB).",
                  "A tartalmi hasonlóság méréséhez túl nagyok (20 MB felett)."),
    "c_content": ("RESULT: content match about {score:.1f}%.", "EREDMÉNY: tartalmi egyezés kb. {score:.1f}%."),
    "webp_missing": ("The WebP codec is not installed in Windows (Microsoft \"WebP Image Extensions\").",
                     "A Windowsban nincs telepítve a WebP kodek (Microsoft „WebP Image Extensions”)."),
    "webp_error": ("WebP read error: {e}", "WebP olvasási hiba: {e}"),
    "webp_title": ("WebP pictures", "WebP képek"),
    "webp_ask": ("{n} WebP picture(s) were skipped: the WebP codec is not installed in Windows.\n\n"
                 "It is a free Microsoft add-on:\n"
                 "• Microsoft Store → search for \"WebP Image Extensions\" (publisher: Microsoft Corporation)\n"
                 "• or this link: {url}\n\n"
                 "After installing, load the folder / start the search again "
                 "(if it still does not work, restart the program).\n\n"
                 "Open the Microsoft Store page now?",
                 "{n} WebP képet kihagytam: a Windowsban nincs telepítve a WebP kodek.\n\n"
                 "Ingyenes Microsoft-bővítmény:\n"
                 "• Microsoft Store → keresd: \"WebP Image Extensions\" (kiadó: Microsoft Corporation)\n"
                 "• vagy ez a link: {url}\n\n"
                 "Telepítés után töltsd be újra a mappát / indítsd újra a keresést "
                 "(ha mégsem működik, indítsd újra a programot).\n\n"
                 "Megnyissam most a Microsoft Store oldalát?"),
    "webp_nonwin": ("{n} WebP picture(s) were skipped: WebP is supported on Windows only.",
                    "{n} WebP képet kihagytam: a WebP csak Windowson támogatott."),
    "gdi_missing": ("GDI+ is not available on this system.", "A GDI+ nem érhető el ezen a rendszeren."),
    "gdi_error": ("{name} failed (GDI+ code: {code})", "{name} hiba (GDI+ kód: {code})"),
    "bin_failed": ("Could not move to the Recycle Bin (code: {code})", "Nem sikerült a Lomtárba helyezni (kód: {code})"),
    "bin_windows": ("The Recycle Bin function works on Windows only.", "A Lomtár funkció csak Windowson működik."),
    "unavailable": ("Not available", "Nem elérhető"),
    "nothing_title": ("Nothing marked", "Nincs megjelölt fájl"),
    "nothing": ("Mark files first: click the circle before the name, or Ctrl + left click on the file.",
                "Előbb jelölj meg fájlokat: kattints a név előtti körre, vagy Ctrl + bal kattintás a fájlon."),
    "confirm": ("Confirm", "Megerősítés"),
    "ask_bin_all": ("Move {n} file(s) to the Recycle Bin?", "{n} fájl kerüljön a Lomtárba?"),
    "ask_permanent": ("PERMANENTLY delete {n} file(s)?\nThey will NOT go to the Recycle Bin and cannot be restored.",
                      "{n} fájl VÉGLEGES törlése?\nNEM kerülnek a Lomtárba, és nem állíthatók vissza."),
    "last_copy": ("⚠  WARNING!  You are about to delete the LAST copy too!\n"
                  "Groups where no file will remain: {n}\nDo you really want to delete them?",
                  "⚠  FIGYELEM!  Az UTOLSÓ példányt is törölni akarod!\n"
                  "Csoportok, ahol egy fájl sem marad: {n}\nBiztosan törlöd?"),
    "ok": ("OK", "OK"),
    "cancel": ("Cancel", "Mégse"),
    "close": ("Close", "Bezárás"),
    "binned": ("{n} file(s) moved to the Recycle Bin.", "{n} fájl a Lomtárba került."),
    "removed": ("{n} file(s) permanently deleted.", "{n} fájl véglegesen törölve."),
    "csv_header": ("Group;Type;Match %;Path", "Csoport;Típus;Egyezés %;Útvonal"),
    "csv_saved": ("CSV saved.", "CSV elmentve."),
    "show_diff": ("Show differences", "Változások mutatása"),
    "full": ("Full screen", "Teljes képernyő"),
    "full_ref": ("REFERENCE", "REFERENCIA"),
    "full_other": ("Compared picture", "Összevetett kép"),
    "full_pos": ("Group {g}/{groups}   •   picture {i}/{count} in group", "{g}/{groups}. csoport   •   {i}/{count}. kép a csoportban"),
    "full_keys": ("Wheel, ↑ ↓, Page Up/Down: browse    + / −: zoom    0: fit    1: 100%    drag: move    Del: right picture to Recycle Bin    Shift+Del: permanently    D: differences    P: pictures only    Esc: close",
                  "Görgő, ↑ ↓, Page Up/Down: lapozás    + / −: nagyítás    0: ablakméret    1: 100%    húzás: mozgatás    Del: jobb oldali kép a Lomtárba    Shift+Del: végleg    D: változások    P: csak képek    Esc: bezárás"),
    "zoom_in": ("+", "+"),
    "zoom_out": ("−", "−"),
    "zoom_fit": ("Fit window", "Ablakméret"),
    "zoom_native": ("100% (1:1)", "Eredeti 100%"),
    "full_first": ("This is the first picture.", "Ez az első kép."),
    "full_last": ("This is the last picture.", "Ez az utolsó kép."),
    "full_empty": ("There is nothing to browse. Run a search first.", "Nincs mit lapozni. Előbb futtass keresést."),
    "diff_result": ("Changed pixels: {p}% (red)", "Eltérő képpontok: {p}% (piros)"),
    "diff_none": ("No visible difference.", "Nincs látható eltérés."),
    "diff_pick": ("Highlight another file of the group to see differences.",
                  "A változásokhoz emeld ki a csoport egy másik fájlját."),
    "diff_images": ("Differences can be shown for images only.", "Változás csak képeknél mutatható."),
    "diff_aspect": ("Different aspect ratio: the result is unreliable.",
                    "Eltérő oldalarány: az eredmény nem megbízható."),
    "diff_working": ("Calculating differences…", "Változások számítása…"),
    "help_text": (
        """HOW TO USE
1. Add folder: choose a folder (repeat for more).
   Add files: select any number of files at once (Ctrl or Shift + click,
   Ctrl + A). The file window shows only pictures, or every file type if
   "Other files too" is ticked. Folders and files can be mixed.
   Remove selected (or Del in this list) only takes entries off the list.
2. Set the options and the similarity threshold. Only pictures are searched,
   unless "Other files too" is ticked.
3. Press Start.

GROUP TYPES (the first, 100% item of each group is the sample: the
best quality, largest file; the others are measured against it)
IDENTICAL FILE – byte-for-byte the same.
IDENTICAL IMAGE – same pixels, different file.
SIMILAR IMAGE – resized or re-compressed version.
SIMILAR FILE – partly matching content (up to 20 MB).

MOUSE
Left click – highlight and preview only.
Shift + click or Shift + Up/Down – highlight several files.
Clicking a circle of a highlighted file marks / unmarks all of them.
Click on the circle – mark / unmark.
Ctrl + left click anywhere on the file – mark / unmark.
Double click on the file – open with the Windows program.

COLUMNS
Click a column title – sort the groups; click again to reverse.
Only the order of the groups changes, not the order inside a group. The top
(100%) file of each group counts. For "Match" (the top one is always 100%)
the best other match of the group counts.
Drag a column title left or right – move the column.
Drag the line between titles – change the width; double click it – fit.
The order and widths are remembered. Shift + wheel scrolls sideways.

KEYBOARD
Space – mark / unmark the highlighted file(s).
Ctrl + A – highlight (blue) every file; the circles do not change.
Unmark button – asks: All / Highlighted only / Cancel.
Clear list – empties the program, nothing is deleted from disk.
Del (or the Delete button with the bin) – marked files to the Recycle Bin.
Shift + Del or Ctrl + Shift + Del – delete marked files PERMANENTLY.
"Don't ask" (next to the Delete button, off at every start):
off – the program asks OK / Cancel before EVERY deletion (Recycle Bin
and permanent), before Unmark, Clear list and Remove selected.
on – no questions, except when the LAST copy would be deleted too
(every file of a group): then a red-yellow warning appears.

PREVIEW BUTTONS
Show differences – red marks on the highlighted picture.
Pictures only – hides the captions so the pictures are as large as possible.
Full screen – large two-sided comparison.

DIFFERENCES
Press "Show differences" above the preview: the highlighted image
is compared with the first item of its group. Differing areas are red.
Small camera movement, tilt and zoom are compensated automatically.
Objects that really moved stay red. Drag the divider to enlarge previews.
Landscape pictures are shown one above the other, portrait ones side by side.
If you highlight the first item, the next one of the group is shown second.

FULL SCREEN
Press "Full screen": the reference (first item of the group) stays on
the left, the similar files appear on the right one by one. After the
last one the next group follows with its own reference.
Mouse wheel, Up/Down arrows, Page Up/Page Down – browse.
Del – the RIGHT picture goes to the Recycle Bin.
Shift + Del – the right picture is deleted permanently.
D – differences on / off.   P – pictures only.   Esc – close.
Buttons at the bottom right (or keys + / - / 0 / 1, Ctrl + wheel): zoom in,
zoom out, back to the window size, and the native 100% size (1:1, one
image pixel = one screen pixel, however small or large the picture is).
Zoom in / out and "Fit window" act on BOTH pictures together; in the
100% mode each picture shows its own native size.
If a picture is larger than its half of the screen, scroll bars appear.
You can also grab a picture with the left mouse button and drag it:
both pictures move together (hold Ctrl to move only the one you drag).

MARK DUPLICATES (button at the bottom)
Fills the circles of the duplicates and leaves the best one unmarked:
1. higher resolution, 2. lossless format (PNG, TIFF, BMP) before JPG,
3. larger file, 4. a name without "(1)" or "copy", then the shorter
name and the older file.
If there are similar pictures, it asks whether to mark only identical
ones (safe) or similar ones too. "Similar other files" are never marked
automatically. Nothing is deleted until you press Delete.
Press the button again to remove these marks. Always check the preview:
quality is judged from these properties, not from sharpness.

UNMARK (button at the bottom; asks unless "Don't ask" is ticked)
If files are highlighted in blue, only their marks are removed (a
highlighted group title means all its files). If nothing is highlighted,
ALL marks are removed. To remove the highlight press Esc or click on the
empty area of the list. Nothing is deleted.

LARGE COLLECTIONS
With tens of thousands of pictures the search can take a long time
(from minutes to hours, depending on the computer and picture size).
The bottom line shows the elapsed and the estimated remaining time;
the estimate becomes more accurate as the search goes on. Stop works
at any time, and with Cache on the finished analysis is not lost.
A HIGHER threshold makes only the MATCHING step faster (a lot above
85%); reading and analysing the pictures takes the same time.
Below about 75% matching becomes much slower and less accurate.

SPEED SWITCHES (after the threshold)
Cache – remembers analysed pictures; unchanged files are not analysed
again. Stored in %APPDATA%\\KepOsszehasonlito\\signatures.db
(it may be deleted at any time).
All cores – analyses pictures on several processor cores at once.
Fast JPG – reads JPG files at reduced size with the Windows WIC codec.
Results can differ by a few tenths of a percent; if WIC fails, the
normal method is used. It has its own cache entries.

ABOUT
Program name, version, license and dedication.

SORTER (button at the top, between Language and Help)
A picture browser and sorter (file: valogato.py). Load folder: any folder,
with or without subfolders; only pictures are loaded. Import
duplicates: takes over every picture of the duplicate groups found in the main window
(marked or not).
Click on a picture – it fades = selected; click again = deselected.
Shift + click – range. Ctrl + A – all. Esc – none. Double click – open.
The slider (or Ctrl + wheel) sets the picture size.
Order (next to Clear list) – name A–Z / Z–A, dimensions or file size, smaller or
larger first. Remembered.
Pictures only – hides the file names.
Tight rows – a row is only as high as its tallest picture (removes the white gaps
where a row has no portrait picture).
Smaller portraits – portrait pictures are shown smaller, so landscape and
portrait ones leave less white space.
Copy / Cut – the selected pictures are copied / moved to a folder you choose.
Delete (Del) – Recycle Bin. Shift + Del – permanent, always with a warning.
"Don't ask" only switches off the question before the Recycle Bin.
Square view – shows the middle of every picture as a square.
Settings are kept in %APPDATA%\\KepOsszehasonlito\\valogato_beallitasok.json

IMPORTANT
The percentage is an estimate: check the preview before deleting.
Do not delete files inside program folders (for example _internal).
Image formats: JPG, BMP, PNG, GIF, TIFF, WebP (WebP needs the free Microsoft
"WebP Image Extensions" from the Microsoft Store; the program offers it if missing).""",
        """HASZNÁLAT
1. Mappa hozzáadása: válassz egy mappát (több is hozzáadható).
   Fájlok hozzáadása: egyszerre tetszőleges számú fájl kijelölhető
   (Ctrl vagy Shift + kattintás, Ctrl + A). A megnyíló ablak csak képeket
   mutat, vagy minden fájltípust, ha az "Egyéb fájlok is" be van ikszelve.
   Mappák és fájlok együtt is lehetnek a listában.
   Kijelöltek elvétele (vagy Del ebben a listában): csak a listából veszi ki.
2. Állítsd be a kapcsolókat és a hasonlósági küszöböt. Csak a képek között
   keres, hacsak be nem ikszeled az "Egyéb fájlok is" kapcsolót.
3. Nyomd meg az Indítás gombot.

CSOPORTTÍPUSOK (minden csoport első, 100%-os eleme a minta: a legjobb
minőségű, nagyobb fájl; a többit ehhez méri)
AZONOS FÁJL – bájtra ugyanaz.
AZONOS KÉP – ugyanazok a képpontok, más fájl.
HASONLÓ KÉP – átméretezett vagy újratömörített változat.
HASONLÓ FÁJL – részben egyező tartalom (20 MB-ig).

EGÉR
Bal kattintás – csak kékkel kiemel és előnézetet mutat.
Shift + kattintás vagy Shift + fel/le nyíl – több fájl kiemelése.
Egy kiemelt fájl körére kattintva mind megjelölődik / visszavonódik.
Kattintás a körön – megjelölés / visszavonás.
Ctrl + bal kattintás bárhol a fájlon – megjelölés / visszavonás.
Dupla kattintás a fájlon – megnyitás a Windows programjával.

OSZLOPOK
Kattintás az oszlop nevén – a csoportok rendezése; újabb kattintás: fordítva.
Csak a csoportok sorrendje változik, a csoporton belüli nem. A csoport felső
(100%-os) fájlja számít. Az "Egyezés" oszlopnál (a felső mindig 100%) a
csoport legjobb további egyezése számít.
Az oszlop nevét balra-jobbra húzva – az oszlop áthelyezése.
A nevek közti vonalat húzva – szélesség; dupla kattintás rajta – igazítás.
A sorrendet és a szélességet megjegyzi. Shift + görgő: vízszintes görgetés.


BILLENTYŰK
Szóköz – a kiemelt fájl(ok) megjelölése / visszavonása.
Ctrl + A – minden fájl kék kijelölése; a jelölőkörök nem változnak.
Jelölés megszüntetése gomb – Mind / Csak teljesen kijelöltek / Mégse.
Lista ürítése – kiüríti a programot, a gépről semmit nem töröl.
Del (vagy a kosaras Törlés gomb) – a megjelöltek a Lomtárba.
Shift + Del vagy Ctrl + Shift + Del – a megjelöltek VÉGLEGES törlése.
"Ne kérdezzen" (a Törlés gomb mellett, induláskor üres):
üresen – OK / Mégse kérdés MINDEN törlés (Lomtár és végleges), a
Jelölés megszüntetése, a Lista ürítése és a Kijelöltek elvétele előtt.
beikszelve – nem kérdez, kivéve ha az UTOLSÓ példányt is törölnéd
(egy csoport minden fájlját): ekkor sárga-piros figyelmeztetés jön.

ELŐNÉZET GOMBOK
Változások mutatása – pirossal jelöli a kiemelt kép eltéréseit.
Csak képek – elrejti az aláírásokat, hogy a képek a lehető legnagyobbak legyenek.
Teljes képernyő – nagy, kétoldalas összehasonlítás.

VÁLTOZÁSOK
Nyomd be az előnézet feletti "Változások mutatása" gombot: a kiemelt
kép a csoportja első elemével lesz összevetve. Az eltérés piros.
A kis kameramozgást, döntést és nagyítást a program kiegyenlíti.
A valóban elmozdult tárgyak pirosak. Az elválasztó húzásával nagyítható.
A fekvő képek egymás alatt, az álló képek egymás mellett jelennek meg.
Ha az első elemet emeled ki, másodikként a csoport következő eleme látszik.

TELJES KÉPERNYŐ
Nyomd meg a "Teljes képernyő" gombot: bal oldalon a referencia (a csoport
első eleme) marad, jobb oldalon sorban jönnek a hasonló fájlok. Az utolsó
után a következő csoport jön a saját referenciájával.
Egérgörgő, fel/le nyíl, Page Up/Page Down – lapozás.
Del – a JOBB OLDALI kép a Lomtárba kerül.
Shift + Del – a jobb oldali kép végleges törlése.
D – változások be / ki.   P – csak képek.   Esc – bezárás.
A jobb alsó sarokban lévő gombok (vagy + / - / 0 / 1 billentyű, Ctrl + görgő):
nagyítás, kicsinyítés, vissza az ablakmérethez, és az eredeti 100%-os méret
(1:1, egy képpont = egy képernyőpont, bármilyen kicsi vagy nagy a kép).
A nagyítás, kicsinyítés és az "Ablakméret" MINDKÉT képre egyszerre hat;
a 100%-os módban mindkét kép a saját eredeti méretében látszik.
Ha egy kép nagyobb a képernyő rá eső felénél, görgetősávok jelennek meg.
A képet a bal egérgombbal meg is foghatod és húzhatod: mindkét kép együtt
mozog (Ctrl lenyomásával csak az a kép mozog, amelyiket húzod).

MÁSODPÉLDÁNYOK JELÖLÉSE (gomb alul)
Kitölti a másodpéldányok körét, a legjobbat jelöletlenül hagyja:
1. nagyobb felbontás, 2. veszteségmentes formátum (PNG, TIFF, BMP) a
JPG előtt, 3. nagyobb fájl, 4. "(1)" vagy "másolat" nélküli név, majd a
rövidebb név és a régebbi fájl.
Ha vannak hasonló képek, megkérdezi, hogy csak az azonosakat (ez a
biztonságos) vagy a hasonlókat is jelölje. A "HASONLÓ FÁJL" csoportokat
sosem jelöli. Semmi nem törlődik, amíg a Törlést meg nem nyomod.
A gomb újabb megnyomása visszavonja ezeket a jelöléseket. Nézd meg az
előnézetet: a minőséget ezek alapján ítéli meg, nem az élesség alapján.

JELÖLÉS MEGSZÜNTETÉSE (gomb alul; kérdez, hacsak nincs "Ne kérdezzen")
Ha fájlok kékkel ki vannak emelve, csak azok jelölése szűnik meg (egy
kiemelt csoportcím a csoport összes fájlját jelenti). Ha semmi nincs
kiemelve, MINDEN jelölés megszűnik. A kiemelés megszüntetése: Esc, vagy
kattintás a lista üres részére. Semmi nem törlődik.

NAGY FÁJLTÖMEG
Több tízezer képnél a keresés sokáig tarthat (a géptől és a képek
méretétől függően percektől órákig). Az alsó sor mutatja az eltelt és a
becsült hátralévő időt; a becslés menet közben pontosodik. A Leállítás
bármikor használható, és bekapcsolt Gyorsítótárral az addigi elemzés
nem vész el.
A MAGASABB küszöb csak a PÁROSÍTÁS lépést gyorsítja (85% felett nagyon);
a képek beolvasása és elemzése ugyanannyi ideig tart.
Kb. 75% alatt a párosítás sokkal lassabb és pontatlanabb.

GYORSÍTÓ KAPCSOLÓK (a küszöb után)
Gyorsítótár – megjegyzi az elemzett képeket; a nem változott fájlt nem
elemzi újra. Helye: %APPDATA%\\KepOsszehasonlito\\signatures.db
(bármikor törölhető).
Több mag – egyszerre több processzormagon elemzi a képeket.
Gyors JPG – a JPG fájlokat a Windows WIC kodekkel kicsinyítve olvassa.
Az eredmény néhány tizedszázalékot eltérhet; ha a WIC nem megy, a
szokásos módszert használja. Külön tárbejegyzései vannak.

EGYÉB
A program neve, verziója, licence és az ajánlás.

VÁLOGATÓ (a gomb fent, a Nyelv és a Súgó között)
Képnézegető és szelektáló (fájl: valogato.py). Mappa betöltése: bármilyen
mappa, almappákkal vagy anélkül; csak a képek kerülnek be. Duplák
átvétele: a főablakban talált dupla-csoportok minden képét átveszi
(megjelölt vagy nem).
Kattintás a képre – elhalványodik = kijelölve; újabb kattintás = visszavonja.
Shift + kattintás – tartomány. Ctrl + A – mind. Esc – semmi. Dupla kattintás – megnyitás.
A csúszka (vagy Ctrl + görgő) a képméretet állítja.
Sorrend (a Lista ürítése mellett) – név A–Z / Z–A, méret vagy adatméret,
kisebb vagy nagyobb elöl. Megjegyzi.
Csak képek – elrejti a fájlneveket.
Szoros sorok – a sor csak a legmagasabb képe magasságú (eltűnik a fehér köz
ott, ahol a sorban nincs álló kép).
Álló képek kisebben – az álló képek kisebbek, így kevesebb a fehér köz.
Másolás / Kivágás – a kijelölt képek a választott mappába kerülnek (másolat / áthelyezés).
Törlés (Del) – Lomtár. Shift + Del – végleges, mindig figyelmeztetéssel.
A "Ne kérdezzen" csak a Lomtár előtti kérdést kapcsolja ki.
Négyzet nézet – minden kép közepét mutatja négyzet alakban.
A beállítások helye: %APPDATA%\\KepOsszehasonlito\\valogato_beallitasok.json

FONTOS
A százalék becslés: törlés előtt nézd meg az előnézetet.
Programmappák fájljait (pl. _internal) ne töröld.
Képformátumok: JPG, BMP, PNG, GIF, TIFF, WebP (a WebP-hez a Microsoft ingyenes
„WebP Image Extensions” bővítménye kell a Microsoft Store-ból; ha hiányzik, a program felajánlja)."""),
}


def tr(key, **values):
    text = TEXT[key][1 if LANG == "hu" else 0]
    return text.format(**values) if values else text


# ───────────────────────── beállítások ─────────────────────────

SETTINGS_FILE = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"),
                             "KepOsszehasonlito", "settings.json")


def load_settings():
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_setting(name, value):
    data = load_settings()
    data[name] = value
    try:
        os.makedirs(os.path.dirname(SETTINGS_FILE), exist_ok=True)
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f)
    except OSError:
        pass   # ha nem írható, a program működik, csak nem jegyzi meg a beállítást


def load_language():
    """Az utoljára választott nyelv; első indításkor (vagy hibás fájlnál) angol."""
    code = load_settings().get("language")
    return code if code in LANGUAGES.values() else "en"


def save_language(code):
    save_setting("language", code)


class Cancelled(Exception):
    pass


def check(cancel):
    if cancel is not None and cancel.is_set():
        raise Cancelled()


# ───────────────────────── képbeolvasás (GDI+) ─────────────────────────

class _StartupInput(ctypes.Structure):
    _fields_ = [("version", ctypes.c_uint32), ("callback", ctypes.c_void_p),
                ("no_thread", ctypes.c_int), ("no_codecs", ctypes.c_int)]


class _Rect(ctypes.Structure):
    _fields_ = [("x", ctypes.c_int), ("y", ctypes.c_int), ("w", ctypes.c_int), ("h", ctypes.c_int)]


class _BitmapData(ctypes.Structure):
    _fields_ = [("width", ctypes.c_uint), ("height", ctypes.c_uint), ("stride", ctypes.c_int),
                ("fmt", ctypes.c_int), ("scan0", ctypes.c_void_p), ("reserved", ctypes.c_void_p),
                ("padding", ctypes.c_byte * 256)]   # a libgdiplus (Linux) nagyobb szerkezetet használ


class Gdiplus:
    ARGB32 = 0x26200A

    def __init__(self):
        if WINDOWS:
            lib = ctypes.WinDLL("gdiplus")
        else:  # Linux/macOS: libgdiplus, ha telepítve van
            name = ctypes.util.find_library("gdiplus")
            if not name:
                raise OSError(tr("gdi_missing"))
            lib = ctypes.CDLL(name)
        P, PP = ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)
        I, U, F = ctypes.c_int, ctypes.c_uint, ctypes.c_float
        signatures = {
            "GdiplusStartup": [ctypes.POINTER(ctypes.c_size_t), ctypes.POINTER(_StartupInput), P],
            "GdipCreateBitmapFromFile": [P, PP],
            "GdipGetImageWidth": [P, ctypes.POINTER(U)],
            "GdipGetImageHeight": [P, ctypes.POINTER(U)],
            "GdipCreateBitmapFromScan0": [I, I, I, I, P, PP],
            "GdipGetImageGraphicsContext": [P, PP],
            "GdipSetInterpolationMode": [P, I],
            "GdipSetPixelOffsetMode": [P, I],
            "GdipGraphicsClear": [P, ctypes.c_uint32],
            "GdipDrawImageRectI": [P, P, I, I, I, I],
            "GdipBitmapLockBits": [P, ctypes.POINTER(_Rect), U, I, ctypes.POINTER(_BitmapData)],
            "GdipBitmapUnlockBits": [P, ctypes.POINTER(_BitmapData)],
            "GdipDrawImageRectRect": [P, P, F, F, F, F, F, F, F, F, I, P, P, P],
            "GdipCreateImageAttributes": [PP],
            "GdipSetImageAttributesWrapMode": [P, I, U, I],
            "GdipDisposeImageAttributes": [P],
            "GdipDeleteGraphics": [P],
            "GdipDisposeImage": [P],
        }
        for fname, args in signatures.items():
            fn = getattr(lib, fname)
            fn.argtypes = args
            fn.restype = ctypes.c_int
        self.lib = lib
        self.token = ctypes.c_size_t()
        self._call("GdiplusStartup", ctypes.byref(self.token),
                   ctypes.byref(_StartupInput(1, None, 0, 0)), None)

    def _call(self, name, *args):
        status = getattr(self.lib, name)(*args)
        if status != 0:
            raise OSError(tr("gdi_error", name=name, code=status))

    def _open(self, path):
        if os.path.splitext(path)[1].lower() == ".webp":
            return self._open_webp(path)
        buf = ctypes.create_string_buffer(os.path.abspath(path).encode("utf-16-le", "surrogatepass") + b"\0\0")
        img = ctypes.c_void_p()
        self._call("GdipCreateBitmapFromFile", buf, ctypes.byref(img))
        return img

    def _open_webp(self, path):
        """WebP: a Windows WIC kodekje dekódolja, abból készül a GDI+ bitkép (a többi kód változatlan marad)."""
        try:
            w, h, pixels = _wic().bgra(path)
        except OSError as e:
            raise wic_error(e)
        img = ctypes.c_void_p()
        self._call("GdipCreateBitmapFromScan0", w, h, 0, self.ARGB32, None, ctypes.byref(img))
        try:
            data = _BitmapData()
            self._call("GdipBitmapLockBits", img, ctypes.byref(_Rect(0, 0, w, h)), 2,
                       self.ARGB32, ctypes.byref(data))
            try:
                source = ctypes.addressof(pixels)
                for y in range(h):
                    ctypes.memmove(data.scan0 + y * data.stride, source + y * w * 4, w * 4)
            finally:
                self._call("GdipBitmapUnlockBits", img, ctypes.byref(data))
        except BaseException:
            self.lib.GdipDisposeImage(img)
            raise
        return img

    def size(self, path):
        if os.path.splitext(path)[1].lower() == ".webp":
            try:
                return _wic().size(path)        # csak a fejlécet olvassa, nem dekódol
            except OSError as e:
                raise wic_error(e)
        img = self._open(path)
        try:
            return self._size(img)
        finally:
            self.lib.GdipDisposeImage(img)

    def _size(self, img):
        w, h = ctypes.c_uint(), ctypes.c_uint()
        self._call("GdipGetImageWidth", img, ctypes.byref(w))
        self._call("GdipGetImageHeight", img, ctypes.byref(h))
        return w.value, h.value

    def _rows(self, bitmap, w, h):
        """A bitkép sorai BGRA bájtokként."""
        data = _BitmapData()
        self._call("GdipBitmapLockBits", bitmap, ctypes.byref(_Rect(0, 0, w, h)), 1,
                   self.ARGB32, ctypes.byref(data))
        try:
            for y in range(h):
                yield ctypes.string_at(data.scan0 + y * data.stride, w * 4)
        finally:
            self._call("GdipBitmapUnlockBits", bitmap, ctypes.byref(data))

    def scaled(self, path, tw, th, keep_aspect=False, enlarge=False):
        """Visszaad: (eredeti_sz, eredeti_m, új_sz, új_m, RGB bájtok)."""
        img = self._open(path)
        canvas, gfx = ctypes.c_void_p(), ctypes.c_void_p()
        try:
            ow, oh = self._size(img)
            if keep_aspect:
                k = min(tw / ow, th / oh)
                if k > 1.0:   # kis kép: csak kérésre nagyítjuk, egész számú szorzóval
                    k = max(1, int(k)) if enlarge else 1.0
                tw, th = max(1, round(ow * k)), max(1, round(oh * k))
            self._call("GdipCreateBitmapFromScan0", tw, th, 0, self.ARGB32, None, ctypes.byref(canvas))
            self._call("GdipGetImageGraphicsContext", canvas, ctypes.byref(gfx))
            # nagyításnál éles képpontok (legközelebbi szomszéd), egyébként jó minőségű bikubikus
            self._call("GdipSetInterpolationMode", gfx, 5 if tw > ow else 7)
            self._call("GdipSetPixelOffsetMode", gfx, 2)
            self._call("GdipGraphicsClear", gfx, 0xFFFFFFFF)  # átlátszóság -> fehér háttér
            self._call("GdipDrawImageRectI", gfx, img, 0, 0, tw, th)
            raw = b"".join(self._rows(canvas, tw, th))
            rgb = bytearray(tw * th * 3)
            rgb[0::3], rgb[1::3], rgb[2::3] = raw[2::4], raw[1::4], raw[0::4]
            return ow, oh, tw, th, bytes(rgb)
        finally:
            if gfx:
                self.lib.GdipDeleteGraphics(gfx)
            if canvas:
                self.lib.GdipDisposeImage(canvas)
            self.lib.GdipDisposeImage(img)

    def load(self, path):
        """A képet memóriába másolja (a fájl nem marad lefoglalva). Visszaad: (kezelő, sz, m)."""
        img = self._open(path)
        mem, gfx = ctypes.c_void_p(), ctypes.c_void_p()
        try:
            w, h = self._size(img)
            self._call("GdipCreateBitmapFromScan0", w, h, 0, self.ARGB32, None, ctypes.byref(mem))
            self._call("GdipGetImageGraphicsContext", mem, ctypes.byref(gfx))
            self._call("GdipSetInterpolationMode", gfx, 5)
            self._call("GdipSetPixelOffsetMode", gfx, 2)
            self._call("GdipGraphicsClear", gfx, 0xFFFFFFFF)
            self._call("GdipDrawImageRectI", gfx, img, 0, 0, w, h)
            result = mem
            mem = None
            return result, w, h
        finally:
            if gfx:
                self.lib.GdipDeleteGraphics(gfx)
            if mem:
                self.lib.GdipDisposeImage(mem)
            self.lib.GdipDisposeImage(img)

    def dispose(self, handle):
        self.lib.GdipDisposeImage(handle)

    def view(self, handle, sx, sy, sw, sh, tw, th, interpolation):
        """A memóriába töltött kép egy részletét (sx, sy, sw, sh) tw×th méretben adja vissza RGB-ben."""
        canvas, gfx, attrs = ctypes.c_void_p(), ctypes.c_void_p(), ctypes.c_void_p()
        try:
            self._call("GdipCreateBitmapFromScan0", tw, th, 0, self.ARGB32, None, ctypes.byref(canvas))
            self._call("GdipGetImageGraphicsContext", canvas, ctypes.byref(gfx))
            self._call("GdipSetInterpolationMode", gfx, interpolation)
            self._call("GdipSetPixelOffsetMode", gfx, 2)
            self._call("GdipGraphicsClear", gfx, 0xFFFFFFFF)
            self._call("GdipCreateImageAttributes", ctypes.byref(attrs))
            self._call("GdipSetImageAttributesWrapMode", attrs, 3, 0, 0)    # a széleken ne legyen halvány csík
            self._call("GdipDrawImageRectRect", gfx, handle, 0.0, 0.0, float(tw), float(th),
                       float(sx), float(sy), float(sw), float(sh), 2, attrs, None, None)
            raw = b"".join(self._rows(canvas, tw, th))
            rgb = bytearray(tw * th * 3)
            rgb[0::3], rgb[1::3], rgb[2::3] = raw[2::4], raw[1::4], raw[0::4]
            return bytes(rgb)
        finally:
            if attrs:
                self.lib.GdipDisposeImageAttributes(attrs)
            if gfx:
                self.lib.GdipDeleteGraphics(gfx)
            if canvas:
                self.lib.GdipDisposeImage(canvas)

    def pixel_hash(self, path, cancel=None):
        """A teljes felbontású képpontok SHA-256 lenyomata."""
        img = self._open(path)
        try:
            w, h = self._size(img)
            digest = hashlib.sha256(f"{w}x{h}".encode())
            for row in self._rows(img, w, h):
                check(cancel)
                digest.update(row)
            return digest.hexdigest()
        finally:
            self.lib.GdipDisposeImage(img)


_gdi = None


def gdi():
    global _gdi
    if _gdi is None:
        _gdi = Gdiplus()
    return _gdi


# ───────────────────────── gyors JPG-olvasás (Windows WIC) ─────────────────────────

JPEG_EXT = {".jpg", ".jpeg", ".jpe", ".jfif"}


def _guid(text):
    return (ctypes.c_byte * 16).from_buffer_copy(uuid.UUID(text).bytes_le)


class Wic:
    """A Windows beépített képkodekje (COM). Kicsinyítve dekódolja a JPG-t."""

    def __init__(self):
        if not WINDOWS:
            raise OSError("WIC: Windows only")
        self.ole = ctypes.OleDLL("ole32")
        try:
            self.ole.CoInitializeEx(None, 0)
        except OSError:
            pass                        # a szálon már inicializálva van más módban
        self.factory = ctypes.c_void_p()
        self.ole.CoCreateInstance(_guid("cacaf262-9370-4615-a13b-9f5539da4c0a"), None, 1,
                                  _guid("ec5ec8a9-c395-4314-9c77-54d7a935ff70"), ctypes.byref(self.factory))

    @staticmethod
    def call(obj, index, types, *args):
        table = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        function = ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *types)(table[index])
        function(obj, *args)            # hibakódnál OSError

    def release(self, obj):
        if obj:
            table = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
            ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(table[2])(obj)

    def size(self, path):
        """A kép mérete dekódolás nélkül: (szélesség, magasság)."""
        P, PP, U = ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p), ctypes.c_uint
        decoder, frame = P(), P()
        try:
            self.call(self.factory, 3, (ctypes.c_wchar_p, P, ctypes.c_uint32, ctypes.c_int, PP),
                      os.path.abspath(path), None, 0x80000000, 0, ctypes.byref(decoder))
            self.call(decoder, 13, (U, PP), 0, ctypes.byref(frame))
            width, height = U(), U()
            self.call(frame, 3, (ctypes.POINTER(U), ctypes.POINTER(U)), ctypes.byref(width), ctypes.byref(height))
            return width.value, height.value
        finally:
            for obj in (frame, decoder):
                self.release(obj)

    def bgra(self, path):
        """Teljes kép 32 bites BGRA-ban (az első képkocka). Visszaad: (sz, m, ctypes bájttömb)."""
        P, PP, U = ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p), ctypes.c_uint
        decoder, frame, converter = P(), P(), P()
        pixel_format = _guid("6fddc324-4e03-4bfe-b185-3d77768dc90f")      # 32bppBGRA
        try:
            self.call(self.factory, 3, (ctypes.c_wchar_p, P, ctypes.c_uint32, ctypes.c_int, PP),
                      os.path.abspath(path), None, 0x80000000, 0, ctypes.byref(decoder))
            self.call(decoder, 13, (U, PP), 0, ctypes.byref(frame))
            width, height = U(), U()
            self.call(frame, 3, (ctypes.POINTER(U), ctypes.POINTER(U)), ctypes.byref(width), ctypes.byref(height))
            self.call(self.factory, 10, (PP,), ctypes.byref(converter))
            self.call(converter, 8, (P, P, ctypes.c_int, P, ctypes.c_double, ctypes.c_int),
                      frame, ctypes.cast(pixel_format, P), 0, None, 0.0, 0)
            w, h = width.value, height.value
            buffer = (ctypes.c_ubyte * (w * h * 4))()
            self.call(converter, 7, (P, U, U, P), None, w * 4, w * h * 4, ctypes.cast(buffer, P))
            return w, h, buffer
        finally:
            for obj in (converter, frame, decoder):
                self.release(obj)

    def scaled(self, path, tw, th):
        """Visszaad: (eredeti_sz, eredeti_m, RGB bájtok tw x th méretben)."""
        P, PP, U = ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p), ctypes.c_uint
        decoder, frame, scaler, converter = P(), P(), P(), P()
        try:
            self.call(self.factory, 3, (ctypes.c_wchar_p, P, ctypes.c_uint32, ctypes.c_int, PP),
                      os.path.abspath(path), None, 0x80000000, 0, ctypes.byref(decoder))
            self.call(decoder, 13, (U, PP), 0, ctypes.byref(frame))
            width, height = U(), U()
            self.call(frame, 3, (ctypes.POINTER(U), ctypes.POINTER(U)), ctypes.byref(width), ctypes.byref(height))
            self.call(self.factory, 11, (PP,), ctypes.byref(scaler))
            self.call(scaler, 8, (P, U, U, ctypes.c_int), frame, tw, th, 3)           # Fant
            self.call(self.factory, 10, (PP,), ctypes.byref(converter))
            self.call(converter, 8, (P, P, ctypes.c_int, P, ctypes.c_double, ctypes.c_int),
                      scaler, ctypes.cast(_guid("6fddc324-4e03-4bfe-b185-3d77768dc90c"), P), 0, None, 0.0, 0)
            buffer = (ctypes.c_ubyte * (tw * th * 3))()
            self.call(converter, 7, (P, U, U, P), None, tw * 3, tw * th * 3, ctypes.cast(buffer, P))
            raw = bytes(buffer)
            rgb = bytearray(raw)
            rgb[0::3], rgb[2::3] = raw[2::3], raw[0::3]                             # BGR -> RGB
            return width.value, height.value, bytes(rgb)
        finally:
            for obj in (converter, scaler, frame, decoder):
                self.release(obj)


_thread = threading.local()


def _wic():
    """A szál saját WIC-példánya."""
    if getattr(_thread, "wic", None) is None:
        _thread.wic = Wic()
    return _thread.wic


# ───────────────────────── WebP (a Windows WIC kodekjével) ─────────────────────────
# A WebP-t a GDI+ nem tudja; a Windows a Microsoft ingyenes "WebP Image Extensions" csomagjával igen.

WEBP_STORE_ID = "9PG2DK419DRG"
WEBP_STORE_URL = "https://apps.microsoft.com/detail/9pg2dk419drg"
WIC_NO_CODEC = {0x88982F50, 0x88982F07}     # nincs ilyen kodek / ismeretlen képformátum
WEBP_STATE = {"ok": False, "skipped": 0}


def _wic_code(error):
    return (getattr(error, "winerror", None) or 0) & 0xFFFFFFFF


def wic_error(error):
    """WIC-hibából érthető OSError: hiányzó kodeknél külön üzenettel."""
    if _wic_code(error) in WIC_NO_CODEC:
        return OSError(tr("webp_missing"))
    return OSError(tr("webp_error", e=error))


def webp_ready(path):
    """Igaz, ha a Windows meg tud nyitni WebP-t (a megadott fájl próbája alapján)."""
    if WEBP_STATE["ok"]:
        return True
    if not WINDOWS:
        return False
    try:
        wic = _wic()
    except OSError:
        return False
    try:
        wic.size(path)
    except OSError as e:
        if _wic_code(e) in WIC_NO_CODEC:
            return False                # a kodek hiányzik (hiba esetén sem jegyezzük meg: telepíthető közben)
    WEBP_STATE["ok"] = True             # kodek van (a fájl legfeljebb sérült)
    return True


def offer_webp_codec(parent, count):
    """Elmondja, hogy a WebP kodek hiányzik, és felajánlja a Microsoft Store megnyitását."""
    if not WINDOWS:
        messagebox.showinfo(tr("webp_title"), tr("webp_nonwin", n=count), parent=parent)
        return
    if messagebox.askyesno(tr("webp_title"), tr("webp_ask", n=count, url=WEBP_STORE_URL), parent=parent):
        try:
            os.startfile("ms-windows-store://pdp/?ProductId=" + WEBP_STORE_ID)
        except (OSError, AttributeError):
            webbrowser.open(WEBP_STORE_URL)


def read_small(path, fast):
    """64x64-es változat: (eredeti_sz, eredeti_m, RGB)."""
    if fast and WINDOWS and os.path.splitext(path)[1].lower() in JPEG_EXT:
        try:
            return _wic().scaled(path, 64, 64)
        except (OSError, ValueError, AttributeError):
            pass                        # hiba esetén a szokásos (GDI+) út
    ow, oh, _, _, rgb = gdi().scaled(path, 64, 64)
    return ow, oh, rgb


# ───────────────────────── saját kép-ujjlenyomat ─────────────────────────

_COS = [[math.cos((2 * x + 1) * u * math.pi / 64) for x in range(32)] for u in range(8)]


def _bits(flags):
    value = 0
    for f in flags:
        value = (value << 1) | bool(f)
    return value


def phash(gray):
    """Frekvencia alapú (DCT) lenyomat 32x32 szürke mátrixból."""
    tmp = [[sum(c * p for c, p in zip(_COS[u], row)) for u in range(8)] for row in gray]
    cols = list(zip(*tmp))
    coef = [sum(c * p for c, p in zip(_COS[v], cols[u])) for v in range(8) for u in range(8)]
    median = sorted(coef[1:])[31]
    return _bits(c > median + 1e-6 for c in coef)


def dhash(gray):
    """Szomszédos területek fényerő-különbsége (9x8 rács)."""
    small = []
    for j in range(8):
        rows = gray[j * 4:(j + 1) * 4]
        line = []
        for i in range(9):
            a, b = i * 32 // 9, (i + 1) * 32 // 9
            line.append(sum(sum(r[a:b]) for r in rows) / (4 * (b - a)))
        small.append(line)
    return _bits(r[i] > r[i + 1] + 0.5 for r in small for i in range(8))


def _orientations(m):
    """A négyzetes mátrix 8 elforgatott / tükrözött változata (az első az eredeti)."""
    out = []
    for _ in range(4):
        out.append(m)
        out.append([row[::-1] for row in m])
        m = [list(r) for r in zip(*m[::-1])]
    return out


class Signature:
    RECORD = 16 + 768          # egy változat mérete a tárban (bájt)

    def __init__(self, path, rotations=False, fast=False):
        ow, oh, rgb = read_small(path, fast)
        self.width, self.height = ow, oh

        def block(x, y, size):
            r = g = b = 0
            for yy in range(y * size, (y + 1) * size):
                start = (yy * 64 + x * size) * 3
                part = rgb[start:start + size * 3]
                r += sum(part[0::3])
                g += sum(part[1::3])
                b += sum(part[2::3])
            n = size * size
            return r / n, g / n, b / n

        gray = [[0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2]
                 for p in (block(x, y, 2) for x in range(32))] for y in range(32)]
        color = [[block(x, y, 4) for x in range(16)] for y in range(16)]
        grays = _orientations(gray) if rotations else [gray]
        colors = _orientations(color) if rotations else [color]
        self.variants = [(phash(g), dhash(g), bytes(int(v + 0.5) for row in c for px in row for v in px))
                         for g, c in zip(grays, colors)]      # tömör tárolás: kb. 1 KB / változat

    def pack(self):
        return b"".join(p.to_bytes(8, "big") + d.to_bytes(8, "big") + c for p, d, c in self.variants)

    @classmethod
    def unpack(cls, width, height, data, rotations):
        if not data or len(data) % cls.RECORD:
            raise ValueError("hibás tárbejegyzés")
        sig = cls.__new__(cls)
        sig.width, sig.height = width, height
        count = len(data) // cls.RECORD if rotations else 1
        sig.variants = [(int.from_bytes(data[o:o + 8], "big"), int.from_bytes(data[o + 8:o + 16], "big"),
                         data[o + 16:o + cls.RECORD]) for o in range(0, count * cls.RECORD, cls.RECORD)]
        return sig


def popcount(n):
    return bin(n).count("1")


def image_similarity(a, b, minimum=0.0):
    """Hasonlóság 0..100 között."""
    p1, d1, c1 = a.variants[0]
    best = 0.0
    for p2, d2, c2 in b.variants:
        distance = (popcount(p1 ^ p2) + popcount(d1 ^ d2)) / 2
        hash_score = max(0.0, 1 - distance / 32)
        if 70 * hash_score + 30 < max(minimum, best):
            continue
        diff = sum(map(abs, map(operator.sub, c1, c2))) / len(c1)
        best = max(best, 70 * hash_score + 30 * max(0.0, 1 - diff / 64))
    return best


# ───────────────────────── különbségkép ─────────────────────────

DIFF_SIZE = 480        # az összevetés legnagyobb oldalhossza képpontban
DIFF_TOLERANCE = 30    # ennél kisebb csatornaeltérés (pl. JPG zaj) nem számít


def _gray(rgb, w, h):
    flat = [(r * 77 + g * 150 + b * 29) >> 8 for r, g, b in zip(rgb[0::3], rgb[1::3], rgb[2::3])]
    mean = sum(flat) // len(flat)      # a világosságkülönbség ne zavarja az igazítást
    return [[v - mean for v in flat[y * w:(y + 1) * w]] for y in range(h)]


def _half(m):
    return [[(a[x] + a[x + 1] + b[x] + b[x + 1]) // 4 for x in range(0, len(a) - 1, 2)]
            for a, b in zip(m[0::2], m[1::2])]


def _sad(a, b, x0, y0, x1, y1, dx, dy):
    """Átlagos eltérés: a[y][x] és b[y+dy][x+dx] között a megadott területen."""
    x0, x1 = max(x0, -dx), min(x1, len(b[0]) - dx)
    y0, y1 = max(y0, -dy), min(y1, len(b) - dy)
    if x1 <= x0 or y1 <= y0:
        return 1e9, 0
    total = 0
    for y in range(y0, y1):
        total += sum(map(abs, map(operator.sub, a[y][x0:x1], b[y + dy][x0 + dx:x1 + dx])))
    area = (x1 - x0) * (y1 - y0)
    return total / area, area


def _shift(a, b):
    """Teljes képre vonatkozó eltolás, durvától finom felbontás felé."""
    levels = [(a, b)]
    while len(levels) < 4 and min(len(a), len(a[0])) >= 32:
        a, b = _half(a), _half(b)
        levels.append((a, b))
    dx = dy = 0
    for n, (a, b) in enumerate(reversed(levels)):
        w, h = len(a[0]), len(a)
        if n == 0:
            rx, ry = w * 3 // 10, h * 3 // 10
        else:
            dx, dy, rx, ry = dx * 2, dy * 2, 2, 2
        best = None
        for y in range(dy - ry, dy + ry + 1):
            for x in range(dx - rx, dx + rx + 1):
                cost, area = _sad(a, b, 0, 0, w, h, x, y)
                if area >= w * h * 0.45 and (best is None or cost < best[0]):
                    best = (cost, x, y)
        if best:
            _, dx, dy = best
    return dx, dy


def _transform(a, b):
    """Eltolás + elforgatás + nagyítás becslése blokkokból: b_pont = m * a_pont + t."""
    gx, gy = _shift(a, b)
    w, h, size = len(a[0]), len(a), 32
    pairs = []
    for top in range(0, h - size + 1, 40):
        for left in range(0, w - size + 1, 40):
            block = [v for row in a[top:top + size] for v in row[left:left + size]]
            mean = sum(block) / len(block)
            if sum(abs(v - mean) for v in block) / len(block) < 5:
                continue                # egyszínű folt: nem lehet biztosan párosítani

            def cost(offset):
                value, area = _sad(a, b, left, top, left + size, top + size, *offset)
                return value if area == size * size else 1e9

            best = min(((x, y) for y in range(gy - 14, gy + 15, 2) for x in range(gx - 14, gx + 15, 2)), key=cost)
            best = min(((best[0] + i, best[1] + j) for i in (-1, 0, 1) for j in (-1, 0, 1)), key=cost)
            if cost(best) < 40:
                centre = complex(left + size / 2, top + size / 2)
                pairs.append((centre, centre + complex(*best)))
    fallback = (1 + 0j, complex(gx, gy))
    if len(pairs) < 4:
        return fallback
    # a mozgó tárgyak kiszűrése: az a mozgás nyer, amellyel a legtöbb blokk egyetért
    rnd, inliers = random.Random(1), []
    for _ in range(400):
        (z1, w1), (z2, w2) = rnd.sample(pairs, 2)
        m = (w2 - w1) / (z2 - z1)
        if not 0.8 < abs(m) < 1.25 or abs(m.imag) > 0.3:
            continue
        t = w1 - m * z1
        found = [(z, q) for z, q in pairs if abs(m * z + t - q) < 2.0]
        if len(found) > len(inliers):
            inliers = found
    if len(inliers) < 4:
        return fallback
    zm = sum(z for z, _ in inliers) / len(inliers)
    qm = sum(q for _, q in inliers) / len(inliers)
    m = (sum((z - zm).conjugate() * (q - qm) for z, q in inliers)
         / sum(abs(z - zm) ** 2 for z, _ in inliers))
    return m, qm - m * zm


def _blur(plane, w, h):
    rows = [plane[y * w:(y + 1) * w] for y in range(h)]
    rows = [bytes((r[max(x - 1, 0)] + 2 * r[x] + r[min(x + 1, w - 1)]) >> 2 for x in range(w)) for r in rows]
    return [bytes((p + 2 * c + n) >> 2 for p, c, n in zip(rows[max(y - 1, 0)], rows[y], rows[min(y + 1, h - 1)]))
            for y in range(h)]


def _warp(rgb, bw, bh, w, h, m, t):
    """A b kép átmintavételezése az a kép koordinátáira; valid: ahol van átfedés."""
    out = bytearray(w * h * 3)
    valid = bytearray(w * h)
    for y in range(h):
        point = m * complex(0.5, y + 0.5) + t - complex(0.5, 0.5)
        for x in range(w):
            px, py = point.real, point.imag
            point += m
            if not (-0.5 <= px <= bw - 0.5 and -0.5 <= py <= bh - 0.5):
                continue
            px, py = min(max(px, 0.0), bw - 1.0), min(max(py, 0.0), bh - 1.0)
            ix, iy = int(px), int(py)
            fx, fy = px - ix, py - iy
            i = (iy * bw + ix) * 3
            right = 3 if ix < bw - 1 else 0
            down = bw * 3 if iy < bh - 1 else 0
            o = (y * w + x) * 3
            for c in range(3):
                upper = rgb[i + c] + (rgb[i + c + right] - rgb[i + c]) * fx
                lower = rgb[i + c + down] + (rgb[i + c + down + right] - rgb[i + c + down]) * fx
                out[o + c] = int(upper + (lower - upper) * fy + 0.5)
            valid[y * w + x] = 1
    return bytes(out), valid


def _compare(a, b, valid, w, h, tolerance):
    """Eltérésmaszk két, már nagyjából egymásra igazított képből."""
    pa = [_blur(a[c::3], w, h) for c in range(3)]
    pb = [_blur(b[c::3], w, h) for c in range(3)]
    sample = [i for i in range(0, w * h, 7) if valid[i]]
    bias = []                          # egységes fényerő- / színeltolódás kiegyenlítése
    for c in range(3):
        values = sorted(pa[c][i // w][i % w] - pb[c][i // w][i % w] for i in sample)
        bias.append(max(-40, min(40, values[len(values) // 2])) if values else 0)
    ga = [[(r * 77 + g * 150 + bl * 29) >> 8 for r, g, bl in zip(*rows)] for rows in zip(*pa)]
    shift = (bias[0] * 77 + bias[1] * 150 + bias[2] * 29) >> 8
    gb = [[((r * 77 + g * 150 + bl * 29) >> 8) + shift for r, g, bl in zip(*rows)] for rows in zip(*pb)]
    raw = bytearray(w * h)
    tile = 32
    offsets = sorted(((i, j) for i in range(-4, 5) for j in range(-4, 5)), key=lambda o: abs(o[0]) + abs(o[1]))
    for top in range(0, h, tile):
        for left in range(0, w, tile):
            x1, y1 = min(left + tile, w), min(top + tile, h)
            # kis helyi finomítás (perspektíva, mélységkülönbség miatt)
            dx, dy = min(offsets, key=lambda o: _sad(ga, gb, left, top, x1, y1, *o)[0])
            for y in range(top, y1):
                for x in range(left, x1):
                    if not valid[y * w + x]:
                        continue
                    va, vb, vc = pa[0][y][x] - bias[0], pa[1][y][x] - bias[1], pa[2][y][x] - bias[2]
                    for j in (0, -1, 1):
                        yy = min(max(y + dy + j, 0), h - 1)
                        for i in (0, -1, 1):
                            xx = min(max(x + dx + i, 0), w - 1)
                            if (abs(va - pb[0][yy][xx]) <= tolerance and abs(vb - pb[1][yy][xx]) <= tolerance
                                    and abs(vc - pb[2][yy][xx]) <= tolerance):
                                break
                        else:
                            continue
                        break
                    else:
                        raw[y * w + x] = 1
    # magányos pontok elhagyása
    mask = bytearray(w * h)
    for i in range(w * h):
        if raw[i]:
            x, y = i % w, i // w
            left, right = max(x - 1, 0), min(x + 2, w)
            near = sum(raw.count(1, r * w + left, r * w + right) for r in range(max(y - 1, 0), min(y + 2, h)))
            mask[i] = near >= 4
    return mask


def diff_mask(reference, other, tolerance=DIFF_TOLERANCE):
    """A reference kép eltérő helyei az other képhez képest.
    Visszaad: (sz, m, maszk, eltérő arány %, eltér-e az oldalarány, kellett-e igazítani)."""
    aw, ah, w, h, a = gdi().scaled(reference, DIFF_SIZE, DIFF_SIZE, keep_aspect=True)
    bw0, bh0, bw, bh, b = gdi().scaled(other, DIFF_SIZE, DIFF_SIZE, keep_aspect=True)
    other_aspect = abs((aw / ah) / (bw0 / bh0) - 1) > 0.02
    if not other_aspect and (bw, bh) != (w, h):
        bw, bh, b = w, h, gdi().scaled(other, w, h)[4]
    if (bw, bh) == (w, h) and a == b:
        return w, h, bytearray(w * h), 0.0, other_aspect, False
    candidates = [(1 + 0j, 0j)]                         # igazítás nélkül
    if min(w, h, bw, bh) >= 48:
        candidates.insert(0, _transform(_gray(a, w, h), _gray(b, bw, bh)))
    best = None
    for m, t in candidates:
        warped, valid = _warp(b, bw, bh, w, h, m, t)
        overlap = valid.count(1)
        if overlap < w * h * 0.3:
            continue
        mask = _compare(a, warped, valid, w, h, tolerance)
        percent = 100.0 * mask.count(1) / overlap
        moved = abs(t) > 1 or abs(m - 1) > 0.004
        if best is None or percent < best[3]:
            best = (w, h, mask, percent, other_aspect, moved)
        if best[3] < 8:          # már jól illeszkedik, nem kell több próba
            break
    if best is None:
        return w, h, bytearray(b"\1") * (w * h), 100.0, other_aspect, False
    return best


def diff_overlay(rgb, pw, ph, mask, w, h, fx0=0.0, fy0=0.0, fx1=1.0, fy1=1.0):
    """Pirosra festi az eltérő helyeket, a többit elhalványítja. Az rgb (pw×ph) a kép
    (fx0..fx1, fy0..fy1) arányú részletét mutatja, a maszk w×h méretű."""
    fade = bytes(110 + v // 2 for v in range(256))
    out = bytearray(rgb.translate(fade))
    red = b"\xff\x00\x00"
    cols = [(min(w - 1, int((fx0 + (fx1 - fx0) * x / pw) * w)),
             min(w, max(int((fx0 + (fx1 - fx0) * x / pw) * w) + 1, math.ceil((fx0 + (fx1 - fx0) * (x + 1) / pw) * w))))
            for x in range(pw)]
    rows = [(min(h - 1, int((fy0 + (fy1 - fy0) * y / ph) * h)),
             min(h, max(int((fy0 + (fy1 - fy0) * y / ph) * h) + 1, math.ceil((fy0 + (fy1 - fy0) * (y + 1) / ph) * h))))
            for y in range(ph)]
    zoomed = all(r - l <= 1 for l, r in cols) and all(b - t <= 1 for t, b in rows)
    index = [l for l, _ in cols]
    cache = {}
    for y, (top, bottom) in enumerate(rows):
        flags = cache.get((top, bottom))
        if flags is None:
            if zoomed:      # nagyításnál: egy képpont = egy maszkpont (gyors)
                flags = bytes(map(bytes(mask[top * w:(top + 1) * w]).__getitem__, index))
            else:           # kicsinyítésnél: egyetlen eltérő képpont is látszik
                flags = bytes(1 if any(mask.find(1, r * w + l, r * w + rt) >= 0 for r in range(top, bottom)) else 0
                              for l, rt in cols)
            cache[(top, bottom)] = flags
        for run in re.finditer(b"\x01+", flags):
            a, b = run.span()
            out[(y * pw + a) * 3:(y * pw + b) * 3] = red * (b - a)
    return bytes(out)


# ───────────────────────── fájlok ─────────────────────────

def file_hash(path, cancel=None):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            check(cancel)
            data = f.read(BLOCK)
            if not data:
                return digest.hexdigest()
            digest.update(data)


def quick_hash(path, size):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        digest.update(f.read(65536))
        if size > 131072:
            f.seek(-65536, os.SEEK_END)
            digest.update(f.read(65536))
    return digest.hexdigest()


# tartalomfüggő darabhatárok: beszúrás után is újra "összetalálnak" a darabok
_BOUNDARY = re.compile(rb"\n|[\x00-\x07][\x80-\x9f]")


def chunks(path):
    with open(path, "rb") as f:
        data = f.read()
    result, start = Counter(), 0

    def add(end):
        nonlocal start
        while start < end:
            piece = data[start:min(end, start + 1024)]
            result[(hashlib.blake2b(piece, digest_size=12).digest(), len(piece))] += 1
            start += len(piece)

    for m in _BOUNDARY.finditer(data):
        if m.end() - start >= 24:
            add(m.end())
    add(len(data))
    return result


def chunk_similarity(a, b):
    total = sum(k[1] * n for k, n in a.items()) + sum(k[1] * n for k, n in b.items())
    if not total:
        return 100.0
    return 200.0 * sum(k[1] * n for k, n in (a & b).items()) / total


def collect(folders, recursive, cancel):
    seen, files, visited = set(), [], set()

    def walk(source):
        if os.path.isfile(source):               # külön hozzáadott fájl
            yield os.path.dirname(os.path.abspath(source)), [os.path.basename(source)]
            return
        for root, dirs, names in os.walk(source):
            if not recursive:
                dirs.clear()
            else:                                # körkörös csatolás (pl. Windows junction): egy mappa egyszer
                keep = []
                for d in dirs:
                    real = os.path.normcase(os.path.realpath(os.path.join(root, d)))
                    if real not in visited:
                        visited.add(real)
                        keep.append(d)
                dirs[:] = keep
            yield root, names

    for folder in folders:
        for root, names in walk(folder):
            check(cancel)
            for name in names:
                path = os.path.abspath(os.path.join(root, name))
                key = os.path.normcase(os.path.realpath(path))
                if key in seen or os.path.islink(path):
                    continue
                seen.add(key)
                try:
                    size = os.path.getsize(path)
                except OSError:
                    continue
                if size > 0:
                    files.append((path, size))
    return sorted(files)


# ───────────────────────── keresés ─────────────────────────

CACHE_FILE = os.path.join(os.path.dirname(SETTINGS_FILE), "signatures.db")
ALGORITHM = 1                  # ha az ujjlenyomat számítása változik, növelni kell


class SignatureCache:
    """SQLite tár. Ha nem nyitható meg vagy sérült, a program tár nélkül dolgozik."""

    def __init__(self, path=None):
        self.db, self.pending = None, 0
        path = path or CACHE_FILE
        for attempt in (1, 2):
            try:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                self.db = sqlite3.connect(path, timeout=5)
                self.db.execute("CREATE TABLE IF NOT EXISTS sig (path TEXT, mode TEXT, size INTEGER, mtime INTEGER,"
                                " w INTEGER, h INTEGER, data BLOB, PRIMARY KEY (path, mode))")
                return
            except sqlite3.OperationalError:          # foglalt vagy nem írható
                break
            except sqlite3.DatabaseError:             # sérült tár: egyszer újraépítjük
                self.close()
                try:
                    os.remove(path)
                except OSError:
                    break
            except (OSError, sqlite3.Error):
                break
        self.close()

    def get(self, path, mode, stat, rotations):
        if not self.db:
            return None
        try:
            row = self.db.execute("SELECT size, mtime, w, h, data FROM sig WHERE path=? AND mode=?",
                                  (path, mode)).fetchone()
            if not row or row[:2] != (stat.st_size, stat.st_mtime_ns):
                return None
            if rotations and len(row[4]) != 8 * Signature.RECORD:
                return None
            return Signature.unpack(row[2], row[3], row[4], rotations)
        except (sqlite3.Error, ValueError, TypeError, UnicodeError):
            return None

    def put(self, path, mode, stat, sig):
        if not self.db:
            return
        try:
            self.db.execute("INSERT OR REPLACE INTO sig VALUES (?,?,?,?,?,?,?)",
                            (path, mode, stat.st_size, stat.st_mtime_ns, sig.width, sig.height, sig.pack()))
            self.pending += 1
            if self.pending >= 200:             # leállításnál se vesszen el sok munka
                self.db.commit()
                self.pending = 0
        except (sqlite3.Error, UnicodeError):
            pass

    def close(self):
        if self.db:
            try:
                self.db.commit()
                self.db.close()
            except sqlite3.Error:
                pass
        self.db = None


def _analyse(job):
    """Egy kép elemzése (külön folyamatban is futhat)."""
    path, rotations, fast = job
    try:
        sig = Signature(path, rotations, fast)
        return path, (sig.width, sig.height, sig.pack()), None
    except Exception as e:                       # egy hibás kép ne állítsa le a keresést
        return path, None, str(e) or type(e).__name__


def _start_worker(language):
    global LANG
    LANG = language


def worker_count():
    return max(1, min((os.cpu_count() or 1) - 1, 8))     # egy mag a felületnek marad


def analyse_many(paths, rotations, fast, cores, cancel):
    """Sorban adja az (útvonal, adat, hiba) eredményeket."""
    jobs = [(p, rotations, fast) for p in paths]
    finished = set()
    workers = worker_count()
    if cores and workers > 1 and len(jobs) >= 40:
        pool = None
        try:
            pool = ProcessPoolExecutor(workers, mp_context=multiprocessing.get_context("spawn"),
                                       initializer=_start_worker, initargs=(LANG,))
            queue_, running = iter(jobs), set()
            while True:
                for job in queue_:
                    running.add(pool.submit(_analyse, job))
                    if len(running) >= workers * 3:
                        break
                if not running:
                    return
                done, running = wait(running, timeout=0.3, return_when=FIRST_COMPLETED)
                check(cancel)
                for future in done:
                    result = future.result()
                    finished.add(result[0])
                    yield result
        except (BrokenProcessPool, OSError, RuntimeError):
            pass                                 # ha a több folyamat nem megy, egy magon folytatjuk
        finally:
            if pool:
                pool.shutdown(wait=True, cancel_futures=True)
    for job in jobs:
        if job[0] not in finished:
            check(cancel)
            yield _analyse(job)


class BandIndex:
    """Okos párosítás, találatvesztés nélkül.

    A küszöbből következik, hogy két hasonló kép 128 bites ujjlenyomata legfeljebb k bitben térhet el.
    Ha a 128 bitet k+1 szeletre vágjuk, legalább egy szelet biztosan pontosan egyezik, ezért csak
    azokat a párokat kell összevetni, amelyeknek van közös szelete."""

    def __init__(self, signatures, threshold):
        bits = int(64 * (100 - threshold) / 70 + 1e-9)
        count = bits + 1
        edges = [128 * i // count for i in range(count + 1)] if count <= 128 else []
        self.bands = [(low, (1 << (high - low)) - 1) for low, high in zip(edges, edges[1:])]
        expected = sum(1 / (mask + 1) for _, mask in self.bands)
        self.usable = bool(self.bands) and expected < 0.3 and len(signatures) > 300
        self.tables = [{} for _ in self.bands] if self.usable else []
        if self.usable:
            for i, sig in enumerate(signatures):
                for p, d, _ in sig.variants:
                    for table, key in zip(self.tables, self.keys(p, d)):
                        bucket = table.setdefault(key, [])
                        if not bucket or bucket[-1] != i:
                            bucket.append(i)

    def keys(self, p, d):
        value = (p << 64) | d
        return [(value >> low) & mask for low, mask in self.bands]

    def after(self, i, sig):
        """Az i utáni lehetséges párok, növekvő sorrendben; és a bejárt bejegyzések száma."""
        found, work = set(), 0
        p, d, _ = sig.variants[0]
        for table, key in zip(self.tables, self.keys(p, d)):
            bucket = table.get(key, ())
            part = bucket[bisect_right(bucket, i):]
            work += len(part)
            found.update(part)
        return sorted(found), work

    def total_work(self, signatures):
        total = 0
        for i, sig in enumerate(signatures):
            p, d, _ = sig.variants[0]
            for table, key in zip(self.tables, self.keys(p, d)):
                bucket = table.get(key, ())
                total += len(bucket) - bisect_right(bucket, i)
        return total


def match_seconds(count, threshold, rotations):
    """Durva előrejelzés a párosítás idejére (az elemzés közbeni teljes becsléshez)."""
    bits = int(64 * (100 - threshold) / 70 + 1e-9)
    width = 128 / (bits + 1)
    share = min(1.0, (bits + 1) * 2 ** -width * (8 if rotations else 1))
    return count * (count - 1) / 2 * share * 2.0e-6


def exact_groups(files, progress, cancel, errors):
    by_size = {}
    for path, size in files:
        by_size.setdefault(size, []).append(path)
    candidates = [(p, s) for s, ps in by_size.items() if len(ps) > 1 for p in ps]
    quick = {}
    for i, (path, size) in enumerate(candidates, 1):
        check(cancel)
        progress(tr("p_quick"), i, len(candidates))
        try:
            quick.setdefault((size, quick_hash(path, size)), []).append(path)
        except OSError as e:
            errors.append(f"{path}: {e}")
    candidates = [(k[0], p) for k, ps in quick.items() if len(ps) > 1 for p in ps]
    full = {}
    total, read = sum(size for size, _ in candidates), 0
    for i, (size, path) in enumerate(candidates, 1):
        progress(tr("p_full"), i, len(candidates), work=(read, total))
        try:
            full.setdefault((size, file_hash(path, cancel)), []).append(path)
        except OSError as e:
            errors.append(f"{path}: {e}")
        read += size
    return [sorted(g) for g in full.values() if len(g) > 1]


def cluster(items, score, threshold, progress, label, cancel, index=None):
    """Minden csoporttag a csoport első eleméhez hasonlít (nincs 'láncolódás')."""
    used, groups = set(), []
    count = len(items)
    smart = index is not None and index.usable
    total = index.total_work([s for _, s in items]) if smart else count * (count - 1) // 2
    done = 0
    for i, (path, sig) in enumerate(items):
        check(cancel)
        progress(label, i + 1, count, work=(done, total))
        if smart:
            others, work = index.after(i, sig)
        else:
            others, work = range(i + 1, count), count - i - 1
        done += work
        if i in used:
            continue
        group = [(path, 100.0)]
        for n, j in enumerate(others):
            if n % 2000 == 1999:
                check(cancel)
                progress(label, i + 1, count, work=(done - work + work * n // len(others), total))
            if j in used:
                continue
            s = score(sig, items[j][1], threshold)
            if s >= threshold:
                group.append((items[j][0], s))
                used.add(j)
        if len(group) > 1:
            groups.append(group)
    return groups


def sign_images(paths, opts, progress, cancel, errors, stats):
    """Ujjlenyomatok: ami lehet, a tárból; a többi elemzéssel."""
    rotations, fast = opts["rotations"], opts.get("fast", False) and WINDOWS
    mode = f"{ALGORITHM}{'w' if fast else 'g'}"
    cache = SignatureCache() if opts.get("cache", True) else None
    found, missing, stats_of = {}, [], {}
    try:
        for i, path in enumerate(paths, 1):
            check(cancel)
            progress(tr("p_cache") if cache else tr("p_list"), i, len(paths))
            try:
                stats_of[path] = os.stat(path)
            except OSError as e:
                errors.append(f"{path}: {e}")
                continue
            sig = cache.get(path, mode, stats_of[path], rotations) if cache else None
            if sig:
                found[path] = sig
            else:
                missing.append(path)
        stats["cached"] = len(found)
        later = match_seconds(len(found) + len(missing), opts["threshold"], rotations)
        if missing:
            progress(tr("p_analyse"), 0, len(missing), extra=later)
        results = analyse_many(missing, rotations, fast, opts.get("cores", True), cancel)
        for i, (path, data, error) in enumerate(results, 1):
            if error:
                errors.append(f"{path}: {error}")
            else:
                width, height, blob = data
                found[path] = Signature.unpack(width, height, blob, rotations)
                if cache:
                    cache.put(path, mode, stats_of[path], found[path])
            progress(tr("p_analyse"), i, len(missing), extra=later)
    finally:
        if cache:
            cache.close()
    return [(p, found[p]) for p in paths if p in found]


def scan(folders, opts, progress, cancel, stats=None):
    """Visszaad: ([(típus, [(útvonal, százalék), ...]), ...], hibák, fájlok száma)"""
    errors, results = [], []
    stats = {} if stats is None else stats
    progress(tr("p_list"), 0, 0)
    files = collect(folders, opts["recursive"], cancel)
    if not opts["other"]:           # egyéb fájlok csak kérésre, azonosság-vizsgálatra sem
        files = [(p, s) for p, s in files if os.path.splitext(p)[1].lower() in IMAGE_EXT]
    exact = exact_groups(files, progress, cancel, errors)
    for g in exact:
        g.sort(key=quality_key, reverse=True)        # felül a megtartásra ajánlott
        results.append(("same_file", [(p, 100.0) for p in g]))
    copies = {p for g in exact for p in g[1:]}   # a másolatokat nem vizsgáljuk újra
    unique = [(p, s) for p, s in files if p not in copies]

    images = [p for p, _ in unique if os.path.splitext(p)[1].lower() in IMAGE_EXT]
    webp = [p for p in images if os.path.splitext(p)[1].lower() == ".webp"]
    if opts["images"] and webp and not webp_ready(webp[0]):        # kodek nélkül a WebP-ket kihagyjuk, és szólunk
        skip = set(webp)
        images = [p for p in images if p not in skip]
        WEBP_STATE["skipped"] = len(webp)
    if opts["images"] and images:
        gdi()
        signed = sign_images(images, opts, progress, cancel, errors, stats)
        # képpontra azonos képek (pl. ugyanaz BMP-ben és PNG-ben)
        buckets = {}
        for path, sig in signed:
            p, d, c = sig.variants[0]
            buckets.setdefault((sig.width, sig.height, p, d, c), []).append(path)
        same_pixels = set()
        candidates = [g for g in buckets.values() if len(g) > 1]
        for i, g in enumerate(candidates, 1):
            progress(tr("p_pixels"), i, len(candidates))
            by_pixels = {}
            for path in g:
                try:
                    by_pixels.setdefault(gdi().pixel_hash(path, cancel), []).append(path)
                except (OSError, MemoryError) as e:
                    errors.append(f"{path}: {e}")
            for same in by_pixels.values():
                if len(same) > 1:
                    same.sort(key=quality_key, reverse=True)
                    results.append(("same_image", [(p, 100.0) for p in same]))
                    same_pixels.update(same[1:])
        signed = [(p, s) for p, s in signed if p not in same_pixels]
        # minőség szerinti sorrendben párosítunk: így a csoport mintája (100%) mindig a legjobb példány
        signed.sort(key=lambda item: quality_key(item[0], (item[1].width, item[1].height)), reverse=True)
        progress(tr("p_pair"), 0, 0)
        index = BandIndex([s for _, s in signed], opts["threshold"])
        groups = cluster(signed, image_similarity, opts["threshold"], progress, tr("p_pair"), cancel, index)
        for g in sorted(groups, key=lambda group: group[0][0]):
            results.append(("sim_image", g))

    if opts["other"]:
        others = [(p, s) for p, s in unique
                  if os.path.splitext(p)[1].lower() not in IMAGE_EXT and s <= SIMILAR_FILE_LIMIT]
        signed = []
        for i, (path, _) in enumerate(others, 1):
            check(cancel)
            progress(tr("p_other"), i, len(others))
            try:
                signed.append((path, chunks(path)))
            except (OSError, MemoryError) as e:
                errors.append(f"{path}: {e}")
        score = lambda a, b, _minimum: chunk_similarity(a, b)
        sizes = dict(others)
        signed.sort(key=lambda item: sizes[item[0]], reverse=True)       # a legnagyobb fájl a minta
        groups = cluster(signed, score, opts["threshold"], progress, tr("p_pair_other"), cancel)
        for g in sorted(groups, key=lambda group: group[0][0]):
            results.append(("sim_file", g))
    return results, errors, len(files)


# ───────────────────────── másodpéldányok ─────────────────────────

LOSSLESS_EXT = {".png", ".tif", ".tiff", ".bmp", ".dib"}
_COPY_NAME = re.compile(r"\(\d+\)$|(?<![^\W_])(copy|másolat|masolat|kópia|kopia)(?![^\W\d_])", re.IGNORECASE)


def quality_key(path, dimensions=None):
    """Minél nagyobb, annál inkább ezt a példányt érdemes megtartani."""
    stem, extension = os.path.splitext(os.path.basename(path))
    extension = extension.lower()
    try:
        info = os.stat(path)
    except OSError:
        return (-1,)                       # hiányzó fájl sosem a megtartandó
    pixels, rank = 0, 0
    if extension in IMAGE_EXT:
        try:
            width, height = dimensions or gdi().size(path)
            pixels = width * height
        except OSError:
            pixels = -1                    # sérült kép
        rank = 2 if extension in LOSSLESS_EXT else 1 if extension in JPEG_EXT else 0
    weight = info.st_size                          # azonos felbontás és típus: a nagyobb fájl
    return pixels, rank, weight, not _COPY_NAME.search(stem.strip()), -len(stem), -info.st_mtime


def linked_groups(groups):
    """A közös fájlt tartalmazó csoportok összevonása (pl. AZONOS FÁJL + HASONLÓ KÉP)."""
    parent = {}

    def root(path):
        parent.setdefault(path, path)
        while parent[path] != path:
            parent[path] = parent[parent[path]]
            path = parent[path]
        return path

    for group in groups:
        for path, _ in group:
            parent[root(path)] = root(group[0][0])
    merged = {}
    for path in list(parent):
        merged.setdefault(root(path), []).append(path)
    return [sorted(paths) for paths in merged.values()]


def rescore(kind, group):
    """Ha a minta törlődött, az új első elem lesz a 100%, a többi hozzá mérve."""
    first = group[0][0]
    if kind not in ("sim_image", "sim_file"):
        return group
    read = Signature if kind == "sim_image" else chunks
    try:
        reference = read(first)
    except (OSError, MemoryError, ZeroDivisionError):
        return group
    result = [(first, 100.0)]
    for path, old in group[1:]:
        try:
            if kind == "sim_image":
                other = Signature(path, rotations=True)
                result.append((path, image_similarity(reference, other)))
            else:
                result.append((path, chunk_similarity(reference, chunks(path))))
        except (OSError, MemoryError, ZeroDivisionError):
            result.append((path, old))
    return result


def find_duplicates(results, similar, progress, cancel):
    """A törlésre jelölhető másodpéldányok; minden összefüggő halmazból a legjobb kimarad."""
    kinds = {"same_file", "same_image"} | ({"sim_image"} if similar else set())
    clusters = linked_groups([group for kind, group in results if kind in kinds])
    total, done, marked = sum(map(len, clusters)), 0, set()
    for paths in clusters:
        keys = {}
        for path in paths:
            check(cancel)
            done += 1
            progress(tr("p_quality"), done, total)
            keys[path] = quality_key(path)
        best = max(paths, key=keys.get)
        marked.update(p for p in paths if p != best)
    return marked


def span(seconds):
    seconds = int(seconds + 0.5)
    if seconds < 90:
        return tr("t_sec", s=seconds)
    minutes = (seconds + 30) // 60
    if minutes < 90:
        return tr("t_min", m=minutes)
    return tr("t_hour", h=minutes // 60, m=minutes % 60)


class Estimator:
    """A haladás szövege eltelt és becsült hátralévő idővel."""

    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.begin = clock()
        self.label, self.start, self.base, self.shown = None, 0.0, 0, 0.0

    def __call__(self, label, i, n, work=None, extra=0.0):
        """Visszaad: (szöveg, százalék), vagy None, ha még nem kell frissíteni."""
        now = self.clock()
        done, total = work if work else (i, n)
        if label != self.label:
            self.label, self.start, self.base = label, now, done
        elif now - self.shown < 0.4 and i != n:
            return None
        self.shown = now
        text = f"{label}: {i}/{n}" if n else f"{label}…"
        parts = [text, tr("elapsed", t=span(now - self.begin))]
        spent, gained = now - self.start, done - self.base
        if n and total and done < total:
            if spent >= 3 and gained > 0:
                left = spent / gained * (total - done)
                parts.append(tr("eta_step", t=span(left)))
                if extra:
                    parts.append(tr("eta_all", t=span(left + extra)))
            else:
                parts.append(tr("eta_wait"))
        return "   •   ".join(parts), 100 * done / total if total else 0


def compare_two(a, b):
    """Két fájl részletes összevetése, szöveges eredménnyel."""
    lines = [f"A: {a}\n    {human(os.path.getsize(a))}", f"B: {b}\n    {human(os.path.getsize(b))}", ""]
    if file_hash(a) == file_hash(b):
        return "\n".join(lines + [tr("c_same")])
    lines.append(tr("c_differ"))
    if all(os.path.splitext(p)[1].lower() in IMAGE_EXT for p in (a, b)):
        try:
            sa, sb = Signature(a), Signature(b, rotations=True)
            lines.append(tr("c_resolution", a=f"{sa.width}x{sa.height}", b=f"{sb.width}x{sb.height}"))
            if gdi().pixel_hash(a) == gdi().pixel_hash(b):
                return "\n".join(lines + [tr("c_pixels")])
            score = image_similarity(sa, sb)
            word = tr("w_almost" if score >= 95 else "w_very" if score >= 85
                      else "w_partly" if score >= 65 else "w_different")
            return "\n".join(lines + [tr("c_visual", score=min(score, 99.9), word=word)])
        except (OSError, ZeroDivisionError) as e:
            lines.append(tr("c_not_image", e=e))
    if max(os.path.getsize(a), os.path.getsize(b)) > SIMILAR_FILE_LIMIT:
        return "\n".join(lines + [tr("c_too_big")])
    score = chunk_similarity(chunks(a), chunks(b))
    return "\n".join(lines + [tr("c_content", score=min(score, 99.9))])


# ───────────────────────── segédek ─────────────────────────

def human(size):
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024


def text_preview(path):
    """Szöveges fájl első sorai; bináris fájlnál csak jelzés."""
    try:
        with open(path, "rb") as f:
            data = f.read(600)
    except OSError as e:
        return tr("unreadable", e=e)
    if b"\0" in data:
        return tr("binary")
    lines = data.decode("utf-8", "replace").splitlines()[:8]
    return "\n".join(line[:45] for line in lines)


def to_recycle_bin(path):
    """Csak Windows: a fájl a Lomtárba kerül."""
    from ctypes import wintypes

    class Op(ctypes.Structure):
        if ctypes.sizeof(ctypes.c_void_p) == 4:
            _pack_ = 1
        _fields_ = [("hwnd", wintypes.HWND), ("func", wintypes.UINT), ("src", ctypes.c_void_p),
                    ("dst", ctypes.c_void_p), ("flags", wintypes.WORD), ("aborted", wintypes.BOOL),
                    ("mappings", ctypes.c_void_p), ("title", wintypes.LPCWSTR)]

    src = ctypes.create_unicode_buffer(os.path.abspath(path) + "\0")  # dupla lezáró nulla
    # visszavonható, kérdés nélkül; ha csak végleg törölhető lenne, a Windows figyelmeztet
    op = Op(None, 3, ctypes.addressof(src), None, 0x40 | 0x10 | 0x4 | 0x4000, False, None, None)
    code = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
    if code or op.aborted or os.path.exists(path):
        raise OSError(tr("bin_failed", code=code))


def open_path(path, folder=False):
    if WINDOWS:
        if folder:
            subprocess.Popen(f'explorer /select,"{os.path.normpath(path)}"')
        else:
            os.startfile(path)
    else:
        subprocess.Popen(["xdg-open", os.path.dirname(path) if folder else path])


# ───────────────────────── felület ─────────────────────────

APP_ID = "szabiz.DupPickTool"      # ettől a Windows tálcán a saját ikon látszik, nem a Pythoné

# Saját rajzolású programikon (két kép, biztosítótűvel összetűzve); méret -> PNG, base64.
ICON_PNG = {
    64: (
        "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"),
    48: (
        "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"),
    40: (
        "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"
        "41/NIVChJqbLVAAAAABJRU5ErkJggg=="),
    32: (
        "iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAMAAABEpIrGAAABgFBMVEXXoBP016EOJjliodJgYVtiX5CUoZ/aqnAHEysTIU0p"
        "SDSkdKO2jCCdi2Tm1uQXB5wfAP8ab0Mmg1NOTk5hk3i0ah+Ydx3XpIrLs93+w34xNzYPGkQpNEEpOk9VAFVDHm+EbUqxnsaf"
        "07cAAAAGFycABBD+xYo2Njb0txaR1P7JzNLT2Nnz+/OHy/kodU5GRTL+xRgAVVWFWq+uucMAAE1mRIu2ur3V9Pw6mGdCnW9L"
        "SDCQdSeNl6S4psyu1caOY7DX2OH4zFL+0zYXJTd0YyycxK2nhSf7u33xuIf61GT/7c8AA0cVZjxxaEj9yTD/9coKHDw5Oy1Q"
        "LnpbPIV8xvSRlZn/1UUCBBsAAHgwNzZkWCu3w8yw0rXFmiTUpin/fwDstin//wAAAywABEYAEjQTIzgZKDlAPixXNHxDQzFc"
        "VDRpcHN1us3Om5Ll1PEAASsqKiokMDg5SFotkFxdVC5SX3BdZFpYYmlWb4ZiPo51rdplsbGEbCyEd0ePgEico6rw/rLiAAAA"
        "gHRSTlP+/xv//f/9/1UK5////voJA///Bf8D/v/7/8pDjf8D///7+wCHS/8E/v///vr///P+A//+E//++///z/3/+/3//v7/"
        "jPf7/f///vw2//X+/mn3/////v4nCK/3/v3+/wL/ASpLVXjV8/+39v7///twBpPi/9j/////////+vX7/x3Q3JAAAAJuSURB"
        "VHjahZKHc9owFIfFJnuv7tbgSNjGxtiJMcQk2CW0hJGyEkIY2bMZzZ7/em0ZKPSu1+/OPr37ffekpxMgOlgjuggE9B9oFrO1"
        "5qJRm5g1wGlbGMP/rVKJGPrToCeZtJqCoGe7h6nnl5fn1JUsr69fqLvZHfdeubxnNTsIaspVjMXSaf3jOA5CUN3sXx0ocvG9"
        "D7qwti1Xi/VwWT48lK80LRyOxzeroMoufYOwVwDElhyGnKYm8QjDa0Iymdzeye6qq4bACkBgIQe5eJZoNGq1RseQLSG7CeX1"
        "OHfUM2EN4NECs+fnPdYxYb8pXMD+bULmnoa6L4kY3u/uwHoxRmSu3K0t3upnqHOT15FC4fU1ckkQlxGDwh2egrUCNXI8CThg"
        "X6TpoLNw+6b3ZsBeoGmnxtbTEK6qwEPN2xwaBHconwL1pWIxnYZPCfITPCpDqL1/Bzy+eYRs48CBmJv+eNhAS5HkwFHKzu7b"
        "g6ohMIyuPCD0YAs6z84ilCtBYhKuDOXBAjIURUGI9nm9QdqMSQtJfvc1BYSYjViskqfnDGEZ55mMZblDQEosZvm3kD9BjFJB"
        "jCkkyMQp3qItMKEQ7tIUZsgoj8/ZEvLjkvSITk7aHfp4vs8yddoWJCkkhR79fqYp9PFRnj8Vc1MzpqD80nPJr2MzhLmfjqhu"
        "3OdyoivTEszc758PGoIeR8WcKOYOBvFFKVIoNIrzFWXDFKKiQ9Q5WMBCZVQaWTEY6cXCoMjf/zA4+IgFiv5S+WripDeMQ05P"
        "L5h8NrbwHvsoatGE8t2WStd63ebYDYgdTwf6m/N214D4D0B/5h0EiL/r35WDzRTZYjsbAAAAAElFTkSuQmCC"),
    24: (
        "iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAMAAADXqc3KAAABgFBMVEUEFS7/xhYZJzd2hpAGFSf9xIgAAAD3uRr+15qO0v6k"
        "4/+KzPtMSjMsNDeOdSuMio8AAUYYJjondkx4Zi1zeofImyPcwqhnWzAAB0FYOIRkQ4uMepWtiSemyOAZKDovNzhCm25zkYmR"
        "Za67kyX3vYYAAE0GGz0RIjYaLUM6lmdbUzGFWqzXpSAGER4AFEIAFEEVJTshLDYhMDtLV2NMp3h9Va2Cbiyoy9f947EAAGYT"
        "ITAbLkQeMUMdajsmLzc+QDQhbkU2lFxVZHNatoyPh6WWk4+leMfDko/N0Y3hqx//16L+98oAADMAFT8AE0QAEUEfLDkhLDkj"
        "LjouNjckM0E/T1w9h142jWBFRTRATV1fQIVbVDBKl4hbrp9YoKRhP4l2UpxjaXF/kKN9oJVmr8V4u8J/xOWdc8WbgCuClKSo"
        "eaa7jLuj0N2k1evToR/UzX3gqiDjrJPyzkr/0h/70TDo0mf778AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADmhZLgAAAA"
        "gHRSTlN2/df+rf4A/vv++//z0/7+MPL+/P7+//xL/v7///9P/f7/////F5B24/78/v94NXCVtS3//f/9/f8Kq97k/9HT////"
        "+//++v3///3/BV0aViia47sj//v/1///0f////77//////v/+//9//v//////////////wAAAAAAAAAAAL23Q08AAAGhSURB"
        "VHjaRY2HcptAFEXfgsSCtIsQiFADCKxiSVG1inuPW7pLeu+95/sDC7bPzM7svDP3XhBiaibU+3UwTUWp1RZveL3eUABBUPqP"
        "ZVfXdVeWNcMghPoTo3wHFKrpGOGDA4xRCnERMgCojhDWuLv9wfE6IS1Dk/1vGMkAGpoQHIGQslhTFK6TCc3Hel1RFNM0b98E"
        "aJRTQTsIoyiu0GRZdl030v24fALQpR+iH9kswgkt0ol8D4RbvTolRosQ8mCdUro2GHAc1xDAK6/Re2VGt8s1m83l5ZWVJudB"
        "busqYzrdAhhdyXiZg9zHgsQo8NegJOYZ4m4s+EKRUeABKuJccp8TS6mQpC/700TwLDETL8Xf37+SKj5JzI7+nYuitP/n+0Xi"
        "8GiWiXcLRenr+Ub4My/mmXglBZtPpTdM8Ifh+FN+Lxvf3gyCJ6vPmPg8DkPHclKxMB/c31BX38bjlfftcGzZ1t5uKuZVVd04"
        "q8Qb19tt23pk2RVWldxVNUiF/dy2rRexWBq9rvLVavxOG42HOztOyXGc0mgJhtwFw5PLv/cf8Ww6H34jIK0AAAAASUVORK5C"
        "YII="),
    20: (
        "iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAMAAAC6V+0/AAABgFBMVEUPHS8UIzSV2P79yIwAAkWWeSjutB0RJDb/1JOVtM6t"
        "iSa7lCXHmiPUoyL+xRcyO0taOYSJzPjKq5MFGTkWJTW4qJkAAE8EFz0vQEiSY7aBcJ2ImKeMrMgBAAAAEzMPHC0rNjgkcEZM"
        "SjWBayuelYv4v4YACEIaKDciKDszOTY8oWt2c5JgkHuSg62ilo/apx795rQADC4DGDAAE0AZJzgaJjMdckQgLDkhLD4uNT0y"
        "iVs5h2tYanpDnnF1ZS5kaW1kjXx9lKhwpY2q2OOj6f/F17HkriHkq5fpsiL/0RP/2aIAAyYADjMABkIAD0AGGT8AFkAIHUEe"
        "b0QkKEAgMD06QDkzklQ+mWhDRThCQjRWUTNfj3pcrp9vSYl5T6F5U596UbNhe3xpiINtmoh9paVotLNvuuNzxM58xeWFW6+I"
        "YJCCcDCagimBoKyc4f+qeqe90rPHlZrPuJrPuKHgqh3m0Frp0WP//wD7/NIAAAAAAAAAAAAAAAAAAAAAAAAAAADXz2MMAAAA"
        "gHRSTlONvP39MPj+jPz+/vz8/v3h/v7+cWz/FlDi/P/+/wDR9qr++u3+/0vKuur8/v/+/v3+u7JSRPn8kN4h/v3///7//v/+"
        "/fr9//3/+/+Txm+DKGeR/ovf6///ptf////9/v///////////f///9z7//v//////f///wH/AAAAAAAAACyTQdsAAAFWSURB"
        "VHjaJct3W4JgFIbxI/ACslIhiFABFc1tQ8uWmja0vffee4+P3wve1/nrd50HfiMRVR61rFF5LZmkqFV5XYtARLPiAo0TBZ5D"
        "KD3Nx2RgkCQJKB5HHC+IcwsHdJsHmJZQkVtWVZWiNE1R0rTEM4DoMieuUF7J4WGMAgP7C5JUjCPEce5ejH21OQB17xGJND1X"
        "FEVB4PlY7Glbg6q8OGiWTdNk5Gh0aXAoGh2qgm/SMIxGw5hUlFoiUcBX84HP3yJwLT9AL0uy+D5dJII4IoyRdEjHIUNdJGa/"
        "m2Hvk+yU2C4SxI80632SZOmv1MXru+abN2ff59lOd367cxS8eXFx/uzVCbnzgavM7tSEHfQDY+j3+kMg9IHxMjM1btsTz8Dk"
        "df00EDguYJzJjG9U7Ep9E+NJAJe1IHUxk6vnDnPnDJPN97tlU6CM9XiNjYykevrctpR/wBgyZMAxIsIAAAAASUVORK5CYII="),
    16: (
        "iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAMAAAAoLQ9TAAABgFBMVEXzxJQpOEaTy/E2QlDYpiRFUF0bKTgxNjpKVml2V5Ck"
        "1/g7SFZkWS+O0f2tiSbEmSPwtRzmsSPyuIf/05kAAFUAAEsYJzg1OjYxPUxFhmZoXDB5ZCXjriP/wxn+5K0AAAAAAEgEGT0H"
        "HTwyODY1SWQ8Um8vflc1mWNJW29JnHNQqI5rWyJtq5OIWLKOZ6+WdxyTdiOmdqe4kSih4f/S1ZbyzKYADz4AAEUAAGMAEDwI"
        "GEEdKC0VazoebUIjKioiLjgyODUxNy84Ois+i3ZRLoBWNoFVTjJNSjNKRSRPTTVBTVVbUjBZUjFaYWpclIJdpH9sR5RmWy9x"
        "Yyx/ai1/bp9hkn1/zP+DbSqEa5eTeCmWermeibqmirTkrh/01lfn0GT/8sAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
        "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA/jLlYAAAA"
        "gHRSTlP9ov7M/ueVp+v+/+ix/fn+/v/+/xouaHPV//fs//z+AEc7VYj0/P783f/+2f/7///t/f/9/f93YxJ+H9D7/pCwW93n"
        "/Pz+fpTC/8zL4+T+/v6Rn7r///yt/tj+///+/P/9AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAFrIGfYAAADrSURB"
        "VHjaJcyHTsMwFAXQZ8fYTptmkb26d0sHLRvKaNl7b/j/r8AJV1d60tHVg2LRdhVFOam6TqXC6BaUFZVExDCMiJAzMqYQGrpW"
        "3XeP7+5fHoJYZ6CpAVnfsCzbLpUu4y8GF1Gsq+pY0wghgU5mYO2dhoPBcPgWdrvbhwdloK0Wr9drm2s1zq84p+DlVnOiDE2X"
        "RaYeSLiARRkCMAFASqHw842RAEh+M8B4MsnATJIMOh38LH7AaGSaKfSa7caRWHz2V2Q5hZtmY3fnGqH3/u1i/noOXq/t+/4T"
        "Qh9iID9KQPNLInnH+b/0D9Z4Gus6ITpsAAAAAElFTkSuQmCC"),
}


def set_app_icon(root):
    """Ikon a címsorba és a tálcára; a később nyíló ablakok (Válogató, párbeszédek) is ezt kapják."""
    root.app_icons = {n: tk.PhotoImage(master=root, data=d) for n, d in ICON_PNG.items()}
    root.iconphoto(True, *root.app_icons.values())

def radio_image(master, marked):
    """Saját rajzolású jelölőkör (a háttere átlátszó)."""
    img = tk.PhotoImage(master=master, width=20, height=16)
    for y in range(16):
        for x in range(16):
            r = math.hypot(x - 7.5, y - 7.5)
            if r <= 7.4:
                if r > 5.8:
                    color = "#0067c0" if marked else "#555555"
                elif marked and r <= 3.8:
                    color = "#0067c0"
                else:
                    color = "#ffffff"
                img.put(color, (x, y))
    return img


def bin_image(master):
    """Saját rajzolású kuka/lomtár ikon."""
    img = tk.PhotoImage(master=master, width=18, height=16)
    dark = "#333333"
    for x0, y0, x1, y1 in ((6, 0, 11, 1), (6, 1, 7, 2), (10, 1, 11, 2),      # fogantyú
                           (2, 2, 15, 4),                                    # fedél
                           (3, 5, 5, 15), (12, 5, 14, 15), (3, 14, 14, 16),  # oldalak és alj
                           (6, 6, 7, 13), (8, 6, 9, 13), (10, 6, 11, 13)):   # bordák
        img.put(dark, to=(x0, y0, x1, y1))
    return img


# a találati lista oszlopai: azonosító -> (szövegkulcs, alapszélesség)
COLUMNS = {"file": ("col_file", 270), "score": ("col_score", 75), "size": ("col_size", 80),
           "dims": ("col_dims", 105), "folder": ("col_folder", 420)}
MARK_WIDTH = 58          # a jelölőkörök rögzített, bal szélső oszlopa


def natural_key(text):
    """Név szerinti sorrend, mint az Intézőben: kep2 a kep10 előtt."""
    return [(0, int(part), "") if part.isdecimal() else (1, 0, part)
            for part in re.split(r"(\d+)", text.casefold()) if part]


def dimensions_of(path):
    """(szélesség, magasság) képeknél; None, ha nem kép vagy nem olvasható."""
    if os.path.splitext(path)[1].lower() not in IMAGE_EXT:
        return None
    try:
        return tuple(gdi().size(path))
    except OSError:
        return None


class Side:
    """A teljes képernyős nézet egyik oldala: vászon, görgetősávok, felirat."""

    def __init__(self, parent, slot, viewer):
        self.slot = slot
        self.frame = ttk.Frame(parent)
        self.canvas = tk.Canvas(self.frame, highlightthickness=0, bd=0, background="#ffffff")
        self.vbar = ttk.Scrollbar(self.frame, orient="vertical",
                                  command=lambda *a: viewer.scrolled(slot, "y", *a))
        self.hbar = ttk.Scrollbar(self.frame, orient="horizontal",
                                  command=lambda *a: viewer.scrolled(slot, "x", *a))
        self.caption = ttk.Label(self.frame, anchor="center", justify="center")
        self.frame.columnconfigure(0, weight=1)
        self.frame.rowconfigure(0, weight=1)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.caption.grid(row=2, column=0, columnspan=2, sticky="ew")
        self.handle = None           # a kép memóriamásolata (a fájl nincs lefoglalva)
        self.ow = self.oh = 0
        self.cx = self.cy = 0.5      # a látott terület közepe a kép arányában
        self.scale = 1.0
        self.photo = None
        self.text = ""
        self.canvas.bind("<ButtonPress-1>", lambda e: viewer.drag_start(self, e))
        self.canvas.bind("<B1-Motion>", lambda e: viewer.drag_move(self, e))
        self.canvas.bind("<ButtonRelease-1>", lambda e: viewer.drag_end(self, e))

    def free(self):
        if self.handle:
            gdi().dispose(self.handle)
        self.handle = None
        self.ow = self.oh = 0


class Viewer(tk.Toplevel):
    """Teljes képernyős összevetés: bal oldalt a csoport referenciája, jobb oldalt sorban a többi.
    Nagyítás / kicsinyítés / ablakméret / eredeti méret, görgetősávok és fogd-és-húzd mozgatás."""

    ZOOM_STEP = 1.25
    ZOOM_MIN, ZOOM_MAX = 0.05, 64.0

    def __init__(self, app, start_path=None, start_group=0):
        super().__init__(app)
        self.app = app
        self.pairs = self.collect_pairs()
        self.index = next((n for n, p in enumerate(self.pairs)
                           if p[0] == start_group and p[4] == start_path),
                          next((n for n, p in enumerate(self.pairs) if p[0] == start_group), 0))
        self.job = None
        self.del_down = False
        self.mode = "fit"            # "fit": ablakméret, "native": eredeti méret
        self.zoom = 1.0              # mindkét képre egyformán ható szorzó
        self.diff = None             # a jobb oldali kép eltérés-maszkja
        self.loaded = None
        self.dragging = False
        self.fine = None
        self.title(tr("full"))
        self.geometry(f"{self.winfo_screenwidth()}x{self.winfo_screenheight()}+0+0")
        self.attributes("-fullscreen", True)

        bar = ttk.Frame(self, padding=6)
        bar.pack(fill="x")
        ttk.Button(bar, text=tr("delete"), image=app.bin_icon, compound="left", takefocus=False,
                   command=self.delete_right).pack(side="left")
        for key, variable in (("show_diff", app.v_diff), ("pics_only", app.v_pics), ("no_ask", app.v_noask)):
            ttk.Checkbutton(bar, text=tr(key), variable=variable, takefocus=False,
                            command=self.render).pack(side="left", padx=(12, 0))
        ttk.Button(bar, text=tr("close"), takefocus=False, command=self.close).pack(side="right")
        self.position = ttk.Label(bar, anchor="center")
        self.position.pack(fill="x", expand=True)

        foot = ttk.Frame(self, padding=(6, 4))
        foot.pack(side="bottom", fill="x")
        buttons = ttk.Frame(foot)
        buttons.pack(side="right")
        self.zoom_label = ttk.Label(buttons, text="", width=14, anchor="e")
        self.zoom_label.pack(side="left", padx=(0, 8))
        for key, command in (("zoom_in", lambda: self.change_zoom(self.ZOOM_STEP)),
                             ("zoom_out", lambda: self.change_zoom(1 / self.ZOOM_STEP)),
                             ("zoom_fit", lambda: self.set_mode("fit")),
                             ("zoom_native", lambda: self.set_mode("native"))):
            ttk.Button(buttons, text=tr(key), width=3 if key in ("zoom_in", "zoom_out") else 12,
                       takefocus=False, command=command).pack(side="left", padx=2)
        self.hint = ttk.Label(foot, text=tr("full_keys"), anchor="w", justify="left")
        self.hint.pack(side="left", fill="x", expand=True)
        foot.bind("<Configure>", lambda e: self.hint.config(wraplength=max(e.width - 470, 200)))

        self.stage = ttk.Frame(self)
        self.stage.pack(fill="both", expand=True)
        self.sides = []
        for n in range(2):
            side = Side(self.stage, n, self)
            side.frame.place(relx=n / 2, rely=0, relwidth=0.5, relheight=1)
            self.sides.append(side)
        ttk.Separator(self.stage, orient="vertical").place(relx=0.5, rely=0, relheight=1)

        self.bind("<Escape>", lambda e: self.close())
        for key, step in (("<Up>", -1), ("<Prior>", -1), ("<Down>", 1), ("<Next>", 1)):
            self.bind(key, lambda e, s=step: self.move(s))
        self.bind("<MouseWheel>", lambda e: self.move(-1 if e.delta > 0 else 1))
        self.bind("<Button-4>", lambda e: self.move(-1))      # görgő Linuxon
        self.bind("<Button-5>", lambda e: self.move(1))
        self.bind("<Control-MouseWheel>", lambda e: self.change_zoom(self.ZOOM_STEP if e.delta > 0 else 1 / self.ZOOM_STEP))
        self.bind("<Control-Button-4>", lambda e: self.change_zoom(self.ZOOM_STEP))
        self.bind("<Control-Button-5>", lambda e: self.change_zoom(1 / self.ZOOM_STEP))
        for keys, action in ((("<plus>", "<equal>", "<KP_Add>"), lambda: self.change_zoom(self.ZOOM_STEP)),
                             (("<minus>", "<KP_Subtract>"), lambda: self.change_zoom(1 / self.ZOOM_STEP)),
                             (("<0>", "<KP_0>"), lambda: self.set_mode("fit")),
                             (("<1>", "<KP_1>"), lambda: self.set_mode("native"))):
            for key in keys:
                self.bind(key, lambda e, a=action: a())
        self.bind("<Delete>", self.on_delete)
        self.bind("<KeyRelease-Delete>", lambda e: setattr(self, "del_down", False))
        for key in ("<Shift-Delete>", "<Control-Shift-Delete>"):
            self.bind(key, lambda e: self.on_delete(permanent=True))
        for keys, variable in ((("<d>", "<D>"), app.v_diff), (("<p>", "<P>"), app.v_pics)):
            for key in keys:
                self.bind(key, lambda e, v=variable: (v.set(not v.get()), self.render()))
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.stage.bind("<Configure>", lambda e: self.schedule())
        self.wait_visibility()
        self.grab_set()
        self.focus_force()

    def collect_pairs(self):
        """(csoport, sorszám a csoportban, darab, referencia, összevetett fájl)"""
        return [(g, i, len(group) - 1, group[0][0], path)
                for g, (_, group) in enumerate(self.app.results)
                for i, (path, _) in enumerate(group[1:], 1)]

    def schedule(self):
        if self.job:
            self.after_cancel(self.job)
        self.job = self.after(120, self.refresh)

    def refresh(self):
        """Átméretezéskor elég újrarajzolni, a képeket nem kell újratölteni."""
        self.job = None
        if self.loaded == self.pairs[self.index:self.index + 1] and self.loaded:
            self.paint()
        else:
            self.render()

    def move(self, step):
        target = self.index + step
        if 0 <= target < len(self.pairs):
            self.index = target
            self.render()
        else:
            self.hint.config(text=tr("full_first" if step < 0 else "full_last") + "    " + tr("full_keys"))
        return "break"

    # ── betöltés ──

    def render(self):
        """Az aktuális pár betöltése (képek, feliratok, eltérések), majd kirajzolás."""
        if self.job:
            self.after_cancel(self.job)
            self.job = None
        if not self.pairs:
            return
        g, i, count, reference, path = self.pairs[self.index]
        self.position.config(text=tr("full_pos", g=g + 1, groups=len(self.app.results), i=i, count=count))
        self.hint.config(text=tr("full_keys"))
        group = self.app.results[g][1]
        self.config(cursor="watch")
        self.update_idletasks()
        self.diff = None
        for slot, (name, heading) in enumerate(((reference, "full_ref"), (path, "full_other"))):
            side = self.sides[slot]
            side.free()
            side.cx = side.cy = 0.5
            score = group[0 if slot == 0 else i][1]
            shown = f"{score:.0f}%" if score == 100 else f"{min(score, 99.9):.1f}%"
            try:
                size = human(os.path.getsize(name))
            except OSError:
                size = "?"
            details, body = [shown, size], ""
            if os.path.splitext(name)[1].lower() in IMAGE_EXT:
                try:
                    side.handle, side.ow, side.oh = gdi().load(name)
                    details.append(tr("pixels", w=side.ow, h=side.oh))
                    if slot == 1 and self.app.v_diff.get():
                        self.diff, note = self.app.difference_info(reference, name)
                        details.append(note.replace("\n", " "))
                except OSError as e:
                    details.append(tr("no_preview", e=e))
            else:
                body = text_preview(name)
            side.text = body
            side.caption.config(text=f"{tr(heading)}:  {os.path.basename(name)}\n"
                                     f"{'   •   '.join(details)}\n{os.path.dirname(name)}")
        self.loaded = self.pairs[self.index:self.index + 1]
        self.paint()
        self.config(cursor="")

    # ── nagyítás, mozgatás ──

    def set_mode(self, mode):
        self.mode, self.zoom = mode, 1.0
        for side in self.sides:
            side.cx = side.cy = 0.5
        self.paint()
        return "break"

    LADDER = (2, 3, 5, 8, 10, 12.5, 16, 20, 25, 33, 40, 50, 66, 80, 100, 125, 150, 200, 300, 400,
              600, 800, 1200, 1600, 3200, 6400)

    def change_zoom(self, factor):
        """Rögzített százalék-lépcsőn lép (…50, 66, 80, 100, 125…) a bal (referencia) kép szerint;
        a jobb kép ugyanakkora arányban követi."""
        side = next((x for x in self.sides if x.handle), None)
        if side is None:
            return "break"
        now = side.scale * 100
        if factor > 1:
            target = next((v for v in self.LADDER if v > now * 1.02), self.LADDER[-1])
        else:
            target = next((v for v in reversed(self.LADDER) if v < now / 1.02), self.LADDER[0])
        self.zoom = min(max(self.zoom * target / now, self.ZOOM_MIN / 10), self.ZOOM_MAX * 10)
        self.paint()
        return "break"

    def drag_start(self, side, event):
        self.dragging = True
        self.last = (event.x, event.y)
        if side.handle:
            side.canvas.config(cursor="fleur")

    def drag_move(self, side, event):
        if not (self.dragging and side.handle):
            return
        dx, dy = event.x - self.last[0], event.y - self.last[1]
        self.last = (event.x, event.y)
        both = not (event.state & 0x4)          # Ctrl: csak ezt a képet mozgatja
        self.pan_by(side, -dx / (side.ow * side.scale), -dy / (side.oh * side.scale), both)

    def drag_end(self, side, _event):
        self.dragging = False
        side.canvas.config(cursor="")
        self.paint()

    def pan_by(self, source, fx, fy, both=True):
        for side in (self.sides if both else [source]):
            side.cx += fx
            side.cy += fy
        self.paint(fast=True)
        if self.fine:
            self.after_cancel(self.fine)
        self.fine = self.after(160, self.paint)

    def scrolled(self, slot, axis, *args):
        side = self.sides[slot]
        if not side.handle:
            return
        lo, hi = (side.hbar if axis == "x" else side.vbar).get()
        span = hi - lo
        if args[0] == "moveto":
            centre = float(args[1]) + span / 2
        else:
            centre = (lo + hi) / 2 + int(args[1]) * span * (0.9 if args[2] == "pages" else 0.1)
        for other in self.sides:
            if axis == "x":
                other.cx = centre
            else:
                other.cy = centre
        self.paint()

    # ── kirajzolás ──

    def fit_scale(self, side, aw, ah):
        k = min(aw / side.ow, ah / side.oh)
        return max(1, int(k)) if k > 1 else k       # kis képet csak egész számú szorzóval nagyítunk

    def paint(self, fast=False):
        if self.fine and not fast:
            self.after_cancel(self.fine)
            self.fine = None
        self.update_idletasks()
        pictures = self.app.v_pics.get()
        labels = []
        thick = self.sides[0].vbar.winfo_reqwidth()
        for side in self.sides:
            if pictures and side.handle:
                side.caption.grid_remove()
            else:
                side.caption.grid()
            side.caption.config(wraplength=max(side.frame.winfo_width() - 20, 100))
            side.frame.update_idletasks()
            fw, fh = side.frame.winfo_width(), side.frame.winfo_height()
            caption = 0 if (pictures and side.handle) else side.caption.winfo_reqheight()
            aw, ah = max(fw - 4, 50), max(fh - caption - 4, 50)
            side.canvas.delete("all")
            if not side.handle:
                side.photo = None
                side.vbar.grid_remove()
                side.hbar.grid_remove()
                if side.text:
                    side.canvas.create_text(8, 8, anchor="nw", text=side.text, width=max(aw - 16, 50),
                                            font="TkFixedFont")
                labels.append("")
                continue
            base = self.fit_scale(side, aw, ah) if self.mode == "fit" else 1.0
            side.scale = min(max(base * self.zoom, 0.01), 128.0)
            sw_, sh_ = side.ow * side.scale, side.oh * side.scale
            need_x, need_y = sw_ > aw + 0.5, sh_ > ah + 0.5
            vw, vh = aw - (thick if need_y else 0), ah - (thick if need_x else 0)
            need_x, need_y = sw_ > vw + 0.5, sh_ > vh + 0.5
            vw, vh = aw - (thick if need_y else 0), ah - (thick if need_x else 0)
            (side.vbar.grid(row=0, column=1, sticky="ns") if need_y else side.vbar.grid_remove())
            (side.hbar.grid(row=1, column=0, sticky="ew") if need_x else side.hbar.grid_remove())
            dw, dh = min(vw, max(1, round(sw_))), min(vh, max(1, round(sh_)))
            src_w, src_h = dw / side.scale, dh / side.scale          # a látott rész a képen
            side.cx = min(max(side.cx, src_w / 2 / side.ow), 1 - src_w / 2 / side.ow) if src_w < side.ow else 0.5
            side.cy = min(max(side.cy, src_h / 2 / side.oh), 1 - src_h / 2 / side.oh) if src_h < side.oh else 0.5
            sx = min(max(side.cx * side.ow - src_w / 2, 0), max(side.ow - src_w, 0))
            sy = min(max(side.cy * side.oh - src_h / 2, 0), max(side.oh - src_h, 0))
            quality = 1 if fast else (5 if side.scale >= 2 else 7)
            try:
                rgb = gdi().view(side.handle, sx, sy, min(src_w, side.ow), min(src_h, side.oh), dw, dh, quality)
                if side.slot == 1 and self.diff:
                    mw, mh, mask = self.diff
                    rgb = diff_overlay(rgb, dw, dh, mask, mw, mh, sx / side.ow, sy / side.oh,
                                       min(1.0, (sx + src_w) / side.ow), min(1.0, (sy + src_h) / side.oh))
                side.photo = tk.PhotoImage(master=self, data=b"P6 %d %d 255\n" % (dw, dh) + rgb, format="PPM")
                side.canvas.create_image((vw - dw) // 2, (vh - dh) // 2, anchor="nw", image=side.photo)
            except (OSError, tk.TclError) as e:
                side.canvas.create_text(8, 8, anchor="nw", text=tr("no_preview", e=e), width=max(aw - 16, 50))
            if need_x:
                side.hbar.set(sx / side.ow, min(1.0, (sx + src_w) / side.ow))
            if need_y:
                side.vbar.set(sy / side.oh, min(1.0, (sy + src_h) / side.oh))
            labels.append(f"{side.scale * 100:.0f}%")
        self.zoom_label.config(text="   |   ".join(x for x in labels if x))

    def on_delete(self, _event=None, permanent=False):
        if not self.del_down:          # a lenyomva tartott Del ne töröljön sorozatban
            self.del_down = True
            self.delete_right(permanent)
        return "break"

    def delete_right(self, permanent=False):
        if not self.pairs:
            return
        if not permanent and not WINDOWS:
            messagebox.showinfo(tr("unavailable"), tr("bin_windows"), parent=self)
            return
        path = self.pairs[self.index][4]
        if not self.app.v_noask.get():       # a bal oldali referencia mindig megmarad
            text = tr("ask_permanent" if permanent else "ask_bin_all", n=1) + "\n\n" + os.path.basename(path)
            confirmed = self.app.dialog(tr("confirm"), text, confirm=True, parent=self,
                                        default_ok=not permanent)
            self.del_down = False
            self.grab_set()
            self.focus_force()
            if not confirmed:
                return
        before = [(p[3], p[4]) for p in self.pairs[:self.index]]
        try:
            (os.remove if permanent else to_recycle_bin)(path)
        except OSError as e:
            messagebox.showerror(tr("error"), str(e), parent=self)
            return
        self.app.forget({path})
        self.app.set_status("removed" if permanent else "binned", n=1)
        self.pairs = self.collect_pairs()
        if not self.pairs:
            self.close()
            return
        left = {(p[3], p[4]) for p in self.pairs}
        self.index = min(sum(key in left for key in before), len(self.pairs) - 1)
        self.render()

    def close(self):
        if self.job:
            self.after_cancel(self.job)
        current = self.pairs[self.index] if self.pairs else None
        if self.fine:
            self.after_cancel(self.fine)
        for side in self.sides:
            side.free()
        self.grab_release()
        self.destroy()
        if current:                     # a fő ablakban ott folytatjuk, ahol abbahagytuk
            self.app.highlight_path(current[0], current[4])
        self.app.tree.focus_force()


class App(tk.Tk):
    def __init__(self):
        global LANG
        super().__init__()
        LANG = load_language()
        set_app_icon(self)
        self.geometry("1150x700")
        self.minsize(1150, 600)
        self.queue = queue.Queue()
        self.cancel = threading.Event()
        self.busy = False
        self.results = []
        self.paths = {}          # fa-elem -> útvonal
        self.row_groups = {}
        self.marked = set()      # törlésre megjelölt útvonalak
        self.auto_marked = set() # a "Másodpéldányok jelölése" gomb által megjelöltek
        self.photos = [None, None]
        self.anchor = None       # Shift-kijelölés kezdőpontja
        self.diff_cache = {}
        self.dims = {}           # útvonal -> (szélesség, magasság)
        self.sort = None         # (oszlop, csökkenő?)
        self.drag = None         # fejléc húzása: [oszlop, kezdő x, húzzuk?]
        self.resizing = False
        self.resize_job = None
        self.translated = []     # (elem, szövegkulcs)
        self.status_key = ("ready", {})
        self.icons = (radio_image(self, False), radio_image(self, True))
        self.bin_icon = bin_image(self)
        self.sorter = None       # a Válogató ablaka (valogato.py), ha nyitva van
        self._build()
        self.apply_language()
        self.bind("<Delete>", lambda e: self.delete(permanent=False))
        for key in ("<Shift-Delete>", "<Control-Shift-Delete>"):
            self.bind(key, lambda e: self.delete(permanent=True))
        for key in ("<Control-a>", "<Control-A>"):
            self.bind(key, self.highlight_all)
        self.after(100, self._poll)
        if WINDOWS:
            self.state("zoomed")             # teljes képernyő: nagyobb előnézet
        self.after(200, lambda: self.panes.sashpos(0, int(self.winfo_width() * 0.54)))

    def _widget(self, cls, parent, key, **options):
        widget = cls(parent, **options)
        self.translated.append((widget, key))
        return widget

    def _build(self):
        self.v_diff = tk.BooleanVar(value=False)
        self.v_pics = tk.BooleanVar(value=False)
        self.v_noask = tk.BooleanVar(value=False)    # induláskor mindig kérdez
        W = self._widget
        tools = ttk.Frame(self, padding=(8, 8, 8, 0))
        tools.pack(fill="x")
        W(ttk.Button, tools, "delete", command=self.delete, image=self.bin_icon, compound="left").pack(side="left")
        W(ttk.Checkbutton, tools, "no_ask", variable=self.v_noask,
          command=lambda: self.tree.focus_set()).pack(side="left", padx=(10, 0))
        self.mark_label = ttk.Label(tools)
        self.mark_label.pack(side="left", padx=10)
        W(ttk.Button, tools, "about", command=self.show_about).pack(side="right")
        W(ttk.Button, tools, "help", command=self.show_help).pack(side="right", padx=(8, 4))
        W(ttk.Button, tools, "sorter", command=self.open_sorter).pack(side="right", padx=(8, 4))
        self.v_lang = tk.StringVar(value=next(n for n, c in LANGUAGES.items() if c == LANG))
        box = ttk.Combobox(tools, textvariable=self.v_lang, values=list(LANGUAGES), state="readonly", width=10)
        box.pack(side="right", padx=8)
        box.bind("<<ComboboxSelected>>", lambda e: self.change_language())
        W(ttk.Label, tools, "language").pack(side="right")

        top = ttk.Frame(self, padding=8)
        top.pack(fill="x")
        self.folders = tk.Listbox(top, height=6, selectmode="extended")
        self.folders.pack(side="left", fill="both", expand=True)
        for key in ("<Delete>", "<Shift-Delete>", "<Control-Shift-Delete>"):
            self.folders.bind(key, lambda e: (self.remove_folder(), "break")[1])   # itt a Del nem töröl fájlt
        side = ttk.Frame(top)
        side.pack(side="left", padx=(8, 0))
        W(ttk.Button, side, "add_folder", command=self.add_folder).pack(fill="x")
        W(ttk.Button, side, "add_files", command=self.add_files).pack(fill="x", pady=(2, 0))
        W(ttk.Button, side, "remove_folder", command=self.remove_folder).pack(fill="x", pady=2)
        W(ttk.Button, side, "two_files", command=self.two_files).pack(fill="x")
        run = ttk.Frame(side)              # Indítás + Leállítás együtt olyan széles, mint a gombok felette
        run.pack(fill="x", pady=(2, 0))
        run.columnconfigure((0, 1), weight=1, uniform="run")
        self.b_start = W(ttk.Button, run, "start", command=self.start, width=1)
        self.b_start.grid(row=0, column=0, sticky="ew", padx=(0, 1))
        self.b_stop = W(ttk.Button, run, "stop", command=self.cancel.set, state="disabled", width=1)
        self.b_stop.grid(row=0, column=1, sticky="ew", padx=(1, 0))

        opt = ttk.Frame(self, padding=(8, 0))
        opt.pack(fill="x")
        self.v_rec = tk.BooleanVar(value=True)
        self.v_img = tk.BooleanVar(value=True)
        self.v_rot = tk.BooleanVar(value=False)
        self.v_other = tk.BooleanVar(value=False)
        self.v_thr = tk.IntVar(value=85)
        for key, var in (("recursive", self.v_rec), ("images", self.v_img),
                         ("rotations", self.v_rot), ("other", self.v_other)):
            W(ttk.Checkbutton, opt, key, variable=var).pack(side="left", padx=(0, 8))
        W(ttk.Label, opt, "threshold").pack(side="left")
        self.thr_label = ttk.Label(opt, text="85%", width=5)
        ttk.Scale(opt, from_=60, to=100, length=110,
                  command=lambda v: (self.v_thr.set(round(float(v))),
                                     self.thr_label.config(text=f"{self.v_thr.get()}%")),
                  value=85).pack(side="left", padx=4)
        self.thr_label.pack(side="left")
        self.v_cache = tk.BooleanVar(value=True)
        self.v_cores = tk.BooleanVar(value=True)
        self.v_fast = tk.BooleanVar(value=False)
        for key, var in (("opt_cache", self.v_cache), ("opt_cores", self.v_cores), ("opt_fast", self.v_fast)):
            W(ttk.Checkbutton, opt, key, variable=var).pack(side="left", padx=(10, 0))

        bar = ttk.Frame(self, padding=8)
        bar.pack(side="bottom", fill="x")
        W(ttk.Button, bar, "open", command=lambda: self.act(False)).pack(side="left")
        W(ttk.Button, bar, "open_folder", command=lambda: self.act(True)).pack(side="left", padx=4)
        W(ttk.Button, bar, "export", command=self.export).pack(side="left")
        W(ttk.Button, bar, "clear", command=self.clear_all).pack(side="left", padx=4)
        W(ttk.Button, bar, "mark_dups", command=self.mark_duplicates).pack(side="left")
        W(ttk.Button, bar, "unmark", command=self.unmark).pack(side="left", padx=4)
        self.status = ttk.Label(bar)
        self.status.pack(side="right")
        self.progress = ttk.Progressbar(self, mode="determinate")
        self.progress.pack(side="bottom", fill="x", padx=8)

        self.panes = ttk.PanedWindow(self, orient="horizontal")   # az elválasztó egérrel húzható
        self.panes.pack(fill="both", expand=True, padx=8, pady=8)
        main = ttk.Frame(self.panes)
        preview = ttk.Frame(self.panes, padding=(6, 0, 0, 0))
        self.panes.add(main, weight=1)
        self.panes.add(preview, weight=1)
        switches = ttk.Frame(preview)
        switches.pack(fill="x", pady=(0, 4))
        switches.columnconfigure((0, 1, 2), weight=1, uniform="switch")
        # három egyforma gomb; a bekapcsolt benyomva marad és pipát kap
        diff = ttk.Button(switches, width=1, command=lambda: self.flip(self.v_diff))
        pics = ttk.Button(switches, width=1, command=lambda: self.flip(self.v_pics))
        full = W(ttk.Button, switches, "full", width=1, command=self.full_screen)
        for column, button in enumerate((diff, pics, full)):
            button.grid(row=0, column=column, sticky="nsew", padx=1, ipady=3)
        self.switches = [(diff, "show_diff", self.v_diff), (pics, "pics_only", self.v_pics)]
        self.stage = ttk.Frame(preview, width=500, height=400)
        self.stage.pack(fill="both", expand=True)
        self.cells, self.preview_labels, self.preview_titles = [], [], []
        for key in ("prev_first", "prev_sel"):
            cell = ttk.Frame(self.stage)
            title = W(ttk.Label, cell, key, anchor="center")
            title.pack(fill="x")
            self.preview_titles.append(title)
            lbl = ttk.Label(cell, anchor="n", justify="center", compound="top")
            lbl.pack(fill="both", expand=True)
            self.cells.append(cell)
            self.preview_labels.append(lbl)
        self.arrange(side_by_side=True)
        self.stage.bind("<Configure>", self.on_resize)
        # a main keret mérete nem függ az oszlopoktól, így szélesítéskor nem ugrál az elválasztó
        main.grid_propagate(False)
        main.rowconfigure(0, weight=1)
        main.columnconfigure(0, weight=1)
        self.tree = ttk.Treeview(main, columns=tuple(COLUMNS), selectmode="extended", height=5)
        self.load_columns()
        scroll = ttk.Scrollbar(main, command=self.tree.yview)
        across = ttk.Scrollbar(main, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=scroll.set, xscrollcommand=across.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        across.grid(row=1, column=0, sticky="ew")
        self.drop_line = tk.Frame(self.tree, width=3, background="#0067c0")   # ide kerül a húzott oszlop
        self.tree.bind("<B1-Motion>", self.on_drag)
        self.tree.bind("<ButtonRelease-1>", self.on_release)
        self.tree.bind("<Shift-MouseWheel>",
                       lambda e: (self.tree.xview_scroll(-60 if e.delta > 0 else 60, "units"), "break")[1])
        self.tree.bind("<<TreeviewSelect>>", self.show_preview)
        self.tree.bind("<Button-1>", self.on_click)
        self.tree.bind("<Control-Button-1>", lambda e: self.on_click(e, ctrl=True))
        self.tree.bind("<Double-Button-1>", self.on_double)
        self.tree.bind("<Control-Double-Button-1>", lambda e: self.on_click(e, ctrl=True))
        self.tree.bind("<space>", lambda e: self.toggle(None))
        self.tree.bind("<Escape>", lambda e: self.tree.selection_set(()))
        self.tree.bind("<Shift-Up>", lambda e: self.extend(-1))
        self.tree.bind("<Shift-Down>", lambda e: self.extend(1))
        self.tree.bind("<Shift-Button-1>", self.on_shift_click)

    # --- nyelv, súgó ---
    def change_language(self):
        global LANG
        LANG = LANGUAGES[self.v_lang.get()]
        save_language(LANG)
        self.apply_language()
        self.tree.focus_set()

    def flip(self, variable):
        variable.set(not variable.get())
        self.update_switches()
        self.show_preview()
        self.tree.focus_set()

    def update_switches(self):
        for button, key, variable in self.switches:
            on = variable.get()
            button.config(text=("✔ " if on else "") + tr(key))
            button.state(["pressed" if on else "!pressed"])
        for title, label in zip(self.preview_titles, self.preview_labels):
            if self.v_pics.get():
                title.pack_forget()
            else:
                title.pack(fill="x", before=label)

    def apply_language(self):
        self.title(f"{APP_NAME} {VERSION} – " + tr("title"))
        for widget, key in self.translated:
            widget.config(text=tr(key))
        self.update_switches()
        self.update_headings()
        self.refresh_keeping_highlight()
        key, values = self.status_key
        self.status.config(text=tr(key, **values))
        if self.sorter is not None and self.sorter.winfo_exists():
            self.sorter.apply_language()

    def set_status(self, key, **values):
        self.status_key = (key, values)
        self.status.config(text=tr(key, **values))

    def confirmed(self, title_key, text):
        """OK / Mégse kérdés; a "Ne kérdezzen" kapcsolóval kimarad."""
        return self.v_noask.get() or self.dialog(tr(title_key), text, confirm=True)

    def dialog(self, title, text, confirm=False, parent=None, warning=None, default_ok=False):
        """Saját ablak, hogy a gombok is a választott nyelven legyenek. Igaz = OK."""
        parent = parent or self
        win = tk.Toplevel(parent)
        win.title(title)
        win.transient(parent)
        answer = [False]

        def close(value):
            answer[0] = value
            win.destroy()

        buttons = ttk.Frame(win, padding=8)
        buttons.pack(side="bottom", fill="x")
        if warning:                      # feltűnő sárga sáv piros félkövér szöveggel
            frame = tk.Frame(win, background="#c40000", padx=4, pady=4)
            frame.pack(side="top", fill="x", padx=8, pady=(8, 0))
            tk.Label(frame, text=warning, background="#ffd800", foreground="#b00000", padx=14, pady=12,
                     font=("Segoe UI", 12, "bold"), wraplength=460, justify="center").pack(fill="x")
        if confirm:
            default = ttk.Button(buttons, text=tr("cancel"), command=lambda: close(False))
            default.pack(side="right")
            ok = ttk.Button(buttons, text=tr("ok"), command=lambda: close(True))
            ok.pack(side="right", padx=8)
            ok.bind("<Return>", lambda e: close(True))
            ttk.Label(win, text=text, padding=16, wraplength=480, justify="left").pack(fill="both", expand=True)
        else:
            default = ttk.Button(buttons, text=tr("close"), command=lambda: close(False))
            default.pack(side="right")
            body = tk.Text(win, width=68, height=28, wrap="word", font="TkDefaultFont", padx=12, pady=8)
            scroll = ttk.Scrollbar(win, command=body.yview)
            body.configure(yscrollcommand=scroll.set)
            body.insert("1.0", text)
            body.config(state="disabled")
            scroll.pack(side="right", fill="y")
            body.pack(fill="both", expand=True)
        default.bind("<Return>", lambda e: close(False))
        if confirm and default_ok:        # Lomtárnál (visszaállítható) az Enter = OK
            default = ok
        win.bind("<Escape>", lambda e: close(False))
        win.update_idletasks()
        x = parent.winfo_rootx() + max(0, (parent.winfo_width() - win.winfo_reqwidth()) // 2)
        y = parent.winfo_rooty() + max(0, (parent.winfo_height() - win.winfo_reqheight()) // 3)
        win.geometry(f"+{x}+{y}")
        win.wait_visibility()
        win.grab_set()
        default.focus_set()
        self.wait_window(win)
        self.tree.focus_set()    # a billentyűk a bezárás után is működjenek
        return answer[0]

    def open_sorter(self):
        """Válogató: képnézegető és szelektáló (külön fájl: valogato.py)."""
        if self.sorter is not None and self.sorter.winfo_exists():
            self.sorter.deiconify()
            self.sorter.lift()
            self.sorter.focus_force()
            return
        before = set(self.winfo_children())
        where = "valogato.py"
        try:
            import valogato
            where = getattr(valogato, "__file__", where)
            self.sorter = valogato.Sorter(self, sys.modules[__name__])
        except Exception as e:   # ne maradjon üres ablak: bezárjuk, és megmutatjuk a hibát
            for window in set(self.winfo_children()) - before:
                window._closed = True
                window.destroy()
            details = "".join(traceback.format_exception(type(e), e, e.__traceback__))
            self.clipboard_clear()
            self.clipboard_append(f"{where}\n{details}")
            messagebox.showerror(tr("error"), f"{where}\n\n{details[-1500:]}")

    def show_help(self):
        self.dialog(tr("help"), tr("help_text"))
        self.tree.focus_set()

    # --- oszlopok és rendezés ---
    def load_columns(self):
        """Az oszlopok mentett sorrendje és szélessége."""
        saved = load_settings().get("columns")
        saved = saved if isinstance(saved, dict) else {}
        order, widths = saved.get("order"), saved.get("widths")
        if not (isinstance(order, list) and sorted(map(str, order)) == sorted(COLUMNS)):
            order = list(COLUMNS)
        widths = widths if isinstance(widths, dict) else {}
        self.tree.column("#0", width=MARK_WIDTH, minwidth=MARK_WIDTH, stretch=False)
        for col, (_, default) in COLUMNS.items():
            width = widths.get(col)
            width = width if isinstance(width, int) and 40 <= width <= 3000 else default
            self.tree.column(col, width=width, minwidth=40, stretch=False,
                             anchor="e" if col in ("size", "dims") else "w")
        self.tree.configure(displaycolumns=order)

    def column_order(self):
        return list(self.tk.splitlist(self.tree.cget("displaycolumns")))

    def save_columns(self):
        save_setting("columns", {"order": self.column_order(),
                                 "widths": {col: self.tree.column(col, "width") for col in COLUMNS}})

    def update_headings(self):
        for col, (key, _) in COLUMNS.items():
            arrow = ""
            if self.sort and self.sort[0] == col:
                arrow = "  ▼" if self.sort[1] else "  ▲"
            self.tree.heading(col, text=tr(key) + arrow, anchor="w")

    def column_at(self, x):
        number = int(self.tree.identify_column(x)[1:] or 0)
        order = self.column_order()
        return order[number - 1] if 0 < number <= len(order) else None

    def column_edges(self):
        """[(oszlop, bal széle, szélessége)] a látható ablakhoz képest."""
        order = self.column_order()
        total = self.tree.column("#0", "width") + sum(self.tree.column(c, "width") for c in order)
        x = self.tree.column("#0", "width") - round(self.tree.xview()[0] * total)
        edges = []
        for col in order:
            width = self.tree.column(col, "width")
            edges.append((col, x, width))
            x += width
        return edges

    def drop_position(self, x):
        edges = self.column_edges()
        index = sum(x > left + width / 2 for _, left, width in edges)
        line = edges[index][1] if index < len(edges) else edges[-1][1] + edges[-1][2]
        return index, line

    def on_heading_press(self, event):
        """Fejléc: kattintás = rendezés, húzás = áthelyezés; a határvonal húzása = szélesítés."""
        region = self.tree.identify_region(event.x, event.y)
        self.resizing = region == "separator"
        self.drag = None
        if self.resizing:
            return None               # a szélesítést a Treeview végzi
        column = self.column_at(event.x)
        if column:
            self.drag = [column, event.x, False]
        return "break"

    def on_drag(self, event):
        if not self.drag:
            return None
        if abs(event.x - self.drag[1]) > 8:
            self.drag[2] = True
        if self.drag[2]:
            if event.x > self.tree.winfo_width() - 20:      # a szélénél tovább görget
                self.tree.xview_scroll(25, "units")
            elif event.x < 20:
                self.tree.xview_scroll(-25, "units")
            self.tree.update_idletasks()
            _, line = self.drop_position(event.x)
            line = min(max(line - 1, 0), self.tree.winfo_width() - 3)
            self.drop_line.place(x=line, y=0, relheight=1)
            self.tree.config(cursor="fleur")
        return "break"

    def on_release(self, event):
        if self.resizing:
            self.resizing = False
            self.after_idle(self.columns_resized)
            return None
        if not self.drag:
            return None
        column, _, moved = self.drag
        self.drag = None
        self.drop_line.place_forget()
        self.tree.config(cursor="")
        if moved:
            self.move_column(column, self.drop_position(event.x)[0])
        elif self.column_at(event.x) == column and self.tree.identify_region(event.x, event.y) == "heading":
            self.sort_by(column)
        return "break"

    def move_column(self, column, index):
        order = self.column_order()
        old = order.index(column)
        order.remove(column)
        order.insert(index - (index > old), column)
        self.tree.configure(displaycolumns=order)
        self.save_columns()

    def columns_resized(self):
        self.tree.configure(displaycolumns=self.column_order())   # a vízszintes csúszka frissítése
        self.save_columns()

    def fit_column(self, column):
        """Dupla kattintás a határvonalon: a leghosszabb tartalomhoz igazít, mint az Intéző."""
        font = tkinter.font.nametofont("TkDefaultFont")
        texts = [self.tree.heading(column, "text")]
        for group in self.tree.get_children():
            texts += [self.tree.set(row, column) for row in (group,) + self.tree.get_children(group)]
        self.tree.column(column, width=min(max(font.measure(t) for t in texts) + 20, 3000))
        self.columns_resized()

    def sort_by(self, column):
        """Ismételt kattintás megfordítja a sorrendet."""
        if self.busy:
            return
        descending = not self.sort[1] if self.sort and self.sort[0] == column else False
        self.sort = (column, descending)
        self.update_headings()
        self.refresh_keeping_highlight()

    def sort_results(self):
        """Csak a csoportok sorrendje változik, a csoporton belüli nem. A kulcs a felső (100%) fájl."""
        if not self.sort:
            return
        column, descending = self.sort

        def size_of(path):
            try:
                return os.path.getsize(path)
            except OSError:
                return -1

        def key(entry):
            group = entry[1]
            first = group[0][0]
            if column == "file":
                return natural_key(os.path.basename(first))
            if column == "folder":
                return natural_key(os.path.dirname(first))
            if column == "size":
                return size_of(first)
            if column == "dims":
                width, height = self.dimensions(first) or (0, 0)
                return width * height, width
            # egyezés: a felső mindig 100%, ezért a csoport legjobb további egyezése számít
            return max(score for _, score in group[1:])

        self.results.sort(key=key, reverse=descending)

    def dimensions(self, path):
        if path not in self.dims:
            self.dims[path] = dimensions_of(path)
        return self.dims[path]

    def refresh_keeping_highlight(self):
        """Újrarajzolás úgy, hogy a kék kijelölés ugyanazokon a sorokon maradjon."""
        def identity(item):
            parent = self.tree.parent(item)
            return self.row_groups.get(parent or item), self.paths.get(item)

        selected = {identity(i) for i in self.tree.selection()}
        focus = identity(self.tree.focus()) if self.tree.focus() else None
        self.refresh()
        rows = [r for g in self.tree.get_children() for r in (g,) + self.tree.get_children(g)]
        again = [r for r in rows if identity(r) in selected]
        if again:
            current = next((r for r in again if identity(r) == focus), again[0])
            self.tree.focus(current)
            self.tree.selection_set(again)
            self.tree.see(current)

    # --- kiemelés és jelölés ---
    def highlight_all(self, event=None):
        """Ctrl+A: minden fájlsor kék kijelölése; a jelölőkörök nem változnak."""
        if event is not None and event.widget in (self.folders, str(self.folders)):
            return None               # a mappalistában nem a találatokat jelöli ki
        rows = self.file_rows()
        if rows:
            if self.tree.focus() not in rows:
                self.tree.focus(rows[0])
            self.anchor = rows[0]
            self.tree.selection_set(rows)
            self.tree.focus_set()
        return "break"

    def file_rows(self):
        return [i for group in self.tree.get_children() for i in self.tree.get_children(group)]

    def highlight_range(self, target):
        """Kékre emeli a kezdőpont és a cél közötti fájlokat; a jelölőkörök nem változnak."""
        rows = self.file_rows()
        selection = self.tree.selection()
        if self.anchor not in rows or len(selection) <= 1:
            start = selection[0] if selection else self.tree.focus()
            self.anchor = start if start in rows else target
        a, b = sorted((rows.index(self.anchor), rows.index(target)))
        self.tree.focus(target)
        self.tree.selection_set(rows[a:b + 1])
        self.tree.see(target)

    def extend(self, step):
        rows, current = self.file_rows(), self.tree.focus()
        if not rows:
            return "break"
        if current in rows:
            target = rows[min(max(rows.index(current) + step, 0), len(rows) - 1)]
        elif current:                   # csoportfejlécen áll
            first = rows.index(self.tree.get_children(current)[0])
            target = rows[first if step > 0 else max(first - 1, 0)]
        else:
            target = rows[0]
        self.highlight_range(target)
        return "break"

    def on_shift_click(self, event):
        if self.tree.identify_region(event.x, event.y) in ("heading", "separator"):
            return self.on_heading_press(event)
        item = self.tree.identify_row(event.y)
        if item not in self.paths:
            return None
        self.tree.focus_set()
        self.highlight_range(item)
        return "break"

    def on_click(self, event, ctrl=False):
        if self.tree.identify_region(event.x, event.y) in ("heading", "separator"):
            return self.on_heading_press(event)
        self.drag, self.resizing = None, False
        item = self.tree.identify_row(event.y)
        if not item and self.tree.identify_region(event.x, event.y) == "nothing":
            self.tree.focus_set()
            self.tree.selection_set(())      # üres területre kattintás: nincs kiemelés
        if item not in self.paths:
            return None
        if not ctrl and "image" not in self.tree.identify("element", event.x, event.y):
            return None          # sima kattintás: csak kiemelés
        self.tree.focus_set()
        self.tree.focus(item)
        if item not in self.tree.selection():
            self.tree.selection_set(item)
        else:
            self.show_preview()
        self.toggle(item)
        return "break"

    def on_double(self, event):
        region = self.tree.identify_region(event.x, event.y)
        if region == "separator":
            column = self.column_at(event.x)
            if column:
                self.fit_column(column)
            return "break"
        if region == "heading":
            return self.on_heading_press(event)      # gyors második kattintás is rendez
        item = self.tree.identify_row(event.y)
        if item not in self.paths:
            return None
        if "image" in self.tree.identify("element", event.x, event.y):
            return self.on_click(event)
        self.tree.focus(item)
        self.tree.selection_set(item)
        self.act(False)
        return "break"

    def toggle(self, item):
        """A fájl jelölésének váltása; ha ki van emelve, az összes kiemelté ugyanarra vált."""
        highlighted = [i for i in self.tree.selection() if i in self.paths]
        if item in highlighted:
            targets = highlighted
        else:
            targets = [item] if item in self.paths else highlighted
        if not targets:
            return "break"
        if item in self.paths:
            mark = self.paths[item] not in self.marked
        else:
            mark = not all(self.paths[i] in self.marked for i in targets)
        paths = {self.paths[i] for i in targets}
        self.marked = self.marked | paths if mark else self.marked - paths
        self.update_marks()
        return "break"

    def choose(self, title, text, options):
        """Saját ablak több gombbal; visszaadja a választott értéket, vagy None."""
        win = tk.Toplevel(self)
        win.title(title)
        win.transient(self)
        answer = [None]

        def close(value):
            answer[0] = value
            win.destroy()

        ttk.Label(win, text=text, padding=16, wraplength=520, justify="left").pack(fill="both", expand=True)
        buttons = ttk.Frame(win, padding=8)
        buttons.pack(fill="x")
        cancel = ttk.Button(buttons, text=tr("cancel"), command=lambda: close(None))
        cancel.pack(side="right")
        for label, value in reversed(options):
            ttk.Button(buttons, text=label, command=lambda v=value: close(v)).pack(side="right", padx=(0, 8))
        win.bind("<Escape>", lambda e: close(None))
        win.update_idletasks()
        x = self.winfo_rootx() + max(0, (self.winfo_width() - win.winfo_reqwidth()) // 2)
        y = self.winfo_rooty() + max(0, (self.winfo_height() - win.winfo_reqheight()) // 3)
        win.geometry(f"+{x}+{y}")
        win.wait_visibility()
        win.grab_set()
        cancel.focus_set()
        self.wait_window(win)
        self.tree.focus_set()
        return answer[0]

    def mark_duplicates(self):
        if self.busy:
            return
        if self.auto_marked and self.marked == self.auto_marked:      # második megnyomás: visszavonás
            self.marked, self.auto_marked = set(), set()
            self.update_marks()
            self.set_status("dups_off")
            return
        kinds = {kind for kind, _ in self.results}
        similar = False
        if "sim_image" in kinds:
            choice = self.choose(tr("dups_title"), tr("dups_ask"),
                                 [(tr("dups_exact"), "exact"), (tr("dups_all"), "all")])
            if choice is None:
                return
            similar = choice == "all"
        results, estimator = list(self.results), Estimator()

        def progress(label, i, n, work=None, extra=0.0):
            update = estimator(label, i, n, work, extra)
            if update:
                self.queue.put(("progress",) + update)

        def done(marked):
            self.marked, self.auto_marked = set(marked), set(marked)
            self.update_marks()
            if not marked:
                self.set_status("dups_none")
                return
            size = sum(os.path.getsize(p) for p in marked if os.path.exists(p))
            self.set_status("dups_done", n=len(marked), size=human(size))

        self.run_worker(lambda: find_duplicates(results, similar, progress, self.cancel), done)

    def unmark(self):
        """Jelölések megszüntetése: Mind / Csak a kékkel kijelöltek / Mégse.
        "Ne kérdezzen" mellett: a kijelölteknél, kijelölés nélkül mindenhol."""
        if self.busy:
            return
        if not self.marked:
            messagebox.showinfo(tr("unmark_title"), tr("unmark_empty"))
            return
        highlighted = set()
        for item in self.tree.selection():
            for row in ([item] if item in self.paths else self.tree.get_children(item)):
                highlighted.add(self.paths[row])
        selected = self.marked & highlighted
        if self.v_noask.get():
            choice = "sel" if highlighted else "all"
        else:
            choice = self.choose(tr("unmark_title"), tr("unmark_ask", n=len(selected), total=len(self.marked)),
                                 [(tr("unmark_btn_all"), "all"), (tr("unmark_btn_sel"), "sel")])
        if choice is None:
            return
        targets = set(self.marked) if choice == "all" else selected
        if not targets:
            messagebox.showinfo(tr("unmark_title"), tr("unmark_none_sel"))
            return
        self.marked -= targets
        if not self.marked:
            self.auto_marked = set()
        self.update_marks()
        self.set_status("unmarked", n=len(targets))

    def update_marks(self):
        for item, path in self.paths.items():
            self.tree.item(item, image=self.icons[path in self.marked])
        self.mark_label.config(text=tr("marked", n=len(self.marked)))

    # --- műveletek ---
    def add_folder(self):
        folder = filedialog.askdirectory()
        if folder and folder not in self.folders.get(0, "end"):
            self.folders.insert("end", folder)

    def add_files(self):
        """Tetszőleges számú fájl; a párbeszédablak a bekapcsolt fájltípusokat mutatja."""
        images = (tr("type_images"), " ".join("*" + e for e in sorted(IMAGE_EXT)))
        types = [(tr("type_all"), "*.*"), images] if self.v_other.get() else [images]
        chosen = filedialog.askopenfilenames(title=tr("pick_files"), filetypes=types)
        if chosen:
            self.insert_sources(self.tk.splitlist(chosen))

    def insert_sources(self, paths):
        listed = set(self.folders.get(0, "end"))
        new = [p for p in dict.fromkeys(paths) if p not in listed]
        if new:
            self.folders.insert("end", *new)
            self.folders.see("end")
        self.set_status("files_added", n=len(new))

    def show_about(self):
        win = tk.Toplevel(self)
        win.title(tr("about"))
        win.transient(self)
        win.resizable(False, False)
        body = ttk.Frame(win, padding=(24, 16))
        body.pack(fill="both", expand=True)

        def line(text, size=10, style="", pady=2):
            ttk.Label(body, text=text, font=("Segoe UI", size, style) if style else ("Segoe UI", size),
                      justify="center", anchor="center").pack(fill="x", pady=pady)

        ttk.Label(body, image=self.app_icons[64], anchor="center").pack(fill="x", pady=(0, 6))
        line(f"{APP_NAME} {VERSION}", 18, "bold")
        line(tr("about_license"), 11)
        license_box = tk.Text(body, width=82, height=20, wrap="word", font=("Segoe UI", 8), padx=8, pady=6)
        license_box.insert("1.0", "\n\n".join(part.replace("\n", " ") for part in LICENSE_TEXT.split("\n\n")))
        license_box.config(state="disabled")
        license_box.pack(fill="x", pady=8)
        line(tr("about_dedication"), 12, "italic", 8)
        ttk.Separator(body).pack(fill="x", pady=6)
        line("Soli Deo Gloria", 13, "italic")
        close = ttk.Button(win, text=tr("close"), command=win.destroy)
        close.pack(pady=(0, 12))
        for key in ("<Escape>", "<Return>"):
            win.bind(key, lambda e: win.destroy())
        win.update_idletasks()
        x = self.winfo_rootx() + max(0, (self.winfo_width() - win.winfo_reqwidth()) // 2)
        y = self.winfo_rooty() + max(0, (self.winfo_height() - win.winfo_reqheight()) // 3)
        win.geometry(f"+{x}+{y}")
        win.wait_visibility()
        win.grab_set()
        close.focus_set()
        self.wait_window(win)
        self.tree.focus_set()

    def remove_folder(self):
        chosen = self.folders.curselection()
        if not chosen or not self.confirmed("remove_folder", tr("ask_remove", n=len(chosen))):
            return
        for i in reversed(chosen):
            self.folders.delete(i)

    def run_worker(self, job, done):
        if self.busy:
            return
        self.busy = True
        self.cancel.clear()
        self.b_start.config(state="disabled")
        self.b_stop.config(state="normal")

        def work():
            try:
                self.queue.put(("done", done, job()))
            except Cancelled:
                self.queue.put(("error", "stopped", {}))
            except Exception as e:  # a hibát a felületen jelezzük
                self.queue.put(("error", "error_status", {"e": e}))

        threading.Thread(target=work, daemon=True).start()

    def start(self):
        folders = list(self.folders.get(0, "end"))
        if not folders:
            messagebox.showinfo(tr("no_folder_title"), tr("no_folder"))
            return
        opts = {"recursive": self.v_rec.get(), "images": self.v_img.get(), "rotations": self.v_rot.get(),
                "other": self.v_other.get(), "threshold": self.v_thr.get(), "cache": self.v_cache.get(),
                "cores": self.v_cores.get(), "fast": self.v_fast.get()}
        estimator, stats = Estimator(), {}

        def progress(label, i, n, work=None, extra=0.0):
            update = estimator(label, i, n, work, extra)
            if update:
                self.queue.put(("progress",) + update)

        def done(outcome):
            self.show_results(outcome)
            summary = tr(self.status_key[0], **self.status_key[1])
            self.set_status("took", summary=summary, t=span(time.monotonic() - estimator.begin),
                            cached=stats.get("cached", 0))

        def job():
            outcome = scan(folders, opts, progress, self.cancel, stats)
            paths = list(dict.fromkeys(p for _, g in outcome[0] for p, _ in g))
            dims = {}
            for i, path in enumerate(paths, 1):
                check(self.cancel)
                progress(tr("p_info"), i, len(paths))
                dims[path] = dimensions_of(path)
            self.dims = dims
            return outcome

        self.run_worker(job, done)

    def two_files(self):
        if self.busy:
            return
        a = filedialog.askopenfilename(title=tr("first_file"))
        b = a and filedialog.askopenfilename(title=tr("second_file"))
        if b:
            self.set_status("comparing")

            def done(text):
                self.set_status("done")
                messagebox.showinfo(tr("comparison"), text)

            self.run_worker(lambda: compare_two(a, b), done)

    def _poll(self):
        try:
            while True:
                kind, a, b = self.queue.get_nowait()
                if kind == "progress":
                    self.status.config(text=a)
                    self.progress["value"] = b
                    continue
                self.busy = False
                self.b_start.config(state="normal")
                self.b_stop.config(state="disabled")
                self.progress["value"] = 0
                if kind == "done":
                    a(b)
                else:
                    self.set_status(a, **b)
        except queue.Empty:
            pass
        self.after(100, self._poll)

    def show_results(self, outcome):
        self.results, errors, count = outcome
        self.marked.clear()
        self.auto_marked = set()
        self.refresh()
        self.set_status("summary", files=count, groups=len(self.results), errors=len(errors))
        if errors:
            more = "\n" + tr("more", n=len(errors) - 15) if len(errors) > 15 else ""
            messagebox.showwarning(tr("unreadable_title"), "\n".join(errors[:15]) + more)
        if WEBP_STATE["skipped"]:
            count, WEBP_STATE["skipped"] = WEBP_STATE["skipped"], 0
            offer_webp_codec(self, count)

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        self.paths.clear()
        self.row_groups = {}     # fejléc-elem -> a csoport azonosítója (rendezés után is ugyanaz)
        self.anchor = None
        self.clear_preview()
        self.sort_results()
        for n, (kind, group) in enumerate(self.results, 1):
            title = tr("group", n=n, kind=tr(kind), count=len(group))
            parent = self.tree.insert("", "end", open=True)
            self.tree.set(parent, "file", title)
            self.row_groups[parent] = id(group)
            for path, score in group:
                try:
                    size = human(os.path.getsize(path))
                except OSError:
                    size = "?"
                shown = f"{score:.0f}%" if score == 100 else f"{min(score, 99.9):.1f}%"
                dims = self.dimensions(path)
                image = os.path.splitext(path)[1].lower() in IMAGE_EXT
                pixels = f"{dims[0]} × {dims[1]}" if dims else "?" if image else ""
                item = self.tree.insert(parent, "end", values=(os.path.basename(path), shown, size,
                                                               pixels, os.path.dirname(path)))
                self.paths[item] = path
        self.update_marks()

    def current(self):
        """Az a sor, amelyiken a kurzor áll (ha ki van emelve)."""
        selection = self.tree.selection()
        if not selection:
            return None
        focus = self.tree.focus()
        return focus if focus in selection else selection[-1]

    def clear_preview(self):
        for label in self.preview_labels:
            label.config(image="", text="")
        self.photos = [None, None]

    def clear_all(self):
        """Kiüríti a programot egy új kereséshez. A lemezen semmit nem módosít."""
        if self.busy or not (self.results or self.folders.size()):
            return
        if not self.confirmed("clear", tr("ask_clear")):
            return
        self.results = []
        self.marked.clear()
        self.auto_marked = set()
        self.diff_cache.clear()
        self.folders.delete(0, "end")
        self.refresh()
        self.set_status("cleared")

    def arrange(self, side_by_side):
        for n, cell in enumerate(self.cells):
            if side_by_side:
                cell.place(relx=n / 2, rely=0, relwidth=0.5, relheight=1)
            else:
                cell.place(relx=0, rely=n / 2, relwidth=1, relheight=0.5)

    def on_resize(self, _event=None):
        if self.resize_job:
            self.after_cancel(self.resize_job)
        self.resize_job = self.after(250, self.show_preview)

    def preview_area(self, path):
        """Fekvő képek egymás alá, álló képek egymás mellé kerülnek."""
        sw, sh = max(self.stage.winfo_width(), 200), max(self.stage.winfo_height(), 200)
        try:
            ow, oh = gdi().size(path)
        except OSError:
            ow, oh = 4, 3
        side_by_side = oh > ow
        self.arrange(side_by_side)
        if self.v_pics.get():           # aláírás nélkül a kép kapja a teljes helyet
            width, height = (sw // 2 - 4, sh - 4) if side_by_side else (sw - 4, sh // 2 - 4)
        else:
            width, height = (sw // 2 - 8, sh - 110) if side_by_side else (sw - 8, sh // 2 - 76)
        return max(width, 60), max(height, 60), side_by_side

    def full_screen(self):
        if self.busy:
            return
        if not self.results:
            messagebox.showinfo(tr("full"), tr("full_empty"))
            return
        item = self.current()
        path, group = None, 0
        if item:
            parent = self.tree.parent(item) or item
            group = self.tree.get_children().index(parent)
            path = self.paths.get(item)
        Viewer(self, path, group)

    def highlight_path(self, group, path):
        parents = self.tree.get_children()
        if group < len(parents):
            for item in self.tree.get_children(parents[group]):
                if self.paths[item] == path:
                    self.tree.focus(item)
                    self.tree.selection_set(item)
                    self.tree.see(item)

    def forget(self, gone):
        """A törölt fájlok kivétele a listából."""
        remaining = []
        for kind, g in self.results:
            lost_reference = g[0][0] in gone
            g = [(p, s) for p, s in g if p not in gone]
            if len(g) > 1:
                remaining.append((kind, rescore(kind, g) if lost_reference else g))
        self.results = remaining
        self.marked &= {p for _, g in remaining for p, _ in g}   # az eltűnt fájl jelölése is megszűnik
        self.refresh()

    def show_preview(self, _event=None):
        item = self.current()
        if item is None:
            return
        group = self.tree.get_children(self.tree.parent(item) if item in self.paths else item)
        # fent mindig a csoport első eleme áll; csoportfejlécnél és az első elem
        # kiemelésekor alul a második jelenik meg, hogy ne legyen kétszer ugyanaz a kép
        if item not in self.paths or item == group[0]:
            item = group[1]
        width, height, side_by_side = self.preview_area(self.paths[item])
        for slot, row in enumerate((group[0], item)):
            path = self.paths[row]
            text, photo = os.path.basename(path), ""
            wanted = slot == 1 and self.v_diff.get()      # különbség csak a kiemelt képnél
            if os.path.splitext(path)[1].lower() in IMAGE_EXT:
                try:
                    ow, oh, w, h, rgb = gdi().scaled(path, width, height, keep_aspect=True, enlarge=True)
                    text += "\n" + tr("pixels", w=ow, h=oh)
                    if w > ow:
                        text += tr("enlarged", k=w // ow)
                    if wanted:
                        rgb, note = self.differences(self.paths[group[0]], path, rgb, w, h)
                        # fekvő elrendezésnél egy sorba írjuk, hogy a kép nagyobb lehessen
                        text += "\n" + note if side_by_side else "  •  " + note.replace("\n", " ")
                    photo = tk.PhotoImage(data=b"P6 %d %d 255\n" % (w, h) + rgb, format="PPM")
                except (OSError, tk.TclError) as e:
                    text += "\n" + tr("no_preview", e=e)
            else:
                text += "\n\n" + (tr("diff_images") if wanted else text_preview(path))
            self.photos[slot] = photo
            if photo and self.v_pics.get():
                text = ""
            self.preview_labels[slot].config(image=photo, text=text, wraplength=width)

    def difference_info(self, first, path):
        """(maszk vagy None, szöveg): a path kép eltérései a first-höz képest."""
        if path == first:
            return None, tr("diff_pick")
        if os.path.splitext(first)[1].lower() not in IMAGE_EXT:
            return None, tr("diff_images")
        before = self.status.cget("text")
        self.status.config(text=tr("diff_working"))
        self.config(cursor="watch")
        self.update_idletasks()
        try:
            key = (first, path, os.path.getmtime(first), os.path.getmtime(path))
            if key not in self.diff_cache:
                self.diff_cache[key] = diff_mask(path, first)   # a maszk a kiemelt képre illeszkedik
            mw, mh, mask, percent, other_aspect, moved = self.diff_cache[key]
            data = None
            if not percent:
                note = tr("diff_none")
            else:
                shown = "<0.1" if percent < 0.1 else f"{percent:.1f}"
                note = tr("diff_result", p=shown)
                data = (mw, mh, mask)
            if moved:
                note += "\n" + tr("diff_aligned")
            if other_aspect:
                note += "\n" + tr("diff_aspect")
            return data, note
        finally:
            self.config(cursor="")
            self.status.config(text=before)

    def differences(self, first, path, rgb, w, h):
        """A kiemelt kép előnézete a különbségekkel, és a hozzá tartozó szöveg."""
        data, note = self.difference_info(first, path)
        if data:
            mw, mh, mask = data
            rgb = diff_overlay(rgb, w, h, mask, mw, mh)
        return rgb, note

    def act(self, folder):
        item = self.current()
        if item in self.paths:
            try:
                open_path(self.paths[item], folder)
            except OSError as e:
                messagebox.showerror(tr("error"), str(e))

    def delete(self, permanent=False):
        if self.busy or self.grab_current():
            return
        if not self.marked:
            messagebox.showinfo(tr("nothing_title"), tr("nothing"))
            return
        if not permanent and not WINDOWS:
            messagebox.showinfo(tr("unavailable"), tr("bin_windows"))
            return
        paths = sorted(self.marked)
        lost = sum(all(p in self.marked for p, _ in g) for _, g in self.results)
        if self.marked <= self.auto_marked:      # automatikus jelölés: a legjobb példány biztosan megmarad
            lost = 0
        # kérdés nélküli módban csak az utolsó példány törlése előtt szól
        if lost or not self.v_noask.get():
            text = tr("ask_permanent" if permanent else "ask_bin_all", n=len(paths))
            text += "\n\n" + "\n".join(os.path.basename(p) for p in paths[:10])
            if len(paths) > 10:
                text += "\n" + tr("more", n=len(paths) - 10)
            if not self.dialog(tr("confirm"), text, confirm=True, default_ok=not (permanent or lost),
                               warning=tr("last_copy", n=lost) if lost else None):
                return
        gone, failed = set(), []
        for p in paths:
            try:
                (os.remove if permanent else to_recycle_bin)(p)
                gone.add(p)
            except OSError as e:
                failed.append(f"{p}: {e}")
        self.forget(gone)
        self.set_status("removed" if permanent else "binned", n=len(gone))
        if failed:
            messagebox.showerror(tr("error"), "\n".join(failed[:15]))

    def export(self):
        if not self.results:
            return
        target = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if not target:
            return
        try:
            with open(target, "w", newline="", encoding="utf-8-sig") as f:
                out = csv.writer(f, delimiter=";")
                out.writerow(tr("csv_header").split(";"))
                for n, (kind, g) in enumerate(self.results, 1):
                    for p, score in g:
                        shown = f"{score:.1f}".replace(".", "," if LANG == "hu" else ".")
                        out.writerow([n, tr(kind), shown, p])
            self.set_status("csv_saved")
        except OSError as e:
            messagebox.showerror(tr("error"), str(e))


if __name__ == "__main__":
    multiprocessing.freeze_support()       # .exe-be csomagolva is működjön a több mag
    if WINDOWS:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass
        try:                                   # az első ablak előtt kell beállítani
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
        except (AttributeError, OSError):
            pass
    App().mainloop()
