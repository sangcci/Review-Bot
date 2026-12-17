from reviewbot.domain import Finding, InlineComment, Label, Reply, ReplyKind, Review

MARKER = "<!-- reviewbot:{run_id} -->"
_MAX_REPLY_EVIDENCE = 3
_PRIORITY = {Label.REQUIRED: 0, Label.QUESTION: 1, Label.SUGGESTION: 2}


def select(findings: list[Finding], limit: int) -> list[Finding]:
    adjusted = [
        f.model_copy(update={"label": Label.SUGGESTION})
        if f.label is Label.REQUIRED and not (f.scenario and f.evidence)
        else f
        for f in findings
    ]
    return sorted(adjusted, key=lambda f: _PRIORITY[f.label])[:limit]


def _cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|")


def _text(finding: Finding) -> str:
    parts = [f"**{finding.label}: {finding.title}**"]
    if finding.scenario:
        steps = "\n".join(f"{i}. {step}" for i, step in enumerate(finding.scenario, 1))
        parts.append(f"**시나리오**\n{steps}")
    if finding.evidence:
        parts.append("**근거**\n" + "\n".join(f"- {e}" for e in finding.evidence))
    if len(finding.options) == 1:
        option = finding.options[0]
        parts.append(f"**수정 방향**\n{option.method} ({option.tradeoff})")
    elif finding.options:
        rows = [f"| {_cell(o.method)} | {_cell(o.tradeoff)} |" for o in finding.options]
        table = "\n".join(["| 방법 | 트레이드 오프 |", "| --- | --- |", *rows])
        parts.append(f"**선택지**\n\n{table}")
    parts.append("<sub>🤖 AI 리뷰. 반영 여부는 작성자가 정합니다.</sub>")
    return "\n\n".join(parts)


def _summary(review: Review, findings: list[Finding]) -> str:
    parts = [f"**변경 요약**\n{review.summary}"]
    if review.decisions:
        parts.append("**사람이 판단할 것**\n" + "\n".join(f"- {d}" for d in review.decisions))
    counts = ", ".join(f"{label} {sum(f.label is label for f in findings)}" for label in Label)
    parts.append(f"**지적:** {counts}")
    parts.append("<sub>🤖 AI 리뷰. 반영 여부와 수정, approve는 사람이 정합니다.</sub>")
    return "\n\n".join(parts)


def render(
    review: Review, findings: list[Finding], lines: dict[str, set[int]], run_id: str
) -> tuple[str, list[InlineComment]]:
    marker = MARKER.format(run_id=run_id)
    comments: list[InlineComment] = []
    outside: list[str] = []
    for f in findings:
        if f.line in lines.get(f.file, set()):
            comments.append(InlineComment(path=f.file, line=f.line, body=f"{_text(f)}\n\n{marker}"))
        else:
            outside.append(f"`{f.file}:{f.line}`\n\n{_text(f)}")
    sections = [_summary(review, findings), *outside]
    return "\n\n---\n\n".join(sections) + f"\n\n{marker}", comments


def preview(body: str, comments: list[InlineComment]) -> str:
    return "\n\n".join([body, *(f"[{c.path}:{c.line}]\n{c.body}" for c in comments)])


def render_reply(reply: Reply, sha: str, run_id: str) -> str:
    if reply.kind is ReplyKind.RECHECK:
        parts = [f"**재확인: {reply.status}** (`{sha[:7]}` 기준)", reply.answer]
        scenario_title = "아직 재현되는 시나리오"
    else:
        parts = [f"**설명**\n{reply.answer}"]
        scenario_title = "예를 들면"
    if reply.scenario:
        steps = "\n".join(f"{i}. {step}" for i, step in enumerate(reply.scenario, 1))
        parts.append(f"**{scenario_title}**\n{steps}")
    if reply.remaining:
        parts.append("**남은 일**\n" + "\n".join(f"- [ ] {r}" for r in reply.remaining))
    if reply.evidence:
        parts.append(
            "**근거**\n" + "\n".join(f"- {e}" for e in reply.evidence[:_MAX_REPLY_EVIDENCE])
        )
    parts.append("<sub>🤖 AI 답변. resolve와 approve는 사람이 정합니다.</sub>")
    parts.append(MARKER.format(run_id=run_id))
    return "\n\n".join(parts)
