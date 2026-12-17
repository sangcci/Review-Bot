from reviewbot.domain import Finding, Label, Option, PostedComment, Review
from reviewbot.feedback import collect
from reviewbot.publisher import render, select


def finding(label: Label, line: int = 3, options: list[Option] | None = None) -> Finding:
    values = {
        "label": label,
        "file": "A.java",
        "line": line,
        "title": "문제",
        "scenario": ["요청", "실패"],
        "evidence": ["근거"],
        "options": options or [Option(method="방법", tradeoff="비용")],
    }
    return Finding.model_validate(values)


def test_required_without_scenario_or_evidence_becomes_suggestion():
    for missing in ("scenario", "evidence"):
        selected = select([finding(Label.REQUIRED).model_copy(update={missing: []})], 5)
        assert selected[0].label is Label.SUGGESTION


def test_limit_keeps_required_then_question():
    findings = [finding(Label.SUGGESTION), finding(Label.QUESTION), finding(Label.REQUIRED)]
    assert [f.label for f in select(findings, 2)] == [Label.REQUIRED, Label.QUESTION]


def test_line_outside_diff_goes_to_body():
    review = Review(summary="요약", decisions=[], findings=[])
    body, comments = render(
        review, [finding(Label.REQUIRED), finding(Label.QUESTION, line=99)], {"A.java": {3}}, "r1"
    )
    assert [c.line for c in comments] == [3]
    assert "`A.java:99`" in body
    assert "<!-- reviewbot:r1 -->" in comments[0].body


def test_multiple_options_render_as_table():
    options = [Option(method="a | b", tradeoff="x"), Option(method="c", tradeoff="y")]
    review = Review(summary="요약", decisions=[], findings=[])
    _, comments = render(review, [finding(Label.QUESTION, options=options)], {"A.java": {3}}, "r1")
    assert "| a \\| b | x |" in comments[0].body


def test_feedback_reads_label_from_rendered_comment():
    review = Review(summary="요약", decisions=[], findings=[])
    _, comments = render(review, [finding(Label.REQUIRED)], {"A.java": {3}}, "r1")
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
