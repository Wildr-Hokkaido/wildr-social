#!/usr/bin/env python3
"""Research for Miller, run in Actions (needs META_TOKEN, IG_USER_ID):
    gh workflow run lookup.yml -f users="explore_share,hokkaidowilds"
For each public business/creator IG account: does it exist, followers, posts, and the
hashtags and @mentions in its last 50 captions (most used first). Use it to check a handle
before tagging it, and to see which hashtags accounts like ours use.
"""
import collections, json, os, re, urllib.error, urllib.parse, urllib.request

G = "https://graph.facebook.com/v21.0/"
tok, me = os.environ["META_TOKEN"], os.environ["IG_USER_ID"]

def g(path, **q):
    q["access_token"] = tok
    try:
        return json.load(urllib.request.urlopen(G + path + "?" + urllib.parse.urlencode(q), timeout=60))
    except urllib.error.HTTPError as e:
        return {"error": json.loads(e.read())["error"].get("message", "")[:160]}

print("our account:", g(me, fields="username,followers_count,media_count"))
tags_all = collections.Counter()
for u in [x.strip().lstrip("@") for x in os.environ.get("USERS", "").split(",") if x.strip()]:
    r = g(me, fields=f"business_discovery.username({u}){{username,name,followers_count,media_count,"
                     "media.limit(50){caption,like_count,comments_count,media_product_type,timestamp}}")
    if "error" in r:
        print(f"\n== @{u}: NOT FOUND or not business/creator ({r['error'][:80]})"); continue
    b = r["business_discovery"]; media = b.get("media", {}).get("data", [])
    tags = collections.Counter(t.lower() for m in media for t in re.findall(r"#\w+", m.get("caption") or ""))
    ats = collections.Counter(t.lower() for m in media for t in re.findall(r"@[\w.]+", m.get("caption") or ""))
    tags_all.update(tags)
    eng = sorted(media, key=lambda m: -(m.get("like_count", 0) + 3 * m.get("comments_count", 0)))[:3]
    print(f"\n== @{b['username']} ({b.get('name')}) followers {b.get('followers_count')} posts {b.get('media_count')}")
    print("  hashtags:", " ".join(f"{t}({n})" for t, n in tags.most_common(25)))
    print("  mentions:", " ".join(f"{t}({n})" for t, n in ats.most_common(12)))
    for m in eng:
        print(f"  top: {m.get('media_product_type')} {m.get('like_count')} likes {m.get('timestamp','')[:10]} | {(m.get('caption') or '')[:90]!r}")
print("\n== hashtags across all:", " ".join(f"{t}({n})" for t, n in tags_all.most_common(60)))
