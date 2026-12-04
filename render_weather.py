#!/usr/bin/env python3
"""Render a 600x800 8-bit grayscale weather image for a Kindle 4/5 (D01100).

Data: Open-Meteo (free, no API key).
Usage:
    python render_weather.py          # fetch live data, write site/weather.png
    python render_weather.py --demo   # use made-up data (no network needed)

Settings come from environment variables (all optional):
    WX_LAT, WX_LON, WX_PLACE, WX_TZ, WX_OUT
"""
import math
import os
import sys
import time
from datetime import datetime

from PIL import Image, ImageDraw, ImageFont

W, H = 600, 800
LAT = float(os.environ.get("WX_LAT") or "30.2672")
LON = float(os.environ.get("WX_LON") or "-97.7431")
PLACE = os.environ.get("WX_PLACE") or "Austin, TX"
TZ = os.environ.get("WX_TZ") or "America/Chicago"
OUT = os.environ.get("WX_OUT") or "site/weather.png"

BLACK, DARK, MID, LIGHT, WHITE = 0, 70, 130, 215, 255

# ----------------------------------------------------------------- fonts
_FONT_DIRS = [
    "/usr/share/fonts/truetype/dejavu",
    "/usr/share/fonts/dejavu",
    "/usr/share/fonts/TTF",
    "/Library/Fonts",
    "/System/Library/Fonts/Supplemental",
    "C:/Windows/Fonts",
]


def font(size, bold=False):
    names = (["DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf"] if bold
             else ["DejaVuSans.ttf", "Arial.ttf", "arial.ttf"])
    for d in _FONT_DIRS:
        for n in names:
            p = os.path.join(d, n)
            if os.path.exists(p):
                return ImageFont.truetype(p, size)
    try:
        return ImageFont.load_default(size)
    except TypeError:
        return ImageFont.load_default()


# ----------------------------------------------------------------- data
def fetch():
    import requests

    params = {
        "latitude": LAT,
        "longitude": LON,
        "current": "temperature_2m,apparent_temperature,relative_humidity_2m,"
                   "weather_code,wind_speed_10m,wind_direction_10m",
        "hourly": "temperature_2m,precipitation_probability",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,"
                 "precipitation_probability_max,sunrise,sunset",
        "temperature_unit": "fahrenheit",
        "wind_speed_unit": "mph",
        "timezone": TZ,
        "forecast_days": 7,
    }
    last = None
    for attempt in range(4):
        try:
            r = requests.get("https://api.open-meteo.com/v1/forecast",
                             params=params, timeout=30)
            r.raise_for_status()
            return r.json()
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(3 * (attempt + 1))
    raise SystemExit(f"Could not fetch weather: {last}")


def demo_data():
    base = datetime(2026, 12, 3)
    hours, temps, pops = [], [], []
    for i in range(24 * 7):
        h = i % 24
        day = i // 24
        hours.append(f"2026-12-{3 + day:02d}T{h:02d}:00")
        temps.append(round(58 + 12 * math.sin((h - 9) / 24 * 2 * math.pi) - day * 1.5, 1))
        pops.append(max(0, int(60 * math.sin(i / 7.0) ** 2) - 10))
    days = [f"2026-12-{3 + d:02d}" for d in range(7)]
    return {
        "current": {
            "time": "2026-12-03T21:45", "temperature_2m": 61.4,
            "apparent_temperature": 59.0, "relative_humidity_2m": 58,
            "weather_code": 2, "wind_speed_10m": 9.3, "wind_direction_10m": 330,
        },
        "hourly": {"time": hours, "temperature_2m": temps,
                   "precipitation_probability": pops},
        "daily": {
            "time": days,
            "weather_code": [2, 3, 61, 63, 0, 1, 95],
            "temperature_2m_max": [70, 66, 61, 58, 64, 69, 72],
            "temperature_2m_min": [52, 49, 47, 44, 41, 46, 55],
            "precipitation_probability_max": [10, 20, 70, 85, 5, 0, 60],
            "sunrise": [d + "T07:13" for d in days],
            "sunset": [d + "T17:30" for d in days],
        },
    }


# ------------------------------------------------------------- helpers
def describe(code):
    t = {
        0: ("Clear", "sun"), 1: ("Mostly clear", "sun"),
        2: ("Partly cloudy", "partly"), 3: ("Overcast", "cloud"),
        45: ("Fog", "fog"), 48: ("Fog", "fog"),
        51: ("Light drizzle", "rain"), 53: ("Drizzle", "rain"),
        55: ("Heavy drizzle", "rain"), 56: ("Freezing drizzle", "rain"),
        57: ("Freezing drizzle", "rain"), 61: ("Light rain", "rain"),
        63: ("Rain", "rain"), 65: ("Heavy rain", "rain"),
        66: ("Freezing rain", "rain"), 67: ("Freezing rain", "rain"),
        71: ("Light snow", "snow"), 73: ("Snow", "snow"),
        75: ("Heavy snow", "snow"), 77: ("Snow grains", "snow"),
        80: ("Light showers", "rain"), 81: ("Showers", "rain"),
        82: ("Heavy showers", "rain"), 85: ("Snow showers", "snow"),
        86: ("Heavy snow showers", "snow"), 95: ("Thunderstorm", "storm"),
        96: ("Thunderstorm, hail", "storm"), 99: ("Thunderstorm, hail", "storm"),
    }
    return t.get(code, ("Unknown", "cloud"))


