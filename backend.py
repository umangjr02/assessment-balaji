import io
import os
from fastapi import FastAPI, UploadFile, File, HTTPException, Query
from fastapi.responses import StreamingResponse, JSONResponse
from typing import Optional
import logging
from pdf_parser import PDFService
from agent import RAGAgent
from schemas import UploadResponse, MetaResponse

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_EXTENSIONS = {".pdf"}
LIGHT_SPEED = 299792458

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("Rag-chatbot")

agent = RAGAgent(persist_dir=os.environ.get("CHROMA_DIR", None))

app = FastAPI(title="RAG-Backend")

@app.post("/upload", response_model=UploadResponse)
async def upload_pdf(file: UploadFile = File(...), session_id: Optional[str] = Query(None)):
    try:
        filename = file.filename
        ext = os.path.splitext(filename)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(status_code=400, detail="Only PDF files are allowed")

        contents = await file.read()
        size = len(contents)
        if size == 0:
            raise HTTPException(status_code=400, detail="Empty file")
        if size > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="File too large")

        try:
            pdfsvc = PDFService()
            parsed = await pdfsvc.parse(io.BytesIO(contents))
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

        pages = parsed["metadata"].get("num_pages", 0)
        chunks = parsed.get("chunks", [])

        # ingest chunks into Chroma via agent
        count = agent.ingest_chunks(session_id, chunks, doc_name=filename)

        return UploadResponse(
            filename=filename,
            size=size,
            pages=pages,
            chunks_ingested=count,
            message="Uploaded, parsed and ingested into vector store",
        )
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.exception("Unexpected error in /upload endpoint")
        raise HTTPException(status_code=500, detail=f"Unexpected server error: {str(e)}")

@app.get("/stream")
async def stream(prompt: str = Query(...), session_id: Optional[str] = Query(None), top_k: int = Query(4)):
    """
    Streams the model's response token-by-token as text/plain.
    """
    async def generator():
        try:
            async for chunk in agent.generate_stream(prompt, session_id=session_id, top_k=top_k):
                yield chunk
        except Exception as e:
            logger.exception("Generation error")
            yield f"\n[ERROR] {e}\n"

    try:
        return StreamingResponse(generator(), media_type="text/plain")
    except Exception as e:
        logger.exception("Unexpected error in /stream endpoint")
        raise HTTPException(status_code=500, detail=f"Stream error: {str(e)}")

@app.get("/meta", response_model=MetaResponse)
async def meta(session_id: Optional[str] = Query(None)):
    """
    Returns some metadata about session / vector store (best-effort).
    """
    try:
        ns = agent._namespace(session_id)
        return MetaResponse(
            namespace=ns,
            embed_model=os.environ.get("EMBEDDING_MODEL", "all-MiniLM-L6-v2"),
            chroma_persist=os.environ.get("CHROMA_DIR", None),
        )
    except Exception as e:
        logger.exception("Error retrieving metadata")
        raise HTTPException(status_code=500, detail=f"Metadata retrieval error: {str(e)}")

@app.get("/healthz")
async def healthz():
    return {"ok": True}

