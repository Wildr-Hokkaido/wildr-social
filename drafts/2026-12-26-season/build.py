#!/usr/bin/env python3
"""Build the 26 Dec 2026 season drafts: reel specs, 4:5 crops, story graphics, post.json files.
Run from the repo root: /usr/bin/python3 drafts/2026-12-26-season/build.py"""
import json, pathlib
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = pathlib.Path(__file__).resolve().parents[2]
D = ROOT / "drafts/2026-12-26-season"
XF = 0.3
S = lambda n: f"assets/story/{'DSCF' if str(n).startswith('3') and len(str(n)) == 4 else 'LM_0'}{n}.jpg"
END = {"endcard": True, "dur": 2.6, "line1": "Ski with us this winter", "line2": "wildr.shop"}
PLAT = ["instagram", "facebook"]


def reel(slug, segs, texts):
    """texts: (segment index, offset in seg, duration, text, style, y, size)"""
    starts, t = [], 0.0
    for s in segs:
        starts.append(t); t += s["dur"] - XF
    out = []
    for i, off, dur, text, style, y, size in texts:
        t0 = round(starts[i] + off, 2)
        e = {"t0": t0, "t1": round(t0 + dur, 2), "text": text, "style": style, "pos": [540, y], "pop": True}
        if size: e["size"] = size
        out.append(e)
    spec = {"out": f"assets/reels/{slug}.mp4", "xf": XF, "segments": segs, "texts": out}
    (ROOT / f"reels/{slug}.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False) + "\n")
    return f"assets/reels/{slug}.mp4"


def crop45(n):
    src = ROOT / S(n); dst = ROOT / f"assets/f_{src.name}"
    if not dst.exists():
        ImageOps.fit(Image.open(src).convert("RGB"), (1080, 1350), centering=(0.5, 0.45)).save(dst, quality=90)
    return f"assets/{dst.name}"


def img(n, dur=2.4): return {"image": S(n), "dur": dur}
def vid(name, start, dur, **kw): return {"video": f"clips/{name}", "start": start, "dur": dur, **kw}


FEED = {}
# 055 tree skiing reel
FEED["055-reel-deep-in-the-birches"] = (reel("21-deep-in-the-birches", [
    vid("IMG_8740.MOV", 3.0, 3.2), img(6506), vid("IMG_4802.MOV", 2.0, 3.0), img(6547),
    vid("VID-20260214-WA0005.mp4", 6.0, 3.0), img(6551), vid("20260220_115714.mp4", 1.0, 3.0), END], [
    (0, 0.1, 2.9, "THIS IS\n*JANUARY*", "Punch", 760, 170), (0, 0.5, 2.5, "tree skiing in central Hokkaido", "Box", 1010, None),
    (3, 0.2, 2.0, "DEEP\n*BIRCH*\nFORESTS", "Punch", 900, 140), (6, 0.2, 2.6, "SAME AGAIN\n*TOMORROW*", "Punch", 900, 130)]),
"""Tree skiing in central Hokkaido after a night of snow.

The birch forest holds the snow, and on stormy days it is also where you see best. We start slowly, then go a little faster once everyone has found their rhythm.

Send us a message if you want to ski these trees with us this winter.

Kamifurano, Hokkaido

#japow #treeskiing #hokkaidopowder #kamifurano #wildrjapan""")

# 056 Asahidake bluebird carousel
FEED["056-asahidake-bluebird"] = ([crop45(n) for n in (6297, 6420, 6389, 6396, 6304)],
"""A bluebird day on Asahidake, the highest mountain in Hokkaido.

Above the trees the volcano opens up, and on clear days there is a sea of cloud below you. We go up here when the weather is calm and the snow is stable.

Swipe for the view from the top, and send us a message if you want to come with us.

Asahidake, Hokkaido

#backcountryskiing #asahidake #hokkaidopowder #daisetsuzan #wildrjapan""")

# 057 three kinds of days reel
FEED["057-reel-three-kinds-of-days"] = (reel("22-three-kinds-of-days", [
    img(6129, 2.6), img(6135, 2.6), img(6401, 2.6), img(6421, 2.6), img(3432, 2.6), img(3398, 2.6), END], [
    (0, 0.1, 2.3, "3 KINDS\nOF *DAYS*", "Punch", 760, 170), (0, 0.4, 2.0, "in Hokkaido, and how we choose", "Box", 1010, None),
    (1, 0.1, 2.2, "1", "Num", 560, None), (1, 0.25, 2.05, "STORM DAY\nIN THE *TREES*", "Punch", 1080, 130),
    (3, 0.1, 2.2, "2", "Num", 560, None), (3, 0.25, 2.05, "BLUE SKY\nON THE *VOLCANO*", "Punch", 1080, 130),
    (5, 0.1, 2.2, "3", "Num", 560, None), (5, 0.25, 2.05, "LONG WALK\n*BIG* VIEW", "Punch", 1080, 130)]),
"""Three kinds of ski days in Hokkaido, and how we choose between them.

1. Storm day. Snow falling hard and poor visibility. We go to the trees, where the light is better and the snow is deepest.
2. Blue sky. Calm weather and stable snow. We go higher, up on the volcanoes.
3. Long walk. Some of the best runs start with an hour on skins, and the view is part of it.

Every morning we look at the weather and the avalanche forecast, and that decides the day.

Send us a message if you want to ski with us this winter.

Kamifurano, Hokkaido

#skitouring #hokkaidoskiing #japanpowder #kamifurano #wildrjapan""")

# 058 alpine carousel
FEED["058-alpine-days"] = ([crop45(n) for n in (3466, 3470, 3462, 3464, 3456)],
"""The high peaks of central Hokkaido on a clear winter day.

Most of our days are spent in the forest. When the weather is calm and the snow has settled, the alpine terrain opens up and the runs get longer.

Swipe through, and send us a message if this is the kind of day you are hoping for.

Central Hokkaido

#backcountryskiing #skijapan #hokkaidoskiing #daisetsuzan #wildrjapan""")

# 059 snowboarders reel
FEED["059-reel-snowboarders"] = (reel("23-snowboarders", [
    img(3479), img(3488), img(6383, 2.6), img(6482), vid("IMG_4802.MOV", 6.0, 3.0), END], [
    (0, 0.1, 2.1, "SNOW\n*BOARDERS*", "Punch", 760, 170), (0, 0.4, 1.8, "this one is for you", "Box", 1010, None),
    (2, 0.2, 2.2, "BOOTPACK\nOR *SPLIT*", "Punch", 900, 140), (4, 0.2, 2.6, "TREES THAT\n*FLOAT*", "Punch", 900, 140)]),
"""Snowboarding and splitboarding in Hokkaido.

Snowboarders ski with us too. In the trees a board floats well in deep snow, and on the way up a splitboard keeps up with the skis.

Tag a snowboarder who should see this.

Kamifurano, Hokkaido

#japow #hokkaidopowder #japanpowder #kamifurano #wildrjapan""")

# 060 guests say reel (real Trustpilot quotes, already used in reel 09)
FEED["060-reel-guests-say"] = (reel("24-guests-say", [
    img(6573, 3.2), img(6626, 3.2), img(6650, 3.2), img(6705, 3.2), END], [
    (0, 0.2, 2.8, "“LIKE NISEKO USED TO BE\n25-30 YEARS *AGO*”", "Punch", 860, 100), (0, 0.5, 2.5, "Peter, Australia", "Box", 1200, None),
    (1, 0.2, 2.8, "“EXPERT GUIDES, SEAMLESS LOGISTICS,\nDEEP POWDER, AND *ZERO* STRESS”", "Punch", 860, 90), (1, 0.5, 2.5, "Jamie, Vietnam", "Box", 1200, None),
    (2, 0.2, 2.8, "“THEIR ABILITY TO FIND THE POW\nIS SECOND TO *NONE*”", "Punch", 860, 100), (2, 0.5, 2.5, "Sarah, Australia", "Box", 1200, None),
    (3, 0.2, 2.8, "“INCREDIBLE JAPANESE POWDER THAT\nMADE EVERY DAY *UNFORGETTABLE*”", "Punch", 860, 90), (3, 0.5, 2.5, "Mads", "Box", 1200, None)]),
"""Four guests on a week of skiing with us in Hokkaido.

All four quotes are from Trustpilot, where you can read the rest of the reviews.

Send us a message if you want to come this winter.

Kamifurano, Hokkaido

#japow #skijapan #hokkaidopowder #kamifurano #wildrjapan""")

# 061 lift-assisted carousel
FEED["061-lift-and-trees"] = ([crop45(n) for n in (6272, 6252, 6255, 6257, 6259)],
"""Lift-assisted powder skiing in Hokkaido.

Some days start with a chairlift. We ride up and then head into the trees beside the resort, where fewer people go.

Swipe through, and send us a message if you want to ski with us this winter.

Central Hokkaido

#powderskiing #treeskiing #hokkaidoskiing #kamifurano #wildrjapan""")

# 062 small groups reel
FEED["062-reel-small-groups"] = (reel("25-small-groups", [
    img(6356, 2.6), img(6527), img(6369, 2.6), img(6529), END], [
    (0, 0.1, 2.3, "SMALL\n*GROUPS*", "Punch", 760, 170), (0, 0.4, 2.0, "on purpose", "Box", 1010, None),
    (1, 0.2, 2.0, "MAX *SIX*\nGUESTS\nPER GUIDE", "Punch", 900, 140), (3, 0.2, 2.0, "YOUR *PACE*", "Punch", 900, 150)]),
"""Small groups for backcountry skiing in Hokkaido.

We take a maximum of six guests per guide. That keeps the pace right for everyone, and the guide can choose terrain that fits the group.

Send us a message if you are a group of friends looking for a week in Hokkaido.

Kamifurano, Hokkaido

#backcountryskiing #skijapan #hokkaidopowder #kamifurano #wildrjapan""")

# 063 why central Hokkaido reel
FEED["063-reel-why-central-hokkaido"] = (reel("26-why-central-hokkaido", [
    img(6497, 2.6), img(6560, 2.6), img(6151, 2.6), {"image": "assets/story/inbox-tokachidake.jpg", "dur": 2.6}, END], [
    (0, 0.1, 2.3, "WHY CENTRAL\n*HOKKAIDO*", "Punch", 760, 150), (0, 0.4, 2.0, "three reasons", "Box", 1010, None),
    (1, 0.1, 2.2, "1", "Num", 560, None), (1, 0.25, 2.05, "QUIET\n*FORESTS*", "Punch", 1080, 140),
    (2, 0.1, 2.2, "2", "Num", 560, None), (2, 0.25, 2.05, "SNOW IN\nTHE *TREES*", "Punch", 1080, 140),
    (3, 0.1, 2.2, "3", "Num", 560, None), (3, 0.25, 2.05, "VOLCANOES\nAND *ONSEN*", "Punch", 1080, 140)]),
"""Why we ski central Hokkaido.

1. Quiet forests. We are based in Kamifurano, away from the busiest resorts.
2. Snow in the trees. The birch forests hold the snow, and storm days are tree days.
3. Volcanoes and onsen. Asahidake and Tokachidake steam all winter, and the day ends in hot water.

Send us a message if you want to ski with us this winter.

Kamifurano, Hokkaido

#hokkaido #furano #japanpowder #kamifurano #wildrjapan""")

# 064 sun after the storm carousel
FEED["064-sun-after-the-storm"] = ([crop45(n) for n in (6702, 6704, 6706, 6726, 6744)],
"""Sunshine in the birch forest after a storm in Hokkaido.

When the clouds clear after a few days of snow, the trees are still full and the light comes back. These are the days people talk about afterwards.

Swipe through, and send us a message if you want to ski with us this winter.

Central Hokkaido

#powderskiing #treeskiing #hokkaidopowder #kamifurano #wildrjapan""")


def story_graphic(n, text, sub, out):
    im = ImageOps.fit(Image.open(ROOT / S(n)).convert("RGB"), (1080, 1920))
    shade = Image.linear_gradient("L").resize((1080, 1920)).point(lambda v: int(v * 0.55))
    im = Image.composite(Image.new("RGB", im.size, (10, 15, 30)), im, shade.rotate(180))
    d = ImageDraw.Draw(im)
    big = ImageFont.truetype("/System/Library/Fonts/Supplemental/Futura.ttc", 150, index=4)
    small = ImageFont.truetype("/System/Library/Fonts/Supplemental/Futura.ttc", 62, index=4)
    y = 620
    for line, accent in text:
        w = d.textlength(line, font=big)
        d.text(((1080 - w) / 2, y), line, font=big, fill=(255, 210, 63) if accent else "white",
               stroke_width=6, stroke_fill="black"); y += 165
    w = d.textlength(sub, font=small) + 60
    d.rectangle([(1080 - w) / 2, y + 40, (1080 + w) / 2, y + 140], fill="white")
    d.text(((1080 - w) / 2 + 30, y + 52), sub, font=small, fill=(15, 23, 42))
    im.save(ROOT / out, quality=90)
    return out


STORY_PHOTOS = [6035, 6042, 6047, 6053, 6097, 6101, 6124, 6146, 6156, 6177, 6182, 6192, 6197,
                6199, 6243, 6364, 6375, 6411, 6443, 6487, 6496, 6520, 6532, 3189, 3234, 3200]
GRAPHICS = {5: (6584, [("WHERE DO", 0), ("WE SKI", 0), ("TOMORROW?", 1)], "the snow decides", "story-where-tomorrow"),
            14: (6613, [("ASK US", 0), ("ANYTHING", 0), ("ABOUT", 0), ("HOKKAIDO", 1)], "send us a message", "story-ask-us"),
            22: (6639, [("SKI WITH US", 0), ("THIS", 0), ("WINTER", 1)], "wildr.shop", "story-ski-with-us")}

if __name__ == "__main__":
    import shutil
    for sub in ("feed", "stories"):
        shutil.rmtree(D / sub, ignore_errors=True)
    for name, (media, caption) in FEED.items():
        p = D / "feed" / name; p.mkdir(parents=True)
        post = {"caption": caption, "platforms": PLAT}
        if isinstance(media, str): post.update(video=media, images=[])
        else: post["images"] = media
        (p / "post.json").write_text(json.dumps(post, indent=2, ensure_ascii=False) + "\n")
    photos = iter(STORY_PHOTOS)
    for k in range(26):
        num = 52 + k
        if k in GRAPHICS:
            n, text, sub, slug = GRAPHICS[k]
            path = story_graphic(n, text, sub, f"assets/story/{slug}.jpg")
        else:
            n = next(photos); path = S(n); slug = pathlib.Path(path).stem.lower().replace("_", "-")
        p = D / "stories" / f"{num:03d}-{slug}"; p.mkdir(parents=True)
        (p / "post.json").write_text(json.dumps({"caption": "", "images": [path], "platforms": PLAT, "format": "story"}, indent=2) + "\n")
    print(len(FEED), "feed,", 26, "stories")
