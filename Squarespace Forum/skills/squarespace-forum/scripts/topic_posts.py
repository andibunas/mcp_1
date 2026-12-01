#!/usr/bin/env python3
"""Pull the conversation out of one Squarespace forum topic.

Usage:
    python3 topic_posts.py <topic-url> [--pages N]

Each post is an <article data-ips-hook="postWrapper">. Inside it:
  - author name and profile link: the a.ipsUsername under h3[data-ips-hook=postUsername]
  - date/time: the <time datetime> in .ipsEntry__date (falls back to the first <time>)
  - content: div[data-ips-hook="postContent"]

By default only the first page of the topic is read. --pages follows the
topic's rel="next" link up to N pages (use 0 for all pages).

Prints JSON:
    {
      "url": ..., "title": ..., "pages_fetched": N, "next_page": url-or-null,
      "posts": [{"id", "author": {"name", "profile_url"}, "datetime", "content"}, ...]
    }
"""

import argparse
import os
import re
import sys
from urllib.parse import urljoin

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forum_html import (  # noqa: E402
    Node, BLOCK_TAGS, SKIP_TEXT_TAGS, parse_html, load_html, FetchError,
    next_page_url, canonical_url, emit, fail,
)


def content_text(node, base_url):
    """Readable text for a post body: keeps paragraphs, code blocks, quotes and link targets."""
    out = []

    def walk(n):
        for child in n.children:
            if isinstance(child, str):
                out.append(re.sub(r"\s+", " ", child))
                continue
            tag = child.tag
            if tag in SKIP_TEXT_TAGS:
                continue
            if tag == "pre":
                code = "".join(_raw_text(child)).strip("\n")
                out.append(f"\n```\n{code}\n```\n")
                continue
            if tag == "blockquote":
                inner = content_text(child, base_url)
                quoted = "\n".join("> " + line if line else ">" for line in inner.splitlines())
                out.append(f"\n{quoted}\n")
                continue
            if tag == "br":
                out.append("\n")
                continue
            if tag == "img":
                alt = child.get("alt") or "image"
                out.append(f"[{alt}]")
                continue
            if tag in BLOCK_TAGS:
                out.append("\n")
            if tag == "li":
                out.append("- ")
            if tag == "a" and child.get("href"):
                label = child.text()
                href = urljoin(base_url or "", child.get("href"))
                out.append(f"{label} ({href})" if label and label != href else href)
                continue
            walk(child)
            if tag in BLOCK_TAGS:
                out.append("\n")

    walk(node)
    text = "".join(out)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n[ \t]+", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _raw_text(node):
    for child in node.children:
        if isinstance(child, str):
            yield child
        elif child.tag == "br":
            yield "\n"
        else:
            yield from _raw_text(child)


def parse_post(article, base_url):
    name_link = None
    header = article.find("h3", data__ips__hook="postUsername")
    if header is not None:
        name_link = header.find("a")
    if name_link is None:
        name_link = article.find("a", class_="ipsUsername")
    if name_link is not None:
        author = {
            "name": name_link.text() or None,
            "profile_url": urljoin(base_url or "", name_link.get("href")) if name_link.get("href") else None,
        }
    else:
        # Guests / deleted members show a name without a profile link.
        author = {"name": header.text() if header is not None else None, "profile_url": None}

    when = None
    date_box = article.find("span", class_="ipsEntry__date")
    time_el = (date_box.find("time", datetime=True) if date_box is not None else None) or article.find("time", datetime=True)
    if time_el is not None:
        when = time_el.get("datetime")

    body = article.find("div", data__ips__hook="postContent")
    post_id = article.get("id", "")
    return {
        "id": post_id.replace("elComment_", "") or None,
        "author": author,
        "datetime": when,
        "content": content_text(body, base_url) if body is not None else "",
    }


def topic_title(root):
    h1 = root.find("h1")
    if h1 is not None and h1.text():
        return h1.text()
    title = root.find("title")
    return title.text() if title is not None else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url", help="Topic URL (or a local .html file for testing)")
    ap.add_argument("--pages", type=int, default=1, help="Topic pages to read (default 1, 0 = all)")
    args = ap.parse_args()
    if args.pages < 0:
        fail("--pages must be 0 or more")
    hard_cap = 50

    posts, seen = [], set()
    url, pages, title, next_url = args.url, 0, None, None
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
        pages += 1
        if title is None:
            title = topic_title(root)
        articles = list(root.find_all("article", data__ips__hook="postWrapper"))
        if pages == 1 and not articles:
            fail("No posts (article[data-ips-hook=postWrapper]) found on the page")
        for art in articles:
            post = parse_post(art, base)
            key = post["id"] or (post["author"]["name"], post["datetime"])
            if key in seen:
                continue
            seen.add(key)
            posts.append(post)

        next_url = next_page_url(root)
        if next_url:
            next_url = urljoin(base, next_url)
        if (args.pages and pages >= args.pages) or pages >= hard_cap:
            break
        url = next_url

    emit({
        "url": args.url,
        "title": title,
        "pages_fetched": pages,
        "next_page": next_url,
        "warnings": warnings,
        "posts": posts,
    })


if __name__ == "__main__":
    main()
