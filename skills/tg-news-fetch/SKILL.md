---
name: tg-news-fetch
preamble-tier: 2
version: 1.0.0
description: |
  Fetch new messages from configured Telegram groups via telerag MCP,
  score them against personal preferences, and save relevant ones to local DB.
---

# /tg-news-fetch

Fetch new Telegram messages, score by personal relevance, save to DB.

## Steps

1. **Read preferences** from the plugin config:
   ```bash
   cat __PLUGIN_DIR__/preferences.toml
   ```
   Remember: `topics`, `scoring.description`, `scoring.min_score`.

2. **Get time window** (since last fetch):
   ```bash
   python __PLUGIN_DIR__/tools/check_schedule.py
   ```
   Use `start_date` from output as the lower bound for fetching.
   `end_date` = current datetime in ISO format.

3. **Get available chats** via telerag MCP:
   ```
   list_chats()
   ```
   Note all chat names from the result.

4. **Fetch messages** — for each chat call:
   ```
   browse_messages(
     chat="<chat_name>",
     start_date="<start_date from step 2>",
     end_date="<current datetime>",
     limit=100,
     min_length=20
   )
   ```
   Collect results from all chats. Add field `"chat_name": "<chat_name>"` to each message.

5. **Score messages** against user preferences from step 1.

   For each message evaluate:
   - Does the text match any of the user's `topics`?
   - Is it a concrete technical post (release, tool, tutorial, research) or noise (chat, ads, reactions)?
   - Use `scoring.description` as the grading rubric.

   Assign integer `score` 1–10 to each message.
   **Drop messages with `score < min_score`** — do not save them.

6. **Format and save** the filtered messages:
   ```bash
   python __PLUGIN_DIR__/tools/save_messages.py << 'EOF'
   [
     {
       "chat": "<chat_name>",
       "msg_id": 12345,
       "sender": "username",
       "date": "2026-04-29T10:00:00",
       "text": "...",
       "score": 8,
       "has_media": false,
       "reactions_total": 3,
       "urls": [{"url": "https://...", "title": ""}]
     },
     ...
   ]
   EOF
   ```
   Print the result JSON (fetched / saved_new / updated counts).

7. **Report** to user:
   - Total messages fetched across all chats
   - How many passed the score filter
   - How many newly saved to DB
   - Any chats that returned errors

## Notes
- If telerag MCP is not available, stop and tell the user to start the telerag server (see CLAUDE.md).
- If `browse_messages` returns `{"error": "rate_limited", ...}` — stop, report the wait time.
- Score in bulk: go through all messages at once rather than one by one, it's faster.
- Skip messages where `text` is empty or under 10 characters even if media is present.
- Idempotent: re-running won't duplicate messages already in DB (upsert logic).
