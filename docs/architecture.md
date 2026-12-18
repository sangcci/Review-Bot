---
slug: /architecture
sidebar_position: 2
sidebar_label: 리뷰 봇 아키텍처
---

# PR 리뷰 봇 아키텍처

봇은 읽고 말하고, 고치는 것과 approve는 사람이 한다.

## 1. 어디서 돌아가나

봇은 노트북의 Docker에서 돈다. GitHub가 노트북을 부르는 일은 없고, 노트북이 1분에 한 번 GitHub에 물어본다. 그래서 billit-server에 workflow 파일이나 webhook을 두지 않는다.

```mermaid
flowchart LR
    subgraph github["GitHub"]
        server["billit-server<br/>PR, 코멘트"]
        docsrepo["billit-docs<br/>정책서, 설계서, API 스펙"]
    end
    subgraph laptop["노트북"]
        watch["reviewbot<br/>Docker, watch"]
        secrets[("App private key<br/>Claude 구독 토큰")]
    end
    claude["Claude<br/>Sonnet 5.5, 구독 계정"]

    watch -->|1. 새 PR, 새 호출 있나?| server
    docsrepo -->|2. 읽기| watch
    watch -->|3. 리뷰, 분류, 답변| claude
    watch -->|"4. billit-reviewbot[bot]으로 코멘트"| server
    secrets -.-> watch

    classDef python fill:#0f766e,stroke:#0f766e,color:#ffffff
    classDef claude fill:#1b5192,stroke:#1b5192,color:#ffffff
    classDef store fill:#5b6b68,stroke:#5b6b68,color:#ffffff
    class watch python
    class claude claude
    class server,docsrepo,secrets store
```

| 자격 증명 | 두는 곳 | 쓰는 곳 |
| --- | --- | --- |
| GitHub App private key | 노트북의 `secrets/` | 1시간짜리 토큰을 발급받아 billit-server를 읽고 코멘트를 씀 |
| Claude 구독 토큰 | 노트북의 `.env` | Claude Code 실행 |
| 없음 | | billit-docs는 공개 저장소라 인증 없이 읽음 |

## 2. 기본 리뷰

watch를 켠 뒤에 올라온 PR을 한 번 전체 리뷰한다. LLM은 후보를 찾고 후보에 대한 사실을 답한다. 라벨을 정하는 것과 GitHub에 쓰는 것은 Python 코드다.

```mermaid
flowchart TD
    open["PR 생성<br/>작성자"]
    subgraph bot["reviewbot (Docker)"]
        prepare["1. 자료 준비<br/>PR checkout, diff 생성"]
        review["2. 리뷰<br/>Claude Code, 읽기 전용"]
        classify["3. 분류<br/>Claude Code, 읽기 전용<br/>후보마다 사실 5개에 답함"]
        label["4. 라벨 결정<br/>필수, 제안, 질문, 버림"]
        publish["5. 게시<br/>템플릿 조립, COMMENT 고정"]
    end
    docs[("docs 저장소<br/>정책서, 설계서, API 스펙")]
    data[("data/<br/>이벤트, 지적, 시간, 토큰")]
    author["6. 판단과 수정<br/>작성자"]
    merge["7. approve와 머지<br/>리뷰어"]

    open -->|"watch가 발견. draft와<br/>켜기 전의 PR은 제외"| prepare
    docs -->|읽기| prepare
    prepare --> review
    review -->|라벨 없는 후보| classify
    classify -->|사실 JSON| label
    label -->|지적, 버린 후보와 이유| publish
    publish -->|기록| data
    publish -->|요약 + 인라인 코멘트| author
    author --> merge

    classDef human fill:#13201f,stroke:#13201f,color:#ffffff
    classDef python fill:#0f766e,stroke:#0f766e,color:#ffffff
    classDef claude fill:#1b5192,stroke:#1b5192,color:#ffffff
    classDef store fill:#5b6b68,stroke:#5b6b68,color:#ffffff
    class open,author,merge human
    class prepare,label,publish python
    class review,classify claude
    class docs,data store
```

