import json
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from reviewbot import prompts, publisher
from reviewbot.checkout import Checkout
from reviewbot.claude import ClaudeCode
from reviewbot.config import Settings
from reviewbot.diff import commentable_lines
from reviewbot.domain import PullRequest, Review, Verification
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
        token = settings.github_token
        self._code = Checkout(settings.repo, repos / "code", token)
        self._docs = Checkout(settings.docs_repo, repos / "docs", token)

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
        diff_path.write_text(diff)
        lines = commentable_lines(diff)
        record["diff_files"] = len(lines)
        dirs = [docs, run_dir]
        code = self._code.path

        review = self._claude.run(
            prompts.review_prompt(pr, diff_path, docs),
            Review,
            code,
            dirs,
            run_dir / "review.events.jsonl",
        )
        record["review"] = review.metrics
        found = review.output.findings

        kept, verdicts = found, []
        if found:
            verify = self._claude.run(
                prompts.verify_prompt(review.output, diff_path, docs),
                Verification,
                code,
                dirs,
                run_dir / "verify.events.jsonl",
            )
            record["verify"] = verify.metrics
            verdicts = [v.model_dump() for v in verify.output.verdicts]
            dropped = {v.index for v in verify.output.verdicts if not v.keep}
            kept = [f for i, f in enumerate(found) if i not in dropped]

        selected = publisher.select(kept, self._settings.max_comments)
        body, comments = publisher.render(review.output, selected, lines, run_id)
        (run_dir / "result.json").write_text(
            json.dumps(
                {
                    "summary": review.output.summary,
                    "decisions": review.output.decisions,
                    "found": [f.model_dump() for f in found],
                    "verdicts": verdicts,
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
