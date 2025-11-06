import os
import uuid
import logging
from typing import Any
import chromadb
from sentence_transformers import SentenceTransformer
from agno.agent import Agent as AgnoAgent
from agno.models.openai import OpenAIChat
from dotenv import load_dotenv

load_dotenv()


logger = logging.getLogger("Rag-chatbot")

EMBEDDING_MODEL_NAME = os.environ.get("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
CHROMA_PERSIST_DIR = os.environ.get("CHROMA_DIR", None)
DEFAULT_NAMESPACE_PREFIX = "session_"


class ChromaStore:
    def __init__(self, persist_directory: str | None = None):
        try:
            if persist_directory:
                # On-disk, survives restarts
                self.client = chromadb.PersistentClient(path=persist_directory)
            else:
                # In-memory, wiped on process exit
                self.client = chromadb.EphemeralClient()
            self.cache: dict[str, object] = {}
            logger.info("ChromaStore initialized successfully.")
        except Exception as e:
            logger.exception("Failed to initialize ChromaStore.")
            raise RuntimeError(f"ChromaStore initialization failed: {e}")

    def get_or_create(self, namespace: str):
        try:
            if namespace in self.cache:
                return self.cache[namespace]
            try:
                coll = self.client.get_collection(name=namespace)
                logger.debug(f"Fetched existing collection '{namespace}'.")
            except Exception:
                coll = self.client.create_collection(name=namespace)
                logger.info(f"Created collection '{namespace}'.")
            self.cache[namespace] = coll
            return coll
        except Exception as e:
            logger.exception(f"Failed to get or create collection: {namespace}")
            raise RuntimeError(f"Collection retrieval/creation failed: {e}")

    def upsert(self, namespace: str, ids: list[str], docs: list[str],
               metas: list[dict], embs: list[list[float]]):
        try:
            coll = self.get_or_create(namespace)
            coll.upsert(ids=ids, documents=docs, metadatas=metas, embeddings=embs)
            logger.info(f"Upserted {len(ids)} documents into '{namespace}'.")
        except Exception as e:
            logger.exception(f"Upsert failed for namespace '{namespace}'.")
            raise RuntimeError(f"Failed to upsert embeddings: {e}")

    def query(self, namespace: str, query_emb: list[float], n_results: int = 4):
        try:
            coll = self.get_or_create(namespace)
            results = coll.query(
                query_embeddings=[query_emb],
                n_results=n_results,
                include=['documents', 'metadatas']
            )
            logger.debug(f"Query successful in namespace '{namespace}'. Returned {len(results.get('documents', [[]])[0])} docs.")
            return results
        except Exception as e:
            logger.exception(f"Query failed in namespace '{namespace}'.")
            raise RuntimeError(f"Chroma query failed: {e}")


class Embedder:
    def __init__(self, model_name: str = EMBEDDING_MODEL_NAME):
        try:
            self.model = SentenceTransformer(model_name)
            logger.info(f"Embedder initialized with model '{model_name}'.")
        except Exception as e:
            logger.exception("Failed to load SentenceTransformer model.")
            raise RuntimeError(f"Embedding model load failed: {e}")

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        try:
            arr = self.model.encode(texts, show_progress_bar=False, convert_to_numpy=True)
            return [x.tolist() for x in arr]
        except Exception as e:
            logger.exception("Embedding documents failed.")
            raise RuntimeError(f"Document embedding failed: {e}")

    def embed_query(self, text: str) -> list[float]:
        try:
            emb = self.model.encode([text], show_progress_bar=False, convert_to_numpy=True)[0].tolist()
            return emb
        except Exception as e:
            logger.exception("Embedding query failed.")
            raise RuntimeError(f"Query embedding failed: {e}")


class RAGAgent:
    def __init__(self, persist_dir: str | None = CHROMA_PERSIST_DIR):
        try:
            self.store = ChromaStore(persist_dir)
            self.embedder = Embedder()
            self.generator = AgnoAgent(
                model=OpenAIChat(
                    id="gpt-4o-mini",
                    api_key=os.environ.get("OPENAI_API_KEY")
                ),
                markdown=True
            )
            logger.info("RAGAgent initialized successfully.")
        except Exception as e:
            logger.exception("Failed to initialize RAGAgent.")
            raise RuntimeError(f"RAGAgent initialization failed: {e}")

    def _namespace(self, session_id: str | None) -> str:
        try:
            return DEFAULT_NAMESPACE_PREFIX + (session_id or "default")
        except Exception as e:
            logger.exception("Namespace generation failed.")
            raise RuntimeError(f"Namespace creation failed: {e}")

    def ingest_chunks(self, session_id: str | None, chunks: list[tuple], doc_name: str | None = None):
        try:
            texts = [c for c, _, _ in chunks]
            ids = [str(uuid.uuid4()) for _ in texts]
            metas = [{"source": doc_name or "uploaded", "chunk_index": i} for i in range(len(texts))]
            embs = self.embedder.embed_documents(texts)
            ns = self._namespace(session_id)
            self.store.upsert(ns, ids, texts, metas, embs)
            logger.info(f"Ingested {len(texts)} chunks into namespace '{ns}'.")
            return len(texts)
        except Exception as e:
            logger.exception("Chunk ingestion failed.")
            raise RuntimeError(f"Chunk ingestion failed: {e}")

    def retrieve(self, session_id: str | None, query: str, k: int = 4):
        try:
            ns = self._namespace(session_id)
            q_emb = self.embedder.embed_query(query)
            res = self.store.query(ns, q_emb, n_results=k)
            docs = res.get("documents", [[]])[0]
            logger.debug(f"Retrieved {len(docs)} documents from namespace '{ns}'.")
            return docs
        except Exception as e:
            logger.exception("Document retrieval failed.")
            raise RuntimeError(f"Retrieval failed: {e}")

    async def generate_stream(self, prompt: str, session_id: str | None = None, top_k: int = 4):
        """
        Retrieve top documents and stream real LLM response from OpenAI.
        """
        try:
            docs = self.retrieve(session_id, prompt, k=top_k)
            context = "\n\n".join(docs[:top_k]) if docs else "No relevant context found."
            full_prompt = (
                f"Answer the question using the following context:\n\n{context}\n\n"
                f"Question: {prompt}\n\nAnswer:"
            )

            async for chunk in self.generator.arun(full_prompt, stream=True):
                try:
                    if hasattr(chunk, 'content') and chunk.content:
                        yield chunk.content
                    elif isinstance(chunk, str):
                        yield chunk
                    elif hasattr(chunk, 'text') and chunk.text:
                        yield chunk.text
                except Exception as inner_e:
                    logger.warning(f"Streaming chunk processing failed: {inner_e}")
                    yield f"[StreamError] {inner_e}\n"
        except Exception as e:
            logger.exception("Error in streaming response generation.")
            yield f"[ERROR] Stream generation failed: {e}\n"