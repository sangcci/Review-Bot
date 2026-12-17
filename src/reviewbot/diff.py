import re

_HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def commentable_lines(diff: str) -> dict[str, set[int]]:
    """GitHub가 인라인 코멘트를 허용하는, diff에 나타난 새 파일 기준 줄 번호."""
    result: dict[str, set[int]] = {}
    lines: set[int] | None = None
    current = 0
    in_hunk = False
    for raw in diff.splitlines():
        if raw.startswith("diff --git "):
            lines, in_hunk = None, False
        elif not in_hunk and raw.startswith("+++ "):
            path = raw[4:]
            lines = result.setdefault(path[2:], set()) if path.startswith("b/") else None
        elif match := _HUNK.match(raw):
            current, in_hunk = int(match[1]), True
        elif in_hunk and lines is not None and raw[:1] in ("+", " "):
            lines.add(current)
            current += 1
    return result
