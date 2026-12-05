"""Telling when the computer goes away (shut down, restarted, logged off, put to sleep) and comes back, so the
updater can turn the screen dark rather than leave it frozen on the last picture.

Windows: a hidden window (the updater has no console) gets WM_QUERYENDSESSION / WM_ENDSESSION and the power
broadcasts. Elsewhere: SIGTERM, which systemd and launchd send on shutdown. A power cut or a crash gives no
warning: the screen then keeps its last picture.
"""

import os
import sys
import threading

from buddy.config import log


def watch(away, back):
    """Call away() (in a background thread, before the computer goes) and back() (after it wakes up)."""
    if sys.platform == "win32":
        threading.Thread(target=_windows, args=(away, back), daemon=True, name="goodbye").start()
    else:
        _signals(away)


def _signals(away):
    import signal

    def on_term(signum, frame):
        away()
        raise SystemExit(0)
    try:
        signal.signal(signal.SIGTERM, on_term)
    except (ValueError, OSError):                   # (not in the main thread)
        pass


WM_QUERYENDSESSION, WM_ENDSESSION, WM_POWERBROADCAST = 0x0011, 0x0016, 0x0218
PBT_APMSUSPEND, PBT_APMRESUMESUSPEND, PBT_APMRESUMEAUTOMATIC = 0x0004, 0x0007, 0x0012


CLASS = f"ClaudeScreenGoodbye{os.getpid()}"        # (one per process: a test can't reach the running updater)


def _windows(away, back):
    import ctypes
    from ctypes import wintypes as wt
    try:
        user32, kernel32 = ctypes.WinDLL("user32", use_last_error=True), ctypes.WinDLL("kernel32")
        LRESULT = ctypes.c_ssize_t
        WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)
        user32.DefWindowProcW.argtypes = (wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)
        user32.DefWindowProcW.restype = LRESULT
        done = {"away": False}

        def gone():
            if not done["away"]:
                done["away"] = True
                away()

        def proc(hwnd, msg, wp, lp):
            try:
                if msg == WM_QUERYENDSESSION or (msg == WM_ENDSESSION and wp):
                    gone()                          # shutting down, restarting or logging off
                    return 1
                if msg == WM_ENDSESSION and done["away"]:
                    done["away"] = False            # ...and then not after all (cancelled)
                    back()
                    return 0
                if msg == WM_POWERBROADCAST:
                    if wp == PBT_APMSUSPEND:
                        gone()                      # going to sleep
                    elif wp in (PBT_APMRESUMESUSPEND, PBT_APMRESUMEAUTOMATIC) and done["away"]:
                        done["away"] = False
                        back()
                    return 1
            except Exception as e:                  # (never let an error escape into Windows)
                log("goodbye:", e)
            return user32.DefWindowProcW(hwnd, msg, wp, lp)

        class WNDCLASS(ctypes.Structure):
            _fields_ = [("style", wt.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                        ("cbWndExtra", ctypes.c_int), ("hInstance", wt.HINSTANCE), ("hIcon", wt.HICON),
                        ("hCursor", wt.HANDLE), ("hbrBackground", wt.HBRUSH), ("lpszMenuName", wt.LPCWSTR),
                        ("lpszClassName", wt.LPCWSTR)]

        wndproc = WNDPROC(proc)                     # (kept alive for as long as the window is)
        hinst = kernel32.GetModuleHandleW(None)
        wc = WNDCLASS(lpfnWndProc=wndproc, hInstance=hinst, lpszClassName=CLASS)
        if not user32.RegisterClassW(ctypes.byref(wc)):
            raise OSError(ctypes.get_last_error())
        user32.CreateWindowExW.restype = wt.HWND
        user32.CreateWindowExW.argtypes = (wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD, ctypes.c_int, ctypes.c_int,
                                           ctypes.c_int, ctypes.c_int, wt.HWND, wt.HMENU, wt.HINSTANCE, wt.LPVOID)
        # a hidden top-level window: message-only windows don't get the end-of-session and power broadcasts
        hwnd = user32.CreateWindowExW(0, CLASS, "claude-screen", 0, 0, 0, 0, 0,
                                      None, None, hinst, None)
        if not hwnd:
            raise OSError(ctypes.get_last_error())
        msg = wt.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
    except Exception as e:
        log("goodbye: can't watch for shutdown:", e)
