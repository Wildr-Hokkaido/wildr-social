# Hashtags, places and tags for Wildr (Miller reads this before every caption)

Updated 26 Dec 2026. Instagram now ranks posts mostly on the words in the caption and on how
people react, not on hashtags. Few precise hashtags beat many generic ones, and Instagram has
moved toward a cap of 5 per post. So:

## Instagram: exactly 5 hashtags, last line of the caption
1. **One big** (reach, lots of competition): `#japow` · `#hokkaido` · `#powderskiing` · `#backcountryskiing` · `#skitouring`
2. **Two mid** (people looking for exactly this): `#hokkaidopowder` · `#japanpowder` · `#furano` · `#asahidake` · `#skijapan` · `#hokkaidoskiing` · `#treeskiing` · `#onsen`
3. **One local** (small, we can rank top): `#kamifurano` · `#tokachidake` · `#daisetsuzan` · `#furanoski` · `#asahikawa` · `#biei` · `#kurodake`
   Japanese, for Japanese skiers: `#上富良野` · `#十勝岳` · `#旭岳` · `#北海道パウダー` · `#バックカントリー`
4. **Brand**: `#wildrjapan` on every post, so all our content sits in one place.

Pick the local tag from where the photo or clip was taken. Never use a tag that does not match the content.

## Facebook: 2 hashtags at most (`#japow #wildrjapan`), or none.

## Words in the caption (this is what Instagram search reads)
- First line: what it is, in plain words, with a place name ("Tree skiing in Kamifurano after a storm night").
- Use the place and the activity words people search for: Hokkaido, Furano, backcountry skiing, ski touring, powder, guided.
- Last line before the hashtags: `Kamifurano, Hokkaido` (or the real place), as a text location.

## Location tag (`location_id` in post.json)
The API only takes a Facebook Page ID that has a location, and Meta's place search is closed to our
app. When PE moves the WILDR page address from Singapore to Kamifurano, set `DEFAULT_LOCATION_ID`
to the WILDR page id in publish.yml and every post gets the WILDR place tag.

## Tagging accounts (`user_tags`, `collaborators` in post.json)
- `user_tags`: only public accounts, and only handles we have checked (run the `Instagram research`
  workflow, or open instagram.com/<handle>). Never guess a handle.
- Guests: tag or invite as collaborator ONLY when the guest has said yes in writing. A collaborator
  post shows on both profiles and reaches their followers too; it is the fastest way to grow.
- Ski areas and brands: tag when they are clearly in the photo (the lift, the skis, the jacket).
  Checked handles go in the list below.

### Checked handles
- `pettererik`: PE's personal profile (4.4K followers). `scripts/publish.py` tags it on EVERY Instagram post
  automatically (PE 30 Dec 2026), so do not add it to post.json.
- `sgnskis`: SGN skis (14K followers), our rental and ambassador skis (PE 30 Dec 2026: build followers
  through SGN). Tag ONLY when SGN skis are clearly visible in the post: the SGN logo or the ski graphics
  can be read in the photo or the reel. Look at the frames before you tag. A skier far away on a slope
  does not count. Example that qualifies: clips/tnvn-2812/p50.jpg (Furano 27 Dec, two SGN pairs).

Checked in Chrome 30 Dec 2026. If Instagram refuses a tag, publish.py posts without tags instead of failing.
