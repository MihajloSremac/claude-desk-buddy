"""Outside Claude: what's playing (the computer's media controls) and which games are running.
All local: nothing is sent anywhere."""

import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path

from buddy.config import ART_FILE, STATE_DIR, log, shorten
from buddy.eggs import egg_for_program, egg_for_title

MEDIA_EVERY, GAMES_EVERY = 3, 10           # seconds between checks
FILE_TITLE = re.compile(r"\.[a-z0-9]{2,4}\b", re.I)          # "something.gif - Photos": a file, not a game
# Windows that are never a game, whatever their title says (a browser tab, this terminal, an editor...)
NOT_GAMES = re.compile(r"^(brave|chrome|firefox|msedge|opera|vivaldi|spotify|discord|windowsterminal|wt|cmd|powershell|"
                       r"pwsh|conhost|code|explorer|notepad|claude|steamwebhelper|steam|epicgameslauncher|obs64|"
                       r"textinputhost|applicationframehost|searchhost|startmenuexperiencehost|python|pythonw|"
                       r"microsoft\.photos|photos|photosapp|vlc|mpv|mpc-hc64|mpc-be64|potplayermini64|wmplayer|"
                       r"mspaint|paint|irfanview|irfanview64|imageglass|nomacs|honeyview|systemsettings)$")
_outside = {"media_ts": 0.0, "music": None, "key": None, "art": "", "games_ts": 0.0, "game": None,
            "active_ts": 0.0, "warned": False}


def clean_track(title, artist, video=True):
    """Tidy what browsers report for videos: "Kino - Topic" channels, "Artist - Song (Official Video)" titles
    (there the uploader is often just a channel, so the artist in the title wins). video=False: a music app
    (Spotify), whose artist is real and whose " - " is part of the title ("Song - Remastered")."""
    title, artist = " ".join((title or "").split()), " ".join((artist or "").split())     # (one line each)
    artist = re.sub(r"\s+-\s+Topic$", "", artist)
    title = re.sub(r"\s*[(\[][^)\]]*(official|video|audio|lyric|remaster|visuali[sz]er|\bhd\b|4k|quality|tracklist)[^)\]]*[)\]]",
                   "", (title or "").strip(), flags=re.I).strip()
    if " - " in title and (video or not artist):
        artist, title = (p.strip() for p in title.split(" - ", 1))
    if " / " in title:                                   # "Gruppa Krovi / Группа Крови": one name is enough
        title = title.split(" / ")[0].strip()
    return title, artist


def _media_windows(known):
    """(title, artist, cover bytes) of what's playing, from Windows' media controls; cover only for a new track."""
    import asyncio
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Manager

    async def get():
        mgr = await Manager.request_async()
        cur = mgr.get_current_session()
        for s in ([cur] if cur else []) + list(mgr.get_sessions()):
            if int(s.get_playback_info().playback_status) != 4:       # 4 = playing
                continue
            p = await s.try_get_media_properties_async()
            art = b""
            if (p.title, p.artist) != known and p.thumbnail:
                try:
                    from winrt.windows.storage.streams import DataReader
                    stream = await p.thumbnail.open_read_async()
                    r = DataReader(stream.get_input_stream_at(0))
                    await r.load_async(stream.size)
                    buf = bytearray(stream.size)
                    r.read_bytes(buf)
                    art = bytes(buf)
                except Exception:
                    pass
            return p.title or "", p.artist or "", art, "spotify" not in (s.source_app_user_model_id or "").lower()
        return None
    return asyncio.run(get())


def _media_linux(known):
    """The same via MPRIS (playerctl): Spotify, browsers, most Linux players."""
    import urllib.parse
    fmt = "\t".join(("{{playerName}}", "{{status}}", "{{artist}}", "{{title}}", "{{mpris:artUrl}}"))
    out = subprocess.run(["playerctl", "metadata", "--format", fmt],
                         capture_output=True, text=True, timeout=5).stdout.rstrip("\n")
    player, status, artist, title, url = (out.split("\t") + ["", "", "", "", ""])[:5]
    if status != "Playing":
        return None
    art = b""
    if (title, artist) != known and url.startswith("file://"):
        art = Path(urllib.parse.unquote(url[7:])).read_bytes()
    return title, artist, art, "spotify" not in player.lower()


