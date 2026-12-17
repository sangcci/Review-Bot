---
sidebar_position: 3
---

# LLM 호출

Claude 호출은 `claude.py`의 `ClaudeCode`에서만 합니다. API를 직접 부르지 않고, 구독 계정으로 로그인한 Claude Code CLI를 headless로 실행합니다.

## 호출 구성

| 호출 | 언제 | 응답 모델 |
| --- | --- | --- |
| 리뷰 | 전체 리뷰마다 1번 | `Review` |
| 검증 | 리뷰에서 지적이 1개 이상일 때 1번 | `Verification` |
| 답변 | `/reviewbot` 호출마다 1번. recheck와 explain 중 무엇인지도 이 호출이 고름 | `Reply` |

## 실행 옵션

| 옵션 | 이유 |
| --- | --- |
| `--restricted` | 명령 실행 도구를 빼고 파일 접근을 작업 폴더와 `--add-dir`로 제한함 |
| `--tools Read,Grep,Glob` | 읽기와 검색만 허용함. PR 내용은 신뢰할 수 없는 입력이므로 도구를 늘리지 않음 |
| `--strict-mcp-config` | 호스트에 등록된 MCP 서버를 쓰지 않음 |
| `--no-session-persistence` | 실행 간에 대화를 이어 가지 않음 |
| `--json-schema` | 응답 형식을 pydantic 모델로 강제함. 응답 텍스트를 직접 파싱하지 않음 |
| `--output-format stream-json` | 도구 호출까지 이벤트로 남기고, 마지막 이벤트에서 시간과 토큰을 읽음 |

## 프롬프트와 템플릿

- 모델은 내용만 필드로 채우고, Markdown은 `publisher.py`가 조립합니다. 코멘트 모양을 바꾸려면 프롬프트가 아니라 `publisher.py`를 고칩니다.
- 코드로 판단할 수 있는 규칙은 프롬프트에 맡기지 않습니다. 시나리오나 근거가 없는 `필수:`를 `제안:`으로 내리는 일과 지적 개수 제한은 `publisher.select`가, 답변의 근거 3개 제한은 `publisher.render_reply`가 합니다.
- 응답 스키마의 필드를 바꾸면 `prompts.py`, `publisher.py`와 테스트를 함께 고칩니다.
- 모델 출력에는 checkout의 절대 경로가 섞입니다. `claude.relativize`가 지웁니다. 출력은 공개 PR에 게시되므로 이 처리를 우회하는 경로를 만들지 않습니다.

## 평가

프롬프트, 응답 스키마나 모델을 바꾸면 정답을 아는 과거 PR로 전후를 비교합니다. 방법은 [로컬 테스트](../operations/local-testing.md#과거-pr로-평가)에 있습니다.

2026-12-17 기준 Sonnet 5.5로 확인한 내용입니다. 표본은 PR 2개이므로 경향으로만 봅니다.

- 전체 리뷰 1번에 약 80~90초, 답변 1번에 약 25초가 걸렸습니다.
- server #219에서 사람이 잡았던 `push_device` 문제를 두 번 모두 찾았습니다. 두 번 모두 사람이 단 `필수:`가 아니라 `질문:`이었습니다.
- server #245에서 사람 리뷰에 없던 정산 취소 우회 버그를 찾았습니다. 같은 버그를 다음 commit의 리뷰에서는 놓쳤습니다. 한 번 돌려 지적이 없다고 문제가 없는 것은 아닙니다.
- server #245에서 사람이 잡은 버그는 머지 전인 다른 PR(#232)과 합쳐야 생기는 문제여서 찾지 못했습니다. 봇은 다른 open PR을 보지 않습니다.
