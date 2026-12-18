"""모델이 쓰는 읽기 전용 git 도구. MCP 서버로 실행하며, 셸을 거치지 않고 인자를 고정해 부른다."""

import subprocess
from pathlib import Path

from mcp.server.mcpserver import MCPServer

MAX_OUTPUT = 6000
MAX_LOG = 30
MAX_BLAME_LINES = 40


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=30, check=False
    )


def _tracked(repo: Path, path: str) -> bool:
    """checkout한 commit에 있는 파일인지. `-`로 시작하는 값은 git 옵션이 되므로 거부한다."""
    return (
        bool(path)
        and not path.startswith("-")
        and _git(repo, "cat-file", "-e", f"HEAD:{path}").returncode == 0
    )


def log(repo: Path, path: str, limit: int = 10) -> str:
    if not _tracked(repo, path):
        return "이 commit에 없는 파일입니다."
    limit = max(1, min(limit, MAX_LOG))
    result = _git(
        repo, "log", f"-n{limit}", "--date=short", "--format=%h %ad %an %s", "HEAD", "--", path
    )
    return result.stdout[:MAX_OUTPUT] or "이력이 없습니다."


def blame(repo: Path, path: str, start: int, end: int) -> str:
    if not _tracked(repo, path):
        return "이 commit에 없는 파일입니다."
    if start < 1 or end < start:
        return "줄 범위가 올바르지 않습니다."
    end = min(end, start + MAX_BLAME_LINES - 1)
    result = _git(repo, "blame", "--date=short", "-L", f"{start},{end}", "HEAD", "--", path)
    return (result.stdout or result.stderr)[:MAX_OUTPUT]


def main() -> None:
    repo = Path.cwd()
    app = MCPServer("git")

    @app.tool()
    def git_log(path: str, limit: int = 10) -> str:
        """파일의 변경 이력(commit, 날짜, 작성자, 제목)을 최근 순으로 반환한다. 최대 30개."""
        return log(repo, path, limit)

    @app.tool()
    def git_blame(path: str, start: int, end: int) -> str:
        """파일의 줄 범위마다 그 줄을 마지막으로 바꾼 commit, 날짜, 작성자를 반환한다. 최대 40줄."""
        return blame(repo, path, start, end)

    app.run()


if __name__ == "__main__":
    main()
