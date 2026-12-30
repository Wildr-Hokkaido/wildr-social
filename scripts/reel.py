#!/usr/bin/env python3
"""Render a 9:16 Reel (1080x1920 MP4) from photos and video clips, with text and an end card.

    /usr/bin/python3 scripts/reel.py reels/01-countdown-40.json

Spec (JSON):
{
  "out": "assets/reels/01-countdown-40.mp4",
  "segments": [
    {"image": "assets/story/LM_06229.jpg", "dur": 2.6},
    {"video": "clips/IMG_4669.mov", "start": 3.0, "dur": 3.0},
    {"endcard": true, "dur": 2.6, "line1": "Hokkaido, this winter", "line2": "wildr.shop"}
  ],
  "texts": [
    {"t0": 0.2, "t1": 2.5, "text": "40 DAYS", "style": "Huge"},
    {"t0": 0.6, "t1": 2.5, "text": "until the lifts open in Hokkaido", "style": "Sub"}
  ]
}
Text times are on the final timeline. Photos get a slow zoom, segments crossfade (XF seconds).
Music: always set "music" to a track in assets/music/ (Pixabay, see SOURCES.md). Instagram cannot add music after publishing (PE 30 Dec 2026).
"""
import json
import re
import pathlib
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
FFMPEG = str(pathlib.Path.home() / ".local/bin/ffmpeg")
W, H, FPS, XF = 1080, 1920, 30, 0.4
NAVY = (15, 23, 42)
LOGO = ROOT / "assets/brand/wildr-logo.png"
FUTURA = "/System/Library/Fonts/Supplemental/Futura.ttc"

