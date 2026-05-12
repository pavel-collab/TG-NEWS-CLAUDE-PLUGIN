---
name: tg-news-status
preamble-tier: 2
version: 1.0.0
description: |
  Show tg-news-plugin pipeline stats: total messages, pending review,
  shown, breakdown by chat, and last fetch time.
---

# /tg-news-status

Show pipeline stats for the Telegram news plugin.

## Steps

1. **Get stats**:
   ```bash
   python __PLUGIN_DIR__/tools/status.py
   ```

2. **Render** a concise summary table:

   ```
   === tg-news-plugin status ===

   Total saved:    42
   Pending review: 11
   Shown/read:     31

   By chat:
     my-tech-group    28
     ai-news          14

   Last fetch: 2026-04-29 10:00:00 (3.2 h ago)
   ```

3. If `pending_notify > 0` — suggest running `/tg-news-review`.
4. If `last_fetch` is null or `hours_since > 12` — suggest running `/tg-news-fetch`.

## Notes
- Compute "hours ago" from `last_fetch.fetched_at` vs current time.
- Keep output concise — no verbose explanations.
