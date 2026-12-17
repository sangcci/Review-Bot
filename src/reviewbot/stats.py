from collections import Counter
from statistics import median
from typing import Any


def summarize(runs: list[dict[str, Any]], feedback: list[dict[str, Any]]) -> str:
    ok = [r for r in runs if r["status"] == "ok"]
    out = [f"실행 {len(runs)}회 (성공 {len(ok)}, 실패 {len(runs) - len(ok)})"]
    if ok:
        found = sum(r["findings"]["found"] for r in ok)
        verified = sum(r["findings"]["verified"] for r in ok)
        selected = sum(r["findings"]["selected"] for r in ok)
        labels = Counter(label for r in ok for label in r["findings"]["labels"])
        cost = [
            sum(r.get(s, {}).get("cost_usd", 0) for s in ("review", "verify", "classify"))
            for r in ok
        ]
        out += [
            f"소요 시간 중앙값: {median(r['total_ms'] for r in ok) / 1000:.0f}초",
            f"API 환산 비용 중앙값: ${median(cost):.2f}",
            f"지적: 생성 {found} -> 분류 통과 {verified} -> 선택 {selected}",
            "표지: " + (", ".join(f"{k} {v}" for k, v in labels.items()) or "없음"),
        ]
    if feedback:
        replied = sum(1 for f in feedback if f["replies"])
        outdated = sum(1 for f in feedback if f["outdated"])
        silent = sum(
            1
            for f in feedback
            if not (f["replies"] or f["outdated"] or f["thumbs_up"] or f["thumbs_down"])
        )
        up = sum(f["thumbs_up"] for f in feedback)
        down = sum(f["thumbs_down"] for f in feedback)
        out += [
            f"게시한 인라인 코멘트 {len(feedback)}개",
            f"- 답글 있음: {replied}",
            f"- 이후 해당 코드 변경됨 (outdated): {outdated}",
            f"- 👍 {up}, 👎 {down}",
            f"- 반응 없음: {silent}",
        ]
    return "\n".join(out)
