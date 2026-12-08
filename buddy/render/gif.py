"""Puts it together: header + scene + weather per frame, colour-corrected, into one animated GIF."""

import io
import math

from buddy.config import H, W
from buddy.eggs import EGGS
from buddy.render.canvas import GROUND, SCENE_Y
from buddy.render.frame import drawing
from buddy.render.header import render_base
from buddy.render.moments import draw_fireworks, draw_shooting_star, draw_ufo, season_layer
from buddy.render.scenes import scene_frames
from buddy.render.sky import draw_bolt, flash_scene, flashing, weather_layer
from buddy.weather import busy_sky

# The panel lifts mid-tones and runs blue; pre-darken so colours land where intended.
GAMMA = (1.0, 1.0, 1.0)      # colours above were tuned on the panel already
BLUE_GAIN = 0.85             # panel runs blue; keeps white from looking icy


def panel_correct(im):
    luts = []
    for c, g in enumerate(GAMMA):
        gain = BLUE_GAIN if c == 2 else 1.0
        luts += [min(255, int(round(255 * (v / 255) ** g * gain))) for v in range(256)]
    return im.point(luts)


IP_EVERY_MS, IP_SHOW_MS = 15_000, 5_000      # while idle: show the screen's address 5 s of every 15
# Not during quick reactions or "needs you": those should reach the screen as fast as possible.
IP_STATES = ("idle", "limited", "working", "thinking", "compacting", "done")
IP_MIN_LOOP_MS = 6_000                       # the address shows at most once per this long


def timeline(view):
    """What the animation's timing depends on. Two views with the same timeline can hand over mid-loop:
    the new picture starts where the old one is, so only the text (or the tool, the weather...) changes."""
    durs = [d for _, d in scene_frames(view)]
    return f"{view['state']}:{len(durs)}:{sum(durs)}:{bool(view.get('ip'))}"


