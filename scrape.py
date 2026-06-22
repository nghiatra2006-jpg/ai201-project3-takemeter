"""
Scrape r/nba posts using PRAW (Reddit's official Python API).
Setup: pip install praw
Credentials: create a free Reddit app at https://www.reddit.com/prefs/apps
  - Type: script
  - Redirect URI: http://localhost:8080

Usage:
  REDDIT_CLIENT_ID=xxx REDDIT_CLIENT_SECRET=xxx python scrape.py
  OR edit the CLIENT_ID / CLIENT_SECRET constants below.
"""

import csv
import os
import time
import praw

CLIENT_ID = os.environ.get("REDDIT_CLIENT_ID", "YOUR_CLIENT_ID")
CLIENT_SECRET = os.environ.get("REDDIT_CLIENT_SECRET", "YOUR_CLIENT_SECRET")
USER_AGENT = "takemeter-scraper/1.0 by takemeter_bot"

VALID_POST_TYPES = {"self"}  # text posts only (no link posts)


def make_reddit() -> praw.Reddit:
    return praw.Reddit(
        client_id=CLIENT_ID,
        client_secret=CLIENT_SECRET,
        user_agent=USER_AGENT,
    )


def post_to_row(post) -> dict | None:
    title = post.title.strip()
    body = (post.selftext or "").strip()
    if body in ("[removed]", "[deleted]"):
        body = ""
    text = f"{title} {body}".strip() if body else title
    if len(text) < 30:
        return None
    return {"id": post.id, "title": title, "selftext": body, "text": text, "label": "", "prelabeled": "0", "notes": ""}


def collect(reddit: praw.Reddit) -> list[dict]:
    seen = set()
    rows = []
    sub = reddit.subreddit("nba")

    def add(gen, max_posts=100):
        count = 0
        for post in gen:
            if count >= max_posts:
                break
            row = post_to_row(post)
            if row and post.id not in seen:
                seen.add(post.id)
                rows.append(row)
                count += 1

    print("top/month (analysis-heavy)...")
    add(sub.top(time_filter="month", limit=100))

    print("controversial/week (hot_take-heavy)...")
    add(sub.controversial(time_filter="week", limit=100))

    print("new (reaction-heavy)...")
    add(sub.new(limit=100))

    print("search: unpopular opinion (hot_take)...")
    add(sub.search("unpopular opinion", sort="relevance", limit=75))

    print("search: film room (analysis)...")
    add(sub.search("film room breakdown", sort="relevance", limit=75))

    print("search: game thread (reaction)...")
    add(sub.search("game thread", sort="new", limit=75))

    print(f"Total collected: {len(rows)}")
    return rows[:260]


def main():
    if CLIENT_ID == "YOUR_CLIENT_ID":
        raise SystemExit(
            "Set REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET env vars.\n"
            "Create a free Reddit app at: https://www.reddit.com/prefs/apps"
        )
    reddit = make_reddit()
    rows = collect(reddit)

    out = "rnba_raw.csv"
    fieldnames = ["id", "title", "selftext", "text", "label", "prelabeled", "notes"]
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Saved {len(rows)} posts to {out}")
    print("Next: GROQ_API_KEY=your_key python prelabel.py")


if __name__ == "__main__":
    main()
