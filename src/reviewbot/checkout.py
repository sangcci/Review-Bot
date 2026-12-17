import base64
import os
import subprocess
from collections.abc import Callable
from pathlib import Path


class Checkout:
    def __init__(self, repo: str, path: Path, token: Callable[[], str | None]) -> None:
        self.path = path
        self.repo = repo
        self._url = f"https://github.com/{repo}.git"
        self._token = token

    def _env(self) -> dict[str, str]:
        env = dict(os.environ)
        if token := self._token():
            # 토큰을 .git/config에 남기지 않는다. checkout은 Claude가 읽는 폴더다.
            basic = base64.b64encode(f"x-access-token:{token}".encode()).decode()
            env |= {
                "GIT_CONFIG_COUNT": "1",
                "GIT_CONFIG_KEY_0": "http.https://github.com/.extraheader",
                "GIT_CONFIG_VALUE_0": f"Authorization: Basic {basic}",
            }
        return env

    def _git(self, *args: str) -> str:
        return subprocess.run(
            ["git", "-C", str(self.path), *args],
            env=self._env(),
            check=True,
            capture_output=True,
            text=True,
        ).stdout

    def _ensure(self) -> None:
        if not (self.path / ".git").exists():
            self.path.mkdir(parents=True, exist_ok=True)
            self._git("init", "--quiet")
            self._git("remote", "add", "origin", self._url)

    def head(self) -> str:
        return self._git("rev-parse", "HEAD").strip()

    def read(self, path: str) -> str | None:
        """checkout한 commit에 있는 파일의 내용. 그런 파일이 없으면 None."""
        try:
            if self._git("cat-file", "-t", f"HEAD:{path}").strip() != "blob":
                return None
            return self._git("show", f"HEAD:{path}")
        except (subprocess.CalledProcessError, UnicodeDecodeError):
            return None

    def at_default_branch(self) -> Path:
        self._ensure()
        self._git("fetch", "--quiet", "origin", "HEAD")
        self._git("checkout", "--quiet", "--force", "--detach", "FETCH_HEAD")
        return self.path

    def at_pull(self, number: int, base_sha: str, sha: str) -> str:
        """PR의 sha를 checkout하고 base와의 diff를 반환한다."""
        self._ensure()
        self._git("fetch", "--quiet", "origin", base_sha, sha, f"refs/pull/{number}/head")
        self._git("checkout", "--quiet", "--force", "--detach", sha)
        return self._git("diff", f"{base_sha}...{sha}")
