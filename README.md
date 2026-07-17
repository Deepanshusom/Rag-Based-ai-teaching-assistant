# 🎓 RAG AI Teaching Assistant v2

A production-grade RAG pipeline powered by **LangChain + LangGraph + ChromaDB + FastAPI + Streamlit**.

---

## Architecture

```
                     User
                       │
                       ▼
              Streamlit Frontend      ← Dark UI, chat + upload + status pages
                       │
              REST API Calls (httpx)
                       │
                       ▼
                 FastAPI Backend      ← /chat  /ingest  /health
                       │
         ┌─────────────┼─────────────┐
         │             │             │
         ▼             ▼             ▼
     LangChain     LangGraph    PostgreSQL
    (splitter,    (RAG graph:   (chat history,
     prompts)      4 nodes)      documents)
         │             │
         └──────┬───────┘
                ▼
         Retrieval Pipeline
                │
         Query Rewriting       ← LLM rewrites vague queries
                │
         Hybrid Retrieval      ← Dense (cosine) + Sparse (BM25-style)
                │
            ChromaDB           ← Persistent vector store
                │
       sentence-transformers   ← Local embeddings (free)
                │
            Documents          ← Video → Whisper → chunks
                │
                ▼
    Gemini / Ollama (free!)    ← LLM generates grounded answer
                │
                ▼
     Response + Citations
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Streamlit |
| Backend | FastAPI + Uvicorn |
| RAG Orchestration | LangGraph (4-node graph) |
| LLM | Google Gemini (free) or Ollama (local) |
| Embeddings | sentence-transformers (local, free) |
| Vector DB | ChromaDB (persistent) |
| Relational DB | PostgreSQL |
| ORM | SQLAlchemy |
| Transcription | OpenAI Whisper (local) |
| Package Manager | uv |

---

## Quick Start

### 1 — Setup

**Windows:**
```
.\setup.bat
```

**Linux / macOS:**
```bash
bash setup.sh
```

### 2 — Start PostgreSQL

```bash
docker compose up -d
```
> No Docker? Update `DATABASE_URL` in `.env` to point to your PostgreSQL instance.

### 3 — Get a free Gemini API key

1. Go to **https://aistudio.google.com/apikey**
2. Click **Create API Key**
3. Paste it into `.env`:
```
GOOGLE_API_KEY=your_key_here
```

### 4 — Run the app (2 terminals)

**Terminal 1 — FastAPI backend:**
```bash
uv run uvicorn backend.main:app --reload --port 8000
```

**Terminal 2 — Streamlit frontend:**
```bash
uv run streamlit run frontend/app.py
```

Open **http://localhost:8501** in your browser.

---

## Using the App

### Step 1 — Upload Videos
Go to **📥 Ingest** → drag & drop your lecture videos → click **Ingest All**

Processing pipeline (runs in background):
```
Video → MP3 (MoviePy) → Transcript (Whisper) → Chunks (LangChain) → ChromaDB
```

### Step 2 — Check Status
Go to **📊 Status** to see ingestion progress and chunk counts.

### Step 3 — Chat
Go to **💬 Chat** and ask anything about your lectures!

---

## LangGraph RAG Pipeline

```
[START]
   │
   ▼
rewrite_query      ← Makes vague queries more specific
   │
   ▼
retrieve_chunks    ← Hybrid: 70% semantic + 30% keyword
   │
   ▼
grade_relevance    ← Filters out irrelevant chunks
   │
   ▼
generate_answer    ← Grounded answer with [Source N] citations
   │
   ▼
 [END]
```

---

## Configuration (`.env`)

| Variable | Default | Description |
|----------|---------|-------------|
| `LLM_PROVIDER` | `gemini` | `gemini` or `ollama` |
| `GOOGLE_API_KEY` | — | **Required for Gemini** |
| `GEMINI_MODEL` | `gemini-1.5-flash` | Fast free model |
| `OLLAMA_MODEL` | `llama3` | For local LLM |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Local embeddings |
| `CHROMA_PATH` | `./data/chroma` | Vector DB storage |
| `DATABASE_URL` | `postgresql://...` | PostgreSQL connection |
| `WHISPER_MODEL` | `base` | Transcription model |
| `TOP_K` | `5` | Chunks retrieved per query |
| `CHUNK_SIZE` | `500` | Words per chunk |
| `CHUNK_OVERLAP` | `50` | Overlap between chunks |

---

## Using Ollama (Fully Local, 100% Free)

```bash
# Install Ollama from https://ollama.com
ollama pull llama3

# Update .env
LLM_PROVIDER=ollama
OLLAMA_MODEL=llama3
```

No internet needed after pulling the model!

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Backend health + chunk count |
| `POST` | `/ingest/upload` | Upload & ingest a file |
| `GET` | `/ingest/status` | List all documents |
| `POST` | `/chat` | Ask a question |
| `GET` | `/chat/history/{id}` | Get session messages |
| `GET` | `/chat/sessions` | List recent sessions |

Interactive docs: **http://localhost:8000/docs**

---

## Project Structure

```
rag_teaching_assistant_v2/
├── backend/
│   ├── __init__.py
│   ├── config.py          ← Pydantic settings from .env
│   ├── database.py        ← SQLAlchemy models (PostgreSQL)
│   ├── vectorstore.py     ← ChromaDB + hybrid retrieval
│   ├── rag_graph.py       ← LangGraph 4-node pipeline
│   └── main.py            ← FastAPI routes
├── frontend/
│   ├── __init__.py
│   └── app.py             ← Streamlit UI
├── data/
│   ├── chroma/            ← ChromaDB persistent storage
│   └── uploads/           ← Uploaded files
├── docker-compose.yml     ← PostgreSQL via Docker
├── pyproject.toml         ← uv dependencies
├── setup.bat              ← Windows setup
├── setup.sh               ← Linux/macOS setup
└── .env.example           ← Config template
```

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `Cannot connect to backend` | Run `uvicorn backend.main:app --reload` |
| `No documents indexed` | Upload files on the Ingest page |
| PostgreSQL connection error | Run `docker compose up -d` |
| Whisper slow | Use `WHISPER_MODEL=tiny` in `.env` |
| `GOOGLE_API_KEY not set` | Get free key at aistudio.google.com |
| Out of memory | Use Ollama with a smaller model (`phi3`) |
