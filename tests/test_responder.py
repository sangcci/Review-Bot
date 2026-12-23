from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest

from reviewbot.cli import answer_calls
from reviewbot.config import Settings
from reviewbot.domain import (
    Comment,
    Evidence,
    PostedComment,
    PullRequest,
    Reply,
    ReplyKind,
    Source,
    Status,
)
from reviewbot.feedback import collect
from reviewbot.publisher import render_reply
from reviewbot.responder import is_call, is_review_request
from reviewbot.store import Store


def note(text: str) -> Evidence:
    return Evidence(note=text, source=Source.PR_BODY, path="", start=0, end=0)


def comment(body: str = "/reviewbot 다시 봐주세요", association: str = "MEMBER") -> Comment:
    return Comment(
        id=7,
        pr=1,
        author="dev",
        association=association,
        body=body,
        created_at=datetime.now(UTC),
        thread=3,
    )


@pytest.mark.parametrize(
    ("body", "association", "expected"),
    [
        ("/reviewbot 다시 봐주세요", "MEMBER", True),
        ("/reviewbot 다시 봐주세요", "NONE", False),
        ("반영했습니다", "MEMBER", False),
        ("/reviewbot 답변\n<!-- reviewbot:r1 -->", "OWNER", False),
    ],
)
def test_is_call(body, association, expected):
    assert is_call(comment(body, association), "/reviewbot") is expected


def test_call_is_answered_once(tmp_path):
    store = Store(tmp_path)
    store.watch_since()
    github = MagicMock()
    github.comments_since.return_value = [comment()]
    github.get.return_value = PullRequest(
        number=1,
        title="",
        body="",
        author="dev",
        base_ref="develop",
        base_sha="a",
        head_ref="feat/1",
        head_sha="b",
        draft=False,
        created_at=datetime.now(UTC),
    )
    responder = MagicMock()
    responder.run.side_effect = lambda *_, comment_id, **__: store.append_reply(
        {"comment_id": comment_id}
    )
    settings = Settings.model_construct()
    answer_calls(settings, github, MagicMock(), responder, store)
    answer_calls(settings, github, MagicMock(), responder, store)
    assert responder.run.call_count == 1


def test_recheck_template():
    reply = Reply(
        kind=ReplyKind.RECHECK,
        status=Status.PARTIAL,
        answer="배치 경로에 남아 있습니다.",
        scenario=["배치가 돕니다."],
        remaining=["배치 쿼리 수정"],
        evidence=[note("근거")],
    )
    body = render_reply(reply, "a096a54a", "r1", lambda _: None)
    assert "**재확인: 일부 해결** (`a096a54` 기준)" in body
    assert "- [ ] 배치 쿼리 수정" in body


def test_explain_template():
    reply = Reply(
        kind=ReplyKind.EXPLAIN, status=None, answer="답", scenario=[], remaining=[], evidence=[]
    )
    body = render_reply(reply, "a096a54a", "r1", lambda _: None)
    assert body.startswith("**설명**\n답")
    assert "남은 일" not in body


def posted(id: int, body: str, in_reply_to: int | None = None) -> PostedComment:
    return PostedComment(
        id=id,
        in_reply_to=in_reply_to,
        author="bot",
        body=body,
        created_at="t",
        url="u",
        path="A",
        outdated=False,
        thumbs_up=0,
        thumbs_down=0,
    )


def test_bot_reply_is_not_counted_as_feedback():
    root = posted(1, "**필수: x**\n<!-- reviewbot:r1 -->")
    reply = posted(2, "**설명**\n<!-- reviewbot:r2 -->", in_reply_to=1)
    assert collect([root, reply])[0]["replies"] == []


def test_reply_shows_at_most_three_evidence_items():
    reply = Reply(
        kind=ReplyKind.EXPLAIN,
        status=None,
        answer="답",
        scenario=[],
        remaining=[],
        evidence=[note(f"근거{i}") for i in range(1, 5)],
    )
    body = render_reply(reply, "a096a54a", "r1", lambda _: None)
    assert "근거3" in body
    assert "근거4" not in body


def test_failed_call_does_not_block_later_calls(tmp_path):
    store = Store(tmp_path)
    store.watch_since()
    github = MagicMock()
    github.comments_since.return_value = [
        comment(),
        comment().model_copy(update={"id": 8, "pr": 2}),
    ]
    github.get.side_effect = [
        RuntimeError("조회 실패"),
        PullRequest(
            number=2,
            title="",
            body="",
            author="dev",
            base_ref="develop",
            base_sha="a",
            head_ref="feat/1",
            head_sha="b",
            draft=False,
            created_at=datetime.now(UTC),
        ),
    ]
    responder = MagicMock()
    answer_calls(Settings.model_construct(authors="dev"), github, MagicMock(), responder, store)
    assert responder.run.call_count == 1


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("/reviewbot review", True),
        ("  /reviewbot   review\n", True),
        ("/reviewbot review 결과가 이해 안 돼요", False),
        ("/reviewbot 다시 봐주세요", False),
        ("/reviewbot", False),
    ],
)
def test_is_review_request(body, expected):
    assert is_review_request(body, "/reviewbot") is expected


@pytest.mark.parametrize("fails", [False, True], ids=["success", "failure"])
def test_review_request_runs_full_review_once(tmp_path, fails):
    store = Store(tmp_path)
    store.watch_since()
    github = MagicMock()
    github.comments_since.return_value = [comment("/reviewbot review")]
    github.get.return_value = PullRequest(
        number=1,
        title="",
        body="",
        author="dev",
        base_ref="develop",
        base_sha="a",
        head_ref="feat/1",
        head_sha="b",
        draft=False,
        created_at=datetime.now(UTC),
    )
    pipeline, responder = MagicMock(), MagicMock()
    if fails:
        pipeline.run.side_effect = RuntimeError("한도 초과")
    settings = Settings.model_construct()
    answer_calls(settings, github, pipeline, responder, store)
    answer_calls(settings, github, pipeline, responder, store)
    assert pipeline.run.call_count == 1
    responder.run.assert_not_called()
