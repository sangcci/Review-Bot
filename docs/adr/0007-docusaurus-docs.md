# 0007. 문서는 저장소 안에 두고 Docusaurus로 본다

2026-12-17

## 배경

제안서, 아키텍처, 개발 가이드를 한곳에서 읽을 수 있어야 한다. billit-docs가 이미 Docusaurus를 쓴다.

## 결정

Markdown과 Mermaid로 쓰고 `website/`의 Docusaurus가 `docs/`, `README.md`, `AGENTS.md`를 그대로 읽는다.

## 근거

- 제안서, 아키텍처, 가이드와 ADR 20개 페이지와 Mermaid 다이어그램 5개를 명령 하나(`npm start`)로 본다.
- `README.md`와 `AGENTS.md`를 사이트용으로 복사한 파일은 0개다. 내용이 두 벌로 갈라지지 않는다.
- billit-docs와 같은 Docusaurus 3.10.2라서 팀이 새로 익힐 도구가 없다.

## 감수하는 점

Python 저장소에 Node 의존성이 생긴다.
