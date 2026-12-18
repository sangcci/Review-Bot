import subprocess
from pathlib import Path

import pytest

from reviewbot.gittools import blame, log


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    def git(*args: str) -> None:
        subprocess.run(
            ["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@t", *args],
            check=True,
            capture_output=True,
        )

    git("init", "--quiet")
    (tmp_path / "A.kt").write_text("one\ntwo\n")
    git("add", ".")
    git("-c", "commit.gpgsign=false", "commit", "--quiet", "-m", "첫 커밋")
    (tmp_path / "A.kt").write_text("one\nchanged\n")
    git("-c", "commit.gpgsign=false", "commit", "--quiet", "-am", "두 번째 커밋")
    (tmp_path / "untracked.env").write_text("TOKEN=x")
    return tmp_path


def test_log_lists_commits_newest_first(repo: Path) -> None:
    lines = log(repo, "A.kt").splitlines()
    assert [line.split(" ", 3)[3] for line in lines] == ["두 번째 커밋", "첫 커밋"]


def test_blame_names_the_commit_of_each_line(repo: Path) -> None:
    lines = blame(repo, "A.kt", 1, 2).splitlines()
    assert len(lines) == 2
    assert lines[0] != lines[1].replace("changed", "one")  # 줄마다 다른 commit


@pytest.mark.parametrize(
    "path", ["", "--output=/tmp/x", "-p", "../x", "untracked.env", "없는파일.kt", "/etc/hosts"]
)
def test_only_files_in_the_commit_are_accepted(repo: Path, path: str) -> None:
    assert log(repo, path) == "이 commit에 없는 파일입니다."
    assert blame(repo, path, 1, 1) == "이 commit에 없는 파일입니다."


def test_blame_rejects_bad_range_and_caps_length(repo: Path) -> None:
    assert blame(repo, "A.kt", 0, 1) == "줄 범위가 올바르지 않습니다."
    assert blame(repo, "A.kt", 3, 2) == "줄 범위가 올바르지 않습니다."


def test_log_limit_is_capped(repo: Path) -> None:
    assert len(log(repo, "A.kt", limit=0).splitlines()) == 1
