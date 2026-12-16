#!/usr/bin/env python3
"""Fetch the posts an X account wrote itself into _data/x_posts.json.

Kept: its own posts, including quote posts (a repost with added text).
Dropped: plain reposts and replies (each new post is looked up once to make sure
it is not a reply, since the profile listing does not always say so).

X's own timeline widget shows nothing to logged-out visitors, so the posts page
instead embeds each post on its own. This script collects the post list from the
public FxTwitter API (https://github.com/FxEmbed/FxEmbed), which needs no key.

The result is always merged with the list already in the repo, so a bad or
partial fetch never removes posts from the page. The workflow
.github/workflows/x-posts.yml runs this every 30 minutes and commits the file
when it changes; a deleted post has to be removed from the file by hand.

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
HEADERS = {"User-Agent": "personal-homepage-x-posts"}


def get_json(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def get_page(url, tries=10):
    """The API often answers 404/500 for a valid request, so retry with a short wait.
    Alternate between the with-replies listing (which has been the more reliable one;
    replies are filtered out later) and the plain listing."""
    for i in range(tries):
        u = url + ("&with_replies=true" if i % 2 == 0 else "")
        try:
            return get_json(u)
        except (urllib.error.URLError, TimeoutError, ValueError) as e:
            if i == tries - 1:
                raise
            print(f"fetch_x_posts: {e}, retrying", file=sys.stderr)
            time.sleep(min(3 * (i + 1), 15))


def fetch():
    """Return (posts, complete). complete is False if a page failed partway."""
    posts, seen, cursor = [], set(), None
    for page in range(MAX_PAGES):
        url = API.format(SCREEN_NAME)
        if cursor:
            url += "&cursor=" + urllib.parse.quote(cursor)
        try:
            data = get_page(url)
        except Exception as e:
            print(f"fetch_x_posts: page {page + 1} failed: {e}", file=sys.stderr)
            return posts, False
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
    return posts, True


def previous():
    """The list already in the repo."""
    try:
        return json.loads(OUT.read_text())
    except Exception:
        return []


STATUS = "https://api.fxtwitter.com/2/status/{}"


def is_reply(post_id, tries=6):
    """True/False from the single-post lookup, which (unlike the profile listing)
    reliably says whether a post is a reply. None if the lookup keeps failing."""
    for i in range(tries):
        try:
            status = get_json(STATUS.format(post_id)).get("status") or {}
            return bool(status.get("replying_to"))
        except (urllib.error.URLError, TimeoutError, ValueError):
            time.sleep(min(3 * (i + 1), 15))
    return None


def main():
    posts, complete = fetch()
    prev = previous()
    print(f"fetch_x_posts: fetched {len(posts)} posts ({'full' if complete else 'partial'}), repo has {len(prev)}")
    # Never let a failed or short fetch shrink the page: add back what we already had.
    have = {p["id"] for p in posts}
    posts += [p for p in prev if p["id"] not in have]

    # Keep only top-level posts. Posts checked on an earlier run are remembered.
    checked = {p["id"] for p in prev if p.get("checked")}
    kept = []
    for p in posts:
        if p["id"] in checked:
            kept.append({**p, "checked": True})
            continue
        reply = is_reply(p["id"])
        if reply is None:
            print(f"fetch_x_posts: could not check {p['id']}, leaving it out this time", file=sys.stderr)
        elif reply:
            print(f"fetch_x_posts: {p['id']} is a reply, leaving it out", file=sys.stderr)
        else:
            kept.append({**p, "checked": True})
    posts = kept

    if not posts:
        print("fetch_x_posts: got no posts, keeping the existing file")
        return
    posts.sort(key=lambda p: int(p["id"]), reverse=True)  # post ids grow with time
    new = [p["id"] for p in posts if p["id"] not in {q["id"] for q in prev}]
    OUT.write_text(json.dumps(posts, ensure_ascii=False, indent=2) + "\n")
    print(f"fetch_x_posts: wrote {len(posts)} posts to {OUT}, new: {new or 'none'}")


if __name__ == "__main__":
    main()
