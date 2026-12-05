"""The weather: fetched from Open-Meteo every 30 minutes and turned into the `sky` of a view."""

import json
import re
import urllib.error
import urllib.parse
import urllib.request

from buddy.config import STATE_DIR, _load, _write_json

WEATHER_FILE = STATE_DIR / "weather.json"


def weather_icon(code, is_day):
    """WMO weather code -> one of our little icons."""
    if code in (0, 1):
        return "sun" if is_day else "moon"
    if code == 2:
        return "partly"
    if code in (45, 48):
        return "fog"
    if code in (71, 73, 75, 77, 85, 86):
        return "snow"
    if code >= 95:
        return "storm"
    if code >= 51:
        return "rain"
    return "cloud"


def weather(now, cfg):
    """{"t": 7, "u": "°", "icon": "rain"} for the place in the config, refreshed every 30 min, or None.
    Uses Open-Meteo (free, no key); only the place name / coordinates are sent."""
    place = str(cfg.get("weather") or "").strip()
    if not place:
        return None
    unit = "fahrenheit" if str(cfg.get("weather_units", "")).lower().startswith("f") else "celsius"
    cache = _load(WEATHER_FILE)
    if cache.get("place") != place or cache.get("unit") != unit:
        cache = {"place": place, "unit": unit}
    if now - cache.get("ts", 0) < 1800 or now - cache.get("tried", 0) < 300:
        return cache.get("now")
    cache["tried"] = now
    try:
        if "lat" not in cache:
            m = re.fullmatch(r"\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*", place)
            if m:
                cache["lat"], cache["lon"] = float(m.group(1)), float(m.group(2))
            else:
                q = urllib.parse.urlencode({"name": place.split(",")[0], "count": 1, "format": "json"})
                with urllib.request.urlopen("https://geocoding-api.open-meteo.com/v1/search?" + q, timeout=6) as r:
                    hit = (json.load(r).get("results") or [None])[0]
                if not hit:
                    _write_json(WEATHER_FILE, cache)
                    return None
                cache["lat"], cache["lon"] = hit["latitude"], hit["longitude"]
        q = urllib.parse.urlencode({"latitude": cache["lat"], "longitude": cache["lon"], "temperature_unit": unit,
                                    "current": "temperature_2m,weather_code,is_day,wind_speed_10m,wind_gusts_10m",
                                    "daily": "sunrise,sunset", "timeformat": "unixtime", "timezone": "auto",
                                    "past_days": 1, "forecast_days": 2})
        with urllib.request.urlopen("https://api.open-meteo.com/v1/forecast?" + q, timeout=6) as r:
            got = json.load(r)
        cur, daily = got["current"], got.get("daily") or {}
        cache["sun"] = sorted([("rise", int(s)) for s in daily.get("sunrise") or [] if s]
                              + [("set", int(s)) for s in daily.get("sunset") or [] if s], key=lambda e: e[1])
        code, t = int(cur["weather_code"]), float(cur["temperature_2m"])
        cache["now"] = {"t": int(round(t)), "u": "°", "icon": weather_icon(code, cur.get("is_day", 1)), "code": code,
                        "is_day": cur.get("is_day", 1), "wind": cur.get("wind_speed_10m", 0) or 0,
                        "gust": cur.get("wind_gusts_10m", 0) or 0, "tc": (t - 32) * 5 / 9 if unit == "fahrenheit" else t}
        kind, prev = sky_kind(code)[0], cache.get("kind")
        hours = min(2.0, (now - cache.get("ts", now)) / 3600)
        if kind in RAINY:                                        # puddles grow while it rains, then dry up
            cache["wet"] = max(0.3, min(1.0, cache.get("wet", 0) + 0.5 * hours))
            cache["last_rain"] = now
            if prev and prev not in RAINY:
                cache["rain_started"] = now
        else:
            cache["wet"] = max(0.0, cache.get("wet", 0) - 0.25 * hours)
        if kind == "snow" and prev and prev != "snow":
            cache["snow_started"] = now
        cache["cover"] = snow_cover(cache.get("cover", 0), kind, sky_kind(code)[1], cache["now"]["tc"], hours)
        if cache["cover"] > 0:
            cache.setdefault("cover_since", now)
        else:
            cache.pop("cover_since", None)
        cache["kind"], cache["ts"] = kind, now
    except Exception:
        pass                                                    # offline: keep the last reading
    _write_json(WEATHER_FILE, cache)
    return cache.get("now")


# The real weather (Open-Meteo, see weather()) plays behind the mascot: rain, snow, storms, fog, wind, stars...
# Everything is drawn per frame and loops seamlessly over the GIF, whatever its length.

RAINY = ("rain", "storm", "hail", "freezing")


