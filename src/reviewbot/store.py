import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


class Store:
    def __init__(self, root: Path) -> None:
        self.root = root
        self._runs = root / "runs.jsonl"
        self._replies = root / "replies.jsonl"
        self._since = root / "watch_since"

    def new_run(self, number: int, sha: str) -> tuple[str, Path]:
        run_id = f"{datetime.now(UTC):%Y%m%dT%H%M%S%fZ}-pr{number}-{sha[:7]}"
        path = (self.root / "runs" / run_id).resolve()
        path.mkdir(parents=True)
        return run_id, path

    def append(self, record: dict[str, Any]) -> None:
        with self._runs.open("a") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def records(self) -> list[dict[str, Any]]:
        if not self._runs.exists():
            return []
        return [json.loads(line) for line in self._runs.read_text().splitlines()]

    def attempted(self) -> set[int]:
        """자동 전체 리뷰를 이미 한 PR 번호. 이후의 리뷰는 호출받았을 때만 한다."""
        return {r["pr"] for r in self.records() if not r["dry_run"] or r["watch"]}

    def append_reply(self, record: dict[str, Any]) -> None:
        with self._replies.open("a") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def answered(self) -> set[int]:
        if not self._replies.exists():
            return set()
        records = [json.loads(line) for line in self._replies.read_text().splitlines()]
        return {r["comment_id"] for r in records if r["comment_id"] is not None}

    def watch_since(self) -> datetime:
        """watch를 처음 켠 시각. 그 전에 달린 호출에는 답하지 않는다."""
        if not self._since.exists():
            self._since.write_text(datetime.now(UTC).isoformat())
        return datetime.fromisoformat(self._since.read_text())
