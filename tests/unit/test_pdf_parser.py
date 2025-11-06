import asyncio
import httpx
import pytest
import pytest_check as check

BASE = "http://localhost:8800"


@pytest.mark.asyncio
async def test_upload_and_stream():
    async with httpx.AsyncClient(timeout=60.0) as client:
        with open("tests/data/sample.pdf", "rb") as f:
            files = {"file": ("sample.pdf", f, "application/pdf")}
            r = await client.post(f"{BASE}/upload", files=files, params={"session_id": "it1"})

        check.equal(r.status_code, 200)
        data = r.json()
        check.greater(data["chunks_ingested"], 0)

        # Stream and verify chunked (multi-part) response
        chunks = []
        async with client.stream(
            "GET",
            f"{BASE}/stream",
            params={"prompt": "Summarize the document", "session_id": "it1", "top_k": 4},
        ) as resp:
            check.equal(resp.status_code, 200)
            async for part in resp.aiter_text():
                if part:
                    chunks.append(part)

        check.greater(len("".join(chunks)), 0)
        check.greater(len(chunks), 1)  # prove it's streaming, not a single blob