# 0017. 아키텍처 문서를 contributing으로 옮기고 문서 컨벤션에 맞춘다

2026-12-18

## 배경

아키텍처 문서가 `docs/architecture.md`에 있어서 개발 가이드(`docs/README.md`)와 `AGENTS.md`의 문서 확인 표에 연결되지 않았다. 문장은 해라체였고, 제목에 번호가 있었으며, 라벨을 코드가 정하게 된 경위가 본문에 들어 있었다. billit-server는 같은 종류의 문서를 `docs/contributing/architecture.md`에 두고, [문서 컨벤션](https://github.com/JECT-Study/Billit-5th-Server/blob/develop/docs/contributing/documentation.md)에 맞춰 쓴다.

## 결정

- `docs/architecture.md`를 `docs/contributing/architecture.md`로 옮긴다. 주소(`/architecture`)는 그대로 둔다.
- 개발 가이드와 `AGENTS.md`의 문서 확인 표에 이 문서를 추가한다. 사이드바에서 별도 항목을 없애고 개발 아래에서 보이게 한다.
- 문서 컨벤션에 맞춰 본문을 고친다. 본문을 합니다체로 쓰고, 제목에서 번호를 뺀다. 경위(#245에서 검증이 진짜 버그를 지운 일)는 [ADR 0009](0009-label-by-code.md)에만 두고, 응답 시간처럼 규칙이 아닌 값은 뺀다. 실행 위치, 흐름도, 라벨 규칙과 답변 형식 예시는 그대로 둔다.

## 근거

- 개발 가이드가 연결하는 문서만 작업 전에 읽힌다. 아키텍처 문서가 표에 없으면 처리 흐름을 바꾸는 작업이 문서를 확인하지 않는다.
- 경위와 측정은 ADR이 맡으므로 아키텍처 문서에서 같은 이야기를 반복하지 않는다.

## 감수하는 점

- billit-server 문서 컨벤션을 이 저장소에 그대로 적용했다. 이 저장소에 아키텍처 문서의 작성 가이드가 따로 없어서, 가장 가까운 기준을 골랐다. 이 저장소만의 작성 규칙이 정해지면 다시 맞춘다.
- 흐름도의 노드 수와 표 형식은 바꾸지 않았다. billit-docs의 예시 블록 가이드는 흐름도 노드를 7개 이하로 정하지만, 이 저장소의 기본 리뷰 흐름도는 이를 넘는다.
