import re
from pathlib import PurePosixPath

from reviewbot.citations import Resolver
from reviewbot.domain import (
    CheckResult,
    Citation,
    Dropped,
    Evidence,
    Finding,
    InlineComment,
    Label,
    Reply,
    ReplyKind,
    Source,
)

_LANGUAGES = {
    ".kt": "kotlin",
    ".kts": "kotlin",
    ".java": "java",
    ".py": "python",
    ".sql": "sql",
    ".yml": "yaml",
    ".yaml": "yaml",
    ".json": "json",
}

MARKER = "<!-- reviewbot:{run_id} -->"
_MAX_REPLY_EVIDENCE = 3
_PRIORITY = {Label.REQUIRED: 0, Label.QUESTION: 1, Label.SUGGESTION: 2}


def select(findings: list[Finding], limit: int) -> list[Finding]:
    return sorted(findings, key=lambda f: _PRIORITY[f.label])[:limit]


def _cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|")


def _details(title: str, content: str) -> str:
    # summary 다음에 빈 줄이 있어야 GitHub가 안쪽을 Markdown으로 렌더링한다.
    return f"<details>\n<summary>{title}</summary>\n\n{content}\n\n</details>"


def _snippet(evidence: Evidence, citation: Citation) -> str:
    link = f"[{citation.label}]({citation.url})"
    if evidence.source is Source.DOCS:
        quoted = "\n".join(f"> {line}".rstrip() for line in citation.text.splitlines())
        return f"{link}\n\n{quoted}"
    longest = max((len(run) for run in re.findall(r"`+", citation.text)), default=0)
    fence = "`" * max(3, longest + 1)
    language = _LANGUAGES.get(PurePosixPath(evidence.path).suffix, "")
    return f"{link}\n{fence}{language}\n{citation.text}\n{fence}"


def _evidence(items: list[Evidence], resolve: Resolver) -> str:
    blocks = []
    for i, evidence in enumerate(items, 1):
        title = f"**{i}. {' '.join(evidence.note.split())}**"
        citation = resolve(evidence)
        blocks.append(f"{title}\n{_snippet(evidence, citation)}" if citation else title)
    return "\n\n".join(blocks)


def _text(finding: Finding, resolve: Resolver) -> str:
    parts = [f"**{finding.label}: {finding.title}**"]
    if finding.scenario:
        steps = "\n".join(f"{i}. {step}" for i, step in enumerate(finding.scenario, 1))
        parts.append(_details("<b>시나리오</b>", steps))
    if finding.evidence:
        parts.append(_details("<b>근거</b>", _evidence(finding.evidence, resolve)))
    if len(finding.options) == 1:
        option = finding.options[0]
        parts.append(f"**수정 방향**\n{option.method} ({option.tradeoff})")
    elif finding.options:
        rows = [f"| {_cell(o.method)} | {_cell(o.tradeoff)} |" for o in finding.options]
        table = "\n".join(["| 방법 | 트레이드 오프 |", "| --- | --- |", *rows])
        parts.append(f"**선택지**\n\n{table}")
    parts.append("<sub>🤖 AI 리뷰. 반영 여부는 작성자가 정합니다.</sub>")
    return "\n\n".join(parts)


def ci_text(results: list[CheckResult] | None) -> str:
    if not results:
        return ""
    states = []
    for r in results:
        if r.status != "completed":
            state = "진행 중"
        elif r.conclusion in ("success", "neutral"):
            state = "통과"
        else:
            state = "실패"
        states.append(f"{r.name} {state}")
    return ", ".join(states)


RELIABILITY_URL = (
    "https://github.com/sangcci/Review-Bot/blob/main/docs/operations/review-reliability.md"
)
NOTICE = f"""\
🤖 AI 리뷰입니다. 해당 리뷰를 반영할지는 직접 판단해서 정해주세요!
- bot은 코드를 실행하지 않고, 읽어서 확인합니다.
- LLM은 매번 리뷰 결과가 달라질 수 있습니다.
- diff 밖에서의 누락은 놓치기 쉬워, 비즈니스 맥락, 관련된 로직의 영향은 직접 확인해주셔야 합니다.
- 리뷰가 잘하는 것과 놓치기 쉬운 것은 [리뷰 신뢰도]({RELIABILITY_URL})에서 확인할 수 있습니다."""


def _summary(summary: str, findings: list[Finding], dropped: list[Dropped], ci: str) -> str:
    parts = [f"**변경 요약**\n{summary}"]
    questions = [f for f in findings if f.label is Label.QUESTION]
    if questions:
        parts.append("**사람이 판단할 것**\n" + "\n".join(f"- {f.title}" for f in questions))
    counts = ", ".join(f"{label} {sum(f.label is label for f in findings)}" for label in Label)
    parts.append(f"**지적:** {counts}")
    if ci:
        parts.append(f"**CI:** {ci}")
    if dropped:
        items = "\n".join(
            f"- `{d.candidate.file}:{d.candidate.line}` {d.candidate.title}\n  - {d.reason}"
            for d in dropped
        )
        parts.append(_details(f"올리지 않은 후보 {len(dropped)}개", items))
    parts.append(NOTICE)
    return "\n\n".join(parts)


def render(
    summary: str,
    findings: list[Finding],
    dropped: list[Dropped],
    lines: dict[str, set[int]],
    run_id: str,
    resolve: Resolver,
    ci: str = "",
) -> tuple[str, list[InlineComment]]:
    marker = MARKER.format(run_id=run_id)
    comments: list[InlineComment] = []
    outside: list[str] = []
    for f in findings:
        if f.line in lines.get(f.file, set()):
            comments.append(
                InlineComment(path=f.file, line=f.line, body=f"{_text(f, resolve)}\n\n{marker}")
            )
        else:
            outside.append(f"`{f.file}:{f.line}`\n\n{_text(f, resolve)}")
    sections = [_summary(summary, findings, dropped, ci), *outside]
    return "\n\n---\n\n".join(sections) + f"\n\n{marker}", comments


def preview(body: str, comments: list[InlineComment]) -> str:
    return "\n\n".join([body, *(f"[{c.path}:{c.line}]\n{c.body}" for c in comments)])


def render_reply(reply: Reply, sha: str, run_id: str, resolve: Resolver) -> str:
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
        parts.append(f"**근거**\n\n{_evidence(reply.evidence[:_MAX_REPLY_EVIDENCE], resolve)}")
    parts.append("<sub>🤖 AI 답변. resolve와 approve는 사람이 정합니다.</sub>")
    parts.append(MARKER.format(run_id=run_id))
    return "\n\n".join(parts)
