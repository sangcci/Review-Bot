import json
import re
from pathlib import Path
from typing import Any

from reviewbot.domain import PostedComment

_MARKER = re.compile(r"<!-- reviewbot:(\S+) -->")


def collect(comments: list[PostedComment]) -> list[dict[str, Any]]:
    """봇이 단 인라인 코멘트마다 답글, 반응, outdated 여부를 모은다."""
    replies: dict[int, list[dict[str, str]]] = {}
    for c in comments:
        if c.in_reply_to is not None and not _MARKER.search(c.body):
            replies.setdefault(c.in_reply_to, []).append(
                {"author": c.author, "body": c.body, "at": c.created_at}
            )
    rows = []
    for c in comments:
        match = _MARKER.search(c.body)
        if not match or c.in_reply_to is not None:
            continue
        rows.append(
            {
                "run_id": match[1],
                "url": c.url,
                "path": c.path,
                "label": c.body.lstrip("*").split(":", 1)[0],
                "body": c.body,
                "outdated": c.outdated,
                "thumbs_up": c.thumbs_up,
                "thumbs_down": c.thumbs_down,
                "replies": replies.get(c.id, []),
            }
        )
    return rows


def save(rows: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
