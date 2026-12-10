#!/usr/bin/env python3
"""Fetch the posts an X account wrote itself into _data/x_posts.json.

Kept: its own posts, including quote posts (a repost with added text).
Dropped: plain reposts and replies.

X's own timeline widget shows nothing to logged-out visitors, so the posts page
instead embeds each post on its own. This script collects the post list from the
public FxTwitter API (https://github.com/FxEmbed/FxEmbed), which needs no key.

On any error it leaves the existing data file untouched, so the site still builds
with the last good list.

Usage: python3 bin/fetch_x_posts.py [screen_name]
"""

import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from email.utils import parsedate_to_datetime
from pathlib import Path

SCREEN_NAME = sys.argv[1] if len(sys.argv) > 1 else "ZhongyangLi0124"
OUT = Path(__file__).resolve().parent.parent / "_data" / "x_posts.json"
API = "https://api.fxtwitter.com/2/profile/{}/statuses?count=50"
MAX_PAGES = 20


def get(url, tries=8):
    """The API sometimes answers 404 for a valid request, so retry with a short wait,
    alternating with the with-replies listing (a superset; replies are filtered out)."""
    for i in range(tries):
        u = url if i % 2 == 0 else url + "&with_replies=true"
        req = urllib.request.Request(u, headers={"User-Agent": "personal-homepage-x-posts"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except (urllib.error.URLError, TimeoutError, ValueError) as e:
            if i == tries - 1:
                raise
            print(f"fetch_x_posts: {e}, retrying", file=sys.stderr)
            time.sleep(2 * (i + 1))


def main():
    posts, seen, cursor = [], set(), None
    for page in range(MAX_PAGES):
        url = API.format(SCREEN_NAME)
        if cursor:
            url += "&cursor=" + urllib.parse.quote(cursor)
        try:
            data = get(url)
        except Exception:
            if page == 0:
                raise
            break  # keep the pages we already have
        results = data.get("results") or []
        if not results:
            break
        for t in results:
            if t["id"] in seen:
                continue
            seen.add(t["id"])
            author = t.get("author") or {}
            if t.get("reposted_by") or t.get("replying_to"):
                continue
            if author.get("screen_name", "").lower() != SCREEN_NAME.lower():
                continue
            date = parsedate_to_datetime(t["created_at"])
            posts.append(
                {
                    "id": t["id"],
                    "url": t.get("url") or f"https://x.com/{author.get('screen_name')}/status/{t['id']}",
                    "author_name": author.get("name", ""),
                    "author_handle": author.get("screen_name", ""),
                    "text": t.get("text", ""),
                    "date": date.strftime("%B %-d, %Y"),
                }
            )
        cursor = (data.get("cursor") or {}).get("bottom")
        if not cursor:
            break

    if not posts:
        sys.exit("fetch_x_posts: got no posts, keeping the existing file")
    OUT.write_text(json.dumps(posts, ensure_ascii=False, indent=2) + "\n")
    print(f"fetch_x_posts: wrote {len(posts)} posts to {OUT}")


if __name__ == "__main__":
    main()
