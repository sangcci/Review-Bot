---
sidebar_position: 1
---

# 모듈 구조

전체 흐름은 [리뷰 봇 아키텍처](../architecture.md)에 있습니다. 이 문서는 코드를 고칠 때 필요한 모듈별 책임을 다룹니다.

```mermaid
flowchart TD
    cli["cli.py"] --> pipeline["pipeline.py<br/>전체 리뷰"]
    cli --> responder["responder.py<br/>호출 답변"]
    pipeline --> io["checkout.py, github.py,<br/>claude.py, store.py"]
    responder --> io
    pipeline --> rule["classify.py<br/>라벨 규칙"]
    rule --> domain
    pipeline --> text["prompts.py, publisher.py"]
    responder --> text
    text --> domain["domain.py"]
    io --> domain
```

모두 `src/reviewbot/`에 있습니다.

| 모듈 | 책임 | 두지 않는 것 |
| --- | --- | --- |
| `cli.py` | 명령 파싱, watch loop | 리뷰와 답변의 처리 순서 |
| `pipeline.py` | 전체 리뷰 한 번의 순서: checkout, 리뷰, 분류, 게시, 기록 | 문구 조립 |
| `classify.py` | 분류 호출의 답으로 라벨과 게시 여부를 결정 | I/O, LLM 호출 |
| `gittools.py` | 모델이 쓰는 읽기 전용 git 도구(MCP 서버). `claude`가 별도 프로세스로 실행 | 쓰기 명령, 셸 실행 |
| `citations.py` | 근거의 위치를 permalink와 해당 줄의 내용으로 변환 | Markdown 조립 |
| `responder.py` | 호출 판별, 답변 한 번의 순서 | 문구 조립 |
| `checkout.py` | git fetch, checkout, diff | GitHub API 호출 |
| `github.py` | GitHub API 호출과 응답을 `domain` 타입으로 변환 | git 명령 |
| `claude.py` | `claude -p` 실행, 이벤트 파싱, 지표 추출 | 프롬프트 |
| `prompts.py` | 지시문 | 출력 형식의 Markdown |
| `publisher.py` | 지적 선별, 코멘트와 답변의 Markdown 조립 | I/O |
| `diff.py` | diff에서 인라인 코멘트를 달 수 있는 줄 계산 | I/O |
| `store.py` | `data/`의 실행 기록과 watch 상태 | 집계 |
| `feedback.py`, `stats.py` | 게시 결과 수집, 요약 | |
| `domain.py` | 지적, 답변, 코멘트, PR 타입 | 다른 모듈 import |

## 경계

- GitHub에 쓰는 코드는 `GitHubClient.post_review`와 `GitHubClient.post_reply` 두 곳입니다. 다른 쓰기 경로를 만들지 않습니다.
- 리뷰 event는 `COMMENT`로 고정합니다. `tests/test_github.py`가 확인합니다.
- `GITHUB_TOKEN`은 `claude` 프로세스에 넘기지 않고, git에는 환경 변수로 넘겨 `.git/config`에 남기지 않습니다. checkout 폴더는 Claude가 읽는 폴더입니다.
- checkout은 `data/repos/code` 하나를 리뷰와 답변이 같이 씁니다. watch는 순서대로 하나씩 처리하므로, 병렬 처리를 넣으려면 checkout부터 나눠야 합니다.
