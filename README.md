# billit-reviewbot

Claude Code로 PR을 리뷰하고 제안 코멘트를 남기는 봇입니다. 코드 수정, approve, 머지는 사람이 합니다.

## 구조

```text
Trigger   review 명령 또는 watch polling (watch를 켠 뒤 올라온 PR)
   |
Context   PR commit checkout, diff 생성, docs 저장소 checkout     checkout.py
   |
Review    claude -p (Read, Grep, Glob만 허용), 라벨 없는 후보     claude.py, prompts.py
   |
Classify  claude -p, 후보마다 사실에 답함                        claude.py, prompts.py
   |
Label     답으로 필수, 제안, 질문, 버림을 결정                   classify.py
   |
Publish   개수 제한, COMMENT 리뷰 게시                           publisher.py, github.py
   |
Log       실행 기록과 지표 저장                                  store.py
```

Claude Code는 `--restricted`로 실행하므로 명령 실행과 파일 수정 도구가 없습니다. GitHub에는 Python 코드만 쓰고, 리뷰 event는 `COMMENT`로 고정합니다.

## 리뷰의 한계

봇은 코드를 실행하지 않고 읽어서 확인하며, 실행마다 결과가 달라질 수 있습니다. 어떤 상황에서 믿을 만하고 어떤 상황에서 놓치거나 틀리기 쉬운지는 [리뷰 신뢰도](docs/operations/review-reliability.md)에 상, 중, 하로 정리했습니다. 리뷰어는 이 목록을 보고 직접 볼 부분을 정합니다.

## 봇 호출

리뷰 스레드의 답글이나 PR 대화 탭에 `/reviewbot`으로 시작하는 코멘트를 답니다. 저장소의 OWNER, MEMBER, COLLABORATOR만 호출할 수 있습니다.

| 호출 예 | 답변 |
| --- | --- |
| `/reviewbot 반영했습니다. 다시 봐주세요` | 재확인: 해결됨, 일부 해결, 해결 안 됨 중 하나와 재현 시나리오, 남은 일 |
| `/reviewbot 이게 왜 문제인지 설명해 주세요` | 설명: 답변, 구체적인 예, 근거 |
| `/reviewbot review` | 최신 commit으로 전체 리뷰를 다시 함. 코멘트 내용이 정확히 이 두 단어일 때만 |

## Docker로 실행

1. `claude setup-token`으로 구독 계정의 토큰을 발급합니다.
2. `.env.example`을 `.env`로 복사하고 `CLAUDE_CODE_OAUTH_TOKEN`을 채웁니다. 코멘트를 게시하려면 GitHub App 또는 `GITHUB_TOKEN`도 설정합니다. 순서는 [배포 가이드](docs/operations/deployment.md)에 있습니다.
3. 실행합니다.

```bash
docker compose build

# PR 하나를 dry-run
docker compose run --rm reviewbot reviewbot review 219

# 상시 실행 (watch)
docker compose up -d
docker compose logs -f
```

`DRY_RUN=true`(기본값)이면 watch는 GitHub에 쓰지 않고 `data/`에만 저장합니다. `review`는 `--post`를 붙일 때만 게시합니다.

## 명령

| 명령 | 하는 일 |
| --- | --- |
| `reviewbot review <번호>` | PR 하나를 리뷰하고 결과를 출력 |
| `reviewbot review <번호> --sha <commit>` | 과거 commit 시점으로 리뷰 (평가용). docs 저장소는 현재 시점 |
| `reviewbot review <번호> --post` | 리뷰를 GitHub에 게시 |
| `reviewbot reply <번호> "<메시지>"` | 호출에 대한 답변을 만들어 출력. 인라인 스레드면 `--thread <첫 코멘트 id>`, 게시는 `--post` |
| `reviewbot watch` | polling. watch를 켠 뒤 올라온 PR을 한 번 전체 리뷰하고, 이후에는 호출받았을 때 답변 |
| `reviewbot feedback` | 게시한 인라인 코멘트의 답글, 반응, outdated 여부를 수집 |
| `reviewbot stats` | 실행 기록과 feedback 요약 |

## 데이터

```text
data/
├── runs.jsonl                  실행 1회당 1줄: PR, commit, 모델, 시간, 토큰, 도구 호출 수, 지적 수
├── replies.jsonl               답변 1회당 1줄: 호출 메시지, 종류, 판정, 시간, 토큰
├── feedback.jsonl              게시한 코멘트 1개당 1줄: 표지, 답글, 반응, outdated
├── repos/                      checkout
└── runs/<run_id>/
    ├── pr.diff                 리뷰한 diff
    ├── review.events.jsonl     Claude Code 전체 이벤트 (읽은 파일, 검색어 포함)
    ├── classify.events.jsonl
    ├── result.json             찾은 후보, 분류 답과 이유, 최종 선택
    └── preview.md              게시했거나 게시할 내용
```

## 문서

아키텍처 문서는 `docs/`에 있고, `website/`의 Docusaurus로 봅니다.

```bash
cd website
npm install
npm start    # http://localhost:3918
```

## 개발

```bash
uv sync
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run pytest
```