def _processes():
    """{pid: program name (lowercase, no .exe)} of everything running."""
    procs = {}
    if os.name == "nt":
        procs = _processes_windows()
    else:
        out = subprocess.run(["ps", "-A", "-o", "pid=,comm="], capture_output=True, text=True, timeout=10).stdout
        for line in out.splitlines():
            pid, _, name = line.strip().partition(" ")
            if pid.isdigit():
                procs[int(pid)] = os.path.basename(name.strip())
    return {pid: (n.lower()[:-4] if n.lower().endswith(".exe") else n.lower()) for pid, n in procs.items() if n}


class _ENTRY(__import__("ctypes").Structure):
    from ctypes import c_char, c_long, c_size_t, c_ulong
    _fields_ = [("dwSize", c_ulong), ("cntUsage", c_ulong), ("th32ProcessID", c_ulong),
                ("th32DefaultHeapID", c_size_t), ("th32ModuleID", c_ulong), ("cntThreads", c_ulong),
                ("th32ParentProcessID", c_ulong), ("pcPriClassBase", c_long), ("dwFlags", c_ulong),
                ("szExeFile", __import__("ctypes").c_wchar * 260)]


def _processes_windows():
    """{pid: program name} straight from Windows (a process snapshot): no `tasklist` started every 10 s."""
    import ctypes
    k32 = ctypes.WinDLL("kernel32")
    k32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)                                      # TH32CS_SNAPPROCESS
    if not snap or snap == ctypes.c_void_p(-1).value:
        return {}
    procs, e = {}, _ENTRY()
    e.dwSize = ctypes.sizeof(_ENTRY)
    try:
        ok = k32.Process32FirstW(ctypes.c_void_p(snap), ctypes.byref(e))
        while ok:
            procs[e.th32ProcessID] = e.szExeFile
            ok = k32.Process32NextW(ctypes.c_void_p(snap), ctypes.byref(e))
    finally:
        k32.CloseHandle(ctypes.c_void_p(snap))
    return procs


def _game_windows(procs):
    """Titles of visible windows on Windows, skipping browsers, terminals and the like."""
    if os.name != "nt":
        return []
    import ctypes
    from ctypes import wintypes
    user32, titles = ctypes.windll.user32, []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(hwnd, _):
        n = user32.GetWindowTextLengthW(hwnd) if user32.IsWindowVisible(hwnd) else 0
        if n:
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, buf, n + 1)
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if not NOT_GAMES.match(procs.get(pid.value, "")):
                titles.append(buf.value)
        return True
    user32.EnumWindows(each, 0)
    return titles


def running_game(extra=None):
    """(easter egg, game name) for a running game we have a scene for, else None: by program name, then by
    window title. extra: {egg: [words]} of your own (claude-screen.json "egg_words")."""
    procs = _processes()
    for name in sorted(set(procs.values())):
        found = egg_for_program(name)
        if found:
            return found
    for title in _game_windows(procs):
        if FILE_TITLE.search(title):
            continue
        egg = egg_for_title(title, extra)
        if egg:
            return egg, shorten(title.split(" - ")[0].strip(), 26)
    return None


def outside(now, cfg):
    """(music, game, last time either was on), checked every few seconds. music: {"title", "artist", "art"}."""
    o = _outside
    if now - o["media_ts"] >= MEDIA_EVERY:
        o["media_ts"], got = now, None
        if cfg.get("music", True):
            try:
                fn = _media_windows if os.name == "nt" else _media_linux if sys.platform.startswith("linux") else None
                got = fn(o["key"]) if fn else None
            except Exception as e:                     # no package / no player: just no music
                if not o["warned"]:
                    o["warned"] = True
                    log("now playing unavailable:", type(e).__name__, e)
        if got and got[0]:
            if (got[0], got[1]) != o["key"]:
                o["key"], o["art"] = (got[0], got[1]), ""
                if got[2]:
                    try:
                        STATE_DIR.mkdir(parents=True, exist_ok=True)
                        ART_FILE.write_bytes(got[2])
                        o["art"] = hashlib.sha1(got[2]).hexdigest()[:10]
                    except OSError:
                        pass
            title, artist = clean_track(got[0], got[1], got[3])
            o["music"] = {"title": title, "artist": artist, "art": o["art"]}
        else:
            o["music"] = None
    if now - o["games_ts"] >= GAMES_EVERY:
        o["games_ts"] = now
        try:
            o["game"] = running_game(cfg.get("egg_words")) if cfg.get("games", True) else None
        except Exception:
            o["game"] = None
    if o["music"] or o["game"]:
        o["active_ts"] = now
    return o["music"], o["game"], o["active_ts"]
