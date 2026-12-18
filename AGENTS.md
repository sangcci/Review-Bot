# 에이전트 작업 가이드

Python 3.12, uv, PyGithub와 Claude Code CLI를 사용합니다. billit-server의 PR을 리뷰해 코멘트를 남기고, 팀원이 `/reviewbot`으로 부르면 재확인하거나 설명하는 봇입니다.

## 문서 확인

[개발 가이드](docs/README.md)와 작업별 문서를 확인합니다. 지침이 없으면 기존 구현을 확인하고, 다른 저장소의 규칙을 임의로 적용하지 않습니다.

| 작업 | 읽을 문서 |
| --- | --- |
| 처리 흐름, 라벨 결정, 호출 방식과 봇의 권한 변경 | [아키텍처](docs/contributing/architecture.md) |
| 모듈 추가, 책임 이동과 의존 방향 변경 | [모듈 구조](docs/contributing/modules.md) |
| Python 코드 작성, 이름과 문구 | [코드 스타일](docs/contributing/code-style.md) |
| 프롬프트, 응답 스키마, 모델과 `claude` 옵션 변경 | [LLM 호출](docs/contributing/llm.md) |
| 테스트 작성과 수정 | [테스트 가이드](docs/contributing/testing.md) |
| 로컬에서 리뷰와 답변 실행 | [로컬 테스트](docs/operations/local-testing.md) |
| 환경 변수 추가와 변경 | [환경 설정](docs/operations/configuration.md) |
| 이미지 빌드와 상시 실행 | [배포](docs/operations/deployment.md) |
| 커밋 | [ADR 작성](docs/contributing/adr.md) |

## 변경 범위

- 봇은 제안만 하고 코드 수정, approve, resolve와 머지는 사람이 합니다. 봇에 쓰기 동작이나 도구를 추가하는 변경은 사용자와 합의한 뒤 진행합니다.
- billit-server와 billit-docs의 규칙을 프롬프트에 옮겨 적지 않습니다. 봇이 실행 중에 두 저장소를 읽게 합니다.
- 요청하지 않은 의존성, 추상화와 설정을 추가하지 않습니다.
- 커밋과 PR은 사용자가 요청한 범위에서 진행합니다.
- 커밋할 때는 그 커밋의 결정을 `docs/adr/`에 ADR 하나로 작성해 함께 담습니다.

## 실행과 검증

저장소 루트에서 실행합니다. 모두 통과한 뒤 작업을 마칩니다.

```bash
uv sync
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run pytest
```

`reviewbot review`, `reviewbot reply`, `reviewbot watch`는 Claude 구독 사용량을 쓰므로 필요한 만큼만 실행합니다. `--post`와 `DRY_RUN=false`는 GitHub에 코멘트를 게시하므로 사용자가 요청할 때만 사용합니다.
