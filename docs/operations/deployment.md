---
sidebar_position: 3
---

# 배포

Docker container 하나로 `reviewbot watch`를 실행합니다. webhook이 아니라 polling이므로 공개 주소가 필요 없습니다.

## 처음 켜기

1. GitHub App을 만들고 `REPO`에 설치합니다. 권한은 [환경 설정](configuration.md#github-권한)을 따르고, webhook은 끕니다.
2. App의 private key를 `secrets/github-app.pem`에 두고, container의 사용자(uid 1000)가 읽을 수 있게 합니다.
3. `data/`를 만들어 둡니다. Linux에서는 없는 폴더를 Docker가 root 소유로 만들어 container가 쓰지 못합니다.

   ```bash
   mkdir -p data secrets
   mv ~/Downloads/*.private-key.pem secrets/github-app.pem
   sudo chown -R 1000:1000 data secrets
   sudo chmod 400 secrets/github-app.pem
   ```

4. `claude setup-token`으로 구독 계정의 토큰을 발급합니다.
5. `.env.example`을 `.env`로 복사하고 채웁니다.

   ```bash
   CLAUDE_CODE_OAUTH_TOKEN=sk-ant-oat01-...
   GITHUB_APP_ID=123456
   DRY_RUN=false
   AUTHORS=           # 비우면 모든 작성자의 PR
   POLL_INTERVAL=60
   ```

6. 켭니다.

   ```bash
   docker compose up -d --build
   docker compose logs -f
   ```

업데이트는 `git pull` 후 `docker compose up -d --build`입니다.

## watch의 동작

- watch를 처음 켠 뒤에 올라온 PR만 자동으로 리뷰합니다. 그 전부터 열려 있던 PR은 `review <번호> --post`로 직접 리뷰합니다.
- draft는 리뷰하지 않습니다. watch를 켠 뒤에 만든 draft는 ready로 바뀌면 리뷰합니다.
- `develop`에서 `main`으로 가는 릴리스 PR은 자동으로 리뷰하지 않습니다. `main`으로 가는 hotfix PR은 리뷰합니다. 릴리스 PR도 `/reviewbot review`로 호출하면 리뷰합니다.
- 노트북이 꺼져 있던 동안 올라온 PR은 다시 켜졌을 때 리뷰합니다.
- 자동 전체 리뷰는 PR당 한 번입니다. 이후 commit에는 `/reviewbot`으로 호출받았을 때만 반응하고, `/reviewbot review`로 호출하면 전체 리뷰를 다시 합니다.
- **dry-run watch가 본 PR과 답한 호출도 처리한 것으로 기록됩니다.** 나중에 `DRY_RUN=false`로 바꿔도 다시 게시하지 않습니다. 게시하려면 `review <번호> --post`나 `reply ... --post`를 직접 실행합니다.
- 실패한 리뷰와 답변도 자동으로 재시도하지 않습니다. 로그에서 원인을 확인하고 직접 실행합니다.
- 기준 시각은 `data/watch_since`에 있습니다. 호출도 이 시각 뒤에 달린 것만 봅니다.

## 데이터와 비밀 값

- `data/` volume에 checkout, 실행 기록과 watch 상태가 남습니다. 지우면 기준 시각이 다음에 켠 시각으로 바뀌어, 그 전에 올라온 PR은 리뷰하지 않습니다.
- `.env`, `secrets/`와 `data/`는 커밋하지 않습니다. 이 저장소는 공개 저장소입니다.
- Claude 사용량은 토큰을 발급한 사람의 구독 한도에서 나갑니다.
- Claude Code 버전은 `Dockerfile`의 `CLAUDE_CODE_VERSION`으로 고정합니다. 올릴 때는 `review` 한 번을 dry-run으로 돌려 봅니다.
