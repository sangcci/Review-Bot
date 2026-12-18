---
sidebar_position: 3
---

# LLM 호출

Claude 호출은 `claude.py`의 `ClaudeCode`에서만 합니다. API를 직접 부르지 않고, 구독 계정으로 로그인한 Claude Code CLI를 headless로 실행합니다.

## 호출 구성

| 호출 | 언제 | 응답 모델 |
| --- | --- | --- |
| 리뷰 | 전체 리뷰마다 1번 | `Review` |
| 분류 | 리뷰에서 후보가 1개 이상일 때 1번 | `Classification` |
| 답변 | `/reviewbot` 호출마다 1번. recheck와 explain 중 무엇인지도 이 호출이 고름 | `Reply` |

## 실행 옵션

| 옵션 | 이유 |
| --- | --- |
| `--restricted` | 명령 실행 도구를 빼고 파일 접근을 작업 폴더와 `--add-dir`로 제한함 |
| `--tools Read,Grep,Glob` | 내장 도구는 읽기와 검색만 허용함. PR 내용은 신뢰할 수 없는 입력이므로 Bash를 주지 않음 |
| `--mcp-config`, `--allowedTools` | 읽기 전용 git 도구 `git_log`, `git_blame`만 추가함. `gittools.py`가 셸 없이 인자를 고정해 실행하고, checkout한 commit에 있는 파일만 받음 |
| `--strict-mcp-config` | 호스트에 등록된 MCP 서버를 쓰지 않음 |
| `--no-session-persistence` | 실행 간에 대화를 이어 가지 않음 |
| `--json-schema` | 응답 형식을 pydantic 모델로 강제함. 응답 텍스트를 직접 파싱하지 않음 |
| `--output-format stream-json` | 도구 호출까지 이벤트로 남기고, 마지막 이벤트에서 시간과 토큰을 읽음 |

## 프롬프트와 템플릿

- 모델은 내용만 필드로 채우고, Markdown은 `publisher.py`가 조립합니다. 코멘트 모양을 바꾸려면 프롬프트가 아니라 `publisher.py`를 고칩니다.
- 코드로 판단할 수 있는 규칙은 프롬프트에 맡기지 않습니다. 라벨과 게시 여부는 `classify.label_of`가, 지적 개수 제한은 `publisher.select`가, 답변의 근거 3개 제한은 `publisher.render_reply`가 합니다.
- 모델에 "이 지적이 중요한가", "올릴 만한가"를 묻지 않습니다. 코드와 문서를 읽으면 답할 수 있는 사실을 묻고, 판단 규칙은 `classify.py`에 둡니다.
- 근거의 인용문을 모델에 쓰게 하지 않습니다. 모델은 저장소, 경로, 줄 번호와 설명만 주고, 내용은 `citations.py`가 읽습니다. 읽은 내용은 공개 PR에 게시되므로 `Checkout.read`로 commit에 있는 파일만 읽고, 파일 시스템 경로로 직접 열지 않습니다.
- 리뷰 응답의 `data_flows`는 후보보다 먼저 채우는 필수 필드입니다. diff가 쓰거나 지우거나 바꾸는 데이터마다(행을 지우거나 바꾸면 그 행의 열마다), 그 데이터를 읽는 코드를 Grep으로 찾은 기록입니다. 검색어(`search`)를 비워 둘 수 없고, 읽는 코드(`readers`)의 경로와 줄은 `pipeline`이 checkout에서 확인해 `ungrounded`로 기록합니다. diff 밖에서 데이터를 읽는 코드가 조건을 어기는 문제는 diff만 읽어서는 보이지 않기 때문입니다.
- 모델이 쓰는 도구에는 쓰기와 실행이 없습니다. 테스트 실행이나 Bash가 필요하다고 느껴도 도구를 늘리기 전에 [ADR 0014](../adr/0014-data-flows-and-read-only-tools.md)의 이유를 확인합니다.
- 모델에 주는 diff에는 `diff.with_line_numbers`로 새 파일 기준 줄 번호를 붙입니다. 원본 diff를 그대로 주면 모델이 diff 파일 안의 줄 번호를 답합니다.
- 응답 스키마의 필드를 바꾸면 `prompts.py`, `publisher.py`와 테스트를 함께 고칩니다.
- 모델 출력에는 checkout의 절대 경로가 섞입니다. `claude.relativize`가 지웁니다. 출력은 공개 PR에 게시되므로 이 처리를 우회하는 경로를 만들지 않습니다.

## 평가

프롬프트, 응답 스키마나 모델을 바꾸면 정답을 아는 과거 PR로 전후를 비교합니다. 방법은 [로컬 테스트](../operations/local-testing.md#과거-pr로-평가)에 있습니다.

2026-12-17 기준 Sonnet 5.5로 확인한 내용입니다. 표본은 PR 2개이므로 경향으로만 봅니다.

- 같은 지적 12개를 5번씩 판정시켰을 때, `필수`를 `필수`로 낸 비율은 라벨을 리뷰 호출에 맡긴 방식이 10/30, 분류 호출과 코드로 나눈 방식이 30/30이었습니다([ADR 0009](../adr/0009-label-by-code.md)).
- 전체 리뷰 1번에 약 80~90초, 답변 1번에 약 25초가 걸렸습니다.
- server #219에서 사람이 잡았던 `push_device` 문제를 두 번 모두 찾았습니다. 라벨을 리뷰 호출에 맡기던 때에는 두 번 모두 사람이 단 `필수:`가 아니라 `질문:`이었습니다.
- server #245에서 사람 리뷰에 없던 정산 취소 우회 버그를 찾았습니다. 같은 버그를 다음 commit의 리뷰에서는 놓쳤습니다. 한 번 돌려 지적이 없다고 문제가 없는 것은 아닙니다.
- server #245에서 사람이 잡은 버그는 머지 전인 다른 PR(#232)과 합쳐야 생기는 문제여서 찾지 못했습니다. 봇은 다른 open PR을 보지 않습니다.
