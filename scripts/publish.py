#!/usr/bin/env python3
"""Publish the next queued post to Instagram + Facebook via the Meta Graph API.

Reads the lowest-numbered folder in queue/, publishes it, then moves it to
posted/ (the workflow commits the move). Images are served to Meta as raw
GitHub URLs, so the repo must be public.

Required env vars:
    META_TOKEN    long-lived Page access token
    IG_USER_ID    Instagram Business account id
    FB_PAGE_ID    Facebook Page id
    GITHUB_REPOSITORY, GITHUB_SHA   (set automatically by Actions)

Optional:
    DRY_RUN=1     validate and print, publish nothing

post.json format:
    {
      "caption": "text with \n\n line breaks and #hashtags",
      "images": ["assets/LM_06584.jpg", "assets/DSCF3430.jpg"],
      "platforms": ["instagram", "facebook"],
      "location_id": "123",            optional, a Facebook Page with a location (IG feed/reels)
      "user_tags": ["someaccount"],    optional, public IG usernames (feed image/reel, stories)
      "collaborators": ["guestname"],  optional, up to 3 IG usernames who must accept (feed/reels)
      "cover": "assets/x.jpg",         optional reel cover; or "thumb_offset": 1500 (ms)
    }
"""
import json
import os
import pathlib
import shutil
import sys
import time
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
GRAPH = "https://graph.facebook.com/v21.0"


def api(path: str, params: dict) -> dict:
    data = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(f"{GRAPH}/{path}", data=data)
    try:
        body = urllib.request.urlopen(req, timeout=120).read()
    except urllib.error.HTTPError as e:
        sys.exit(f"Graph API error on /{path}: {e.read().decode()[:800]}")
    return json.loads(body)


def wait_ready(container_id: str, token: str, attempts: int = 20):
    """Poll a media container until Meta has finished processing it."""
    for _ in range(attempts):
        url = f"{GRAPH}/{container_id}?fields=status_code&access_token={urllib.parse.quote(token)}"
        status = json.loads(urllib.request.urlopen(url, timeout=60).read())
        code = status.get("status_code")
        if code == "FINISHED":
            return
        if code == "ERROR":
            sys.exit(f"Container {container_id} failed processing")
        time.sleep(3)
    sys.exit(f"Container {container_id} never finished processing")


# Errors Meta returns on media_publish when the container is not ready yet or the
# lookup briefly fails ("Media Not Found" 24/2207006, "not ready" 9007/2207027).
RETRYABLE_PUBLISH = {(24, 2207006), (9007, 2207027)}


def publish_container(ig_id: str, container: str, token: str, attempts: int = 5) -> dict:
    """Call media_publish, retrying transient 'media not found / not ready' errors."""
    for attempt in range(1, attempts + 1):
        data = urllib.parse.urlencode({"creation_id": container, "access_token": token}).encode()
        req = urllib.request.Request(f"{GRAPH}/{ig_id}/media_publish", data=data)
        try:
            return json.loads(urllib.request.urlopen(req, timeout=120).read())
        except urllib.error.HTTPError as e:
            body = e.read().decode()
            try:
                err = json.loads(body).get("error", {})
            except ValueError:
                err = {}
            key = (err.get("code"), err.get("error_subcode"))
            if attempt < attempts and (key in RETRYABLE_PUBLISH or err.get("is_transient")):
                print(f"media_publish attempt {attempt} failed ({key}); retrying in 15s")
                time.sleep(15)
                continue
            sys.exit(f"Graph API error on /{ig_id}/media_publish: {body[:800]}")


def rupload(upload_url: str, token: str, file_url: str):
    """Tell Meta's resumable-upload endpoint to pull the video from a URL."""
    req = urllib.request.Request(
        upload_url,
        method="POST",
        data=b"",
        headers={"Authorization": f"OAuth {token}", "file_url": file_url},
    )
    try:
        body = urllib.request.urlopen(req, timeout=300).read()
    except urllib.error.HTTPError as e:
        sys.exit(f"rupload error: {e.read().decode()[:800]}")
    result = json.loads(body)
    if not result.get("success"):
        sys.exit(f"rupload did not succeed: {result}")


def hosted_video_publish(page_id, token, edge, video_url, extra_finish_params):
    """Shared start->upload->finish flow for /video_reels and /video_stories."""
    start = api(f"{page_id}/{edge}", {"upload_phase": "start", "access_token": token})
    video_id, upload_url = start["video_id"], start["upload_url"]
    rupload(upload_url, token, video_url)
    for attempt in range(12):
        try:
            api(
                f"{page_id}/{edge}",
                {
                    "upload_phase": "finish",
                    "video_id": video_id,
                    "access_token": token,
                    **extra_finish_params,
                },
            )
            return video_id
        except SystemExit:
            if attempt == 11:
                raise
            time.sleep(10)  # video still ingesting; retry finish


def publish_facebook_reel(page_id, token, caption, video_url):
    video_id = hosted_video_publish(
        page_id, token, "video_reels", video_url,
        {"video_state": "PUBLISHED", "description": caption},
    )
    print(f"Facebook: published reel {video_id}")
    return video_id


