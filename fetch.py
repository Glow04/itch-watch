#!/usr/bin/env python3
"""抓 itch.io 的 devlog RSS，产出 data.json。运行在 GitHub Actions 上。"""
import json, re, sys, time, urllib.request
import xml.etree.ElementTree as ET

GAMES = {
    "desert-stalker": [
        "https://zetands.itch.io/desert-stalker/devlog.rss",
        "https://zetan.itch.io/desert-stalker/devlog.rss",
        "https://zetands.itch.io/desert-stalker-016/devlog.rss",
    ],
    "eternum": [
        "https://caribdis.itch.io/eternum/devlog.rss",
    ],
    "a-house-in-the-rift": [
        "https://zanithone.itch.io/a-house-in-the-rift/devlog.rss",
    ],
}
UA = {"User-Agent": "Mozilla/5.0 itch-watch"}


def get(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=timeout).read()


def fetch_rss(urls):
    last = None
    for url in urls:
        try:
            root = ET.fromstring(get(url))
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
    raise RuntimeError(last)


def probe_authors(pages):
    """抓作者页，列出可见的游戏 slug，用于排查 404。"""
    out = {}
    for p in pages:
        try:
            html = get(p).decode("utf-8", "replace")
            slugs = sorted(set(re.findall(r'href="(/[a-z0-9][a-z0-9-]{2,}/[a-z0-9-]+)"', html)))
            hits = [x for x in slugs if "desert" in x.lower() or "stalker" in x.lower()]
            out[p] = {"status": "ok", "hits": hits[:20], "n_links": len(slugs)}
        except Exception as e:
            out[p] = {"status": "err", "error": str(e)}
    return out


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
    if out.get("desert-stalker", {}).get("error"):
        out["_debug"] = probe_authors(["https://itch.io/search?q=desert+stalker",
                                       "https://itch.io/search?q=desertstalker"])
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    return 1 if failed == len(GAMES) else 0


if __name__ == "__main__":
    sys.exit(main())
