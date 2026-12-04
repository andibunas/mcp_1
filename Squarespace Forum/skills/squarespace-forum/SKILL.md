---
name: squarespace-forum
description: Reads a Squarespace community forum (forum.squarespace.com) listing page and its topics in the browser, then summarizes the topics and pulls out the specific information the user asks for (such as features people say they cannot do). Use when the user asks to look at, read, scan, digest, or summarize a Squarespace forum, a forum category page, or a set of Squarespace forum topics. Reads only the first listing page unless the user says how far back to go by date or pages.
---
 
# Squarespace Forum
 
Read the forum in the browser. The shell usually cannot reach forum.squarespace.com (the agent proxy returns 403), so do not start with the Python scripts.
 
## Browser tools
 
Use the built-in browser tools, loaded with ToolSearch if needed:
- `navigate` to open a URL
- `get_page_text` to read a page's visible text (titles, authors, dates, post bodies)
- `read_page` with `filter: "interactive"` to get the link addresses (topic URLs and pagination)

If the built-in browser is unavailable, use Claude in Chrome if it is available. If neither works, ask the user to open the page and paste the text or send a saved HTML file.
 
## Scripts (optional)
 
Two bundled Python scripts parse saved HTML files offline (standard library only, Python 3.9+). Use them only when the user gives a saved `.html` file, or when the structure of the page matters more than the text:
 
| Script | Input | Output (JSON on stdout) |
|---|---|---|
| `scripts/list_topics.py` | listing URL or saved `.html` file | `{source_url, pages_fetched, next_page, warnings, topics: [{url, title}]}` |
| `scripts/topic_posts.py` | topic URL or saved `.html` file | `{url, title, pages_fetched, next_page, warnings, posts: [{id, author: {name, profile_url}, datetime, content}]}` |
 
Run them with `python3 "${CLAUDE_SKILL_DIR}/scripts/<script>.py" ...`. If `${CLAUDE_SKILL_DIR}` is not set, use the path of this skill's `scripts/` folder. On failure a script exits with code 1 and prints `{"error": ..., "blocked": true|false}` to stderr. Do not run the scripts against the live URL unless a quick check shows the host is reachable.
 
## Scope: how far back to go
 
- **Default:** first listing page only.
- **User gives a number of pages** ("last 3 pages"): read that many listing pages using the `page/N/` links.
- **User gives a date** ("since Nov 1", "last two weeks"): turn it into an absolute `YYYY-MM-DD` date. Read listing pages until topics show a last-activity date before that date. The date is the last-activity date shown in the listing.
- If the scope is unclear (for example "go back a while"), ask for a date or page count.
## Steps
 
1. **Open the listing page** in the browser and read it with `get_page_text`. Use `read_page` with `filter: "interactive"` to get each topic's link address (the links whose address contains `/topic/`) and the pagination links.
2. **Count the topics** on the listing and tell the user the count before reading them one by one.
3. **Read each topic** by navigating to its URL and calling `get_page_text`. A topic page usually shows the first posts. If a topic continues on more pages, read the next page (the `page/N/` links) only if the rest of the conversation matters for the summary.
4. **Extract what the user asked for.** If the user gave a focus (for example "topics where users say they cannot do a specific feature"), judge each topic against it and say which ones match and why. Quote a post only when the exact wording matters, and keep quotes short.
5. **Summarize each topic** from its posts:
   - What the original poster asked or reported (the first post).
   - What replies suggested, and whether it was solved (an accepted answer, a staff reply, or the poster confirming a fix).
   - Who answered (staff accounts often end in `_SQSP`) and the date range of the posts.
   - Keep each summary to 2–4 sentences.
6. **Analyze across topics:** recurring problems, the requested information, unanswered questions, and anything time-sensitive (such as announced platform changes). Base everything on the text you read. Do not fill gaps with guesses; say when a topic had no replies or could not be read.
## Output format
 
```
## <Forum or category name> — <N> topics (<scope: page 1 | pages 1–3 | since YYYY-MM-DD>)
 
### Themes
- ...
 
### Topics
1. **[<title>](<url>)** — <status: solved / answered / unanswered / partly answered> · <first post date> → <last post date>
   <2–4 sentence summary>
...
 
### Not read
- <url> — <reason>   (omit this section if every topic was read)
```
 
## Notes
 
- Topic URLs from the page are absolute, so they are safe to link.
- If a page shows a challenge, a login wall, or no topics, say so rather than guessing.
- Do not click reply, sign-in, or post buttons. This skill only reads.
 