from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel


class Label(StrEnum):
    REQUIRED = "필수"
    SUGGESTION = "제안"
    QUESTION = "질문"


class Option(BaseModel):
    method: str
    tradeoff: str


class Finding(BaseModel):
    label: Label
    file: str
    line: int
    title: str
    scenario: list[str]
    evidence: list[str]
    options: list[Option]


class Review(BaseModel):
    summary: str
    decisions: list[str]
    findings: list[Finding]


class Verdict(BaseModel):
    index: int
    keep: bool
    reason: str


class Verification(BaseModel):
    verdicts: list[Verdict]


class Status(StrEnum):
    RESOLVED = "해결됨"
    PARTIAL = "일부 해결"
    UNRESOLVED = "해결 안 됨"


class ReplyKind(StrEnum):
    RECHECK = "recheck"
    EXPLAIN = "explain"


class Reply(BaseModel):
    kind: ReplyKind
    status: Status | None
    answer: str
    scenario: list[str]
    remaining: list[str]
    evidence: list[str]


class Comment(BaseModel):
    id: int
    pr: int
    author: str
    association: str
    body: str
    created_at: datetime
    # 인라인 스레드의 첫 코멘트 id. PR 대화 탭의 코멘트면 None.
    thread: int | None
    path: str | None = None
    line: int | None = None
    commit: str | None = None


class InlineComment(BaseModel):
    """게시할 인라인 코멘트."""

    path: str
    line: int
    body: str


class PostedComment(BaseModel):
    """게시된 인라인 코멘트와 그에 대한 반응."""

    id: int
    in_reply_to: int | None
    author: str
    body: str
    created_at: str
    url: str
    path: str
    outdated: bool
    thumbs_up: int
    thumbs_down: int


class PullRequest(BaseModel):
    number: int
    title: str
    body: str
    author: str
    base_sha: str
    head_sha: str
    draft: bool