def compass(deg):
    pts = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    return pts[int((deg % 360) / 45 + 0.5) % 8]


def fmt_time(iso):
    dt = datetime.fromisoformat(iso)
    return dt.strftime("%I:%M %p").lstrip("0")


def fmt_hour(iso):
    return datetime.fromisoformat(iso).strftime("%I %p").lstrip("0")


def deg(v):
    return f"{round(v)}\u00b0"


def text(d, xy, s, f, anchor="la", fill=BLACK):
    d.text(xy, s, font=f, anchor=anchor, fill=fill)


# --------------------------------------------------------------- icons
def cloud(d, cx, cy, s, fill=WHITE, ink=BLACK, lw=3):
    circles = [(cx - 0.17 * s, cy + 0.02 * s, 0.16 * s),
               (cx + 0.02 * s, cy - 0.10 * s, 0.22 * s),
               (cx + 0.22 * s, cy + 0.04 * s, 0.15 * s)]
    base = [cx - 0.33 * s, cy + 0.02 * s, cx + 0.37 * s, cy + 0.19 * s]
    for grow, col in ((lw, ink), (0, fill)):
        for x, y, r in circles:
            d.ellipse([x - r - grow, y - r - grow, x + r + grow, y + r + grow], fill=col)
        d.rounded_rectangle([base[0] - grow, base[1] - grow, base[2] + grow, base[3] + grow],
                            radius=0.09 * s, fill=col)


def sun(d, cx, cy, s, fill=LIGHT, ink=BLACK, lw=3):
    r = 0.2 * s
    for k in range(8):
        a = k * math.pi / 4
        d.line([cx + math.cos(a) * r * 1.45, cy + math.sin(a) * r * 1.45,
                cx + math.cos(a) * r * 2.1, cy + math.sin(a) * r * 2.1], fill=ink, width=lw + 1)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill, outline=ink, width=lw)


def icon(d, kind, cx, cy, s):
    lw = max(2, int(s / 40))
    if kind == "sun":
        sun(d, cx, cy, s, lw=lw)
    elif kind == "partly":
        sun(d, cx - 0.14 * s, cy - 0.14 * s, s * 0.8, lw=lw)
        cloud(d, cx + 0.06 * s, cy + 0.08 * s, s * 0.85, lw=lw)
    elif kind == "cloud":
        cloud(d, cx, cy, s, fill=LIGHT, lw=lw)
    elif kind == "fog":
        for i, (dx, w) in enumerate([(-0.05, 0.7), (0.05, 0.7), (-0.05, 0.55), (0.05, 0.7)]):
            y = cy - 0.24 * s + i * 0.16 * s
            d.line([cx + dx * s - w * s / 2, y, cx + dx * s + w * s / 2, y],
                   fill=DARK, width=lw + 1)
    elif kind == "rain":
        cloud(d, cx, cy - 0.12 * s, s, fill=LIGHT, lw=lw)
        for dx in (-0.2, 0.0, 0.2):
            x = cx + dx * s
            d.line([x + 0.04 * s, cy + 0.14 * s, x - 0.04 * s, cy + 0.34 * s],
                   fill=BLACK, width=lw + 1)
    elif kind == "snow":
        cloud(d, cx, cy - 0.12 * s, s, fill=LIGHT, lw=lw)
        for dx, dy in ((-0.2, 0.2), (0.0, 0.32), (0.2, 0.2)):
            x, y, r = cx + dx * s, cy + dy * s, max(2, 0.04 * s)
            d.ellipse([x - r, y - r, x + r, y + r], fill=BLACK)
    elif kind == "storm":
        cloud(d, cx, cy - 0.12 * s, s, fill=MID, lw=lw)
        bolt = [(0.04, 0.10), (-0.08, 0.28), (0.0, 0.28), (-0.06, 0.44),
                (0.12, 0.22), (0.03, 0.22), (0.10, 0.10)]
        d.polygon([(cx + x * s, cy + y * s) for x, y in bolt], fill=BLACK)


