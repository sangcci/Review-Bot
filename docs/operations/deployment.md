---
sidebar_position: 3
---

# 배포

Docker container 하나로 `reviewbot watch`를 실행합니다. webhook이 아니라 polling이므로 공개 주소가 필요 없습니다.

## 처음 켜기

1. `claude setup-token`으로 구독 계정의 토큰을 발급합니다.
2. `.env.example`을 `.env`로 복사하고 `CLAUDE_CODE_OAUTH_TOKEN`, `GITHUB_TOKEN`을 채웁니다.
3. `AUTHORS`를 본인 계정 하나로 두고 `DRY_RUN=false`로 실행해, PR 하나에서 리뷰와 `/reviewbot` 답변을 확인합니다.
4. 문제가 없으면 `AUTHORS`를 넓힙니다.

```bash
docker compose build
docker compose up -d
docker compose logs -f
```

## watch의 동작

- 전체 리뷰는 PR당 한 번입니다. 이후 commit에는 `/reviewbot`으로 호출받았을 때만 반응합니다.
- **dry-run watch가 본 PR과 답한 호출도 처리한 것으로 기록됩니다.** 나중에 `DRY_RUN=false`로 바꿔도 다시 게시하지 않습니다. 게시하려면 `review <번호> --post`나 `reply ... --post`를 직접 실행합니다.
- 실패한 리뷰와 답변도 자동으로 재시도하지 않습니다. 로그에서 원인을 확인하고 직접 실행합니다.
- 호출은 watch를 처음 켠 뒤에 달린 것만 봅니다. 기준 시각은 `data/watch_since`에 있습니다.

## 데이터와 비밀 값

- `data/` volume에 checkout, 실행 기록과 watch 상태가 남습니다. 지우면 열린 PR을 처음 보는 것으로 알고 다시 리뷰합니다.
- `.env`와 `data/`는 커밋하지 않습니다.
- Claude 사용량은 토큰을 발급한 사람의 구독 한도에서 나갑니다.
- Claude Code 버전은 `Dockerfile`의 `CLAUDE_CODE_VERSION`으로 고정합니다. 올릴 때는 `review` 한 번을 dry-run으로 돌려 봅니다.
