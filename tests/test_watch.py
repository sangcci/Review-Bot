from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from reviewbot.cli import review_new
from reviewbot.config import Settings
from reviewbot.domain import PullRequest
from reviewbot.store import Store


def pull(
    created_at: datetime,
    draft: bool = False,
    head_ref: str = "feat/1",
    base_ref: str = "develop",
) -> PullRequest:
    return PullRequest(
        number=1,
        title="",
        body="",
        author="dev",
        base_ref=base_ref,
        base_sha="a",
        head_ref=head_ref,
        head_sha="b" * 7,
        draft=draft,
        created_at=created_at,
    )


@pytest.mark.parametrize(
    ("offset", "draft", "reviewed"),
    [
        (timedelta(minutes=1), False, True),
        (timedelta(days=-1), False, False),
        (timedelta(minutes=1), True, False),
    ],
    ids=["opened_after_watch", "opened_before_watch", "draft"],
)
def test_reviews_only_ready_pulls_opened_after_watch_started(
    tmp_path: Path, offset: timedelta, draft: bool, reviewed: bool
) -> None:
    store = Store(tmp_path)
    github = MagicMock()
    github.open_pulls.return_value = [pull(store.watch_since() + offset, draft)]
    pipeline = MagicMock()
    review_new(Settings.model_construct(), github, pipeline, store)
    assert pipeline.run.called is reviewed


@pytest.mark.parametrize(
    ("head_ref", "base_ref", "reviewed"),
    [
        ("develop", "main", False),
        ("hotfix/1", "main", True),
        ("develop", "feat/1", True),
    ],
    ids=["release", "hotfix", "develop_into_feature"],
)
def test_release_pull_is_not_reviewed(
    tmp_path: Path, head_ref: str, base_ref: str, reviewed: bool
) -> None:
    store = Store(tmp_path)
    store.watch_since()
    github = MagicMock()
    github.open_pulls.return_value = [pull(datetime.now(UTC), head_ref=head_ref, base_ref=base_ref)]
    pipeline = MagicMock()
    review_new(Settings.model_construct(), github, pipeline, store)
    assert pipeline.run.called is reviewed


def test_reviewed_pull_is_not_reviewed_again(tmp_path: Path) -> None:
    store = Store(tmp_path)
    store.watch_since()
    github = MagicMock()
    github.open_pulls.return_value = [pull(datetime.now(UTC))]
    pipeline = MagicMock()
    pipeline.run.side_effect = lambda pr, *_, **__: store.append(
        {"pr": pr.number, "dry_run": False, "watch": True}
    )
    settings = Settings.model_construct()
    review_new(settings, github, pipeline, store)
    review_new(settings, github, pipeline, store)
    assert pipeline.run.call_count == 1
