#!/usr/bin/env python3
"""Set the WILDR Facebook page profile picture and/or cover from files in the repo.
    gh workflow run branding.yml -f picture=assets/brand/wildr-profile-photo.jpg -f cover=assets/brand/fb-cover.jpg
Instagram's profile picture cannot be set through the API; change it in the app.
"""
import json, os, sys, urllib.error, urllib.parse, urllib.request

G = "https://graph.facebook.com/v21.0/"
tok, page = os.environ["META_TOKEN"], os.environ["FB_PAGE_ID"]
raw = lambda rel: f"https://raw.githubusercontent.com/{os.environ['GITHUB_REPOSITORY']}/{os.environ['GITHUB_SHA']}/{rel}"

def post(path, **q):
    q["access_token"] = tok
    try:
        return json.load(urllib.request.urlopen(urllib.request.Request(G + path, data=urllib.parse.urlencode(q).encode()), timeout=120))
    except urllib.error.HTTPError as e:
        return {"error": json.loads(e.read())["error"].get("message", "")[:300]}

ok = True
if os.environ.get("PICTURE"):
    r = post(f"{page}/picture", picture=raw(os.environ["PICTURE"]))
    print("profile picture:", r); ok &= "error" not in r
if os.environ.get("COVER"):
    photo = post(f"{page}/photos", url=raw(os.environ["COVER"]), published="false")
    r = photo if "error" in photo else post(page, cover=photo["id"])
    print("cover:", r); ok &= "error" not in r
sys.exit(0 if ok else 1)
