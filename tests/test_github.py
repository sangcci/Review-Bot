from unittest.mock import MagicMock

from reviewbot.github import GitHubClient


def test_review_is_always_posted_as_comment():
    client = GitHubClient("owner/repo", None)
    client._repo = MagicMock()
    client.post_review(1, "abc", "body", [])
    review = client._repo.get_pull.return_value.create_review
    assert review.call_args.kwargs["event"] == "COMMENT"
