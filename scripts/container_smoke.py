"""Exercise the full no-key desktop workflow against a running container."""

import http.cookiejar
import json
import urllib.request


def main():
    client = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
    )

    def call(path, payload=None):
        body = json.dumps(payload).encode() if payload is not None else None
        request = urllib.request.Request(
            "http://127.0.0.1:8001" + path,
            data=body,
            headers={"Content-Type": "application/json", "Origin": "http://127.0.0.1:8001"},
        )
        with client.open(request, timeout=60) as response:
            return response.read()

    assert b"root" in call("/ProcureIQ/")
    call("/api/v1/auth/desktop", {})
    documents = json.loads(call("/api/v1/samples/partial-delivery", {}))
    case = json.loads(call("/api/v1/cases", {"document_ids": [d["id"] for d in documents]}))
    assert case["result"]["comparisons"][0]["unsupported_amount"] == "2500.00"
    result = json.loads(call(f"/api/v1/cases/{case['id']}/investigate", {}))
    assert len(result["investigation"]["tool_trace"]) == 7
    assert call(f"/api/v1/cases/{case['id']}/export/pdf").startswith(b"%PDF-")
    print(
        "PASS: container frontend, no-key session, source ingestion, reconciliation, tools and PDF export"
    )


if __name__ == "__main__":
    main()
