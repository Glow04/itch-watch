#!/usr/bin/env python3
"""抓 itch.io 的 devlog RSS，产出 data.json。运行在 GitHub Actions 上。
候选地址全失败时，会去 itch 搜索页找真实页面，结果写进 _debug。
"""
import json, re, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

GAMES = {
    "eternum": ["https://caribdis.itch.io/eternum/devlog.rss"],
    "a-house-in-the-rift": ["https://zanithone.itch.io/a-house-in-the-rift/devlog.rss"],
    "freshwomen-s3": [
        "https://oppaiman.itch.io/freshwomen/devlog.rss",
        "https://oppaiman.itch.io/freshwomen-season-3/devlog.rss",
    ],
    "reclaiming-the-lost": [
        "https://passions-portal.itch.io/reclaiming-the-lost/devlog.rss",
        "https://passionsportal.itch.io/reclaiming-the-lost/devlog.rss",
    ],
    "taffy-tales-redux": [
        "https://uberpie.itch.io/taffy-tales/devlog.rss",
        "https://thedarkpassenger.itch.io/taffy-tales/devlog.rss",
    ],
    "monster-girl-tavern": [
        "https://twistedscarlett.itch.io/monster-girl-tavern/devlog.rss",
        "https://twistedscarlett60.itch.io/monster-girl-tavern/devlog.rss",
    ],
}
SEARCH_FOR = {
    "freshwomen-s3": "freshwomen",
    "reclaiming-the-lost": "reclaiming the lost",
    "taffy-tales-redux": "taffy tales",
    "monster-girl-tavern": "monster girl tavern",
}
UA = {"User-Agent": "Mozilla/5.0 itch-watch"}
SKIP_HOSTS = {"static", "img", "itch", "www", "cdn", "assets", "cloudflare"}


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


def search_slugs(q):
    try:
        html = get("https://itch.io/search?q=" + urllib.parse.quote(q)).decode("utf-8", "replace")
    except Exception as e:
        return ["search failed: %s" % e]
    pairs = re.findall(r"https://([a-z0-9-]+)\.itch\.io/([a-z0-9][a-z0-9-]+)", html)
    seen, out = set(), []
    for user, slug in pairs:
        if user in SKIP_HOSTS:
            continue
        k = "%s/%s" % (user, slug)
        if k not in seen:
            seen.add(k)
            out.append(k)
    return out[:15]


def main():
    out = {"fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    debug = {}
    failed = 0
    for key, urls in GAMES.items():
        try:
            out[key] = fetch_rss(urls)
            print("ok", key, "|", out[key]["title"])
        except Exception as e:
            out[key] = {"error": str(e)}
            failed += 1
            print("ERR", key, e)
            if key in SEARCH_FOR:
                debug[key] = search_slugs(SEARCH_FOR[key])
    if debug:
        out["_debug"] = debug
    out["_probe"] = {}
    for u in ("https://passions-portal.itch.io/", "https://passionsportal.itch.io/", "https://uberpie.itch.io/"):
        try:
            html = get(u).decode("utf-8", "replace")
            t = re.search(r"<title>(.*?)</title>", html, re.S)
            links = sorted(set(re.findall(r"https://([a-z0-9-]+)\.itch\.io/([a-z0-9][a-z0-9-]+)", html)))
            out["_probe"][u] = {"title": (t.group(1).strip()[:60] if t else ""),
                                "games": ["%s/%s" % (a, b) for a, b in links][:12]}
        except Exception as e:
            out["_probe"][u] = {"error": str(e)}
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    return 1 if failed == len(GAMES) else 0


if __name__ == "__main__":
    sys.exit(main())
