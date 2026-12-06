import json

import httpx
import pytest
from procureiq.matching import propose_lines
from procureiq.providers import TextProvider


def test_provider_disabled_and_url_boundary():
    with pytest.raises(ValueError, match="HTTPS"):
        TextProvider("http://external.example", "test")
    with pytest.raises(ValueError, match="disabled"):
        TextProvider("http://127.0.0.1:11434/v1", "test").recommend({"findings": []})


@pytest.mark.parametrize("invalid", [None, "evidence", "approval", "structure"])
def test_provider_contract_without_network(invalid):
    result = {"findings": [{"document_ids": ["invoice-1"], "code": "QUANTITY"}]}
    recommendation = {
        "summary": "Review receipt evidence.",
        "evidence_document_ids": ["invoice-1"],
        "requires_human_review": True,
        "financial_approval": False,
    }
    if invalid == "evidence":
        recommendation["evidence_document_ids"] = ["other-workspace-document"]
    if invalid == "approval":
        recommendation["financial_approval"] = True
    if invalid == "structure":
        recommendation.pop("summary")
    calls = []

    def respond(request):
        calls.append(json.loads(request.content))
        return httpx.Response(
            200, json={"choices": [{"message": {"content": json.dumps(recommendation)}}]}
        )

    provider = TextProvider(
        "https://provider.invalid/v1",
        "fixture-model",
        enabled=True,
        transport=httpx.MockTransport(respond),
    )
    if invalid:
        with pytest.raises(ValueError):
            provider.recommend(result)
    else:
        observed = provider.recommend(result)
        assert observed["llm_used"] and observed["financial_approval"] is False
    assert len(calls) == 1 and calls[0]["max_tokens"] == 700


def test_global_assignment_is_a_review_proposal():
    lines = [{"description": "Brass valve 10 mm"}, {"description": "Steel pipe 20 mm"}]
    other = [{"description": "20 mm Steel pipe"}, {"description": "10 mm Brass valve"}]
    proposals = propose_lines(lines, other)
    assert [(p["order_line"], p["other_line"]) for p in proposals] == [(0, 1), (1, 0)]
    assert all(p["requires_human_review"] for p in proposals)
    assert propose_lines([], other) == []
