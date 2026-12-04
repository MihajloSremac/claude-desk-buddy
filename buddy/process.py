"""Starting, finding and stopping the updater process (one per computer, on a localhost port)."""

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

from buddy.config import DISABLED_FILE, ENTRY, LOG_FILE, PORT, STATE_DIR


def ensure_daemon():
    """Start the updater in the background unless it's running already (or turned off)."""
    if DISABLED_FILE.exists():
        return
    try:
        socket.create_connection(("127.0.0.1", PORT), timeout=0.3).close()
        return
    except OSError:
        pass
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    big = LOG_FILE.exists() and LOG_FILE.stat().st_size > 1_000_000
    logf = open(LOG_FILE, "wb" if big else "ab")
    exe = sys.executable
    kw = {"stdin": subprocess.DEVNULL, "stdout": logf, "stderr": subprocess.STDOUT, "close_fds": True}
    if os.name == "nt":
        pyw = Path(exe).with_name("pythonw.exe")
        if pyw.exists():
            exe = str(pyw)                       # no console window
        kw["creationflags"] = 0x00000008 | 0x00000200 | 0x08000000  # DETACHED | NEW_GROUP | NO_WINDOW
    else:
        kw["start_new_session"] = True
    subprocess.Popen([exe, str(ENTRY), "daemon"], **kw)


def _running():
    try:
        socket.create_connection(("127.0.0.1", PORT), timeout=0.3).close()
        return True
    except OSError:
        return False


def stop_daemon(wait=40):
    """Ask the updater to exit and wait until it has (it may be mid-upload)."""
    try:
        c = socket.create_connection(("127.0.0.1", PORT), timeout=1)
        c.sendall(b"stop")
        c.close()
    except OSError:
        return False
    for _ in range(wait * 4):
        time.sleep(0.25)
        try:                                     # bind succeeds only once the old updater released the port
            t = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            t.bind(("127.0.0.1", PORT))
            t.close()
            return True
        except OSError:
            continue
    return True