# -------------------------------------------------------------- render
def hourly_chart(d, times, temps, pops, box):
    x0, y0, x1, y1 = box
    n = len(temps)
    tmin, tmax = min(temps), max(temps)
    if tmax - tmin < 6:
        mid = (tmax + tmin) / 2
        tmin, tmax = mid - 3, mid + 3
    top, bot = y0 + 22, y1 - 26  # leave room for labels and bars

    def px(i):
        return x0 + (x1 - x0) * i / (n - 1)

    def py(t):
        return bot - (t - tmin) / (tmax - tmin) * (bot - top)

    bw = (x1 - x0) / n
    for i, p in enumerate(pops):
        h = (p / 100.0) * 22
        if h > 1:
            d.rectangle([px(i) - bw / 2 + 1, y1 - h, px(i) + bw / 2 - 1, y1], fill=LIGHT)
    pts = [(px(i), py(t)) for i, t in enumerate(temps)]
    d.line(pts, fill=BLACK, width=3, joint="curve")
    f = font(15, bold=True)
    imax, imin = temps.index(max(temps)), temps.index(min(temps))
    for i, up in ((imax, True), (imin, False)):
        x, y = pts[i]
        d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=BLACK)
        ax = "ma" if 3 < i < n - 4 else ("la" if i <= 3 else "ra")
        text(d, (x, y - 22 if up else y + 7), deg(temps[i]), f, anchor=ax)
    fl = font(14)
    for i in range(0, n, 6):
        text(d, (px(i), y1 + 6), fmt_hour(times[i]), fl,
             anchor="la" if i == 0 else "ma", fill=DARK)


def render(data):
    img = Image.new("L", (W, H), WHITE)
    d = ImageDraw.Draw(img)
    cur, hr, day = data["current"], data["hourly"], data["daily"]
    now = datetime.fromisoformat(cur["time"])

    # Header
    text(d, (24, 10), now.strftime("%A, %b ") + str(now.day), font(30, True))
    text(d, (24, 48), PLACE, font(18), fill=DARK)
    text(d, (576, 16), "Updated " + fmt_time(cur["time"]), font(15), anchor="ra", fill=MID)
    d.line([24, 80, 576, 80], fill=BLACK, width=2)

    # Current conditions
    label, kind = describe(cur["weather_code"])
    icon(d, kind, 105, 178, 150)
    text(d, (205, 84), deg(cur["temperature_2m"]), font(100, True))
    text(d, (205, 208), label, font(30))
    text(d, (576, 112), "H " + deg(day["temperature_2m_max"][0]), font(28, True), anchor="ra")
    text(d, (576, 152), "L " + deg(day["temperature_2m_min"][0]), font(28), anchor="ra", fill=DARK)
    line = (f"Feels {deg(cur['apparent_temperature'])}   \u2022   "
            f"Wind {round(cur['wind_speed_10m'])} mph {compass(cur['wind_direction_10m'])}   \u2022   "
            f"Humidity {round(cur['relative_humidity_2m'])}%")
    text(d, (300, 262), line, font(18), anchor="ma", fill=DARK)
    d.line([24, 296, 576, 296], fill=LIGHT, width=2)

    # Sun times
    text(d, (24, 306), "Sunrise " + fmt_time(day["sunrise"][0]), font(20))
    text(d, (576, 306), "Sunset " + fmt_time(day["sunset"][0]), font(20), anchor="ra")
    d.line([24, 342, 576, 342], fill=LIGHT, width=2)

    # Next 24 hours
    times = hr["time"]
    key = cur["time"][:13] + ":00"
    start = times.index(key) if key in times else 0
    sl = slice(start, start + 24)
    text(d, (24, 350), "NEXT 24 HOURS", font(14, True), fill=MID)
    text(d, (576, 350), "bars = chance of precipitation", font(14), anchor="ra", fill=MID)
    hourly_chart(d, times[sl], hr["temperature_2m"][sl],
                 [p or 0 for p in hr["precipitation_probability"][sl]],
                 (40, 366, 560, 466))
    d.line([24, 488, 576, 488], fill=BLACK, width=2)

    # 5-day forecast (tomorrow onward)
    row_h, y = 61, 494
    for i in range(1, 6):
        dt = datetime.fromisoformat(day["time"][i])
        lab, k = describe(day["weather_code"][i])
        cy = y + row_h // 2 - 3
        text(d, (24, cy), dt.strftime("%a"), font(28, True), anchor="lm")
        icon(d, k, 125, cy, 52)
        text(d, (172, cy), lab, font(20), anchor="lm")
        pop = day["precipitation_probability_max"][i]
        text(d, (452, cy), f"{round(pop or 0)}%", font(20), anchor="rm", fill=DARK)
        text(d, (522, cy), deg(day["temperature_2m_max"][i]), font(28, True), anchor="rm")
        text(d, (576, cy), deg(day["temperature_2m_min"][i]), font(28), anchor="rm", fill=MID)
        y += row_h
        if i < 5:
            d.line([24, y - 3, 576, y - 3], fill=LIGHT, width=1)
    return img


def main():
    data = demo_data() if "--demo" in sys.argv else fetch()
    img = render(data)
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    img.save(OUT, "PNG", optimize=True)  # mode L, 8-bit, non-interlaced
    with open(os.path.join(os.path.dirname(OUT) or ".", "index.html"), "w") as f:
        f.write('<!doctype html><meta name="viewport" content="width=device-width">'
                '<title>Kindle weather</title><img src="weather.png" style="max-width:100%">')
    print(f"Wrote {OUT} ({W}x{H})")


if __name__ == "__main__":
    main()
