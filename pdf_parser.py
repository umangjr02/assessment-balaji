import io
import logging
from typing import Dict, List, Tuple
from PyPDF2 import PdfReader

logger = logging.getLogger("Rag-chatbot")


class PDFService:
    """
    Parse PDF and split into overlapping text chunks for RAG ingestion.
    Uses character-based chunking (simple and robust).
    """
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        try:
            if PdfReader is None:
                raise RuntimeError("PyPDF2 is required. Install with `pip install PyPDF2`.")
            assert chunk_size > chunk_overlap, "chunk_size must be larger than chunk_overlap"
            self.chunk_size = chunk_size
            self.chunk_overlap = chunk_overlap
        except AssertionError as e:
            logger.exception("Invalid chunking parameters provided.")
            raise ValueError(f"Invalid chunking parameters: {e}")
        except Exception as e:
            logger.exception("Unexpected initialization error in PDFService.")
            raise RuntimeError(f"PDFService initialization failed: {e}")

    async def parse(self, file_stream: io.BytesIO) -> Dict[str, object]:
        """
        Parse PDF bytes into plain text and return metadata.
        Returns: { 'text': full_text, 'metadata': { 'num_pages': int }, 'chunks': [(chunk_text, start_idx, end_idx), ...] }
        """
        try:
            file_stream.seek(0)
        except Exception as e:
            logger.exception("Failed to reset file stream position.")
            raise RuntimeError(f"Failed to reset stream: {e}")

        try:
            reader = PdfReader(file_stream)
        except Exception as e:
            logger.exception("Failed to initialize PdfReader.")
            raise RuntimeError(f"Failed to read PDF: {e}")

        pages_text = []
        try:
            for i, page in enumerate(reader.pages):
                try:
                    text = page.extract_text() or ""
                except Exception as e:
                    logger.warning(f"Failed to extract text from page {i}: {e}")
                    text = ""
                pages_text.append(text)
        except Exception as e:
            logger.exception("Unexpected error during PDF page iteration.")
            raise RuntimeError(f"Error iterating through pages: {e}")

        full_text = "\n\n".join(pages_text).strip()

        try:
            chunks = self._chunk_text(full_text)
        except Exception as e:
            logger.exception("Chunking process failed.")
            raise RuntimeError(f"Text chunking failed: {e}")

        metadata = {"num_pages": len(reader.pages)}

        return {"text": full_text, "metadata": metadata, "chunks": chunks}

    def _chunk_text(self, text: str) -> List[Tuple[str,int,int]]:
        """
        Break text into overlapping chunks.
        Returns list of (chunk_text, start_index, end_index).
        """
        try:
            if not text:
                return []
            step = self.chunk_size - self.chunk_overlap
            n = len(text)
            chunks = []
            start = 0

            while start < n:
                end = start + self.chunk_size
                chunk = text[start:end]
                chunks.append((chunk, start, min(end, n)))
                start += step

            return chunks
        except Exception as e:
            logger.exception("Error occurred while splitting text into chunks.")
            raise RuntimeError(f"Chunking failed: {e}")