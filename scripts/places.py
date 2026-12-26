#!/usr/bin/env python3
"""Look up Facebook location Pages to use as `location_id` in post.json.
Runs in Actions (needs META_TOKEN):  gh workflow run places.yml -f q="Furano,Asahidake"
"""
import json, os, urllib.error, urllib.parse, urllib.request

G = "https://graph.facebook.com/v21.0/"
tok = os.environ["META_TOKEN"]

def g(path, **q):
    q["access_token"] = tok
    try:
        return json.load(urllib.request.urlopen(G + path + "?" + urllib.parse.urlencode(q), timeout=60))
    except urllib.error.HTTPError as e:
        return {"error": json.loads(e.read())["error"].get("message", "")[:200]}

print("WILDR page:", g(os.environ["FB_PAGE_ID"], fields="name,location"))
for q in os.environ.get("Q", "").split(","):
    if q.strip():
        r = g("pages/search", q=q.strip(), fields="id,name,location{city,country,latitude,longitude}")
        print(f"\n== {q.strip()}")
        for p in r.get("data", [])[:8]:
            print(p.get("id"), "|", p.get("name"), "|", p.get("location"))
        if "error" in r:
            print("error:", r["error"])
