#!/usr/bin/env python3
"""Writes site/games.json with free games that are live now or coming soon."""
import html, json, os, urllib.parse, urllib.request
from datetime import datetime, timezone

EPIC = "https://store-site-backend-static-ipv4.ak.epicgames.com/freeGamesPromotions?locale=en-US&country=LK&allowCountries=LK"
GAMERPOWER = "https://www.gamerpower.com/api/giveaways?type=game"

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "free-games-page/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def first_free(groups):
    for group in groups or []:
        for offer in group.get("promotionalOffers", []):
            if offer.get("discountSetting", {}).get("discountPercentage") == 0:
                return offer

def epic(data):
    for g in data["data"]["Catalog"]["searchStore"]["elements"]:
        promo = g.get("promotions") or {}
        now = first_free(promo.get("promotionalOffers"))
        soon = first_free(promo.get("upcomingPromotionalOffers"))
        if now and g["price"]["totalPrice"]["discountPrice"] != 0:
            now = None
        offer = now or soon
        if not offer:
            continue
        maps = (g.get("catalogNs") or {}).get("mappings") or g.get("offerMappings") or []
        slug = (maps[0]["pageSlug"] if maps else g.get("productSlug") or "").split("/")[0]
        if slug == "[]":
            slug = ""
        images = g.get("keyImages") or [{}]
        image = next((i for i in images if i.get("type") == "OfferImageWide"), images[0])
        yield {
            "title": g["title"], "store": "Epic Games", "soon": not now,
            "image": image.get("url", ""), "start": offer.get("startDate"), "end": offer.get("endDate"),
            "url": f"https://store.epicgames.com/en-US/p/{slug}" if slug else "https://store.epicgames.com/en-US/free-games",
        }

def gamerpower(data):
    # Epic comes from Epic itself, so skip it here.
    for g in data if isinstance(data, list) else []:
        platforms = g.get("platforms", "")
        if "Epic Games" in platforms:
            continue
        end = g.get("end_date", "")
        yield {
            "title": g["title"], "soon": False, "image": g.get("image", ""), "start": None,
            "store": next((s for s in ("Steam", "GOG", "Itch.io", "Android", "iOS") if s in platforms), "Other"),
            "end": end.replace(" ", "T") + "Z" if end[:1].isdigit() else None,
            "url": g["open_giveaway_url"],
        }

PAGE = "https://pathum686.github.io/free-games/"

def live():
    key = os.environ.get("YT_API_KEY")
    if not key:
        return
    old = None
    try:
        old = get(PAGE + "live.json")
        # One search costs 100 of the 10,000 daily quota units, so reuse it for 30 minutes.
        if (datetime.now(timezone.utc) - datetime.fromisoformat(old["updated"])).total_seconds() < 1800:
            data = old
        else:
            raise ValueError("stale")
    except Exception:
        try:
            query = urllib.parse.urlencode({"part": "snippet", "type": "video", "eventType": "live",
                "videoCategoryId": "20", "videoEmbeddable": "true", "order": "viewCount", "maxResults": 8, "key": key})
            items = get("https://www.googleapis.com/youtube/v3/search?" + query)["items"]
            data = {"updated": datetime.now(timezone.utc).isoformat(), "videos": [{
                "id": i["id"]["videoId"], "title": html.unescape(i["snippet"]["title"]),
                "channel": html.unescape(i["snippet"]["channelTitle"]),
                "image": i["snippet"]["thumbnails"]["medium"]["url"]} for i in items]}
        except Exception as e:
            print("YouTube failed:", type(e).__name__)
            data = old
    if data:
        with open("site/live.json", "w") as f:
            json.dump(data, f)

def main():
    games, errors = [], []
    for name, url, parse in (("Epic", EPIC, epic), ("GamerPower", GAMERPOWER, gamerpower)):
        try:
            games += list(parse(get(url)))
        except Exception as e:
            errors.append(name)
            print(f"{name} failed: {e!r}")
    if len(errors) == 2:
        raise SystemExit("Both sources failed; keeping the previous page.")
    with open("site/games.json", "w") as f:
        json.dump({"updated": datetime.now(timezone.utc).isoformat(), "errors": errors, "games": games}, f)
    print(len(games), "games")
    live()

if __name__ == "__main__":
    main()
