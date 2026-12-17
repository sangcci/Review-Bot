---
sidebar_position: 1
---

# 로컬 테스트

외부 연동이 적은 순서로 확인합니다. 설정 값은 [환경 설정](configuration.md)을 따릅니다.

## 단위 테스트

로그인과 토큰 없이 실행합니다.

```bash
uv run pytest
```

## PR 하나 리뷰

호스트에 로그인된 Claude Code를 사용합니다. `--post`가 없으면 GitHub에 쓰지 않습니다.

```bash
uv run reviewbot review 219
```

결과는 터미널에 나오고 `data/runs/<run_id>/`에도 남습니다.

| 파일 | 볼 때 |
| --- | --- |
| `preview.md` | 게시될 모습을 볼 때 |
| `result.json` | 후보마다 분류 호출이 뭐라고 답했는지 볼 때 |
| `review.events.jsonl`, `classify.events.jsonl` | 봇이 어떤 파일을 읽고 무엇을 검색했는지 볼 때 |

## 답변 확인

```bash
# 인라인 스레드에서 호출받은 상황. --thread는 스레드 첫 코멘트의 id
uv run reviewbot reply 245 "/reviewbot 반영했습니다. 다시 봐주세요" --thread 4946197286

# PR 대화 탭에서 호출받은 상황
uv run reviewbot reply 245 "/reviewbot 이게 왜 문제인지 설명해 주세요"
```

스레드 id는 GitHub 코멘트 링크의 `#discussion_r` 뒤 숫자입니다.

## 과거 PR로 평가

사람 리뷰가 문제를 잡은 PR을, 그 코멘트가 달린 당시의 commit으로 돌립니다.

```bash
# 코멘트가 달린 commit 확인
gh api repos/JECT-Study/Billit-5th-Server/pulls/comments/4898823902 --jq .original_commit_id

uv run reviewbot review 219 --sha 073d8dfed1d80bed6930fce26f40ebd02cf60b7f
```

결과를 비교할 때 다음을 확인합니다.

- PR 본문은 현재 내용이 들어갑니다. 리뷰를 반영하며 본문을 고친 PR이면 봇에게 답을 알려 주는 셈입니다. GraphQL의 `userContentEdits`로 당시 본문을 확인합니다.
- billit-docs는 현재 main을 읽습니다. 리뷰 이후에 문서가 바뀌었을 수 있습니다.
- 사람이 잡은 문제가 다른 open PR이 있어야 생기는 문제인지 확인합니다. 봇은 다른 PR을 보지 않습니다.
- 같은 commit도 실행마다 지적이 달라집니다. 한 번의 결과로 프롬프트 변경을 판단하지 않습니다.

## Docker로 실행

상시 실행과 같은 이미지로 확인합니다. `.env`에 `CLAUDE_CODE_OAUTH_TOKEN`이 있어야 합니다.

```bash
docker compose build
docker compose run --rm reviewbot reviewbot review 219
```

## 문서 사이트

```bash
cd website
npm install
npm start    # http://localhost:3918
```
