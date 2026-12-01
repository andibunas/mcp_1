# Squarespace Forum plugin

A skill that reads a Squarespace community forum page and summarizes its topics.

## Contents

```
Squarespace Forum/
├── .claude-plugin/plugin.json
└── skills/squarespace-forum/
    ├── SKILL.md
    └── scripts/
        ├── forum_html.py     # shared: fetch + standard-library HTML tree
        ├── list_topics.py    # listing page -> [{url, title}]
        └── topic_posts.py    # topic page   -> [{id, author, datetime, content}]
```

## Usage

Ask Claude, for example:

- "Summarize the Squarespace forum at https://forum.squarespace.com/forum/39-customize-with-code/"
- "Look at the Customize with code forum back to November 1"
- "Summarize the first 3 pages of that forum"

Only the first listing page is read unless you give a date or a page count.

## Running the scripts directly

```bash
python3 skills/squarespace-forum/scripts/list_topics.py <url-or-file> [--pages N] [--since YYYY-MM-DD]
python3 skills/squarespace-forum/scripts/topic_posts.py <url-or-file> [--pages N|0]
```

Both scripts accept a saved `.html` file in place of a URL.

## Known limitation

forum.squarespace.com uses a Cloudflare browser check, which refuses plain HTTP requests (HTTP 403, `cf-mitigated: challenge`). When that happens the scripts return `"blocked": true`. The skill then reads the page through a browser tool if one is available, or asks you to save the page HTML and give it the file path.
