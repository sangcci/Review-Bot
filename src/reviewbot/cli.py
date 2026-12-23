import argparse
import json
import logging
import time

from reviewbot import feedback, stats
from reviewbot.claude import ClaudeCode
from reviewbot.config import Settings
from reviewbot.github import GitHubClient, make_auth
from reviewbot.pipeline import Pipeline
from reviewbot.responder import Responder, is_call, is_review_request
from reviewbot.store import Store

log = logging.getLogger("reviewbot")


def answer_calls(
    settings: Settings,
    github: GitHubClient,
    pipeline: Pipeline,
    responder: Responder,
    store: Store,
) -> None:
    since = store.watch_since()
    answered = store.answered()
    for c in github.comments_since(since):
        if c.id in answered or c.created_at < since or not is_call(c, settings.trigger):
            continue
        try:
            if settings.author_set and github.get(c.pr).author not in settings.author_set:
                continue
            if is_review_request(c.body, settings.trigger):
                pr = github.get(c.pr)
                log.info("재리뷰: #%s %s comment %s", c.pr, pr.head_sha[:7], c.id)
                try:
                    pipeline.run(pr, pr.head_sha, settings.dry_run, watch=True)
                finally:
                    # 실패해도 기록한다. 안 그러면 polling마다 전체 리뷰를 다시 시도한다.
                    store.append_reply({"comment_id": c.id, "pr": c.pr, "kind": "review"})
                continue
            log.info("답변: #%s comment %s", c.pr, c.id)
            responder.run(c.pr, c.thread, c.body, settings.dry_run, comment_id=c.id)
        except Exception:
            log.exception("답변 실패: #%s comment %s", c.pr, c.id)


def review_new(settings: Settings, github: GitHubClient, pipeline: Pipeline, store: Store) -> None:
    since = store.watch_since()
    done = store.attempted()
    for pr in github.open_pulls():
        # watch를 켜기 전부터 열려 있던 PR까지 리뷰하면 구독 한도를 한 번에 쓴다.
        if pr.draft or pr.number in done or pr.created_at < since:
            continue
        # 릴리스 PR은 develop에 머지된 변경을 모은 것이다. main으로 가는 hotfix는 리뷰한다.
        if pr.head_ref == "develop" and pr.base_ref == "main":
            continue
        if settings.author_set and pr.author not in settings.author_set:
            continue
        log.info("리뷰: #%s %s", pr.number, pr.head_sha[:7])
        try:
            pipeline.run(pr, pr.head_sha, settings.dry_run, watch=True)
        except Exception:
            log.exception("리뷰 실패: #%s", pr.number)


def watch(
    settings: Settings,
    github: GitHubClient,
    pipeline: Pipeline,
    responder: Responder,
    store: Store,
) -> None:
    log.info("watch 시작: %s, dry_run=%s", settings.repo, settings.dry_run)
    while True:
        try:
            review_new(settings, github, pipeline, store)
            answer_calls(settings, github, pipeline, responder, store)
        except Exception:
            log.exception("polling 실패")
        time.sleep(settings.poll_interval)


def main() -> None:
    parser = argparse.ArgumentParser(prog="reviewbot")
    commands = parser.add_subparsers(dest="command", required=True)
    review = commands.add_parser("review", help="PR 하나를 리뷰한다")
    review.add_argument("number", type=int)
    review.add_argument("--sha", help="head 대신 리뷰할 commit (과거 시점 평가)")
    review.add_argument("--post", action="store_true", help="GitHub에 게시한다")
    reply = commands.add_parser("reply", help="호출 메시지에 대한 답변을 만든다")
    reply.add_argument("number", type=int)
    reply.add_argument("message")
    reply.add_argument("--thread", type=int, help="인라인 스레드의 첫 코멘트 id")
    reply.add_argument("--post", action="store_true", help="GitHub에 게시한다")
    commands.add_parser("watch", help="열린 PR을 polling하며 리뷰한다")
    commands.add_parser("feedback", help="게시한 코멘트의 답글과 반응을 수집한다")
    commands.add_parser("stats", help="쌓인 데이터를 요약한다")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    settings = Settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    store = Store(settings.data_dir)
    feedback_path = settings.data_dir / "feedback.jsonl"

    if args.command == "stats":
        rows = []
        if feedback_path.exists():
            rows = [json.loads(line) for line in feedback_path.read_text().splitlines()]
        print(stats.summarize(store.records(), rows))
        return

    github = GitHubClient(settings.repo, make_auth(settings))
    if args.command == "feedback":
        rows = feedback.collect(github.review_comments())
        feedback.save(rows, feedback_path)
        print(f"{len(rows)}개 -> {feedback_path}")
        return

    claude = ClaudeCode(settings)
    pipeline = Pipeline(settings, github, claude, store)
    responder = Responder(settings, github, claude, store)
    if args.command == "watch":
        watch(settings, github, pipeline, responder, store)
    elif args.command == "reply":
        print(responder.run(args.number, args.thread, args.message, dry_run=not args.post))
    else:
        pr = github.get(args.number)
        print(pipeline.run(pr, args.sha or pr.head_sha, dry_run=not args.post))
