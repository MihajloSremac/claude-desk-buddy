"""The screen itself (GeekMagic SmallTV-Ultra, stock firmware): upload, show, brightness, discovery."""

import re
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

from buddy.config import HOST_ID

FILE_RE = re.compile(r"cs_(\d+)_([0-9a-f]{4})[ab]\.gif")


class Device:
    def __init__(self, ip):
        self.ip = ip
        self.current = None

    def get(self, path, timeout=5):
        with urllib.request.urlopen(f"http://{self.ip}{path}", timeout=timeout) as r:
            return r.read().decode("utf-8", "ignore")

    def upload(self, name, data):
        boundary = uuid.uuid4().hex
        body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{name}\"\r\n"
                f"Content-Type: image/gif\r\n\r\n").encode() + data + f"\r\n--{boundary}--\r\n".encode()
        req = urllib.request.Request(f"http://{self.ip}/doUpload?dir=/image/", data=body, method="POST",
                                     headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        with urllib.request.urlopen(req, timeout=30) as r:
            r.read()

    def delete(self, name):
        try:
            self.get("/delete?file=" + urllib.parse.quote("/image/" + name, safe=""))
        except Exception:
            pass

    def setup(self):
        self.get("/set?theme=3")                 # photo album
        self.get("/set?i_i=30&autoplay=0")       # don't rotate away from our picture

    def files(self):
        return sorted(set(re.findall(r"href='/image/+([^']+)'", self.get("/filelist?dir=/image/"))))

    def owner(self):
        """(activity_ts, host) of whichever computer's picture is on the screen, or (0, None)."""
        best = (0, None)
        for f in self.files():
            m = FILE_RE.fullmatch(f)
            if m and int(m.group(1)) >= best[0]:
                best = (int(m.group(1)), m.group(2))
        return best

    def show(self, data, activity_ts, at=None):
        """Upload and switch to the picture. at: switch at this moment (time.time()) if the upload is done
        by then, so a continued animation lines up. Returns (upload seconds, time of the switch)."""
        # The name carries this computer's last Claude activity, so several computers on one
        # network can tell who was active most recently. Alternating a/b forces a refresh.
        suffix = "b" if self.current and self.current.endswith("a.gif") else "a"
        name = f"cs_{int(activity_ts)}_{HOST_ID}{suffix}.gif"
        t0 = time.time()
        self.upload(name, data)
        up = time.time() - t0
        if at and 0 < at - time.time() < 15:
            time.sleep(at - time.time())
        t_set = time.time()
        self.get("/set?img=" + urllib.parse.quote("/image/" + name, safe=""))
        for f in self.files():                   # drop older pictures (ours or other computers'), never newer ones
            m = FILE_RE.fullmatch(f)
            if f != name and ((m and int(m.group(1)) <= int(activity_ts)) or f in ("claude_a.gif", "claude_b.gif")):
                self.delete(f)
        self.current = name
        return up, t_set


def local_prefixes():
    """/24 prefixes of this computer's IPv4 addresses, primary interface first."""
    out = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        out.append(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    try:
        out += [a[4][0] for a in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)]
    except OSError:
        pass
    prefixes = []
    for ip in out:
        p = ip.rsplit(".", 1)[0]
        if not ip.startswith("127.") and p not in prefixes:
            prefixes.append(p)
    return prefixes


def discover():
    """Find a SmallTV on the local network(s) by asking every host for /v.json."""
    from concurrent.futures import ThreadPoolExecutor

    def probe(ip):
        try:
            with urllib.request.urlopen(f"http://{ip}/v.json", timeout=1.5) as r:
                if "SmallTV" in r.read(200).decode("utf-8", "ignore"):
                    return ip
        except Exception:
            return None

    for prefix in local_prefixes():
        with ThreadPoolExecutor(64) as ex:
            for ip in ex.map(probe, [f"{prefix}.{i}" for i in range(1, 255)]):
                if ip:
                    return ip
    return None
