import json
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from reviewbot import citations, classify, prompts, publisher
from reviewbot.checkout import Checkout
from reviewbot.claude import ClaudeCode
from reviewbot.config import Settings
from reviewbot.diff import commentable_lines, with_line_numbers
from reviewbot.domain import Answer, Classification, PullRequest, Review
from reviewbot.github import GitHubClient
from reviewbot.store import Store


class Pipeline:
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

    def run(self, pr: PullRequest, sha: str, dry_run: bool, watch: bool = False) -> str:
        run_id, run_dir = self._store.new_run(pr.number, sha)
        record: dict[str, Any] = {
            "run_id": run_id,
            "at": datetime.now(UTC).isoformat(),
            "repo": self._settings.repo,
            "pr": pr.number,
            "sha": sha,
            "author": pr.author,
            "model": self._settings.model,
            "dry_run": dry_run,
            "watch": watch,
        }
        started = time.monotonic()
        try:
            output = self._review(pr, sha, dry_run, run_id, run_dir, record)
            record["status"] = "ok"
            return output
        except Exception as e:
            record |= {"status": "error", "error": f"{type(e).__name__}: {e}"}
            raise
        finally:
            record["total_ms"] = round((time.monotonic() - started) * 1000)
            self._store.append(record)

    def _is_real(self, path: str, line: int) -> bool:
        """모델이 읽었다고 한 코드가 이 commit에 실제로 있는지."""
        content = self._code.read(path)
        return content is not None and 1 <= line <= len(content.splitlines())

    def _review(
        self,
        pr: PullRequest,
        sha: str,
        dry_run: bool,
        run_id: str,
        run_dir: Path,
        record: dict[str, Any],
    ) -> str:
        diff = self._code.at_pull(pr.number, pr.base_sha, sha)
        docs = self._docs.at_default_branch()
        diff_path = run_dir / "pr.diff"
        diff_path.write_text(with_line_numbers(diff))
        lines = commentable_lines(diff)
        record["diff_files"] = len(lines)
        dirs = [docs, run_dir]
        code = self._code.path
        ci = publisher.ci_text(self._github.check_results(sha))

        review = self._claude.run(
            prompts.review_prompt(pr, diff_path, docs, ci),
            Review,
            code,
            dirs,
            run_dir / "review.events.jsonl",
        )
        record["review"] = review.metrics
        found = review.output.candidates
        flows = review.output.data_flows
        readers = [r for f in flows for r in f.readers]
        record["data_flows"] = {
            "count": len(flows),
            "readers": len(readers),
            "ungrounded": sum(not self._is_real(r.path, r.line) for r in readers),
        }

        answers: list[Answer] = []
        if found:
            classified = self._claude.run(
                prompts.classify_prompt(pr, review.output, diff_path, docs),
                Classification,
                code,
                dirs,
                run_dir / "classify.events.jsonl",
            )
            record["classify"] = classified.metrics
            answers = classified.output.answers

        kept, dropped = classify.split(found, answers)
        selected = publisher.select(kept, self._settings.max_comments)
        body, comments = publisher.render(
            review.output.summary,
            selected,
            dropped,
            lines,
            run_id,
            citations.resolver(self._code, self._docs),
            ci,
        )
        (run_dir / "result.json").write_text(
            json.dumps(
                {
                    "summary": review.output.summary,
                    "data_flows": [f.model_dump() for f in flows],
                    "found": [c.model_dump() for c in found],
                    "answers": [a.model_dump(mode="json") for a in answers],
                    "selected": [f.model_dump() for f in selected],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        record["findings"] = {
            "found": len(found),
            "verified": len(kept),
            "selected": len(selected),
            "labels": [str(f.label) for f in selected],
        }

        if not dry_run:
            self._github.post_review(pr.number, sha, body, comments)
        preview = publisher.preview(body, comments)
        (run_dir / "preview.md").write_text(preview)
        return preview
