#!/usr/bin/env python3
"""Sends a WhatsApp message (via CallMeBot) when a new free game appears."""
import json, os, urllib.parse, urllib.request

PAGE = "https://pathum686.github.io/free-games/"

def new_games(old, new):
    seen = {(g["title"], g["url"]) for g in old if not g["soon"]}
    return [g for g in new if not g["soon"] and (g["title"], g["url"]) not in seen]

def send(text):
    query = urllib.parse.urlencode({"phone": os.environ["WA_PHONE"], "apikey": os.environ["WA_APIKEY"], "text": text})
    with urllib.request.urlopen("https://api.callmebot.com/whatsapp.php?" + query, timeout=60) as r:
        print("CallMeBot status", r.status)

def main():
    if not os.environ.get("WA_PHONE") or not os.environ.get("WA_APIKEY"):
        return print("WhatsApp secrets not set")
    try:
        if os.environ.get("TEST") == "true":
            send("Free Games bot test OK\n" + PAGE)
        with urllib.request.urlopen(PAGE + "games.json", timeout=30) as r:
            data = json.load(r)
        # A source that failed last time would make all its games look new.
        old = None if data["errors"] else data["games"]
        with open("site/games.json") as f:
            games = [] if old is None else new_games(old, json.load(f)["games"])
        if games:
            lines = [f"{g['title']} ({g['store']})\n{g['url']}" for g in games[:5]]
            more = f"\n\n+{len(games) - 5} more: {PAGE}" if len(games) > 5 else ""
            send("New free games\n\n" + "\n\n".join(lines) + more)
        print(len(games), "new games")
    except Exception as e:
        # Never block the site update; the error text is not printed because logs are public.
        print("Notify failed:", type(e).__name__)

if __name__ == "__main__":
    main()
