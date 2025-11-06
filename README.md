# 📚 RAG Document Chatbot

A **Retrieval-Augmented Generation (RAG)** chatbot built with **FastAPI**, **Agno**, and **NiceGUI** that enables you to upload PDF documents and ask questions about their content with real-time streaming responses.

> **Built for**: Python Engineer Challenge — TacticalEdgeAI

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com/)

---

## 🎯 Overview

This project demonstrates a complete RAG pipeline that:
- Accepts PDF document uploads
- Parses and chunks documents intelligently
- Generates embeddings and stores them in a vector database
- Retrieves relevant context for user queries
- Streams AI-generated responses in real-time

**Live Demo**: Upload a PDF → Ask questions → Get contextual answers instantly

---

## ✨ Features

### 🚀 Core Capabilities
- **📤 PDF Upload & Processing**: Automatic document parsing and chunking with overlap
- **🔍 Semantic Search**: Vector embeddings using SentenceTransformer for accurate retrieval
- **💬 Streaming Responses**: Real-time token streaming from OpenAI via Server-Sent Events
- **🧠 RAG Pipeline**: Retrieval-Augmented Generation with ChromaDB vector store
- **👥 Multi-Session Support**: Isolated namespaces per user session
- **⚡ Async Architecture**: Non-blocking operations throughout the stack

### 🛠️ Technical Highlights
- **FastAPI Backend**: High-performance async API with automatic OpenAPI docs
- **Agno Integration**: Leverages Agno's Agent and OpenAIChat for conversational AI
- **NiceGUI Frontend**: Clean, reactive UI with live status updates
- **ChromaDB**: Persistent vector storage with efficient similarity search
- **Type Safety**: Pydantic models for request/response validation

---

## 🏗️ Architecture

```
┌─────────────────┐
│  User (Browser) │
└────────┬────────┘
         │
         ▼
┌─────────────────────────┐
│   NiceGUI Frontend      │
│   (localhost:8080)      │
└────────┬────────────────┘
         │ async httpx
         ▼
┌─────────────────────────┐
│   FastAPI Backend       │
│   (localhost:8800)      │
├─────────────────────────┤
│ /upload  → Parse PDF    │
│ /stream  → RAG Query    │
│ /meta    → Metadata     │
│ /healthz → Health Check │
└────────┬────────────────┘
         │
         ▼
┌─────────────────────────┐
│   Core Components       │
├─────────────────────────┤
│ • pdf_parser.py         │
│   └─ PDFService         │
│ • agent.py              │
│   └─ RAGAgent           │
│ • backend.py            │
│   └─ API Routes         │
│ • ui.py                 │
│   └─ Interface          │
└─────────────────────────┘
         │
         ▼
┌─────────────────────────┐
│   Data Layer            │
├─────────────────────────┤
│ • ChromaDB (vectors)    │
│ • OpenAI API            │
│ • SentenceTransformer   │
└─────────────────────────┘
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.9 or higher
- OpenAI API key
- ~500MB disk space for models and dependencies

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/<your-username>/rag-chatbot.git
cd rag-chatbot
```

2. **Create virtual environment**
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure environment**
```bash
cp .env.example .env
```

Edit `.env` with your settings:
```ini
OPENAI_API_KEY=sk-your-api-key-here
EMBEDDING_MODEL=all-MiniLM-L6-v2
CHROMA_DIR=.chroma
```

### Running the Application

1. **Start the FastAPI backend**
```bash
uvicorn backend:app --host 0.0.0.0 --port 8800 --reload
```

2. **Start the NiceGUI frontend** (in a new terminal)
```bash
python ui.py
```

3. **Open your browser**
```
http://localhost:8080
```

The API documentation is available at:
```
http://localhost:8800/docs
```

---

## 📖 Usage

### Uploading a Document
1. Click the **"Upload PDF"** button
2. Select your PDF file (max 10MB recommended)
3. Wait for processing confirmation
4. View document metadata (pages, chunks, tokens)

### Asking Questions
1. Type your question in the chat input
2. Press Enter or click Send
3. Watch the response stream in real-time
4. Continue the conversation with follow-up questions

### Example Queries
```
"What is the main topic of this document?"
"Summarize the key findings in section 3"
"What recommendations does the author make?"
"Explain the methodology used in the study"
```

---

## 🧪 Testing

The project includes comprehensive unit and integration tests using **pytest**.

### Run Specific Test Suites
```bash
# Unit tests only
pytest tests/unit/test_pdf_parser.py -v

# Integration tests only
pytest tests/integration/test_flow.py -v
```

### Test Structure
```
tests/
├── data/
│   └── sample.pdf              # Test PDF file
├── unit/
│   └── test_pdf_parser.py      # PDF parsing tests
└── integration/
    └── test_flow.py            # End-to-end flow tests
```

### What's Tested
- ✅ PDF parsing and text extraction
- ✅ Document chunking with overlap
- ✅ Vector embedding generation
- ✅ ChromaDB storage and retrieval
- ✅ Streaming response generation
- ✅ API endpoint responses
- ✅ Session isolation

---

## 🛠️ Development Setup

### Cursor IDE Configuration

This project was developed using **Cursor** with the following setup:

#### MCP Servers
- **Agno Docs**: AI agent framework documentation
- **NiceGUI Docs**: UI framework reference
- **FastAPI Docs**: API framework documentation

