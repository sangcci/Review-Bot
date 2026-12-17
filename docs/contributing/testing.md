---
sidebar_position: 4
---

# 테스트 가이드

## 범위

| 대상 | 방법 |
| --- | --- |
| diff 해석, 라벨 규칙, 지적 선별, 코멘트와 답변 템플릿 | 입력과 출력을 비교하는 단위 테스트 |
| `claude` 이벤트 파싱, 경로 제거 | 가상의 이벤트 문자열로 단위 테스트 |
| 호출 판별, 중복 답변 방지 | mock `GitHubClient`와 임시 폴더의 `Store` |
| `GitHubClient` | 리뷰 event가 `COMMENT`인지만 mock으로 확인 |
| `Checkout`, 실제 게시, watch loop | 자동 테스트 없음. [로컬 테스트](../operations/local-testing.md)로 확인 |

- 테스트에서 Claude와 GitHub API를 실제로 호출하지 않습니다.
- 리뷰 품질은 자동 테스트로 검증하지 않습니다. [과거 PR로 평가](../operations/local-testing.md#과거-pr로-평가)합니다.

## 작성

- 테스트 이름은 `test_<동작>` 형식의 영어로 씁니다. 예: `test_call_is_answered_once`
- 테스트 데이터는 가상의 코드와 문장을 씁니다.
