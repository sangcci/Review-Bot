import json
import os
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from reviewbot.config import Settings


class ClaudeError(RuntimeError):
    pass


@dataclass(frozen=True)
class Call[T]:
    output: T
    metrics: dict[str, Any]


def parse_events[T: BaseModel](events: str, schema: type[T]) -> Call[T]:
    tools: Counter[str] = Counter()
    result: dict[str, Any] | None = None
    for line in events.splitlines():
        event = json.loads(line)
        if event["type"] == "assistant":
            for block in event["message"]["content"]:
                if block["type"] == "tool_use":
                    tools[block["name"]] += 1
        elif event["type"] == "result":
            result = event
    if result is None or result["is_error"] or "structured_output" not in result:
        raise ClaudeError(f"Claude Code 실행 실패: {result}")
    usage = result["usage"]
    return Call(
        output=schema.model_validate(result["structured_output"]),
        metrics={
            "duration_ms": result["duration_ms"],
            "num_turns": result["num_turns"],
            "cost_usd": result["total_cost_usd"],
            "input_tokens": usage["input_tokens"],
            "cache_creation_tokens": usage["cache_creation_input_tokens"],
            "cache_read_tokens": usage["cache_read_input_tokens"],
            "output_tokens": usage["output_tokens"],
            "tools": dict(tools),
        },
    )


def relativize(text: str, cwd: Path, add_dirs: list[Path]) -> str:
    """답변에 인용된 로컬 절대 경로를 지운다. 결과는 공개 PR에 게시될 수 있다."""
    text = text.replace(f"{cwd}/", "")
    for directory in add_dirs:
        text = text.replace(f"{directory}/", f"{directory.name}/")
    return text


class ClaudeCode:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        # GITHUB_TOKEN 같은 다른 환경 변수는 Claude Code 프로세스에 넘기지 않는다.
        self._env = {k: os.environ[k] for k in ("PATH", "HOME", "USER") if k in os.environ}
        if settings.claude_code_oauth_token:
            self._env["CLAUDE_CODE_OAUTH_TOKEN"] = settings.claude_code_oauth_token

    def run[T: BaseModel](
        self, prompt: str, schema: type[T], cwd: Path, add_dirs: list[Path], log: Path
    ) -> Call[T]:
        command = [
            "claude",
            "-p",
            "--model",
            self._settings.model,
            "--restricted",
            "--strict-mcp-config",
            "--mcp-config",
            json.dumps(
                {
                    "mcpServers": {
                        "git": {"command": sys.executable, "args": ["-m", "reviewbot.gittools"]}
                    }
                }
            ),
            "--tools",
            "Read,Grep,Glob",
            "--allowedTools",
            "mcp__git__git_log",
            "mcp__git__git_blame",
            "--no-session-persistence",
            "--output-format",
            "stream-json",
            "--verbose",
            "--json-schema",
            json.dumps(schema.model_json_schema()),
        ]
        for directory in add_dirs:
            command += ["--add-dir", str(directory)]
        with log.open("w") as out:
            process = subprocess.run(
                command,
                input=prompt,
                cwd=cwd,
                env=self._env,
                stdout=out,
                stderr=subprocess.PIPE,
                text=True,
                timeout=self._settings.claude_timeout,
            )
        if process.returncode != 0 and not log.stat().st_size:
            raise ClaudeError(f"claude 종료 코드 {process.returncode}: {process.stderr[-2000:]}")
        return parse_events(relativize(log.read_text(), cwd, add_dirs), schema)
