---
sidebar_position: 2
---

# 환경 설정

`.env` 또는 환경 변수로 지정합니다. 예시는 저장소 루트의 `.env.example`에 있습니다. 빈 값은 지정하지 않은 것으로 봅니다.

| 변수 | 기본값 | 설명 |
| --- | --- | --- |
| `CLAUDE_CODE_OAUTH_TOKEN` | 없음 | `claude setup-token`으로 발급. 비우면 호스트에 로그인된 계정을 사용. Docker에서는 필수 |
| `GITHUB_APP_ID` | 없음 | 지정하면 GitHub App으로 인증하고 `GITHUB_TOKEN`보다 우선함 |
| `GITHUB_APP_PRIVATE_KEY_PATH` | `secrets/github-app.pem` | App의 private key 파일 |
| `GITHUB_TOKEN` | 없음 | App을 쓰지 않을 때의 인증. 공개 저장소의 dry-run `review`, `reply`는 둘 다 없어도 됨 |
| `REPO` | `JECT-Study/Billit-5th-Server` | 리뷰할 저장소 |
| `DOCS_REPO` | `JECT-Study/Billit-5th-Docs` | 정책서와 설계서를 읽을 저장소 |
| `MODEL` | `claude-sonnet-5-5` | 리뷰, 분류, 답변에 쓰는 모델 |
| `DRY_RUN` | `true` | `false`일 때 watch가 GitHub에 게시. `review`와 `reply`는 이 값과 관계없이 `--post`로 게시 |
| `AUTHORS` | 빈 값 (전체) | watch가 반응할 PR의 작성자. 쉼표로 구분 |
| `MAX_COMMENTS` | `10` | 전체 리뷰 한 번에 남길 지적의 최대 개수 |
| `TRIGGER` | `/reviewbot` | 이 문자열로 시작하는 팀원 코멘트를 호출로 봄 |
| `POLL_INTERVAL` | `300` | watch의 polling 간격(초) |
| `CLAUDE_TIMEOUT` | `900` | `claude` 호출 한 번의 제한 시간(초) |
| `DATA_DIR` | `data` | checkout과 실행 기록 위치 |

## GitHub 권한

App과 fine-grained token 모두 `REPO`에 대해 아래 권한만 줍니다.

| 권한 | 수준 |
| --- | --- |
| Contents | Read-only |
| Pull requests | Read and write |
| Issues | Read and write (PR 대화 탭의 코멘트) |
| Checks | Read-only (CI 결과. 없으면 CI를 표시하지 않고 리뷰는 그대로 진행) |

`DOCS_REPO`는 공개 저장소라 App을 설치하지 않고 인증 없이 읽습니다.