def publish_facebook_story(page_id, token, media_url, is_video):
    if is_video:
        video_id = hosted_video_publish(page_id, token, "video_stories", media_url, {})
        print(f"Facebook: published video story {video_id}")
        return video_id
    photo = api(
        f"{page_id}/photos",
        {"url": media_url, "published": "false", "access_token": token},
    )["id"]
    result = api(f"{page_id}/photo_stories", {"photo_id": photo, "access_token": token})
    story_id = result.get("post_id") or result.get("id", "ok")
    print(f"Facebook: published photo story {story_id}")
    return story_id


ALWAYS_TAG = ["pettererik"]  # PE 30 Dec 2026: tag PE's personal profile on every Instagram post


def with_tag_fallback(call, extra):
    """Publish with tags; if Instagram refuses them (a handle that blocks tagging), publish without."""
    try:
        return call(extra)
    except Exception as e:
        if not any(k in extra for k in ("user_tags", "_child_tags")):
            raise
        print(f"Instagram refused the tags ({e}); publishing without them")
        return call({k: v for k, v in extra.items() if k not in ("user_tags", "_child_tags")})


def ig_extras(post, kind, raw_url):
    """Optional Instagram fields from post.json. kind: image | reel | story | carousel."""
    out = {}
    loc = post.get("location_id") or os.environ.get("DEFAULT_LOCATION_ID")
    if loc and kind != "story":
        out["location_id"] = loc
    tags = list(dict.fromkeys(u.lstrip("@") for u in (post.get("user_tags") or []) + ALWAYS_TAG))
    pos = lambda i: {"x": round((i + 1) / (len(tags) + 1), 2), "y": 0.85}
    if kind == "carousel":  # the carousel container takes no tags; they go on the first photo
        out["_child_tags"] = json.dumps([{"username": u, **pos(i)} for i, u in enumerate(tags)])
    elif tags:
        out["user_tags"] = json.dumps([{"username": u, **(pos(i) if kind == "image" else {})} for i, u in enumerate(tags)])
    if post.get("collaborators") and kind != "story":
        out["collaborators"] = json.dumps([u.lstrip("@") for u in post["collaborators"][:3]])
    if kind == "reel":
        if post.get("cover"):
            out["cover_url"] = raw_url(post["cover"])
        elif post.get("thumb_offset"):
            out["thumb_offset"] = str(post["thumb_offset"])
    return out


def publish_instagram_story(ig_id, token, media_url, is_video, extra=None):
    params = {"media_type": "STORIES", "access_token": token, **(extra or {})}
    params["video_url" if is_video else "image_url"] = media_url
    container = api(f"{ig_id}/media", params)["id"]
    wait_ready(container, token, attempts=60)
    result = publish_container(ig_id, container, token)
    print(f"Instagram: published story {result['id']}")
    return result["id"]


def publish_instagram_reel(ig_id, token, caption, video_url, extra=None):
    container = api(
        f"{ig_id}/media",
        {
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption,
            "share_to_feed": "true",
            "access_token": token,
            **(extra or {}),
        },
    )["id"]
    wait_ready(container, token, attempts=60)  # video processing takes a while
    result = publish_container(ig_id, container, token)
    print(f"Instagram: published reel {result['id']}")
    return result["id"]


def publish_instagram(ig_id, token, caption, image_urls, extra=None):
    if len(image_urls) == 1:
        container = api(
            f"{ig_id}/media",
            {"image_url": image_urls[0], "caption": caption, "access_token": token, **(extra or {})},
        )["id"]
    else:
        children = []
        extra = dict(extra or {})
        child_tags = extra.pop("_child_tags", None)
        for i, url in enumerate(image_urls):
            child = api(
                f"{ig_id}/media",
                {"image_url": url, "is_carousel_item": "true", "access_token": token,
                 **({"user_tags": child_tags} if child_tags and i == 0 else {})},
            )["id"]
            children.append(child)
        for child in children:
            wait_ready(child, token)
        container = api(
            f"{ig_id}/media",
            {
                "media_type": "CAROUSEL",
                "children": ",".join(children),
                "caption": caption,
                "access_token": token,
                **(extra or {}),
            },
        )["id"]
    wait_ready(container, token)
    result = publish_container(ig_id, container, token)
    print(f"Instagram: published media {result['id']}")
    return result["id"]


def publish_facebook(page_id, token, caption, image_urls):
    media = []
    for url in image_urls:
        photo = api(
            f"{page_id}/photos",
            {"url": url, "published": "false", "access_token": token},
        )["id"]
        media.append(photo)
    params = {"message": caption, "access_token": token}
    for i, photo_id in enumerate(media):
        params[f"attached_media[{i}]"] = json.dumps({"media_fbid": photo_id})
    result = api(f"{page_id}/feed", params)
    print(f"Facebook: published post {result['id']}")
    return result["id"]