#### Code Quality Tools
```yaml
lint: ruff
format: black
typecheck: mypy
```

#### `.cursorrules` Configuration
```yaml
lint: ruff
format: black
typecheck: mypy
docs:
  - agno
  - nicegui
  - fastapi
```

#### Cursor Features Used
- 📚 Inline documentation lookups for Agno API
- ✨ Auto-completion for Pydantic model fields
- 🔍 Live lint feedback (ruff + mypy)
- 📝 Incremental commits with diff staging
- 🤖 AI-assisted refactoring and debugging

---

## 📡 API Reference

### Endpoints

#### `POST /upload`
Upload and process a PDF document.

**Request**: `multipart/form-data`
- `file`: PDF file (required)
- `session_id`: Session identifier (optional, auto-generated if not provided)

**Response**:
```json
{
  "status": "success",
  "session_id": "session_abc123",
  "metadata": {
    "filename": "document.pdf",
    "pages": 42,
    "chunks": 156,
    "total_tokens": 12450
  }
}
```

#### `GET /stream`
Stream a response to a query using RAG.

**Query Parameters**:
- `prompt`: User question (required)
- `session_id`: Session identifier (required)

**Response**: `text/event-stream`
```
data: {"chunk": "The document discusses..."}
data: {"chunk": " various approaches to..."}
data: {"chunk": " machine learning."}
data: {"done": true}
```

#### `GET /meta`
Get session metadata.

**Query Parameters**:
- `session_id`: Session identifier (required)

**Response**:
```json
{
  "session_id": "session_abc123",
  "document_count": 1,
  "chunk_count": 156,
  "created_at": "2025-11-06T10:30:00Z"
}
```

#### `GET /healthz`
Health check endpoint.

**Response**:
```json
{
  "status": "healthy",
  "timestamp": "2025-11-06T10:30:00Z"
}
```

---

## 🏛️ Design Decisions

| Component | Choice | Rationale |
|-----------|--------|-----------|
| **Vector Store** | ChromaDB | Lightweight, local persistence, easy setup |
| **Embeddings** | SentenceTransformer (MiniLM-L6-v2) | Fast inference, good accuracy, runs locally |
| **LLM Framework** | Agno + OpenAIChat | Simple integration, built-in streaming support |
| **Web Framework** | FastAPI | Async native, automatic docs, high performance |
| **UI Framework** | NiceGUI | Python-native, async-friendly, minimal boilerplate |
| **Session Management** | Namespaced collections | Clean isolation between users |
| **Validation** | Pydantic | Type safety, automatic validation, clear errors |
| **Testing** | pytest + pytest-check | Clear assertions, detailed failure messages |

### Trade-offs Considered

**ChromaDB vs. Pinecone/Weaviate**
- ✅ Chose ChromaDB for local development simplicity
- ⚠️ Trade-off: Less scalable for production (easily swappable)

**SentenceTransformer vs. OpenAI Embeddings**
- ✅ Chose local embeddings for speed and cost
- ⚠️ Trade-off: Slightly lower accuracy than `text-embedding-3-large`

**NiceGUI vs. React/Vue**
- ✅ Chose NiceGUI for Python-only stack
- ⚠️ Trade-off: Less customizable than full JS frameworks

---

## 📁 Project Structure

```
rag-chatbot/
├── backend.py              # FastAPI application
├── ui.py                   # NiceGUI frontend
├── agent.py                # RAGAgent implementation
├── pdf_parser.py           # PDF processing service
├── requirements.txt        # Python dependencies
├── .env.example           # Environment template
├── README.md              # This file
├── .chroma/               # ChromaDB storage (gitignored)
├── tests/
  ├── conftest.py
  ├── data/
  │   └── sample.pdf
  ├── unit/
  │   └── test_pdf_parser.py
  └── integration/
      └── test_flow.py
```

---

## 🔐 Security Notes

- **API Keys**: Never commit `.env` to version control
- **File Upload**: Maximum file size is enforced (configurable)
- **Input Validation**: All inputs are validated via Pydantic
- **Session Isolation**: Each session has its own namespace
- **CORS**: Configure appropriately for production deployment

---

# Run both services
```bash
uvicorn backend:app --host 0.0.0.0 --port 8800 # for backend
python ui.py # for frontend
```

---

### Production Considerations
- Use **nginx** as reverse proxy
- Enable **HTTPS** with Let's Encrypt
- Set up **rate limiting** on API endpoints
- Configure **logging** and monitoring
- Use **Redis** for session management at scale
- Consider **managed vector DB** (Pinecone/Weaviate) for production

---

## 🤝 Contributing

Contributions are welcome! Please follow these guidelines:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Code Style
- Run `black` for formatting
- Run `ruff` for linting
- Run `mypy` for type checking
- Write tests for new features

---

## 🙏 Acknowledgments

- **TacticalEdgeAI** for the challenge prompt
- **Agno** for the agent framework
- **NiceGUI** for the UI framework
- **ChromaDB** for vector storage
- **Sentence Transformers** for embeddings

---

## 📧 Contact

For questions or feedback, please open an issue on GitHub.

---

## 🐇 Easter Eggs

```python
LIGHT_SPEED = 299792458  # m/s - The speed of light in vacuum (SI definition)
```

*"follow the white rabbit"* 🐰

---

