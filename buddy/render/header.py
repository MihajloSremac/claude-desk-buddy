"""The static part of each frame: the header, the limit bars, the now-playing card, the clock."""

from buddy.config import ART_FILE, BG, BLUE, CREAM, DIM, GREEN, H, ORANGE, RED, SOFT, TRACK, W, YELLOW
from buddy.render.canvas import CLOCK_X, NOTE_ROWS, pixel_sprite, spark
from buddy.render.fonts import fit, font


def level_color(p):
    return GREEN if p < 50 else YELLOW if p < 80 else RED
HELPER = (150, 60, 30)              # sub-agent helpers: the mascot's colour, further away
DOT_COLORS = {"you": ORANGE, "busy": CREAM, "idle": (70, 69, 64)}


def draw_weather_icon(d, kind, cx, cy):
    """A ~16px weather symbol centred on cx, cy."""
    def cloud(x, y, col=CREAM):
        d.ellipse([x - 8, y - 3, x + 8, y + 4], fill=col)
        d.ellipse([x - 5, y - 8, x + 3, y + 1], fill=col)
    if kind == "sun":
        spark(d, cx, cy, 8, YELLOW, 2)
        d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=YELLOW)
    elif kind == "moon":
        d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=CREAM)
        d.ellipse([cx - 2, cy - 8, cx + 8, cy + 3], fill=BG)
    elif kind == "partly":
        d.ellipse([cx - 1, cy - 9, cx + 7, cy - 1], fill=YELLOW)
        cloud(cx - 1, cy + 2)
    elif kind == "fog":
        for k in range(3):
            d.line([cx - 8 + 2 * (k % 2), cy - 5 + 5 * k, cx + 8 - 2 * (k % 2), cy - 5 + 5 * k], fill=SOFT, width=2)
    else:
        cloud(cx, cy - 2, SOFT if kind == "cloud" else CREAM)
        if kind == "rain":
            for k in (-5, 0, 5):
                d.line([cx + k, cy + 4, cx + k - 2, cy + 8], fill=BLUE, width=2)
        elif kind == "snow":
            for k in (-5, 0, 5):
                d.rectangle([cx + k - 1, cy + 5, cx + k + 1, cy + 7], fill=CREAM)
        elif kind == "storm":
            d.line([cx + 1, cy + 2, cx - 2, cy + 6, cx + 2, cy + 6, cx - 1, cy + 10], fill=YELLOW, width=2)


_art = {}


