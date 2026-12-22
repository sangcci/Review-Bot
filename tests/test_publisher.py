from reviewbot.domain import (
    Candidate,
    CheckResult,
    Citation,
    Dropped,
    Evidence,
    Finding,
    Label,
    Option,
    PostedComment,
    Source,
)
from reviewbot.feedback import collect
from reviewbot.publisher import ci_text, render, select


def no_citation(_: Evidence) -> Citation | None:
    return None


def finding(label: Label, line: int = 3, options: list[Option] | None = None) -> Finding:
    values = {
        "label": label,
        "file": "A.java",
        "line": line,
        "title": "문제",
        "scenario": ["요청", "실패"],
        "evidence": [Evidence(note="근거", source=Source.PR_BODY, path="", start=0, end=0)],
        "options": options or [Option(method="방법", tradeoff="비용")],
    }
    return Finding.model_validate(values)


def test_limit_keeps_required_then_question():
    findings = [finding(Label.SUGGESTION), finding(Label.QUESTION), finding(Label.REQUIRED)]
    assert [f.label for f in select(findings, 2)] == [Label.REQUIRED, Label.QUESTION]


def test_line_outside_diff_goes_to_body():
    body, comments = render(
        "요약",
        [finding(Label.REQUIRED), finding(Label.QUESTION, line=99)],
        [],
        {"A.java": {3}},
        "r1",
        no_citation,
    )
    assert [c.line for c in comments] == [3]
    assert "`A.java:99`" in body
    assert "<!-- reviewbot:r1 -->" in comments[0].body


def test_multiple_options_render_as_table():
    options = [Option(method="a | b", tradeoff="x"), Option(method="c", tradeoff="y")]
    _, comments = render(
        "요약", [finding(Label.QUESTION, options=options)], [], {"A.java": {3}}, "r1", no_citation
    )
    assert "| a \\| b | x |" in comments[0].body


def test_scenario_and_evidence_are_collapsed():
    _, comments = render("요약", [finding(Label.REQUIRED)], [], {"A.java": {3}}, "r1", no_citation)
    body = comments[0].body
    assert "<details>\n<summary><b>시나리오</b></summary>\n\n1. 요청\n2. 실패\n\n</details>" in body
    assert "<details>\n<summary><b>근거</b></summary>\n\n**1. 근거**\n\n</details>" in body


def test_feedback_reads_label_from_rendered_comment():
    _, comments = render("요약", [finding(Label.REQUIRED)], [], {"A.java": {3}}, "r1", no_citation)
    posted = PostedComment(
        id=1,
        in_reply_to=None,
        author="bot",
        body=comments[0].body,
        created_at="t",
        url="u",
        path="A.java",
        outdated=False,
        thumbs_up=0,
        thumbs_down=0,
    )
    assert collect([posted])[0]["label"] == "필수"


def test_summary_lists_questions_and_dropped_candidates():
    question = finding(Label.QUESTION).model_copy(update={"title": "정해야 할 것"})
    required = finding(Label.REQUIRED).model_copy(update={"title": "고쳐야 할 것"})
    candidate = Candidate(
        file="B.java", line=7, title="헛짚은 것", scenario=[], evidence=[], options=[]
    )
    body, _ = render(
        "요약",
        [required, question],
        [Dropped(candidate=candidate, reason="이미 처리함")],
        {"A.java": {3}},
        "r1",
        no_citation,
    )
    assert "**사람이 판단할 것**\n- 정해야 할 것" in body
    assert "고쳐야 할 것" not in body
    assert "올리지 않은 후보 1개" in body
    assert "`B.java:7` 헛짚은 것\n  - 이미 처리함" in body


def test_code_evidence_renders_as_link_and_code_block():
    evidence = Evidence(note="먼저 탈퇴시킵니다", source=Source.CODE, path="a/B.kt", start=3, end=4)
    f = finding(Label.REQUIRED).model_copy(update={"evidence": [evidence]})
    citation = Citation(label="B.kt:3-4", url="https://x/B.kt#L3-L4", text="first()\nsecond()")
    _, comments = render("요약", [f], [], {"A.java": {3}}, "r1", lambda _: citation)
    assert (
        "**1. 먼저 탈퇴시킵니다**\n[B.kt:3-4](https://x/B.kt#L3-L4)\n```kotlin\nfirst()\nsecond()\n```"
        in comments[0].body
    )


def test_docs_evidence_renders_as_quote():
    evidence = Evidence(note="정책", source=Source.DOCS, path="policy/a.md", start=1, end=1)
    f = finding(Label.REQUIRED).model_copy(update={"evidence": [evidence]})
    citation = Citation(label="a.md:1", url="https://x/a.md", text="삭제하면 안내한다.")
    _, comments = render("요약", [f], [], {"A.java": {3}}, "r1", lambda _: citation)
    assert "[a.md:1](https://x/a.md)\n\n> 삭제하면 안내한다." in comments[0].body


def test_code_fence_is_longer_than_backticks_in_the_code():
    evidence = Evidence(note="예시", source=Source.CODE, path="a.kt", start=1, end=1)
    f = finding(Label.REQUIRED).model_copy(update={"evidence": [evidence]})
    citation = Citation(label="a.kt:1", url="u", text='val s = "```"')
    _, comments = render("요약", [f], [], {"A.java": {3}}, "r1", lambda _: citation)
    assert '````kotlin\nval s = "```"\n````' in comments[0].body


def test_ci_text_summarizes_each_check():
    results = [
        CheckResult(name="test", status="completed", conclusion="success"),
        CheckResult(name="lint", status="completed", conclusion="failure"),
        CheckResult(name="check", status="in_progress", conclusion=None),
    ]
    assert ci_text(results) == "test 통과, lint 실패, check 진행 중"
    assert ci_text(None) == ""
    assert ci_text([]) == ""


def test_summary_shows_ci_only_when_known():
    with_ci, _ = render("요약", [], [], {}, "r1", no_citation, ci="test 통과")
    without, _ = render("요약", [], [], {}, "r1", no_citation)
    assert "**CI:** test 통과" in with_ci
    assert "**CI:**" not in without


def test_summary_ends_with_the_notice_about_what_the_review_cannot_guarantee():
    body, _ = render("요약", [], [], {}, "r1", no_citation)
    assert body.split("\n\n")[-2].startswith("🤖 AI 리뷰입니다.")  # 마지막은 실행 표식
    assert "코드를 실행하지 않고" in body
    assert "매번 리뷰 결과가 달라질 수 있습니다" in body
    assert "직접 확인해주셔야 합니다" in body
    assert "docs/operations/review-reliability.md" in body
