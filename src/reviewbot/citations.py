"""모델이 가리킨 근거의 위치를 링크와 실제 내용으로 바꾼다.

내용은 공개 PR에 게시되므로 파일 시스템이 아니라 `Checkout.read`로, commit에 있는 파일만 읽는다.
"""

from collections.abc import Callable
from pathlib import PurePosixPath
from urllib.parse import quote

from reviewbot.checkout import Checkout
from reviewbot.domain import Citation, Evidence, Source

MAX_LINES = 15

Resolver = Callable[[Evidence], Citation | None]


def resolver(code: Checkout, docs: Checkout) -> Resolver:
    checkouts = {Source.CODE: code, Source.DOCS: docs}

    def resolve(evidence: Evidence) -> Citation | None:
        checkout = checkouts.get(evidence.source)
        if checkout is None:
            return None
        path = evidence.path
        if evidence.source is Source.DOCS:
            path = path.removeprefix("docs/")
        content = checkout.read(path)
        if content is None:
            return None
        lines = content.splitlines()
        start = evidence.start
        if not 1 <= start <= len(lines):
            return None
        end = min(max(evidence.end, start), len(lines), start + MAX_LINES - 1)
        span, anchor = (
            (f"{start}", f"L{start}")
            if start == end
            else (
                f"{start}-{end}",
                f"L{start}-L{end}",
            )
        )
        # Markdown 파일은 plain=1이 있어야 줄 번호로 이동한다.
        plain = "?plain=1" if path.endswith(".md") else ""
        return Citation(
            label=f"{PurePosixPath(path).name}:{span}",
            url=f"https://github.com/{checkout.repo}/blob/{checkout.head()}/{quote(path)}{plain}#{anchor}",
            text="\n".join(lines[start - 1 : end]),
        )

    return resolve