ASS_HEAD = """[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Huge,DIN Condensed,320,&H00FFFFFF,&H00FFFFFF,&H50000000,&H64000000,-1,0,0,0,100,100,2,0,1,4,6,5,60,60,0,1
Style: Big,DIN Condensed,160,&H00FFFFFF,&H00FFFFFF,&H50000000,&H64000000,-1,0,0,0,100,100,1,0,1,4,5,5,80,80,0,1
Style: Sub,Futura,70,&H00FFFFFF,&H00FFFFFF,&H6E0F172A,&H00000000,-1,0,0,0,100,100,0,0,3,20,0,5,90,90,0,1
Style: Low,Futura,74,&H00FFFFFF,&H00FFFFFF,&H6E0F172A,&H00000000,-1,0,0,0,100,100,0,0,3,20,0,2,90,90,300,1
Style: Hook,Futura,80,&H00FFFFFF,&H00FFFFFF,&H00000000,&H78000000,-1,0,0,0,100,100,0,0,1,3,4,8,80,80,330,1
Style: Serif,Georgia,72,&H00FFFFFF,&H00FFFFFF,&H8C000000,&H00000000,0,0,0,0,100,100,0,0,3,18,0,5,110,110,0,1
Style: Top,DIN Condensed,130,&H00FFFFFF,&H00FFFFFF,&H50000000,&H64000000,-1,0,0,0,100,100,1,0,1,4,5,8,80,80,240,1
Style: Punch,Futura Condensed ExtraBold,150,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,1,0,1,7,8,5,70,70,0,1
Style: Box,Futura Condensed ExtraBold,82,&H002A170F,&H002A170F,&H00FFFFFF,&H00000000,0,0,0,0,100,100,0,0,3,22,0,5,90,90,0,1
Style: Num,Futura Condensed ExtraBold,420,&H003FD2FF,&H003FD2FF,&H00000000,&H96000000,0,0,0,0,100,100,0,0,1,10,10,5,60,60,0,1
Style: BPunch,Bricolage Cond XB,150,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,0,0,1,7,8,5,70,70,0,1
Style: BBig,Bricolage XB,110,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,0,0,1,6,6,5,80,80,0,1
Style: BBox,Bricolage XB,80,&H002A170F,&H002A170F,&H00FFFFFF,&H00000000,0,0,0,0,100,100,0,0,3,20,0,5,90,90,0,1
Style: BChat,Bricolage SB,84,&H00201A14,&H00201A14,&H00C6F8DC,&H00000000,0,0,0,0,100,100,0,0,3,26,0,5,90,90,0,1
Style: BName,Bricolage SB,46,&H00FFFFFF,&H00FFFFFF,&H00000000,&H78000000,0,0,0,0,100,100,0,0,1,3,3,5,90,90,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def ts(t):
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def run(args):
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


def endcard(seg, path):
    """Navy card with a white Wildr logo and two lines of text."""
    im = Image.new("RGB", (W, H), NAVY)
    logo = Image.open(LOGO).convert("RGBA")
    white = Image.new("RGBA", logo.size, (255, 255, 255, 255))
    white.putalpha(logo.getchannel("A"))
    white = white.resize((540, int(540 * logo.height / logo.width)))
    im.paste(white, ((W - white.width) // 2, 560), white)
    d = ImageDraw.Draw(im)
    for text, size, y in ((seg.get("line1", ""), 64, 1140), (seg.get("line2", "wildr.shop"), 54, 1240)):
        f = ImageFont.truetype(FUTURA, size)
        w = d.textlength(text, font=f)
        d.text(((W - w) / 2, y), text, font=f, fill=(220, 231, 242))
    im.save(path, quality=95)


def segment(seg, path, tmp):
    frames = int(round(seg["dur"] * FPS))
    if seg.get("endcard"):
        card = tmp / f"{path.stem}.jpg"
        endcard(seg, card)
        src, vf = ["-loop", "1", "-t", str(seg["dur"]), "-i", str(card)], f"fps={FPS},format=yuv420p"
    elif "image" in seg and not seg.get("fit"):
        z = seg.get("zoom", 0.0007)
        # upscale 2x before zoompan so the slow zoom does not shimmer
        vf = (f"scale={W*2}:{H*2}:force_original_aspect_ratio=increase,crop={W*2}:{H*2},"
              f"zoompan=z='min(zoom+{z},1.12)':d={frames}:s={W}x{H}:fps={FPS}"
              ":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)',format=yuv420p")
        src = ["-loop", "1", "-t", str(seg["dur"]), "-i", str(ROOT / seg["image"])]
    elif seg.get("fit"):  # other aspect ratio: whole frame on a blurred fill, nothing cropped away
        vf = (f"split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30[bg];"
              f"[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,"
              f"fps={FPS},setpts=PTS/{seg.get('speed', 1.0)},format=yuv420p")
        if "image" in seg:  # +1 s: fps= drops the last frame and xfade then ends the reel early; -frames:v trims
            src = ["-loop", "1", "-t", str(seg["dur"] + 1), "-i", str(ROOT / seg["image"])]
        else:
            src = ["-ss", str(seg.get("start", 0)), "-t", str(seg["dur"] * seg.get("speed", 1.0)),
                   "-i", str(ROOT / seg["video"])]
    else:  # "cx": horizontal crop centre 0..1 (0.5 = middle), for subjects off-centre in landscape clips
        vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase,"
              f"crop={W}:{H}:(iw-ow)*{seg.get('cx', 0.5)}:(ih-oh)/2,fps={FPS},"
              f"setpts=PTS/{seg.get('speed', 1.0)},format=yuv420p")
        src = ["-ss", str(seg.get("start", 0)), "-t", str(seg["dur"] * seg.get("speed", 1.0)),
               "-i", str(ROOT / seg["video"])]
    if seg.get("grade"):  # e.g. "eq=saturation=0.25:contrast=1.05" for the muted Still going look
        vf = vf.replace(",format=yuv420p", "," + seg["grade"] + ",format=yuv420p")
    run([*src, "-vf", vf, "-frames:v", str(frames), "-an", "-c:v", "libx264", "-preset", "medium",
         "-crf", "18", str(path)])


def main():
    global XF, W, H
    spec = json.loads(pathlib.Path(sys.argv[1]).read_text())
    W, H = spec.get("size", [W, H])  # [1920, 1080] for landscape
    XF = spec.get("xf", XF)  # 0.04 = near hard cut (viral formats)
    out = ROOT / spec["out"]
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        tmp = pathlib.Path(td)
        parts = []
        for i, seg in enumerate(spec["segments"]):
            p = tmp / f"s{i:02d}.mp4"
            segment(seg, p, tmp)
            parts.append((p, seg["dur"]))
        # crossfade chain; each fade overlaps XF seconds, so the timeline shrinks by XF per cut
        inputs, chain, offset, last = [], [], 0.0, "0:v"
        for i, (p, dur) in enumerate(parts):
            inputs += ["-i", str(p)]
            if i == 0:
                offset = dur - XF
                continue
            label = f"x{i}"
            chain.append(f"[{last}][{i}:v]xfade=transition=fade:duration={XF}:offset={offset:.3f}[{label}]")
            last, offset = label, offset + dur - XF
        total = offset + XF
        ass = tmp / "t.ass"
        lines = []
        for t in spec.get("texts", []):
            tags = "\\fad(%s)" % t.get("fad", "300,300") + ("\\pos(%d,%d)" % tuple(t["pos"]) if "pos" in t else "")
            if t.get("size"):
                tags += "\\fs%d" % t["size"]
            if t.get("pop"):  # scale in from 70 % with a small overshoot, the way Reels captions land
                tags += "\\fscx70\\fscy70\\t(0,110,\\fscx108\\fscy108)\\t(110,190,\\fscx100\\fscy100)"
            # *word* = accent colour (Wildr yellow), so one word per line carries the eye
            text = re.sub(r"\*(.+?)\*", r"{\\c&H003FD2FF&}\1{\\c}", t["text"]).replace("\n", "\\N")
            lines.append(f"Dialogue: 0,{ts(t['t0'])},{ts(t['t1'])},{t.get('style', 'Sub')},,0,0,0,,{{{tags}}}{text}\n")
        ass.write_text(ASS_HEAD.replace("{W}", str(W)).replace("{H}", str(H)) + "".join(lines))
        fonts = ROOT / "assets/fonts"  # B* styles: static Bricolage Grotesque cuts (OFL)
        chain.append(f"[{last if chain else '0:v'}]ass='{ass}':fontsdir='{fonts}'[v]")
        if spec.get("music"):  # own/royalty-free track only; fades in/out, volume via "music_vol"
            audio = ["-i", spec["music"]]
            chain.append(f"[{len(parts)}:a]atrim=0:{total:.3f},volume={spec.get('music_vol', 0.8)},"
                         f"afade=t=in:d=0.2,afade=t=out:st={total - 1.5:.3f}:d=1.5[a]")
            amap = "[a]"
        else:
            audio, amap = ["-f", "lavfi", "-t", f"{total:.3f}", "-i", "anullsrc=r=44100:cl=stereo"], f"{len(parts)}:a"
        run([*inputs, *audio,
             "-filter_complex", ";".join(chain), "-map", "[v]", "-map", amap,
             "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-shortest", "-movflags", "+faststart", str(out)])
    print(f"{out}  {total:.1f}s")


if __name__ == "__main__":
    main()
