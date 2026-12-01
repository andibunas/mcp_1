#!/usr/bin/env python3
"""List the topics on a Squarespace forum listing page.

Usage:
    python3 list_topics.py <forum-url> [--pages N] [--since YYYY-MM-DD]

Each topic is an <li data-ips-hook="row">. Its first <a> holds the topic
URL, and the text of the <span> inside that <a> is the title.

By default only the first page is read. --pages follows the forum's
rel="next" link up to N pages. --since keeps only topics whose last activity
is on or after that date, and stops paging once a page has no topic that new.

Prints JSON:
    {
      "source_url": ..., "pages_fetched": N, "next_page": url-or-null,
      "topics": [{"url": ..., "title": ...}, ...]
    }
"""

import argparse
import datetime as dt
import os
import sys
from urllib.parse import urljoin

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forum_html import parse_html, load_html, FetchError, next_page_url, canonical_url, emit, fail  # noqa: E402


def parse_date(value):
    try:
        return dt.date.fromisoformat(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a YYYY-MM-DD date: {value}")


def last_activity(row):
    """Latest <time datetime> in the row (the last-post time), as a date."""
    latest = None
    for t in row.find_all("time", datetime=True):
        try:
            when = dt.datetime.fromisoformat(t.get("datetime").replace("Z", "+00:00")).date()
        except ValueError:
            continue
        if latest is None or when > latest:
            latest = when
    return latest


def parse_rows(root, base_url):
    rows = []
    for row in root.find_all("li", data__ips__hook="row"):
        link = row.find("a")
        if link is None or not link.get("href"):
            continue
        span = link.find("span")
        title = (span or link).text()
        rows.append({
            "url": urljoin(base_url or "", link.get("href")),
            "title": title,
            "_last_activity": last_activity(row),
        })
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url", help="Forum listing URL (or a local .html file for testing)")
    ap.add_argument("--pages", type=int, default=None, help="Maximum listing pages to read (default 1, or unlimited with --since)")
    ap.add_argument("--since", type=parse_date, default=None, help="Only topics active on or after this date (YYYY-MM-DD)")
    args = ap.parse_args()

    if args.pages is not None and args.pages < 1:
        fail("--pages must be 1 or more")
    max_pages = args.pages if args.pages is not None else (None if args.since else 1)
    hard_cap = 50  # safety limit when paging by date only

    topics, seen = [], set()
    url, pages = args.url, 0
    next_url = None
    warnings = []
    while url:
        try:
            html, fetched_url = load_html(url)
        except FetchError as exc:
            if pages == 0:
                fail(str(exc), blocked=exc.blocked)
            warnings.append(f"Stopped early: {exc}")
            next_url = url
            break
        root = parse_html(html)
        base = fetched_url or canonical_url(root) or url
        rows = parse_rows(root, base)
        pages += 1
        if pages == 1 and not rows:
            fail("No topic rows (li[data-ips-hook=row]) found on the page")

        page_has_recent = False
        for r in rows:
            recent = args.since is None or r["_last_activity"] is None or r["_last_activity"] >= args.since
            if not recent:
                continue
            page_has_recent = True
            if r["url"] in seen:
                continue
            seen.add(r["url"])
            topics.append({"url": r["url"], "title": r["title"]})

        next_url = next_page_url(root)
        if next_url:
            next_url = urljoin(base, next_url)
        if max_pages is not None and pages >= max_pages:
            break
        if args.since and not page_has_recent:
            break
        if pages >= hard_cap:
            break
        url = next_url

    emit({
        "source_url": args.url,
        "pages_fetched": pages,
        "next_page": next_url,
        "warnings": warnings,
        "topics": topics,
    })


if __name__ == "__main__":
    main()