def music_art(music):
    """The track's cover as 12x12 chunky pixels (36 px), or None."""
    h = (music or {}).get("art")
    if not h:
        return None
    if h not in _art:
        from PIL import Image, ImageEnhance
        try:
            im = Image.open(music.get("art_path") or ART_FILE).convert("RGB")
        except OSError:
            return None
        w, hh = im.size
        e = min(w, hh)                                          # square middle (video thumbnails are 16:9)
        im = im.crop(((w - e) // 2, (hh - e) // 2, (w - e) // 2 + e, (hh - e) // 2 + e))
        small = ImageEnhance.Color(im.resize((12, 12), Image.BOX)).enhance(1.3)   # the panel washes colours out
        _art.clear()
        _art[h] = small.resize((36, 36), Image.NEAREST)
    return _art[h]


def render_base(view):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    # header: model · project · one dot per open session (orange = waiting on you)
    spark(d, 13, 13, 7, ORANGE)
    d.text((26, 13), fit(d, view["model"], font(15), 105), fill=CREAM, font=font(15), anchor="lm")
    right = 233
    for kind, current in reversed(view["dots"]):
        r = 4
        cx = right - r
        if current:
            d.ellipse([cx - r - 2, 13 - r - 2, cx + r + 2, 13 + r + 2], outline=SOFT, width=1)
        d.ellipse([cx - r, 13 - r, cx + r, 13 + r], fill=DOT_COLORS[kind])
        right -= 2 * r + 6
    corner = view.get("corner")
    if corner:                                      # an easter egg naps: "14:35 ☁ 7°" where the project goes
        f13, wx = font(13), corner.get("weather")
        tx = right
        room = right - 26 - d.textlength(view["model"], font=font(15)) - 10
        temp = f"{wx['t']}{wx.get('u', '°')}" if wx else ""
        if wx and d.textlength(corner["clock"] + temp, font=f13) + 28 > room:
            wx = None                                # no room next to the session dots: just the time
        if wx:
            temp = f"{wx['t']}{wx.get('u', '°')}"
            d.text((tx, 13), temp, fill=SOFT, font=f13, anchor="rm")
            tx -= d.textlength(temp, font=f13) + 13
            draw_weather_icon(d, wx.get("icon", "cloud"), tx, 13)
            tx -= 15
        d.text((tx, 13), corner["clock"], fill=CREAM, font=f13, anchor="rm")
    elif view["project"]:
        room = right - 26 - d.textlength(view["model"], font=font(15)) - 8
        if room > 30:
            d.text((right, 13), fit(d, view["project"], font(12, False), room), fill=SOFT, font=font(12, False), anchor="rm")
    # context: thin strip under the header
    d.rectangle([8, 26, 232, 28], fill=TRACK)
    if view["ctx"]:
        d.rectangle([8, 26, 8 + 224 * view["ctx"] // 100, 28], fill=level_color(view["ctx"]))
    # napping: a big clock on the left of the scene, the mascot dozes on the right
    if view.get("clock"):
        wx = view.get("weather")
        d.text((CLOCK_X, 66), view["clock"], fill=CREAM, font=font(36), anchor="mm")
        date, f13, fb = view.get("date", ""), font(13, False), font(13)
        if wx:                                          # "Thu 03 Dec  ☁ 7°" on one line under the clock
            date = date.rsplit(" ", 1)[0] if " " in date else date     # drop the month to make room
            temp = f"{wx['t']}{wx.get('u', '°')}"
            dw, tw = d.textlength(date, font=f13), d.textlength(temp, font=fb)
            x0 = CLOCK_X - (dw + 26 + tw) / 2
            d.text((x0, 94), date, fill=SOFT, font=f13, anchor="lm")
            draw_weather_icon(d, wx.get("icon", "cloud"), int(x0 + dw + 14), 93)
            d.text((x0 + dw + 26, 94), temp, fill=CREAM, font=fb, anchor="lm")
        else:
            d.text((CLOCK_X, 94), date, fill=SOFT, font=f13, anchor="mm")
    # working: the last few tools (between the detail line and the bars), current one brightest
    trail = view.get("trail") or []
    if len(trail) > 1:
        f11 = font(10, False)
        parts = [(t, DIM if k < len(trail) - 1 else SOFT) for k, t in enumerate(trail)]
        sep = "  ›  "
        total = sum(d.textlength(t, font=f11) for t, _ in parts) + d.textlength(sep, font=f11) * (len(parts) - 1)
        while total > 224 and len(parts) > 2:
            total -= d.textlength(parts[0][0], font=f11) + d.textlength(sep, font=f11)
            parts = parts[1:]
        tx = 120 - total / 2
        for k, (t, c) in enumerate(parts):
            if k:
                d.text((tx, 161), sep, fill=DIM, font=f11, anchor="lm")
                tx += d.textlength(sep, font=f11)
            d.text((tx, 161), t, fill=c, font=f11, anchor="lm")
            tx += d.textlength(t, font=f11)
    # activity
    hc = {"needs_you": ORANGE, "limited": RED, "done": GREEN, "party": GREEN, "fresh": GREEN, "passed": GREEN,
          "comeback": GREEN, "bug": YELLOW, "tableflip": RED, "rainstart": BLUE, "ci_passed": GREEN,
          "ci_failed": RED}.get(view["state"], CREAM)
    if view.get("card"):                            # now playing: the cover, then title and artist
        art = music_art(view.get("music"))
        if art:
            im.paste(art, (8, 118))
        else:
            d.rectangle([8, 118, 43, 153], fill=TRACK)
            pixel_sprite(d, 19, 128, NOTE_ROWS[0], {"y": SOFT})
        hs = next((z for z in (17, 15, 13) if d.textlength(view["headline"], font=font(z)) <= 180), 13)
        d.text((52, 127), fit(d, view["headline"], font(hs), 180), fill=CREAM, font=font(hs), anchor="lm")
        f12 = font(12, False)
        d.text((52, 146), fit(d, "♪ " + view["detail"], f12, 180), fill=SOFT, font=f12, anchor="lm")
    else:
        hs = next((z for z in (18, 16, 14) if d.textlength(view["headline"], font=font(z)) <= 230), 14)
        d.text((120, 126), fit(d, view["headline"], font(hs), 230), fill=hc, font=font(hs), anchor="mm")
    if view["detail"] and not view.get("card"):
        f12 = font(12, False)
        d.text((120, 147), fit(d, view["detail"], f12, 230), fill=SOFT, font=f12, anchor="mm")
    # 5h / 7d limits: big and readable
    for i, (label, p, left) in enumerate(view["bars"]):
        y = 177 + i * 34
        d.text((8, y), label, fill=SOFT, font=font(15, mono=True), anchor="lm")
        x0, x1 = 38, 140
        d.rounded_rectangle([x0, y - 6, x1, y + 6], 3, fill=TRACK)
        if p is None:
            d.text((190, y), "—", fill=SOFT, font=font(17), anchor="rm")
            continue
        if p > 0:
            d.rounded_rectangle([x0, y - 6, max(x0 + 6, x0 + (x1 - x0) * p // 100), y + 6], 3, fill=level_color(p))
        proj = (view.get("pace") or [None, None])[i]
        if proj:                                    # a tick where the pace so far lands by the reset (red: you'd hit it)
            tx = min(x1, x0 + (x1 - x0) * proj // 100)
            d.rectangle([tx - 1, y - 9, tx, y + 9], fill=RED if proj >= 100 else CREAM)
        d.text((192, y), f"{p}%", fill=CREAM, font=font(17 if p < 100 else 15), anchor="rm")   # ("100%" is wider)
        if left:
            d.text((234, y), left, fill=SOFT, font=font(13, False), anchor="rm")
    return im
