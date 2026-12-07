#!/usr/bin/env python3
"""抓 itch.io 的 devlog RSS，产出 data.json。运行在 GitHub Actions 上。"""
import json, sys, time, urllib.request
import xml.etree.ElementTree as ET

GAMES = {
    "eternum": ["https://caribdis.itch.io/eternum/devlog.rss"],
    "a-house-in-the-rift": ["https://zanithone.itch.io/a-house-in-the-rift/devlog.rss"],
    "freshwomen-s3": ["https://oppaiman.itch.io/freshwomen/devlog.rss"],
    "reclaiming-the-lost": ["https://passion-portal.itch.io/reclaiming-the-lost-game/devlog.rss"],
    "taffy-tales-redux": ["https://uberpie.itch.io/taffy-tales-redux-season-2/devlog.rss"],
    "monster-girl-tavern": ["https://twistedscarlett60.itch.io/monster-girl-tavern/devlog.rss"],
}
UA = {"User-Agent": "Mozilla/5.0 itch-watch"}


def fetch_rss(urls):
    last = None
    for url in urls:
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers=UA)
                root = ET.fromstring(urllib.request.urlopen(req, timeout=30).read())
                item = root.find("./channel/item")
                if item is None:
                    raise RuntimeError("no <item>")
                return {
                    "title": (item.findtext("title") or "").strip(),
                    "link": (item.findtext("link") or "").strip(),
                    "date": (item.findtext("pubDate") or "").strip(),
                    "guid": (item.findtext("guid") or item.findtext("link") or "").strip(),
                    "feed": url,
                }
            except Exception as e:
                last = "%s -> %s" % (url, e)
                if "429" in str(e) and attempt < 2:
                    time.sleep(15)      # itch 限流，等一会儿再来
                    continue
                break
        time.sleep(2)
    raise RuntimeError(last)


def main():
    out = {"fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    failed = 0
    for key, urls in GAMES.items():
        try:
            out[key] = fetch_rss(urls)
            print("ok", key, "|", out[key]["title"])
        except Exception as e:
            out[key] = {"error": str(e)}
            failed += 1
            print("ERR", key, e)
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    return 1 if failed == len(GAMES) else 0


if __name__ == "__main__":
    sys.exit(main())
