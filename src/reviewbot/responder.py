import json
import time
from datetime import UTC, datetime
from typing import Any

from reviewbot import citations, prompts, publisher
from reviewbot.checkout import Checkout
from reviewbot.claude import ClaudeCode
from reviewbot.config import Settings
from reviewbot.diff import with_line_numbers
from reviewbot.domain import Comment, Reply
from reviewbot.github import GitHubClient
from reviewbot.store import Store

_TEAM = {"OWNER", "MEMBER", "COLLABORATOR"}


def is_call(comment: Comment, trigger: str) -> bool:
    return (
        comment.body.lstrip().startswith(trigger)
        and comment.association in _TEAM
        and "<!-- reviewbot:" not in comment.body
    )


def is_review_request(body: str, trigger: str) -> bool:
    # 전체 리뷰는 비용이 커서, "review 결과가 이해 안 돼요" 같은 질문과 섞이지 않게 정확히 비교한다.
    return body.split() == [trigger, "review"]


class Responder:
    def __init__(
        self, settings: Settings, github: GitHubClient, claude: ClaudeCode, store: Store
    ) -> None:
        self._settings = settings
        self._github = github
        self._claude = claude
        self._store = store
        repos = settings.data_dir.resolve() / "repos"
        self._code = Checkout(settings.repo, repos / "code", github.token)
        # docs 저장소는 App 설치 대상이 아니다. 공개 저장소라 토큰 없이 읽는다.
        self._docs = Checkout(settings.docs_repo, repos / "docs", lambda: settings.github_token)

    def run(
        self,
        number: int,
        thread: int | None,
        message: str,
        dry_run: bool,
        comment_id: int | None = None,
    ) -> str:
        pr = self._github.get(number)
        run_id, run_dir = self._store.new_run(number, pr.head_sha)
        record: dict[str, Any] = {
            "run_id": run_id,
            "at": datetime.now(UTC).isoformat(),
            "pr": number,
            "sha": pr.head_sha,
            "comment_id": comment_id,
            "thread": thread,
            "message": message,
            "model": self._settings.model,
            "dry_run": dry_run,
        }
        started = time.monotonic()
        try:
            diff = self._code.at_pull(number, pr.base_sha, pr.head_sha)
            docs = self._docs.at_default_branch()
            diff_path = run_dir / "pr.diff"
            diff_path.write_text(with_line_numbers(diff))
            discussion = [c for c in self._github.discussion(number, thread) if c.id != comment_id]
            call = self._claude.run(
                prompts.respond_prompt(pr.head_sha, discussion, message, diff_path, docs),
                Reply,
                self._code.path,
                [docs, run_dir],
                run_dir / "reply.events.jsonl",
            )
            reply = call.output
            record |= {"reply": call.metrics, "kind": reply.kind, "result": reply.status}
            (run_dir / "result.json").write_text(
                json.dumps(reply.model_dump(mode="json"), ensure_ascii=False, indent=2)
            )
            body = publisher.render_reply(
                reply, pr.head_sha, run_id, citations.resolver(self._code, self._docs)
            )
            (run_dir / "preview.md").write_text(body)
            if not dry_run:
                self._github.post_reply(number, thread, body)
            record["status"] = "ok"
            return body
        except Exception as e:
            record |= {"status": "error", "error": f"{type(e).__name__}: {e}"}
            raise
        finally:
            record["total_ms"] = round((time.monotonic() - started) * 1000)
            self._store.append_reply(record)
