#!/usr/bin/env python3
"""
Save Claude's scored messages to SQLite.

Reads JSON from stdin. Expected format:
[
  {
    "chat": "my-tech-group",
    "msg_id": 12345,
    "sender": "username",
    "date": "2026-04-29T10:00:00",
    "text": "...",
    "score": 8,
    "has_media": false,
    "reactions_total": 5,
    "urls": [{"url": "https://...", "title": ""}]
  },
  ...
]

Messages with score < min_score should already be filtered by Claude before piping here.
Messages with missing/invalid score are saved with score=null.

Usage:
    echo '[...]' | python tools/save_messages.py
    python tools/save_messages.py < scored.json
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import db


def main() -> None:
    db.init_db()

    try:
        data = json.load(sys.stdin)
    except json.JSONDecodeError as e:
        print(json.dumps({"error": f"Invalid JSON: {e}"}), file=sys.stderr)
        sys.exit(1)

    if not isinstance(data, list):
        print(json.dumps({"error": "Expected JSON array"}), file=sys.stderr)
        sys.exit(1)

    fetched_count = len(data)
    saved_count = 0
    updated_count = 0

    for item in data:
        score = item.get("score")
        if score is not None:
            try:
                score = max(1, min(10, int(score)))
            except (ValueError, TypeError):
                score = None

        urls = item.get("urls", [])
        urls_json = json.dumps(urls, ensure_ascii=False)

        is_new = db.upsert_message(
            chat=item.get("chat", ""),
            msg_id=int(item.get("msg_id", 0)),
            sender=item.get("sender", ""),
            date=item.get("date", ""),
            text=item.get("text", ""),
            score=score,
            has_media=bool(item.get("has_media", False)),
            reactions_total=int(item.get("reactions_total", 0)),
            urls=urls_json,
        )
        if is_new:
            saved_count += 1
        else:
            updated_count += 1

    db.log_fetch(messages_fetched=fetched_count, messages_saved=saved_count)

    print(json.dumps({
        "fetched": fetched_count,
        "saved_new": saved_count,
        "updated": updated_count,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
