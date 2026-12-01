"""Shared helpers for the Squarespace Forum scripts.

Standard library only: fetches a page and builds a small element tree with
html.parser so the list and topic scripts can search it.
"""

import os
import re
import sys
import json
import urllib.request
import urllib.error
from html.parser import HTMLParser

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)
TIMEOUT_SECONDS = 30

VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
    "meta", "param", "source", "track", "wbr",
}
BLOCK_TAGS = {
    "p", "div", "br", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6",
    "blockquote", "pre", "table", "tr", "section", "article", "figure",
}
SKIP_TEXT_TAGS = {"script", "style", "noscript", "template", "svg"}


class Node:
    __slots__ = ("tag", "attrs", "children", "parent")

    def __init__(self, tag, attrs=None, parent=None):
        self.tag = tag
        self.attrs = attrs or {}
        self.children = []  # Node or str
        self.parent = parent

    def get(self, name, default=None):
        return self.attrs.get(name, default)

    def iter(self):
        """Depth-first walk over descendant elements (not including self)."""
        stack = list(reversed([c for c in self.children if isinstance(c, Node)]))
        while stack:
            node = stack.pop()
            yield node
            stack.extend(reversed([c for c in node.children if isinstance(c, Node)]))

    def find_all(self, tag=None, **attrs):
        for node in self.iter():
            if tag and node.tag != tag:
                continue
            if all(_attr_match(node, k, v) for k, v in attrs.items()):
                yield node

    def find(self, tag=None, **attrs):
        return next(self.find_all(tag, **attrs), None)

    def text(self):
        """Visible text with whitespace collapsed."""
        parts = []
        _collect_text(self, parts)
        return re.sub(r"\s+", " ", "".join(parts)).strip()


def _attr_match(node, key, value):
    key = key.rstrip("_").replace("__", "-")
    actual = node.attrs.get(key)
    if value is True:
        return key in node.attrs
    if actual is None:
        return False
    if key == "class":
        return value in actual.split()
    return actual == value


def _collect_text(node, parts):
    for child in node.children:
        if isinstance(child, str):
            parts.append(child)
        elif child.tag not in SKIP_TEXT_TAGS:
            _collect_text(child, parts)


class _TreeBuilder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root")
        self.current = self.root

    def handle_starttag(self, tag, attrs):
        node = Node(tag, {k: (v if v is not None else "") for k, v in attrs}, self.current)
        self.current.children.append(node)
        if tag not in VOID_TAGS:
            self.current = node

    def handle_startendtag(self, tag, attrs):
        node = Node(tag, {k: (v if v is not None else "") for k, v in attrs}, self.current)
        self.current.children.append(node)

    def handle_endtag(self, tag):
        # Walk up to the matching open tag; ignore stray end tags.
        node = self.current
        while node is not self.root and node.tag != tag:
            node = node.parent
        if node is not self.root:
            self.current = node.parent

    def handle_data(self, data):
        self.current.children.append(data)


def parse_html(html):
    builder = _TreeBuilder()
    builder.feed(html)
    builder.close()
    return builder.root


class FetchError(Exception):
    """Raised when a page cannot be loaded. `blocked` is True for a bot challenge."""

    def __init__(self, message, blocked=False):
        super().__init__(message)
        self.blocked = blocked


def _is_challenge(status, headers, body):
    if headers.get("cf-mitigated", "").lower() == "challenge":
        return True
    return status in (403, 503) and "<title>Just a moment...</title>" in body[:2000]


def load_html(source):
    """Return (html, base_url). `source` is an http(s) URL or a local file path."""
    if re.match(r"^https?://", source, re.I):
        req = urllib.request.Request(source, headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "en-US,en;q=0.9",
        })
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as resp:
                charset = resp.headers.get_content_charset() or "utf-8"
                body = resp.read().decode(charset, errors="replace")
                if _is_challenge(resp.status, resp.headers, body):
                    raise FetchError(f"Blocked by a bot challenge at {source}", blocked=True)
                return body, resp.geturl()
        except urllib.error.HTTPError as exc:
            body = exc.read(4000).decode("utf-8", errors="replace")
            if _is_challenge(exc.code, exc.headers, body):
                raise FetchError(
                    f"Blocked by a bot challenge (HTTP {exc.code}) at {source}. "
                    "Save the page HTML from a browser and pass the file path instead.",
                    blocked=True,
                )
            raise FetchError(f"HTTP {exc.code} fetching {source}")
        except urllib.error.URLError as exc:
            raise FetchError(f"Could not reach {source}: {exc.reason}")
    path = source[7:] if source.startswith("file://") else source
    try:
        with open(os.path.expanduser(path), encoding="utf-8", errors="replace") as fh:
            return fh.read(), None
    except OSError as exc:
        raise FetchError(f"Could not read {source}: {exc}")


def canonical_url(root):
    link = root.find("link", rel="canonical")
    return link.get("href") if link is not None else None


def next_page_url(root):
    link = root.find("link", rel="next")
    return link.get("href") if link is not None else None


def emit(payload):
    json.dump(payload, sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")


def fail(message, code=1, **extra):
    json.dump({"error": message, **extra}, sys.stderr)
    sys.stderr.write("\n")
    sys.exit(code)