색은 담당을 나타낸다. 검정은 사람, 청록은 Python 코드, 파랑은 Claude Code (Sonnet 5.5), 회색은 자료와 저장이다. 2와 3에는 Read, Grep, Glob과 읽기 전용 git 조회(`git_log`, `git_blame`)만 있어서 코드를 고치거나 실행하거나 GitHub에 쓸 수 없다. 2는 후보를 쓰기 전에 diff가 바꾸는 데이터를 읽는 코드를 찾아 기록하고(`data_flows`), 요약에는 코드가 가져온 CI 결과가 붙는다.

### 라벨은 코드가 정한다

처음에는 리뷰 호출이 라벨을 붙이고 검증 호출이 올릴지를 정했다. 둘 다 프롬프트의 문장을 읽고 감으로 정하는 구조여서, 문제를 찾고도 결과가 달라졌다. server #245를 `a096a54`에서 리뷰했을 때 실제로 이렇게 됐다.

```text
1. 리뷰: records_deleted_at을 기록하지 않는 버그를 찾음. 설계서 근거도 맞음
2. 리뷰: 라벨을 "질문"으로 붙임
3. 검증: "코드 주석에 의도라고 적혀 있고, 설계 선택에 대한 질문이다" -> 삭제
4. 게시될 결과: 필수 0, 제안 0, 질문 0
```

그래서 "이게 필수인가"를 모델에 묻지 않는다. 분류 호출은 아래 질문에 답만 하고, 라벨은 `classify.py`가 정한다.

| 질문 | 답 |
| --- | --- |
| 1. 후보가 말하는 상태가 현재 코드에 있는가 | 예, 아니오 |
| 2. 이 diff가 만들거나 바꿨는가 | 예, 아니오 |
| 3. 문서는 뭐라고 하는가. PR 본문과 코드 주석은 문서가 아님 | 코드와 다름, 답 없음, 문서끼리 충돌, 코드와 같음 |
| 4. 사용자 응답이나 저장되는 데이터가 달라지는가 | 예, 아니오 |
| 5. PR이 하겠다고 한 범위인데 빠졌는가 | 예, 아니오 |

```mermaid
flowchart TD
    q1{"1. 현재 코드에 있나"}
    q2{"2. 이 diff가 만들었나"}
    q3{"3. 문서는?"}
    q4a{"4. 결과가 달라지나"}
    q4b{"4. 결과가 달라지나"}
    q5{"5. 하겠다고 하고 빠뜨렸나"}
    required["필수"]
    suggestion["제안"]
    question["질문"]
    drop["버림<br/>이유와 함께 요약에 표시"]

    q1 -->|아니오| drop
    q1 -->|예| q2
    q2 -->|아니오| q5
    q2 -->|예| q3
    q3 -->|코드와 다름| q4a
    q4a -->|예| required
    q4a -->|아니오| suggestion
    q3 -->|문서끼리 충돌| question
    q3 -->|답 없음| q4b
    q4b -->|예| question
    q4b -->|아니오| suggestion
    q3 -->|코드와 같음| q5
    q5 -->|예| question
    q5 -->|아니오| drop
```

측정 결과와 남은 한계는 [ADR 0009](adr/0009-label-by-code.md)에 있다.

## 3. 호출해서 다시 묻기

