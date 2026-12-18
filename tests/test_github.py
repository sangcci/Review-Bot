from pathlib import Path
from unittest.mock import MagicMock, patch

from reviewbot.config import Settings
from reviewbot.github import GitHubClient, make_auth


def test_review_is_always_posted_as_comment():
    client = GitHubClient("owner/repo", None)
    client._repo = MagicMock()
    client.post_review(1, "abc", "body", [])
    review = client._repo.get_pull.return_value.create_review
    assert review.call_args.kwargs["event"] == "COMMENT"


def test_app_id_uses_installation_auth_for_the_target_repo(tmp_path: Path) -> None:
    key = tmp_path / "app.pem"
    key.write_text("key")
    settings = Settings.model_construct(
        github_app_id="123", github_app_private_key_path=key, repo="owner/repo"
    )
    with (
        patch("reviewbot.github.Auth.AppAuth") as app,
        patch("reviewbot.github.GithubIntegration") as integration,
    ):
        integration.return_value.get_repo_installation.return_value.id = 42
        auth = make_auth(settings)
    app.assert_called_once_with("123", "key")
    integration.return_value.get_repo_installation.assert_called_once_with("owner", "repo")
    assert auth is app.return_value.get_installation_auth.return_value


def test_without_app_id_falls_back_to_token() -> None:
    auth = make_auth(Settings.model_construct(github_app_id=None, github_token="t"))
    assert auth is not None
    assert auth.token == "t"
    assert make_auth(Settings.model_construct(github_app_id=None, github_token=None)) is None


def test_check_results_hide_skipped_and_tolerate_missing_permission() -> None:
    from github import GithubException

    client = GitHubClient("owner/repo", None)
    client._repo = MagicMock()
    runs = [MagicMock(status="completed", conclusion=c) for c in ("success", "skipped")]
    runs[0].name, runs[1].name = "test", "CodeRabbit"
    client._repo.get_commit.return_value.get_check_runs.return_value = runs
    assert [r.name for r in client.check_results("abc") or []] == ["test"]
    client._repo.get_commit.side_effect = GithubException(403, {}, {})
    assert client.check_results("abc") is None
