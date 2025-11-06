import io
import pytest
import pytest_check as check
from pdf_parser import PDFService

@pytest.mark.asyncio
async def test_parse_ok():
    svc = PDFService(chunk_size=200, chunk_overlap=50)
    with open("tests/data/sample.pdf", "rb") as f:
        parsed = await svc.parse(io.BytesIO(f.read()))
    check.greater_equal(parsed["metadata"]["num_pages"], 1)
    check.is_true(isinstance(parsed["chunks"], list))
    check.greater_equal(len(parsed["chunks"]), 1)


@pytest.mark.asyncio
async def test_parse_empty_raises():
    svc = PDFService()
    with pytest.raises(RuntimeError):
        await svc.parse(io.BytesIO(b""))


@pytest.mark.asyncio
async def test_parse_corrupt_raises():
    svc = PDFService()
    with pytest.raises(RuntimeError):
        await svc.parse(io.BytesIO(b"%PDF-1.4\n%% This is not a real PDF"))