리뷰 이후에는 팀원이 `/reviewbot`으로 부를 때만 움직인다. 수정했다는 말이면 최신 코드로 재확인하고, 질문이면 설명한다. 둘 중 무엇인지는 봇이 메시지를 보고 고른다. 코멘트가 정확히 `/reviewbot review`이면 이 흐름 대신 최신 commit으로 [기본 리뷰](#2-기본-리뷰)를 다시 한다.

```mermaid
flowchart TD
    comment["/reviewbot 코멘트<br/>스레드 답글 또는 PR 대화 탭"]
    check["1. 호출 확인<br/>팀원인지, 이미 답했는지"]
    analyze["2. 코드 재분석<br/>최신 commit, 대화, docs"]
    recheck["재확인 템플릿<br/>해결됨, 일부 해결, 해결 안 됨"]
    explain["설명 템플릿<br/>답변, 예시, 근거"]
    post["3. 답글 게시<br/>호출한 스레드에"]
    person["4. 수정, 재호출, resolve<br/>사람"]

    comment --> check --> analyze
    analyze -->|고쳤어요, 다시 봐주세요| recheck
    analyze -->|왜 문제인가요?| explain
    recheck --> post
    explain --> post
    post --> person

    classDef human fill:#13201f,stroke:#13201f,color:#ffffff
    classDef python fill:#0f766e,stroke:#0f766e,color:#ffffff
    classDef claude fill:#1b5192,stroke:#1b5192,color:#ffffff
    class comment,person human
    class check,recheck,explain,post python
    class analyze claude
```

작성자가 고쳤다고 써도 봇은 최신 commit에서 시나리오가 재현되는지 직접 확인한다.

## 4. 답변 템플릿

PR #245로 dry-run한 실제 출력을 줄인 것이다. 각 답변에 24~28초가 걸렸다.

### 고쳐진 경우

> 팀원: `/reviewbot 반영했습니다. 다시 봐주세요`

> **재확인: 해결됨 (`a096a54` 기준)**
>
> 비로그인 참여자를 먼저 탈퇴로 바꾼 뒤 같은 트랜잭션에서 삭제하므로, 비로그인 참여자끼리의 송금 관계는 더는 남지 않습니다.
>
> **근거**
>
> - `WithdrawMemberUseCase.kt:111`
> - `WithdrawMemberUseCase.kt:112`
>
> AI 답변. resolve와 approve는 사람이 정합니다.

### 고쳤다고 했지만 안 고쳐진 경우

> 팀원: `/reviewbot 정산 취소 문제 고쳤습니다. 다시 봐주세요`

> **재확인: 해결 안 됨 (`a096a54` 기준)**
>
> 현재 head에는 이 문제를 막는 변경이 없습니다. 수정 커밋이 푸시되었는지 확인해 주세요.
>
> **아직 재현되는 시나리오**
>
> 1. 서연이 30,000원 수령을 확인합니다.
> 2. 송금인 지훈과 수령인 서연이 모두 탈퇴합니다.
> 3. 수령 확인된 송금 행이 삭제됩니다.
> 4. 관리자가 취소를 요청하면 정산이 `CANCELED`로 바뀝니다.
>
> **남은 일**
>
> - 수령 확인이 있었다는 사실을 정산에 저장하고 취소 판단에서 확인
> - 90일 배치의 같은 경로도 막기
> - 409를 반환하는 회귀 테스트 추가
>
> AI 답변. resolve와 approve는 사람이 정합니다.

### 설명을 요청한 경우

> 팀원: `/reviewbot 무슨 말인지 잘 모르겠어요. 예를 들어서 설명해 주세요`

> **설명**
>
> 서버는 "이미 돈을 받은 정산인가"를 수령 확인된 송금 행이 남아 있는지로만 판단합니다. 그 행이 지워지면 돈이 오간 정산도 취소할 수 있게 됩니다.
>
> **예를 들면**
>
> 1. 지훈이 서연에게 30,000원을 보내고, 서연이 수령 확인을 누릅니다.
> 2. 이때 관리자 민지가 취소를 누르면 409로 거절됩니다.
> 3. 지훈과 서연이 차례로 탈퇴하고, 30,000원 송금 행이 삭제됩니다.
> 4. 민지가 다시 취소를 누르면, 아까는 거절되던 취소가 성공합니다.
>
> **근거**
>
> - `CancelSettlementUseCase.kt:61`
> - `SettlementRepositoryAdapter.kt:130`
>
> AI 답변. resolve와 approve는 사람이 정합니다.

## 5. 봇과 사람의 경계

| 하는 일 | 누가 | 지키는 방법 |
| --- | --- | --- |
| 코드와 문서 읽기 | 봇 | Claude Code를 `--restricted`, Read, Grep, Glob으로 실행 |
| 코멘트 게시 | 봇 | Python 코드만 게시하고 리뷰 event는 `COMMENT`로 고정 |
| 봇 호출 | 팀원 | OWNER, MEMBER, COLLABORATOR의 코멘트에만 반응 |
| 코드 수정, commit | 사람 | 봇에 수정 도구가 없음 |
| resolve, approve, 머지 | 사람 | 봇에 해당 동작을 구현하지 않음 |
