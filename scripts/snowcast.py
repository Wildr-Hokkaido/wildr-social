#!/usr/bin/env python3
"""Render a "snow this week" card: forecast snowfall for the next 7 days at
Furano, Asahidake and Kurodake, over a photo.

Numbers come from Open-Meteo (free, no key) at lift-top elevation. They are a
model forecast, so render the card the day before it publishes, not earlier.

Usage:
    python3 scripts/snowcast.py assets/story/LM_06147.jpg --out assets/snowcast/2026-12-16.jpg
    python3 scripts/snowcast.py assets/story/LM_06147.jpg --story --out assets/snowcast/story-2026-12-17.jpg
"""
import argparse
import datetime as dt
import json
import pathlib
import urllib.request

from PIL import Image, ImageDraw, ImageFont, ImageOps

FONT = "/System/Library/Fonts/Supplemental/Futura.ttc"  # macOS only, same as countdown.py
# (name, lat, lon, elevation in metres)
PLACES = [("FURANO", 43.329, 142.343, 1070),
          ("ASAHIDAKE", 43.652, 142.798, 1600),
          ("KURODAKE", 43.709, 142.935, 1300)]


def forecast(lat, lon, elev, days=7):
    """Return [(date, cm), ...] for the next `days` days, starting today in Japan."""
    url = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s&elevation=%s"
           "&daily=snowfall_sum&timezone=Asia%%2FTokyo&forecast_days=%d" % (lat, lon, elev, days))
    d = json.load(urllib.request.urlopen(url, timeout=30))["daily"]
    return [(dt.date.fromisoformat(t), s or 0.0) for t, s in zip(d["time"], d["snowfall_sum"])]


def summary(rows):
    """Total cm (rounded) and the snowiest day."""
    best = max(rows, key=lambda r: r[1])
    return round(sum(cm for _, cm in rows)), best[0]


def render(photo, out, story=False):
    data = [(name, forecast(lat, lon, el)) for name, lat, lon, el in PLACES]
    first, last = data[0][1][0][0], data[0][1][-1][0]
    size = (1080, 1920) if story else (1080, 1350)
    im = ImageOps.fit(Image.open(photo).convert("RGB"), size)
    im = Image.blend(im, Image.new("RGB", size, "black"), 0.45)  # white text must read on snow

    d = ImageDraw.Draw(im)
    w, h = size
    head = ImageFont.truetype(FONT, 76, index=2)
    num = ImageFont.truetype(FONT, 150, index=4)
    lab = ImageFont.truetype(FONT, 44, index=2)
    small = ImageFont.truetype(FONT, 32, index=0)
    y = 330 if story else 130
    d.text((w // 2, y), "SNOW THIS WEEK", font=head, fill="white", anchor="ms")
    d.text((w // 2, y + 56), "%s – %s  ·  forecast" % (first.strftime("%-d %b"), last.strftime("%-d %b")),
           font=small, fill="white", anchor="ms")
    y += 250
    for name, rows in data:
        total, best = summary(rows)
        d.text((w // 2 - 40, y), str(total), font=num, fill="white", anchor="rs")
        d.text((w // 2 - 20, y), "cm", font=lab, fill="white", anchor="ls")
        d.text((w // 2 + 110, y - 62), name, font=lab, fill="white", anchor="ls")
        d.text((w // 2 + 110, y - 14), "most on %s" % best.strftime("%a %-d %b"), font=small,
               fill="white", anchor="ls")
        y += 270
    d.text((w // 2, h - (230 if story else 70)), "WILDR  ·  KAMIFURANO  ·  data: Open-Meteo",
           font=small, fill="white", anchor="ms")
    pathlib.Path(out).parent.mkdir(parents=True, exist_ok=True)
    im.save(out, "JPEG", quality=90)
    return [(n,) + summary(r) for n, r in data]


if __name__ == "__main__":
    # self-check on the summary math, no network needed
    t = dt.date(2026, 12, 16)
    assert summary([(t, 0.0), (t + dt.timedelta(1), 4.2), (t + dt.timedelta(2), 7.7)]) == (12, t + dt.timedelta(2))
    p = argparse.ArgumentParser()
    p.add_argument("photo")
    p.add_argument("--out", required=True)
    p.add_argument("--story", action="store_true", help="9:16 instead of 4:5")
    a = p.parse_args()
    for name, total, best in render(a.photo, a.out, a.story):
        print("%-10s %3d cm, most on %s" % (name, total, best))
