"""The updater hears the computer going away (shut down, log off, sleep) and coming back."""
import sys
import time
import unittest

import helpers
assert helpers.ROOT.exists()                    # (helpers puts the repository on the path)
from buddy import goodbye
from buddy.goodbye import watch


@unittest.skipUnless(sys.platform == "win32", "Windows: a hidden window gets the session and power messages")
class Goodbye(unittest.TestCase):
    def test_messages(self):
        import ctypes
        ev = []
        watch(lambda: ev.append("away"), lambda: ev.append("back"))
        u = ctypes.WinDLL("user32")
        u.FindWindowW.restype = ctypes.c_void_p
        hwnd = None
        for _ in range(50):
            hwnd = u.FindWindowW(goodbye.CLASS, None)       # this process's own window, never the updater's
            if hwnd:
                break
            time.sleep(0.05)
        self.assertTrue(hwnd)
        send = lambda m, w: u.SendMessageW(ctypes.c_void_p(hwnd), m, w, 0)
        send(0x11, 0)                           # shutting down / logging off...
        send(0x11, 0)                           # (asked twice: still one goodbye)
        send(0x16, 0)                           # ...cancelled
        send(0x218, 4)                          # going to sleep
        send(0x218, 0x12)                       # awake again
        self.assertEqual(ev, ["away", "back", "away", "back"])
