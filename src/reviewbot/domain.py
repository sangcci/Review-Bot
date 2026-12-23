from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class Label(StrEnum):
    REQUIRED = "필수"
    SUGGESTION = "제안"
    QUESTION = "질문"


class Option(BaseModel):
    method: str
    tradeoff: str


class Source(StrEnum):
    CODE = "code"
    DOCS = "docs"
    PR_BODY = "pr_body"


class Evidence(BaseModel):
    """근거 하나. 인용문은 모델이 쓰지 않고, 위치의 내용을 봇이 저장소에서 읽는다."""

    note: str
    source: Source
    path: str
    start: int
    end: int


class Citation(BaseModel):
    """저장소에서 확인한 근거의 위치와 내용."""

    label: str
    url: str
    text: str


class Candidate(BaseModel):
    """리뷰 호출이 찾은 문제. 아직 라벨이 없다."""

    file: str
    line: int
    title: str
    scenario: list[str]
    evidence: list[Evidence]
    options: list[Option]


class Finding(Candidate):
    label: Label


class Reader(BaseModel):
    """바뀌는 데이터를 읽는 코드."""

    path: str
    line: int
    # 데이터가 바뀐 뒤에도 이 코드의 조건이 성립하는가
    holds: bool


class DataFlow(BaseModel):
    """diff가 쓰거나 지우거나 바꾸는 데이터와, 그것을 읽는 코드를 찾아 본 기록."""

    data: str
    change: str
    # 읽는 코드를 찾으려고 Grep에 쓴 검색어. 비워 둘 수 없다.
    search: str = Field(min_length=1)
    readers: list[Reader]


class Review(BaseModel):
    summary: str
    data_flows: list[DataFlow]
    candidates: list[Candidate]


class CheckResult(BaseModel):
    name: str
    status: str
    conclusion: str | None


class DocsStance(StrEnum):
    DIFFERS = "코드와 다름"
    SILENT = "답 없음"
    CONFLICT = "문서끼리 충돌"
    SAME = "코드와 같음"


class Answer(BaseModel):
    index: int
    present: bool
    introduced: bool
    docs: DocsStance
    quote: str
    impact: bool
    missing: bool
    reason: str


class Classification(BaseModel):
    answers: list[Answer]


class Dropped(BaseModel):
    candidate: Candidate
    reason: str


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
    evidence: list[Evidence]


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
    base_ref: str
    base_sha: str
    head_ref: str
    head_sha: str
    draft: bool
    created_at: datetime
