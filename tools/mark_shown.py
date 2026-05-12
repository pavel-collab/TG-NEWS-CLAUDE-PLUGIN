#!/usr/bin/env python3
"""
Mark a message as shown after review.

Usage:
    python tools/mark_shown.py --pk "my-group:12345"
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import db


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pk", required=True, help="Message PK in format 'chat:msg_id'")
    args = parser.parse_args()

    db.init_db()

    try:
        db.mark_shown(args.pk)
        print(json.dumps({"ok": True, "pk": args.pk}))
    except Exception as e:
        print(json.dumps({"error": str(e)}), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
