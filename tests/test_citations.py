import subprocess
from pathlib import Path

import pytest

from reviewbot.checkout import Checkout
from reviewbot.citations import resolver
from reviewbot.domain import Evidence, Source


@pytest.fixture
def checkout(tmp_path: Path) -> Checkout:
    (tmp_path / "secret.env").write_text("TOKEN=outside")
    repo = tmp_path / "repo"
    (repo / "policy").mkdir(parents=True)
    (repo / "A.kt").write_text("".join(f"line{i}\n" for i in range(1, 31)))
    (repo / "policy" / "user.md").write_text("첫 줄\n둘째 줄\n")

    def git(*args: str) -> None:
        subprocess.run(
            ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *args],
            check=True,
            capture_output=True,
        )

    git("init", "--quiet")
    git("add", ".")
    git("-c", "commit.gpgsign=false", "commit", "--quiet", "-m", "init")
    (repo / "untracked.env").write_text("TOKEN=untracked")
    return Checkout("owner/repo", repo, lambda: None)


def evidence(path: str, start: int = 3, end: int = 4, source: Source = Source.CODE) -> Evidence:
    return Evidence(note="설명", source=source, path=path, start=start, end=end)


def test_reads_lines_and_links_to_the_commit(checkout: Checkout) -> None:
    citation = resolver(checkout, checkout)(evidence("A.kt"))
    assert citation is not None
    assert citation.text == "line3\nline4"
    assert citation.label == "A.kt:3-4"
    assert citation.url == f"https://github.com/owner/repo/blob/{checkout.head()}/A.kt#L3-L4"


def test_markdown_link_opens_as_plain_text(checkout: Checkout) -> None:
    citation = resolver(checkout, checkout)(evidence("docs/policy/user.md", 2, 2, Source.DOCS))
    assert citation is not None
    assert citation.text == "둘째 줄"
    assert citation.url.endswith("/policy/user.md?plain=1#L2")


def test_long_range_is_capped(checkout: Checkout) -> None:
    citation = resolver(checkout, checkout)(evidence("A.kt", 1, 30))
    assert citation is not None
    assert citation.label == "A.kt:1-15"


@pytest.mark.parametrize(
    "path",
    ["../secret.env", "untracked.env", ".git/config", "/etc/hosts", "policy", "없는파일.kt", ""],
)
def test_only_files_in_the_commit_are_read(checkout: Checkout, path: str) -> None:
    assert resolver(checkout, checkout)(evidence(path, 1, 1)) is None


@pytest.mark.parametrize("start", [0, 31])
def test_line_outside_the_file_is_rejected(checkout: Checkout, start: int) -> None:
    assert resolver(checkout, checkout)(evidence("A.kt", start, start)) is None


def test_pr_body_has_no_citation(checkout: Checkout) -> None:
    assert resolver(checkout, checkout)(evidence("", 0, 0, Source.PR_BODY)) is None