SHARE_TEXT = {
    "no": "📣 Ny Wildr-post er ute nå. Del den i storyen din (trykk på papirflyet, så «Legg til i story»), så når den flere enn de 28 som følger oss.",
    "en": "📣 A new Wildr post is live. Please share it to your story (tap the paper plane, then \"Add to story\") so it reaches more than our followers.",
}


def notify_team(results, token):
    """Ask the team to share each new feed post (PE, 30 Dec 2026). Bot tokens and chat ids are secrets."""
    links = []
    if results.get("instagram"):
        try:
            r = json.loads(urllib.request.urlopen(f"{GRAPH}/{results['instagram']}?fields=permalink&access_token={urllib.parse.quote(token)}", timeout=30).read())
            links.append("Instagram: " + r["permalink"])
        except Exception as e:
            print(f"permalink failed: {e}")
    if results.get("facebook"):
        page, _, post_id = results["facebook"].partition("_")
        links.append(f"Facebook: https://www.facebook.com/{page}/posts/{post_id}")
    if not links:
        return
    for bot, lang in (("TG_CREW", "no"), ("TG_TEAM", "en")):
        tok, chats = os.environ.get(bot + "_TOKEN"), os.environ.get(bot + "_CHATS", "").split()
        for chat in chats if tok else []:
            data = urllib.parse.urlencode({"chat_id": chat, "text": SHARE_TEXT[lang] + "\n\n" + "\n".join(links)}).encode()
            try:
                urllib.request.urlopen(f"https://api.telegram.org/bot{tok}/sendMessage", data=data, timeout=30)
            except Exception as e:  # a failed nudge must never fail the publish run
                print(f"telegram {bot} failed: {e}")
        print(f"share nudge: {bot} -> {len(chats) if tok else 0} chats")


def main():
    dry = os.environ.get("DRY_RUN") == "1"
    queue_dir = os.environ.get("QUEUE_DIR", "queue")
    queue = sorted(p for p in (ROOT / queue_dir).iterdir() if p.is_dir())
    if not queue:
        print(f"{queue_dir}/ empty — nothing to publish. Refill it!")
        return
    post_dir = queue[0]
    post = json.loads((post_dir / "post.json").read_text())
    caption = post["caption"].strip()
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    sha = os.environ.get("GITHUB_SHA", "main")

    def raw_url(rel):
        return f"https://raw.githubusercontent.com/{repo}/{sha}/{urllib.parse.quote(rel)}"

    video = post.get("video")
    fmt = post.get("format", "feed")  # "feed" | "story"
    media_rels = [video] if video else post["images"]
    for rel in media_rels:
        if not (ROOT / rel).exists():
            sys.exit(f"Missing media file: {rel}")
    media_urls = [raw_url(rel) for rel in media_rels]

    kind = "video" if video else f"{len(media_urls)} image(s)"
    print(f"Publishing {post_dir.name} [{fmt}]: {kind}")
    if dry:
        print("[dry-run] caption:\n" + caption)
        print("[dry-run] urls:\n" + "\n".join(media_urls))
        kind = "story" if fmt == "story" else "reel" if video else "image" if len(media_urls) == 1 else "carousel"
        print("[dry-run] instagram extras:", ig_extras(post, kind, raw_url))
        return

    token = os.environ["META_TOKEN"]
    ig_id, page_id = os.environ.get("IG_USER_ID", ""), os.environ["FB_PAGE_ID"]
    results = {}
    platforms = post.get("platforms", ["instagram", "facebook"])
    if "instagram" in platforms and (not ig_id or ig_id == "PENDING"):
        print("IG_USER_ID not configured yet — skipping Instagram for this post")
        platforms = [p for p in platforms if p != "instagram"]
    if fmt == "story":
        # Stories take one media item; caption text is not shown on stories.
        if "instagram" in platforms:
            results["instagram"] = with_tag_fallback(lambda ex: publish_instagram_story(
                ig_id, token, media_urls[0], bool(video), ex), ig_extras(post, "story", raw_url))
        if "facebook" in platforms:
            results["facebook"] = publish_facebook_story(
                page_id, token, media_urls[0], bool(video)
            )
    else:
        if "instagram" in platforms:
            if video:
                results["instagram"] = with_tag_fallback(lambda ex: publish_instagram_reel(
                    ig_id, token, caption, media_urls[0], ex), ig_extras(post, "reel", raw_url))
            else:
                kind = "image" if len(media_urls) == 1 else "carousel"
                results["instagram"] = with_tag_fallback(lambda ex: publish_instagram(
                    ig_id, token, caption, media_urls, ex), ig_extras(post, kind, raw_url))
        if "facebook" in platforms:
            if video:
                results["facebook"] = publish_facebook_reel(page_id, token, caption, media_urls[0])
            else:
                results["facebook"] = publish_facebook(page_id, token, caption, media_urls)

    if fmt != "story":
        notify_team(results, token)
    post["published"] = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **results}
    (post_dir / "post.json").write_text(json.dumps(post, indent=2, ensure_ascii=False))
    dest = ROOT / "posted" / post_dir.name
    shutil.move(str(post_dir), str(dest))
    print(f"Moved {post_dir.name} -> posted/")


if __name__ == "__main__":
    main()
