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


def with_line_numbers(diff: str) -> str:
    """diff의 각 줄 앞에 새 파일 기준 줄 번호를 붙인다.

    번호가 없으면 모델이 diff 파일 안에서의 줄 번호를 소스 파일의 줄 번호로 답한다.
    """
    out: list[str] = []
    number, old_left, new_left = 0, 0, 0
    for line in diff.splitlines():
        if old_left <= 0 and new_left <= 0:
            if match := re.match(r"@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", line):
                old_left = int(match[1] or 1)
                number, new_left = int(match[2]), int(match[3] or 1)
            out.append(line)
        elif line.startswith("\\"):
            out.append(line)
        elif line.startswith("-"):
            old_left -= 1
            out.append(f"{'':5} {line}")
        else:
            if not line.startswith("+"):
                old_left -= 1
            new_left -= 1
            out.append(f"{number:5} {line}")
            number += 1
    return "\n".join(out) + "\n"