def sky_kind(code):
    """WMO weather code -> (kind, level 1..3)."""
    table = {51: ("rain", 1), 53: ("rain", 1), 55: ("rain", 1), 61: ("rain", 1), 63: ("rain", 2), 65: ("rain", 3),
             80: ("rain", 1), 81: ("rain", 2), 82: ("rain", 3), 56: ("freezing", 1), 57: ("freezing", 2),
             66: ("freezing", 1), 67: ("freezing", 2), 71: ("snow", 1), 73: ("snow", 2), 75: ("snow", 3),
             77: ("snow", 1), 85: ("snow", 1), 86: ("snow", 3), 95: ("storm", 3), 96: ("hail", 2), 99: ("hail", 3),
             45: ("fog", 1), 48: ("fog", 2)}
    return table.get(code) or (("clear", 1) if code in (0, 1) else ("cloudy", 1))


def snow_cover(cover, kind, level, tc, hours):
    """How much snow lies on the ground (0..1): it piles up while it snows, keeps while it freezes, and melts
    above zero (faster the warmer it is, and in rain)."""
    if kind == "snow":
        return round(min(1.0, cover + 0.5 * level * hours), 2)
    if tc > 0:
        melt = (0.2 + 0.06 * tc + (0.3 if kind in RAINY else 0)) * hours
    else:
        melt = 0.02 * hours
    return round(max(0.0, cover - melt), 2)


SNOWMAN_AT = (20 * 60, 50 * 60, 90 * 60)          # snow on the ground this long: one ball, two, the whole snowman


def snowman_for(cache, now, tc):
    """0 (none), 1-3 (being built), 4 (thawing: warm, and the snow going) for the snow on the ground."""
    cover, since = cache.get("cover", 0), cache.get("cover_since")
    if cover < 0.05 or since is None:
        return 0
    stage = sum(now - since >= s for s in SNOWMAN_AT)
    if stage == 3 and tc > 0 and cover < 0.4:
        return 4
    return stage


GLOW_BEFORE, GLOW_AFTER = 40 * 60, 40 * 60          # dawn and dusk: this long either side of sunrise / sunset
NEW_MOON, LUNATION = 947182440, 29.530588853       # a new moon (2000-01-06 18:14 UTC); days from one to the next


def moon_phase(now):
    """Where the moon is in its cycle, in 28 steps: 0 new, 7 first quarter, 14 full, 21 last quarter."""
    return round((((now - NEW_MOON) / 86400) % LUNATION) / LUNATION * 28) % 28


def glow_for(cache, now, kind, level):
    """("dawn" | "dusk", strength 0.1..1 in tenths) around the real sunrise / sunset, or None. The weather decides
    how much of it shows: all of it under a clear sky, less through cloud, a trace through fog or drizzle, and
    nothing in proper rain, snow or a storm."""
    seen = {"clear": 1.0, "cloudy": 0.55, "fog": 0.25}.get(kind, 0.2 if kind == "rain" and level == 1 else 0)
    for which, ts in cache.get("sun") or []:
        dt = now - ts
        if -GLOW_BEFORE <= dt <= GLOW_AFTER:
            g = 1 - abs(dt) / (GLOW_BEFORE if dt < 0 else GLOW_AFTER)
            g = round(min(1.0, 0.25 + g) * seen, 1)
            if g >= 0.1:
                return ["dawn" if which == "rise" else "dusk", g, round(dt / 600)]   # (dt: where the sun is)
    return None


def sky_for(cache, now):
    """What the scene should show for the last weather reading, or None."""
    cur = cache.get("now") or {}
    if "code" not in cur:
        return None
    kind, level = sky_kind(cur["code"])
    day = bool(cur.get("is_day", 1))
    wind, gust, tc = cur.get("wind", 0), cur.get("gust", 0), cur.get("tc", cur.get("t", 10))
    sky = {"kind": kind, "level": level, "night": not day,
            "wind": 2 if wind >= 45 or gust >= 65 else 1 if wind >= 25 or gust >= 45 else 0,
            "temp": "cold" if tc <= 0 else "hot" if tc >= 30 else "",
            "sunny": cur["code"] in (0, 1) and day,
            "wet": round(cache.get("wet", 0), 1)}
    if cache.get("cover", 0) >= 0.05:
        sky["cover"] = round(cache["cover"], 1)                  # snow lying on the ground
        man = snowman_for(cache, now, tc)
        if man:
            sky["snowman"] = man
    glow = glow_for(cache, now, kind, level)
    if glow:
        sky["glow"] = glow
    if not day:
        sky["moon"] = moon_phase(now)
        if cache.get("lat", 1) < 0:
            sky["south"] = True                      # (the moon's lit side is the other way round down there)
    return sky


def busy_sky(sky):
    """Does the weather animate the whole scene (so long loops would get heavy)?"""
    return bool(sky) and (sky["kind"] in RAINY + ("snow", "fog") or sky["wind"] > 0
                          or (sky["night"] and sky["kind"] == "clear") or (sky["temp"] == "hot" and sky["sunny"]))
