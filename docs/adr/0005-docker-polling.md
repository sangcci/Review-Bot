# 0005. Docker에서 polling으로 운영한다

2026-12-17

## 배경

로컬 PC에서도 바로 돌릴 수 있어야 하고, webhook은 공개 주소가 필요하다.

## 결정

container 하나에서 `reviewbot watch`가 `POLL_INTERVAL`마다 GitHub를 조회한다.

## 근거

- 기본 `POLL_INTERVAL`은 300초이므로 리뷰 시작 지연은 최대 5분이다.
- server의 500줄 미만 PR은 머지까지 중앙값 7.6시간이 걸린다([개선 제안](../proposal.md)의 조사). 5분은 그 1.1%다.
- 그 대가로 공개 주소, TLS 인증서, webhook secret을 관리하지 않는다.

## 감수하는 점

PR이 열리고 리뷰가 시작되기까지 최대 polling 간격만큼 늦는다.
