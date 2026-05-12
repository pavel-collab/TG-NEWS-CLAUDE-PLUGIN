---
name: tg-news-review
preamble-tier: 2
version: 1.0.0
description: |
  Interactively review pending Telegram news items.
  For each: show details, mark as read, or skip.
---

# /tg-news-review

Interactive review of pending news items before marking them as read.

## Steps

1. **Get pending** messages:
   ```bash
   python __PLUGIN_DIR__/tools/get_pending.py --limit 20
   ```
   If empty — report "No pending news" and stop.

2. **Show all** pending items as a numbered list:
   ```
   [1] score=9 | chat: my-tech-group | 2026-04-29 10:00
       Rust 2.0 released with async traits stabilized...
       https://blog.rust-lang.org/...

   [2] score=7 | chat: ai-news | 2026-04-29 09:30
       Meta released Llama 4 with 128k context...
   ```
   Show: index, score, chat name, date, first 150 chars of text, first URL if present.

3. **Ask user** what to do. Accept these commands:
   - `<number>` or `r <number>` — mark item N as read (shown)
   - `r <n1> <n2> ...` — mark multiple items as read
   - `r all` — mark all pending as read
   - `s <number>` — skip (keep pending)
   - `x` / done — finish review without changes

4. **For each "mark as read"** action:
   ```bash
   python __PLUGIN_DIR__/tools/mark_shown.py --pk "<pk from JSON>"
   ```
   The `pk` field is in the format `"chat_name:msg_id"`.

5. **Summary** at the end: how many marked as read, how many remain pending.

## Notes
- Show items sorted by score DESC (already handled by get_pending.py).
- For long texts, truncate to 200 chars in the list view.
- If there are URLs in the message, always show the first one — it's usually the most important part.
- After marking all as read, suggest running `/tg-news-fetch` to get fresh news.
