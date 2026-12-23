import re
from datetime import datetime
from typing import Any

from github import Auth, Github, GithubException, GithubIntegration
from github.PullRequest import PullRequest as GhPullRequest

from reviewbot.config import Settings
from reviewbot.domain import CheckResult, Comment, InlineComment, PostedComment, PullRequest


def make_auth(settings: Settings) -> Auth.Auth | None:
    """App ID가 있으면 GitHub App으로, 없으면 GITHUB_TOKEN으로 인증한다."""
    if settings.github_app_id:
        app = Auth.AppAuth(settings.github_app_id, settings.github_app_private_key_path.read_text())
        owner, name = settings.repo.split("/")
        installation = GithubIntegration(auth=app).get_repo_installation(owner, name)
        return app.get_installation_auth(installation.id)
    return Auth.Token(settings.github_token) if settings.github_token else None


def _number(url: str) -> int:
    match = re.search(r"/(\d+)$", url)
    assert match, url
    return int(match[1])


def _inline(raw: dict[str, Any]) -> Comment:
    return Comment(
        id=raw["id"],
        pr=_number(raw["pull_request_url"]),
        author=raw["user"]["login"],
        association=raw["author_association"],
        body=raw["body"],
        created_at=raw["created_at"],
        thread=raw.get("in_reply_to_id") or raw["id"],
        path=raw["path"],
        line=raw.get("line") or raw.get("original_line"),
        commit=raw["original_commit_id"],
    )


def _conversation(raw: dict[str, Any]) -> Comment:
    return Comment(
        id=raw["id"],
        pr=_number(raw["issue_url"]),
        author=raw["user"]["login"],
        association=raw["author_association"],
        body=raw["body"],
        created_at=raw["created_at"],
        thread=None,
    )


def _posted(raw: dict[str, Any]) -> PostedComment:
    reactions = raw.get("reactions", {})
    return PostedComment(
        id=raw["id"],
        in_reply_to=raw.get("in_reply_to_id"),
        author=raw["user"]["login"],
        body=raw["body"],
        created_at=raw["created_at"],
        url=raw["html_url"],
        path=raw["path"],
        outdated=raw.get("position") is None,
        thumbs_up=reactions.get("+1", 0),
        thumbs_down=reactions.get("-1", 0),
    )


def _convert(pr: GhPullRequest) -> PullRequest:
    return PullRequest(
        number=pr.number,
        title=pr.title,
        body=pr.body or "",
        author=pr.user.login,
        base_ref=pr.base.ref,
        base_sha=pr.base.sha,
        head_ref=pr.head.ref,
        head_sha=pr.head.sha,
        draft=pr.draft,
        created_at=pr.created_at,
    )


class GitHubClient:
    def __init__(self, repo: str, auth: Auth.Auth | None) -> None:
        self._auth = auth
        client = Github(auth=auth)
        self._repo = client.get_repo(repo, lazy=True)

    def token(self) -> str | None:
        """git에 넘길 토큰. App 토큰은 1시간 뒤 만료되므로 쓸 때마다 받는다."""
        return self._auth.token if self._auth else None

    def get(self, number: int) -> PullRequest:
        return _convert(self._repo.get_pull(number))

    def check_results(self, sha: str) -> list[CheckResult] | None:
        """commit의 CI 결과. 권한이 없거나 조회에 실패하면 None."""
        try:
            runs = self._repo.get_commit(sha).get_check_runs()
            return [
                CheckResult(name=r.name, status=r.status, conclusion=r.conclusion)
                for r in runs
                if r.conclusion != "skipped"
            ]
        except GithubException:
            return None

    def open_pulls(self) -> list[PullRequest]:
        return [_convert(pr) for pr in self._repo.get_pulls(state="open")]

    def post_review(self, number: int, sha: str, body: str, comments: list[InlineComment]) -> None:
        # event는 COMMENT로 고정한다. 봇은 approve와 request changes를 하지 않는다.
        self._repo.get_pull(number).create_review(
            commit=self._repo.get_commit(sha),
            body=body,
            event="COMMENT",
            comments=[
                {"path": c.path, "line": c.line, "side": "RIGHT", "body": c.body} for c in comments
            ],
        )

    def review_comments(self) -> list[PostedComment]:
        return [_posted(c.raw_data) for c in self._repo.get_pulls_review_comments()]

    def comments_since(self, since: datetime) -> list[Comment]:
        inline = [_inline(c.raw_data) for c in self._repo.get_pulls_review_comments(since=since)]
        conversation = [
            _conversation(c.raw_data)
            for c in self._repo.get_issues_comments(since=since)
            if "/pull/" in c.html_url
        ]
        return sorted(inline + conversation, key=lambda c: c.created_at)

    def discussion(self, number: int, thread: int | None) -> list[Comment]:
        """인라인 스레드면 그 스레드 전체, 아니면 PR의 모든 코멘트."""
        pr = self._repo.get_pull(number)
        inline = [_inline(c.raw_data) for c in pr.get_review_comments()]
        if thread is not None:
            found = [c for c in inline if c.thread == thread]
        else:
            found = inline + [_conversation(c.raw_data) for c in pr.get_issue_comments()]
        return sorted(found, key=lambda c: c.created_at)

    def post_reply(self, number: int, thread: int | None, body: str) -> None:
        pr = self._repo.get_pull(number)
        if thread is None:
            pr.create_issue_comment(body)
        else:
            pr.create_review_comment_reply(thread, body)
