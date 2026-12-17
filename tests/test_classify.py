import pytest

from reviewbot.classify import label_of, split
from reviewbot.domain import Answer, Candidate, DocsStance, Label


def answer(
    docs: DocsStance,
    impact: bool,
    present: bool = True,
    introduced: bool = True,
    missing: bool = False,
    index: int = 0,
) -> Answer:
    return Answer(
        index=index,
        present=present,
        introduced=introduced,
        docs=docs,
        quote="",
        impact=impact,
        missing=missing,
        reason="이유",
    )


@pytest.mark.parametrize(
    ("docs", "impact", "expected"),
    [
        (DocsStance.DIFFERS, True, Label.REQUIRED),
        (DocsStance.DIFFERS, False, Label.SUGGESTION),
        (DocsStance.CONFLICT, True, Label.QUESTION),
        (DocsStance.CONFLICT, False, Label.QUESTION),
        (DocsStance.SILENT, True, Label.QUESTION),
        (DocsStance.SILENT, False, Label.SUGGESTION),
        (DocsStance.SAME, True, None),
        (DocsStance.SAME, False, None),
    ],
)
def test_label_from_docs_and_impact(docs: DocsStance, impact: bool, expected: Label | None) -> None:
    assert label_of(answer(docs, impact)) is expected


def test_absent_is_dropped_even_if_missing() -> None:
    assert label_of(answer(DocsStance.DIFFERS, True, present=False, missing=True)) is None


def test_not_introduced_is_dropped() -> None:
    assert label_of(answer(DocsStance.DIFFERS, True, introduced=False)) is None


@pytest.mark.parametrize("introduced", [True, False])
def test_missing_from_promised_scope_becomes_question(introduced: bool) -> None:
    a = answer(DocsStance.SAME, True, introduced=introduced, missing=True)
    assert label_of(a) is Label.QUESTION


def test_missing_does_not_downgrade_required() -> None:
    assert label_of(answer(DocsStance.DIFFERS, True, missing=True)) is Label.REQUIRED


def candidate(title: str) -> Candidate:
    return Candidate(file="A.kt", line=1, title=title, scenario=[], evidence=[], options=[])


def test_split_matches_answers_by_index() -> None:
    answers = [answer(DocsStance.SAME, True, index=1), answer(DocsStance.DIFFERS, True)]
    findings, dropped = split([candidate("a"), candidate("b")], answers)
    assert [(f.title, f.label) for f in findings] == [("a", Label.REQUIRED)]
    assert [d.candidate.title for d in dropped] == ["b"]


@pytest.mark.parametrize("indexes", [[0], [0, 0], [0, 2], [0, 1, 1]])
def test_split_rejects_incomplete_answers(indexes: list[int]) -> None:
    answers = [answer(DocsStance.DIFFERS, True, index=i) for i in indexes]
    with pytest.raises(ValueError):
        split([candidate("a"), candidate("b")], answers)