def render_gif(view, correct=True, start_ms=0):
    """start_ms: begin the loop this far in (to continue an animation already on the screen)."""
    from PIL import Image, ImageDraw
    base = render_base(view)
    scene = scene_frames(view)
    plan = [(base, fn, dur) for fn, dur in scene]
    sky = view.get("sky")
    if view.get("ip") and view["state"] in IP_STATES:
        # The screen's address (its settings page) takes the project's place in the header now and then: 5 s of
        # every 15 while napping, a third of each loop (at most 5 s) while busy. Short loops play a few times
        # over in one GIF to make room for the pause in between (the device loops it on its own: no extra
        # uploads). Weather loops and the walking loop are big already, so they show it once per loop.
        ip_base = render_base({**view, "project": view["ip"], "corner": None})
        loop = sum(dur for _, dur in scene)
        target = IP_EVERY_MS if view["state"] in ("idle", "limited") else IP_EVERY_MS // 2
        reps = 1 if busy_sky(sky) else max(1, math.ceil(target / loop))
        total = loop * reps
        if total >= IP_MIN_LOOP_MS:     # a short loop that can't be stretched (busy weather) skips it: no flicker
            period = total / max(1, round(total / target))
            show, plan, t = min(IP_SHOW_MS, period / 3), [], 0
            for fn, dur in scene * reps:
                plan.append((ip_base if t % period < show else base, fn, dur))
                t += dur
    # Thunder: in a storm, some pictures (not all, so it stays a surprise) get one clap. Short loops skip it,
    # or the mascot would jump every couple of seconds.
    import random
    clap = sky and sky.get("kind") == "storm" and len(plan) >= 40 and view.get("thunder", random.random() < 0.6)
    drawing.flash = len(plan) * 5 // 8 if clap else None
    # an easter egg's backdrop while Claude works (idle: it has a scene; napping against a limit's wall the big clock
    # needs the room, and so do the recap's numbers: there it wears its outfit only)
    egg = EGGS.get(view.get("egg") or "") if view["state"] not in ("idle", "recap") and not view.get("napping") else None
    over = view["state"] == "idle" and view.get("egg") in EGGS      # its scene has its own sky: weather goes on top
    fireworks = view.get("fireworks") and not over                   # New Year: all over the sky, behind the clock
    if fireworks:
        from PIL import ImageChops
        band = base.crop((0, SCENE_Y, W, GROUND))                    # the clock and the date stay in front of them
        text = ImageChops.difference(band, Image.new("RGB", band.size, base.getpixel((W // 2, GROUND - 4))))
        text_mask = text.convert("L").point(lambda v: 255 if v else 0)
    rgb, frame_ms = [], sum(dur for _, _, dur in plan) / len(plan)
    for n, (b, draw_fn, dur) in enumerate(plan):
        drawing.index, drawing.length, drawing.head = n, len(plan), None
        fr = b.copy()
        if egg:                                       # an easter egg's backdrop while Claude works
            egg.backdrop(ImageDraw.Draw(fr), view, n)
        if sky and not over:
            weather_layer(fr, view, sky, n, len(plan), front=False)
        if fireworks:
            draw_fireworks(ImageDraw.Draw(fr), n, len(plan), (24, SCENE_Y + 12, W - 24, SCENE_Y + 34))
            fr.paste(b.crop((0, SCENE_Y, W, GROUND)), (0, SCENE_Y), text_mask)
        if egg:
            egg.overlay(ImageDraw.Draw(fr), view, n, len(plan))
        draw_fn(ImageDraw.Draw(fr))
        if over and view.get("moment") == "ufo" and drawing.head:     # visitors over an egg's outdoor scene
            draw_ufo(ImageDraw.Draw(fr), *drawing.head, n, len(plan), aside=True)
        elif over and view.get("moment") == "star":
            draw_shooting_star(ImageDraw.Draw(fr), n, len(plan))
        if sky and over:                              # rain, snow, fog falling on the egg's outdoor scene
            weather_layer(fr, view, sky, n, len(plan), front=False, over=True)
            if flashing(n):
                flash_scene(fr)
        elif sky and flashing(n):                     # the lightning bolt, in whatever sky the scene left open
            draw_bolt(fr, len(plan))
        if view.get("season"):                        # leaves, blossoms, fireflies
            season_layer(ImageDraw.Draw(fr), view, n, len(plan), frame_ms)
        if sky:
            weather_layer(fr, view, sky, n, len(plan), front=True)
        fr.paste(b.crop((0, 0, W, SCENE_Y - 2)), (0, 0))          # jumps and hats never spill over the header
        # a GIF stores durations in hundredths of a second (and Pillow rounds down): 125 ms plays as 120. Keep
        # what the screen will really play, or the updater's hand-overs drift on such scenes.
        rgb.append((panel_correct(fr) if correct else fr, dur // 10 * 10))
    total = sum(d for _, d in rgb)
    drawing.loop_ms = total
    rot = 0
    if start_ms:                                   # pick up where the picture on screen is now
        t, k = start_ms % total, 0
        while k < len(rgb) - 1 and t >= rgb[k][1]:
            t -= rgb[k][1]
            k += 1
        rgb, rot = rgb[k:] + rgb[:k], k
    # one shared palette so static areas never change between frames
    m = min(8, len(rgb))
    sheet = Image.new("RGB", (W * m, H))
    picks = [k * len(rgb) // m for k in range(m)]
    if drawing.flash is not None:                   # the lightning's colours belong in the palette too
        picks[-1] = (drawing.flash - rot) % len(rgb)
    for k, i in enumerate(picks):
        sheet.paste(rgb[i][0], (W * k, 0))
    pal = sheet.quantize(colors=128, method=Image.Quantize.MEDIANCUT)
    frames = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f, _ in rgb]
    buf = io.BytesIO()
    frames[0].save(buf, "GIF", save_all=True, append_images=frames[1:],
                   duration=[d for _, d in rgb], loop=0, optimize=False, disposal=1)
    return buf.getvalue(), [f for f, _ in rgb]
