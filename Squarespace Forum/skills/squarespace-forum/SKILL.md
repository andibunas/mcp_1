---
name: squarespace-forum
description: Reads a Squarespace community forum (forum.squarespace.com) listing page, pulls each topic's conversation, and summarizes the topics and the overall themes. Use when the user asks to look at, read, scan, digest or summarize a Squarespace forum, a forum category page, or a set of Squarespace forum topics. Reads only the first page of the listing page unless the user says how far back to go by date or pages.
---

# Squarespace Forum

Two bundled Python scripts do the parsing (standard library only, Python 3.9+):

| Script | Input | Output (JSON on stdout) |
|---|---|---|
| `scripts/list_topics.py` | forum listing URL or saved `.html` file | `{source_url, pages_fetched, next_page, warnings, topics: [{url, title}]}` |
| `scripts/topic_posts.py` | topic URL or saved `.html` file | `{url, title, pages_fetched, next_page, warnings, posts: [{id, author: {name, profile_url}, datetime, content}]}` |

Run them with `python3 "${CLAUDE_SKILL_DIR}/scripts/<script>.py" ...`. If `${CLAUDE_SKILL_DIR}` is not set, use the path of this skill's `scripts/` folder. On failure a script exits with code 1 and prints `{"error": ..., "blocked": true|false}` to stderr.

## Scope: how far back to go

- **Default:** first listing page only. Do not pass `--pages` or `--since`.
- **User gives a number of pages** ("last 3 pages"): pass `--pages 3`.
- **User gives a date** ("since Nov 1", "last two weeks"): turn it into an absolute `YYYY-MM-DD` date and pass `--since <date>`. The script keeps topics whose last activity is on or after that date and stops paging when a page has none that recent. Combine with `--pages N` if the user gives both. The date limit is the last-activity date, which includes pinned topics.
- If the request is unclear about scope (for example "go back a while"), ask the user for a date or page count.

## Steps

1. **List the topics.**
   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/list_topics.py" "<forum-url>" [--pages N] [--since YYYY-MM-DD]
   ```
2. **If the page is blocked** (`"blocked": true`, or a warning starting `Stopped early: Blocked by a bot challenge`): forum.squarespace.com sits behind a Cloudflare browser check, so plain HTTP requests are often refused. Do not try to get around the check. Instead, get the page HTML another way:
   - If a browser tool is available (for example Claude in Chrome), open the page in the user's browser, read `document.documentElement.outerHTML`, save it to a `.html` file in the scratchpad directory, and pass that file path to the script.
   - Otherwise, ask the user to open the page and save it (in Chrome: File > Save Page As > "Webpage, HTML Only") and give you the file path.
   - For more listing pages, take `next_page` from the JSON, get that page's HTML the same way, and run the script again. Combine the topic lists and drop duplicate URLs.
3. **Read each topic.** For every `topics[].url`:
   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/topic_posts.py" "<topic-url>"
   ```
   It reads the topic's first page of posts (about 25 posts). If `next_page` is not null and the rest of the conversation matters, run it again with `--pages 0` (all pages) or `--pages N`. If topics are blocked, use the same fallback as step 2. With many topics, tell the user how many there are before fetching them one by one.
4. **Summarize each topic** from its `posts`:
   - What the original poster asked or reported (the first post).
   - What replies suggested, and whether it was solved (look for an accepted answer, a staff reply, or the poster confirming a fix).
   - Who answered (staff accounts often end in `_SQSP`) and the date range of the posts.
   - Keep each summary to 2–4 sentences. Quote code only when it is the answer.
5. **Analyze across topics:** recurring problems, feature requests, unanswered questions, and anything time-sensitive (such as announced platform changes). Base everything on the posts you parsed. Do not fill gaps with guesses; say when a topic had no replies or could not be read.

## Output format

```
## <Forum name> — <N> topics (<scope: page 1 | pages 1–3 | since YYYY-MM-DD>)

### Themes
- ...

### Topics
1. **[<title>](<url>)** — <status: solved / answered / unanswered> · <first post date> → <last post date>
   <2–4 sentence summary>
...

### Not read
- <url> — <reason>   (omit this section if every topic was read)
```

## Notes

- Topic URLs in the JSON are absolute, so they are safe to link.
- `content` is plain text: paragraphs kept, code blocks wrapped in ``` fences, quotes prefixed with `>`, and links written as `label (url)`.
- Only the forum HTML structure described in the scripts is supported (Invision Community markup: `li[data-ips-hook=row]` rows and `article[data-ips-hook=postWrapper]` posts). If a script reports no rows or posts, the page is probably a challenge page, a login page, or a different layout. Say so rather than guessing.
