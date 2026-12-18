import json
from pathlib import Path
from typing import Any

import pytest

from reviewbot.claude import ClaudeError, parse_events, relativize
from reviewbot.domain import Review


def events(*items: dict[str, Any]) -> str:
    return "\n".join(json.dumps(i) for i in items)


def test_parses_output_and_metrics():
    call = parse_events(
        events(
            {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Read"}]}},
            {
                "type": "result",
                "is_error": False,
                "duration_ms": 10,
                "num_turns": 2,
                "total_cost_usd": 0.1,
                "usage": {
                    "input_tokens": 1,
                    "cache_creation_input_tokens": 2,
                    "cache_read_input_tokens": 3,
                    "output_tokens": 4,
                },
                "structured_output": {"summary": "s", "data_flows": [], "candidates": []},
            },
        ),
        Review,
    )
    assert call.output.summary == "s"
    assert call.metrics["tools"] == {"Read": 1}


def test_error_result_raises():
    with pytest.raises(ClaudeError):
        parse_events(events({"type": "result", "is_error": True}), Review)


def test_local_paths_are_removed():
    text = "/home/me/data/repos/code/src/A.kt:3 /home/me/data/repos/docs/policy/user.md:1"
    result = relativize(text, Path("/home/me/data/repos/code"), [Path("/home/me/data/repos/docs")])
    assert result == "src/A.kt:3 docs/policy/user.md:1"


def test_data_flow_requires_the_search_that_found_its_readers():
    from pydantic import ValidationError

    from reviewbot.domain import DataFlow

    with pytest.raises(ValidationError):
        DataFlow(data="d", change="c", search="", readers=[])
    assert DataFlow(data="d", change="c", search="existsReceived", readers=[]).readers == []
