"""분류 호출의 답으로 라벨을 정한다. LLM은 사실만 답하고, 올릴지와 라벨은 여기서 정한다."""

from reviewbot.domain import Answer, Candidate, DocsStance, Dropped, Finding, Label


def label_of(answer: Answer) -> Label | None:
    """라벨을 반환한다. None이면 게시하지 않는다."""
    if not answer.present:
        return None
    label = _by_docs(answer) if answer.introduced else None
    if label is None and answer.missing:
        return Label.QUESTION
    return label


def _by_docs(answer: Answer) -> Label | None:
    match answer.docs:
        case DocsStance.DIFFERS:
            return Label.REQUIRED if answer.impact else Label.SUGGESTION
        case DocsStance.CONFLICT:
            return Label.QUESTION
        case DocsStance.SILENT:
            return Label.QUESTION if answer.impact else Label.SUGGESTION
        case DocsStance.SAME:
            return None


def split(
    candidates: list[Candidate], answers: list[Answer]
) -> tuple[list[Finding], list[Dropped]]:
    by_index = {a.index: a for a in answers}
    if len(answers) != len(candidates) or set(by_index) != set(range(len(candidates))):
        raise ValueError(
            f"후보 {len(candidates)}개와 분류 결과의 index가 맞지 않습니다: "
            f"{[a.index for a in answers]}"
        )
    findings: list[Finding] = []
    dropped: list[Dropped] = []
    for i, candidate in enumerate(candidates):
        label = label_of(by_index[i])
        if label is None:
            dropped.append(Dropped(candidate=candidate, reason=by_index[i].reason))
        else:
            findings.append(Finding(**candidate.model_dump(), label=label))
    return findings, dropped
