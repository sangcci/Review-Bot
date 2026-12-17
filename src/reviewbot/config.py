from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_ignore_empty=True, extra="ignore")

    claude_code_oauth_token: str | None = None
    github_token: str | None = None
    github_app_id: str | None = None
    github_app_private_key_path: Path = Path("secrets/github-app.pem")
    repo: str = "JECT-Study/Billit-5th-Server"
    docs_repo: str = "JECT-Study/Billit-5th-Docs"
    model: str = "claude-sonnet-5-5"
    dry_run: bool = True
    authors: str = ""
    max_comments: int = 10
    trigger: str = "/reviewbot"
    poll_interval: int = 300
    claude_timeout: int = 900
    data_dir: Path = Path("data")

    @property
    def author_set(self) -> frozenset[str]:
        return frozenset(a.strip() for a in self.authors.split(",") if a.strip())
